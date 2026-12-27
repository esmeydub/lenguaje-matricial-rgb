#include "job.h"

// Keep the same Vulkan allocation, memory visibility and timestamp helpers as
// the vector backend. This profile has its own dispatch and transfer sizes.
#include "../transfer.c"

_Static_assert(sizeof(Scalar) == 12, "scalar ABI");

static VkDescriptorSet bind_reduction(Job *job, VkDeviceSize partial_bytes) {
    VkDevice device = job->device->device;
    VkDescriptorPoolSize size = {VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, 3};
    VkDescriptorPoolCreateInfo pool = {.sType = VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,
        .maxSets = 1, .poolSizeCount = 1, .pPoolSizes = &size};
    VK(vkCreateDescriptorPool(device, &pool, NULL, &job->descriptors));
    VkDescriptorSet set;
    VkDescriptorSetAllocateInfo allocation = {.sType = VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,
        .descriptorPool = job->descriptors, .descriptorSetCount = 1, .pSetLayouts = &job->device->descriptors};
    VK(vkAllocateDescriptorSets(device, &allocation, &set));
    VkDescriptorBufferInfo info[] = {
        {job->input[0].buffer, 0, job->input_bytes}, {job->input[1].buffer, 0, partial_bytes},
        {job->output.buffer, 0, job->output_bytes}
    };
    VkWriteDescriptorSet writes[3];
    for (uint32_t i = 0; i < 3; ++i) writes[i] = (VkWriteDescriptorSet){
        .sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, .dstSet = set, .dstBinding = i,
        .descriptorCount = 1, .descriptorType = VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, .pBufferInfo = &info[i]
    };
    vkUpdateDescriptorSets(device, 3, writes, 0, NULL);
    return set;
}

static void submit_shape(Job *job, uint32_t shape, uint32_t groups) {
    vkCmdPushConstants(job->command, job->device->layout, VK_SHADER_STAGE_COMPUTE_BIT, 0, sizeof(shape), &shape);
    vkCmdDispatch(job->command, groups, 1, 1);
}

