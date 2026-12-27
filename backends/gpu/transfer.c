#include "runtime.h"

#include <string.h>

static Buffer buffer(Device *d, VkDeviceSize size, VkBufferUsageFlags usage, VkMemoryPropertyFlags flags) {
    Buffer result;
    VkBufferCreateInfo create = {.sType = VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,
        .size = size, .usage = usage, .sharingMode = VK_SHARING_MODE_EXCLUSIVE};
    VK(vkCreateBuffer(d->device, &create, NULL, &result.buffer));
    VkMemoryRequirements requirements;
    vkGetBufferMemoryRequirements(d->device, result.buffer, &requirements);
    VkPhysicalDeviceMemoryProperties memory;
    vkGetPhysicalDeviceMemoryProperties(d->physical, &memory);
    uint32_t i = memory.memoryTypeCount;
    VkMemoryPropertyFlags preferred = (flags & VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT) ?
                                      VK_MEMORY_PROPERTY_HOST_CACHED_BIT : 0;
    for (uint32_t candidate = 0; candidate < memory.memoryTypeCount; ++candidate) {
        VkMemoryPropertyFlags available = memory.memoryTypes[candidate].propertyFlags;
        if (!(requirements.memoryTypeBits & (1u << candidate)) || (available & flags) != flags) continue;
        if (i == memory.memoryTypeCount) i = candidate;
        if ((available & preferred) == preferred) {
            i = candidate;
            break;
        }
    }
    if (i == memory.memoryTypeCount) fatal("no compatible Vulkan buffer memory");
    VkMemoryAllocateInfo allocate = {.sType = VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,
        .allocationSize = requirements.size, .memoryTypeIndex = i};
    VK(vkAllocateMemory(d->device, &allocate, NULL, &result.memory));
    result.allocation_bytes = requirements.size;
    result.properties = memory.memoryTypes[i].propertyFlags;
    VK(vkBindBufferMemory(d->device, result.buffer, result.memory, 0));
    return result;
}

static VkDescriptorSet bind_buffers(Job *job) {
    VkDevice d = job->device->device;
    VkDescriptorPoolSize size = {VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, 3};
    VkDescriptorPoolCreateInfo pool = {.sType = VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,
        .maxSets = 1, .poolSizeCount = 1, .pPoolSizes = &size};
    VK(vkCreateDescriptorPool(d, &pool, NULL, &job->descriptors));
    VkDescriptorSet set;
    VkDescriptorSetAllocateInfo allocation = {.sType = VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,
        .descriptorPool = job->descriptors, .descriptorSetCount = 1, .pSetLayouts = &job->device->descriptors};
    VK(vkAllocateDescriptorSets(d, &allocation, &set));
    VkDescriptorBufferInfo info[] = {
        {job->input[0].buffer, 0, job->input_bytes}, {job->input[1].buffer, 0, job->input_bytes},
        {job->output.buffer, 0, job->output_bytes}
    };
    VkWriteDescriptorSet writes[3];
    for (uint32_t i = 0; i < 3; ++i) writes[i] = (VkWriteDescriptorSet){
        .sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, .dstSet = set, .dstBinding = i,
        .descriptorCount = 1, .descriptorType = VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, .pBufferInfo = &info[i]
    };
    vkUpdateDescriptorSets(d, 3, writes, 0, NULL);
    return set;
}

static void barrier(VkCommandBuffer command, VkPipelineStageFlags src, VkAccessFlags write,
                    VkPipelineStageFlags dst, VkAccessFlags read) {
    VkMemoryBarrier dependency = {.sType = VK_STRUCTURE_TYPE_MEMORY_BARRIER,
        .srcAccessMask = write, .dstAccessMask = read};
    vkCmdPipelineBarrier(command, src, dst, 0, 1, &dependency, 0, NULL, 0, NULL);
}

static void record(Job *job, VkDescriptorSet set) {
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
    for (uint32_t i = 0; i < 2; ++i) {
        VkBufferCopy copy = {i * job->input_bytes, 0, job->input_bytes};
        vkCmdCopyBuffer(c, job->stage.buffer, job->input[i].buffer, 1, &copy);
    }
    barrier(c, VK_PIPELINE_STAGE_TRANSFER_BIT, VK_ACCESS_TRANSFER_WRITE_BIT,
            VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT, VK_ACCESS_SHADER_READ_BIT);
    vkCmdWriteTimestamp(c, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, job->queries, 1);

    vkCmdBindPipeline(c, VK_PIPELINE_BIND_POINT_COMPUTE, d->pipeline);
    vkCmdBindDescriptorSets(c, VK_PIPELINE_BIND_POINT_COMPUTE, d->layout, 0, 1, &set, 0, NULL);
    vkCmdPushConstants(c, d->layout, VK_SHADER_STAGE_COMPUTE_BIT, 0, sizeof(job->count), &job->count);
    vkCmdDispatch(c, (job->count - 1) / job->group + 1, 1, 1);
    barrier(c, VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT, VK_ACCESS_SHADER_WRITE_BIT,
            VK_PIPELINE_STAGE_TRANSFER_BIT, VK_ACCESS_TRANSFER_READ_BIT);
    vkCmdWriteTimestamp(c, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, job->queries, 2);

    VkBufferCopy copy = {0, 2 * job->input_bytes, job->output_bytes};
    vkCmdCopyBuffer(c, job->output.buffer, job->stage.buffer, 1, &copy);
    barrier(c, VK_PIPELINE_STAGE_TRANSFER_BIT, VK_ACCESS_TRANSFER_WRITE_BIT,
            VK_PIPELINE_STAGE_HOST_BIT, VK_ACCESS_HOST_READ_BIT);
    vkCmdWriteTimestamp(c, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, job->queries, 3);
    VK(vkEndCommandBuffer(c));
}

