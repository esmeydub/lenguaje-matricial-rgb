#include "job.h"

// Reuse the stable allocation, synchronization, timing and teardown helpers.
#include "../transfer.c"

static VkDescriptorSet bind_matrix(MatrixJob *m) {
    Job *job = &m->base;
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
        {job->input[0].buffer, 0, m->left_bytes}, {job->input[1].buffer, 0, m->right_bytes},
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

static uint32_t groups(uint32_t extent) {
    return (extent + SIDE - 1) / SIDE;
}

static void record_matrix(MatrixJob *m, Shape shape, VkDescriptorSet set) {
    Job *job = &m->base;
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
    VkBufferCopy a = {0, 0, m->left_bytes}, b = {m->left_bytes, 0, m->right_bytes};
    vkCmdCopyBuffer(c, job->stage.buffer, job->input[0].buffer, 1, &a);
    vkCmdCopyBuffer(c, job->stage.buffer, job->input[1].buffer, 1, &b);
    barrier(c, VK_PIPELINE_STAGE_TRANSFER_BIT, VK_ACCESS_TRANSFER_WRITE_BIT,
            VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT, VK_ACCESS_SHADER_READ_BIT);
    vkCmdWriteTimestamp(c, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, job->queries, 1);

    uint32_t packed = (shape.rows - 1) | ((shape.depth - 1) << 10) | ((shape.cols - 1) << 20);
    vkCmdBindPipeline(c, VK_PIPELINE_BIND_POINT_COMPUTE, d->pipeline);
    vkCmdBindDescriptorSets(c, VK_PIPELINE_BIND_POINT_COMPUTE, d->layout, 0, 1, &set, 0, NULL);
    vkCmdPushConstants(c, d->layout, VK_SHADER_STAGE_COMPUTE_BIT, 0, sizeof(packed), &packed);
    vkCmdDispatch(c, groups(shape.cols), groups(shape.rows), 1);
    barrier(c, VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT, VK_ACCESS_SHADER_WRITE_BIT,
            VK_PIPELINE_STAGE_TRANSFER_BIT, VK_ACCESS_TRANSFER_READ_BIT);
    vkCmdWriteTimestamp(c, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, job->queries, 2);
    VkBufferCopy down = {0, m->left_bytes + m->right_bytes, job->output_bytes};
    vkCmdCopyBuffer(c, job->output.buffer, job->stage.buffer, 1, &down);
    barrier(c, VK_PIPELINE_STAGE_TRANSFER_BIT, VK_ACCESS_TRANSFER_WRITE_BIT,
            VK_PIPELINE_STAGE_HOST_BIT, VK_ACCESS_HOST_READ_BIT);
    vkCmdWriteTimestamp(c, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, job->queries, 3);
    VK(vkEndCommandBuffer(c));
}

MatrixJob matrix_open(Device *d, Shape shape) {
    if (!shape.rows || !shape.depth || !shape.cols || shape.rows > MATRIX_LIMIT ||
        shape.depth > MATRIX_LIMIT || shape.cols > MATRIX_LIMIT) fatal("matrix extent");
    MatrixJob m = {.base = {.device = d, .output_bytes = (VkDeviceSize)shape.rows * shape.cols * 4},
        .left_bytes = (VkDeviceSize)shape.rows * shape.depth * 4,
        .right_bytes = (VkDeviceSize)shape.depth * shape.cols * 4};
    Job *job = &m.base;
    VkPhysicalDeviceLimits l = d->properties.limits;
    if (m.left_bytes > l.maxStorageBufferRange || m.right_bytes > l.maxStorageBufferRange ||
        job->output_bytes > l.maxStorageBufferRange || SIDE > l.maxComputeWorkGroupSize[0] ||
        SIDE > l.maxComputeWorkGroupSize[1] || SIDE * SIDE > l.maxComputeWorkGroupInvocations ||
        8 * SIDE * SIDE > l.maxComputeSharedMemorySize || groups(shape.cols) > l.maxComputeWorkGroupCount[0] ||
        groups(shape.rows) > l.maxComputeWorkGroupCount[1]) fatal("Vulkan matrix limits");

    job->input[0] = buffer(d, m.left_bytes, VK_BUFFER_USAGE_STORAGE_BUFFER_BIT |
                          VK_BUFFER_USAGE_TRANSFER_DST_BIT, VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
    job->input[1] = buffer(d, m.right_bytes, VK_BUFFER_USAGE_STORAGE_BUFFER_BIT |
                          VK_BUFFER_USAGE_TRANSFER_DST_BIT, VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
    job->output = buffer(d, job->output_bytes, VK_BUFFER_USAGE_STORAGE_BUFFER_BIT |
                        VK_BUFFER_USAGE_TRANSFER_SRC_BIT, VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
    job->stage = buffer(d, m.left_bytes + m.right_bytes + job->output_bytes,
                       VK_BUFFER_USAGE_TRANSFER_SRC_BIT | VK_BUFFER_USAGE_TRANSFER_DST_BIT,
                       VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
    VK(vkMapMemory(d->device, job->stage.memory, 0, VK_WHOLE_SIZE, 0, &job->mapped));
    VkQueryPoolCreateInfo queries = {.sType = VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO,
        .queryType = VK_QUERY_TYPE_TIMESTAMP, .queryCount = 4};
    VK(vkCreateQueryPool(d->device, &queries, NULL, &job->queries));
    VkFenceCreateInfo fence = {.sType = VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
    VK(vkCreateFence(d->device, &fence, NULL, &job->fence));
    record_matrix(&m, shape, bind_matrix(&m));
    return m;
}

Sample matrix_run(MatrixJob *m, const uint32_t *left, const uint32_t *right, uint32_t *result) {
    Job *job = &m->base;
    Device *d = job->device;
    VkSubmitInfo submit = {.sType = VK_STRUCTURE_TYPE_SUBMIT_INFO,
        .commandBufferCount = 1, .pCommandBuffers = &job->command};
    VK(vkResetFences(d->device, 1, &job->fence));
    unsigned char *stage = job->mapped;
    uint64_t start = now();
    memcpy(stage, left, m->left_bytes);
    memcpy(stage + m->left_bytes, right, m->right_bytes);
    uint64_t uploaded = now();
    VK(vkQueueSubmit(d->queue, 1, &submit, job->fence));
    VK(vkWaitForFences(d->device, 1, &job->fence, VK_TRUE, UINT64_C(10000000000)));
    uint64_t waited = now();
    memcpy(result, stage + m->left_bytes + m->right_bytes, job->output_bytes);
    uint64_t finished = now();
    uint64_t stamps[4];
    VK(vkGetQueryPoolResults(d->device, job->queries, 0, 4, sizeof(stamps), stamps, sizeof(stamps[0]),
                            VK_QUERY_RESULT_64_BIT | VK_QUERY_RESULT_WAIT_BIT));
    return (Sample){duration(d, stamps[0], stamps[1]), duration(d, stamps[1], stamps[2]),
                    duration(d, stamps[2], stamps[3]), finished - start,
                    uploaded - start, waited - uploaded, finished - waited};
}

void matrix_close(MatrixJob *m) {
    job_close(&m->base);
}