static void record_reduction(Reduction *r, VkDescriptorSet set) {
    Job *job = &r->base;
    Device *d = job->device;
    VkCommandBufferAllocateInfo alloc = {.sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,
        .commandPool = d->commands, .level = VK_COMMAND_BUFFER_LEVEL_PRIMARY, .commandBufferCount = 1};
    VK(vkAllocateCommandBuffers(d->device, &alloc, &job->command));
    VkCommandBuffer c = job->command;
    VkCommandBufferBeginInfo begin = {.sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
    VK(vkBeginCommandBuffer(c, &begin));
    vkCmdResetQueryPool(c, job->queries, 0, 4);
    vkCmdWriteTimestamp(c, VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT, job->queries, 0);
    barrier(c, VK_PIPELINE_STAGE_HOST_BIT, VK_ACCESS_HOST_WRITE_BIT,
            VK_PIPELINE_STAGE_TRANSFER_BIT, VK_ACCESS_TRANSFER_READ_BIT);
    VkBufferCopy upload = {0, 0, job->input_bytes};
    vkCmdCopyBuffer(c, job->stage.buffer, job->input[0].buffer, 1, &upload);
    barrier(c, VK_PIPELINE_STAGE_TRANSFER_BIT, VK_ACCESS_TRANSFER_WRITE_BIT,
            VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT, VK_ACCESS_SHADER_READ_BIT);
    vkCmdWriteTimestamp(c, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, job->queries, 1);

    vkCmdBindPipeline(c, VK_PIPELINE_BIND_POINT_COMPUTE, d->pipeline);
    vkCmdBindDescriptorSets(c, VK_PIPELINE_BIND_POINT_COMPUTE, d->layout, 0, 1, &set, 0, NULL);
    if (r->groups == 1) {
        submit_shape(job, job->count | UINT32_C(0x40000000), 1);
    } else {
        submit_shape(job, job->count, r->groups);
        barrier(c, VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT, VK_ACCESS_SHADER_WRITE_BIT,
                VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT, VK_ACCESS_SHADER_READ_BIT);
        submit_shape(job, r->groups | UINT32_C(0x80000000), 1);
    }
    barrier(c, VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT, VK_ACCESS_SHADER_WRITE_BIT,
            VK_PIPELINE_STAGE_TRANSFER_BIT, VK_ACCESS_TRANSFER_READ_BIT);
    vkCmdWriteTimestamp(c, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, job->queries, 2);

    VkBufferCopy download = {0, job->input_bytes, job->output_bytes};
    vkCmdCopyBuffer(c, job->output.buffer, job->stage.buffer, 1, &download);
    barrier(c, VK_PIPELINE_STAGE_TRANSFER_BIT, VK_ACCESS_TRANSFER_WRITE_BIT,
            VK_PIPELINE_STAGE_HOST_BIT, VK_ACCESS_HOST_READ_BIT);
    vkCmdWriteTimestamp(c, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, job->queries, 3);
    VK(vkEndCommandBuffer(c));
}

Reduction reduction_open(Device *d, uint32_t count) {
    if (!count || count > REDUCE_MAX_COUNT) fatal("reduction count");
    uint32_t groups = (count - 1) / REDUCE_GROUP + 1;
    if (groups > 2048) groups = 2048;
    Reduction r = {.base = {.device = d, .count = count, .group = REDUCE_GROUP,
        .input_bytes = (VkDeviceSize)count * sizeof(uint32_t), .output_bytes = sizeof(Scalar)}, .groups = groups};
    Job *job = &r.base;
    VkDeviceSize partial_bytes = (VkDeviceSize)groups * 16;
    VkPhysicalDeviceLimits limits = d->properties.limits;
    if (job->input_bytes > limits.maxStorageBufferRange || partial_bytes > limits.maxStorageBufferRange ||
        REDUCE_GROUP > limits.maxComputeWorkGroupSize[0] ||
        REDUCE_GROUP > limits.maxComputeWorkGroupInvocations ||
        REDUCE_GROUP * 16 > limits.maxComputeSharedMemorySize ||
        groups > limits.maxComputeWorkGroupCount[0]) fatal("Vulkan reduction limit");

    job->input[0] = buffer(d, job->input_bytes, VK_BUFFER_USAGE_STORAGE_BUFFER_BIT |
                          VK_BUFFER_USAGE_TRANSFER_DST_BIT, VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
    job->input[1] = buffer(d, partial_bytes, VK_BUFFER_USAGE_STORAGE_BUFFER_BIT, VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
    job->output = buffer(d, job->output_bytes, VK_BUFFER_USAGE_STORAGE_BUFFER_BIT |
                        VK_BUFFER_USAGE_TRANSFER_SRC_BIT, VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
    job->stage = buffer(d, job->input_bytes + job->output_bytes, VK_BUFFER_USAGE_TRANSFER_SRC_BIT |
                       VK_BUFFER_USAGE_TRANSFER_DST_BIT,
                       VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
    VK(vkMapMemory(d->device, job->stage.memory, 0, VK_WHOLE_SIZE, 0, &job->mapped));
    VkQueryPoolCreateInfo queries = {.sType = VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO,
        .queryType = VK_QUERY_TYPE_TIMESTAMP, .queryCount = 4};
    VK(vkCreateQueryPool(d->device, &queries, NULL, &job->queries));
    VkFenceCreateInfo fence = {.sType = VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
    VK(vkCreateFence(d->device, &fence, NULL, &job->fence));
    record_reduction(&r, bind_reduction(job, partial_bytes));
    return r;
}

Sample reduction_run(Reduction *r, const uint32_t *input, Scalar *result) {
    Job *job = &r->base;
    Device *d = job->device;
    VkSubmitInfo submit = {.sType = VK_STRUCTURE_TYPE_SUBMIT_INFO,
        .commandBufferCount = 1, .pCommandBuffers = &job->command};
    VK(vkResetFences(d->device, 1, &job->fence));
    uint64_t start = now();
    unsigned char *stage = job->mapped;
    memcpy(stage, input, job->input_bytes);
    uint64_t uploaded = now();
    VK(vkQueueSubmit(d->queue, 1, &submit, job->fence));
    VK(vkWaitForFences(d->device, 1, &job->fence, VK_TRUE, UINT64_C(10000000000)));
    uint64_t waited = now();
    memcpy(result, stage + job->input_bytes, sizeof(*result));
    uint64_t finished = now();
    uint64_t stamps[4];
    VK(vkGetQueryPoolResults(d->device, job->queries, 0, 4, sizeof(stamps), stamps, sizeof(stamps[0]),
                             VK_QUERY_RESULT_64_BIT | VK_QUERY_RESULT_WAIT_BIT));
    return (Sample){duration(d, stamps[0], stamps[1]), duration(d, stamps[1], stamps[2]),
                    duration(d, stamps[2], stamps[3]), finished - start,
                    uploaded - start, waited - uploaded, finished - waited};
}

void reduction_close(Reduction *r) {
    job_close(&r->base);
}