Job job_open(Device *d, uint32_t count, uint32_t group) {
    Job job = {.device = d, .count = count, .group = group,
        .input_bytes = (VkDeviceSize)count * sizeof(uint32_t), .output_bytes = (VkDeviceSize)count * sizeof(Value)};
    VkPhysicalDeviceLimits lim = d->properties.limits;
    if (!count || job.output_bytes > lim.maxStorageBufferRange ||
        group > lim.maxComputeWorkGroupSize[0] || group > lim.maxComputeWorkGroupInvocations ||
        (count - 1) / group + 1 > lim.maxComputeWorkGroupCount[0]) fatal("Vulkan dispatch or buffer size limit");
    for (uint32_t i = 0; i < 2; ++i)
        job.input[i] = buffer(d, job.input_bytes, VK_BUFFER_USAGE_STORAGE_BUFFER_BIT |
                              VK_BUFFER_USAGE_TRANSFER_DST_BIT, VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
    job.output = buffer(d, job.output_bytes, VK_BUFFER_USAGE_STORAGE_BUFFER_BIT |
                        VK_BUFFER_USAGE_TRANSFER_SRC_BIT, VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
    job.stage = buffer(d, 2 * job.input_bytes + job.output_bytes, VK_BUFFER_USAGE_TRANSFER_SRC_BIT |
                       VK_BUFFER_USAGE_TRANSFER_DST_BIT,
                       VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
    VK(vkMapMemory(d->device, job.stage.memory, 0, VK_WHOLE_SIZE, 0, &job.mapped));
    VkQueryPoolCreateInfo queries = {.sType = VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO,
        .queryType = VK_QUERY_TYPE_TIMESTAMP, .queryCount = 4};
    VK(vkCreateQueryPool(d->device, &queries, NULL, &job.queries));
    VkFenceCreateInfo fence = {.sType = VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
    VK(vkCreateFence(d->device, &fence, NULL, &job.fence));
    VkDescriptorSet set = bind_buffers(&job);
    record(&job, set);
    return job;
}

static uint64_t duration(const Device *d, uint64_t from, uint64_t to) {
    uint32_t bits = d->timestamp_bits;
    uint64_t mask = bits == 64 ? UINT64_MAX : ((UINT64_C(1) << bits) - 1);
    return (uint64_t)(((to - from) & mask) * (double)d->properties.limits.timestampPeriod);
}

Sample job_run(Job *job, const uint32_t *a, const uint32_t *b, Value *output) {
    Device *d = job->device;
    VkSubmitInfo submit = {.sType = VK_STRUCTURE_TYPE_SUBMIT_INFO,
        .commandBufferCount = 1, .pCommandBuffers = &job->command};
    VK(vkResetFences(d->device, 1, &job->fence));
    uint64_t start = now();
    unsigned char *memory = job->mapped;
    memcpy(memory, a, job->input_bytes);
    memcpy(memory + job->input_bytes, b, job->input_bytes);
    uint64_t uploaded = now();
    VK(vkQueueSubmit(d->queue, 1, &submit, job->fence));
    VK(vkWaitForFences(d->device, 1, &job->fence, VK_TRUE, UINT64_C(10000000000)));
    uint64_t waited = now();
    memcpy(output, memory + 2 * job->input_bytes, job->output_bytes);
    uint64_t finished = now();
    uint64_t stamps[4];
    VK(vkGetQueryPoolResults(d->device, job->queries, 0, 4, sizeof(stamps), stamps, sizeof(stamps[0]),
                             VK_QUERY_RESULT_64_BIT | VK_QUERY_RESULT_WAIT_BIT));
    return (Sample){duration(d, stamps[0], stamps[1]), duration(d, stamps[1], stamps[2]),
                    duration(d, stamps[2], stamps[3]), finished - start,
                    uploaded - start, waited - uploaded, finished - waited};
}

static void destroy(VkDevice d, Buffer b) {
    vkDestroyBuffer(d, b.buffer, NULL);
    vkFreeMemory(d, b.memory, NULL);
}

void job_close(Job *job) {
    VkDevice d = job->device->device;
    vkFreeCommandBuffers(d, job->device->commands, 1, &job->command);
    vkDestroyFence(d, job->fence, NULL);
    vkDestroyQueryPool(d, job->queries, NULL);
    vkDestroyDescriptorPool(d, job->descriptors, NULL);
    vkUnmapMemory(d, job->stage.memory);
    destroy(d, job->stage);
    destroy(d, job->output);
    destroy(d, job->input[1]);
    destroy(d, job->input[0]);
}
