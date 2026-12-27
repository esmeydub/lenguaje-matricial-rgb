#pragma once

#include <stdint.h>
#include <vulkan/vulkan.h>

typedef struct {
    uint32_t value, status;
} Value;

typedef struct {
    VkInstance instance;
    VkPhysicalDevice physical;
    VkPhysicalDeviceProperties properties;
    VkPhysicalDeviceDriverProperties driver;
    VkDevice device;
    VkQueue queue;
    VkCommandPool commands;
    VkDescriptorSetLayout descriptors;
    VkPipelineLayout layout;
    VkPipeline pipeline;
    uint32_t family, timestamp_bits;
} Device;

typedef struct {
    VkBuffer buffer;
    VkDeviceMemory memory;
    VkDeviceSize allocation_bytes;
    VkMemoryPropertyFlags properties;
} Buffer;

typedef struct {
    Device *device;
    uint32_t count, group;
    VkDeviceSize input_bytes, output_bytes;
    Buffer input[2], output, stage;
    void *mapped;
    VkDescriptorPool descriptors;
    VkQueryPool queries;
    VkCommandBuffer command;
    VkFence fence;
} Job;

typedef struct {
    uint64_t upload_ns, kernel_ns, download_ns, total_ns;
    uint64_t host_upload_ns, submit_wait_ns, host_download_ns;
} Sample;

void fatal(const char *message);
void vk_require(VkResult result, const char *operation);
#define VK(call) vk_require((call), #call)

uint64_t now(void);
Device device_open(const char *shader, const char *device_type);
void device_close(Device *device);
Job job_open(Device *device, uint32_t count, uint32_t group);
void job_close(Job *job);
Sample job_run(Job *job, const uint32_t *a, const uint32_t *b, Value *output);
void cpu_sum(const uint32_t *a, const uint32_t *b, Value *output, uint32_t count);
