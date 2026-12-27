#include "runtime.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void vk_require(VkResult result, const char *operation) {
    if (result != VK_SUCCESS) {
        fprintf(stderr, "%s failed: VkResult %d\n", operation, result);
        exit(1);
    }
}

void fatal(const char *message) {
    fputs(message, stderr);
    fputc('\n', stderr);
    exit(1);
}

static uint32_t type_rank(VkPhysicalDeviceType type, const char *want) {
    if (!strcmp(want, "software")) return type == VK_PHYSICAL_DEVICE_TYPE_CPU;
    if (!strcmp(want, "integrated")) return type == VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU;
    if (!strcmp(want, "discrete")) return type == VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU;
    return type == VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU ? 2 : type == VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU;
}

static void choose(Device *d, const char *want) {
    uint32_t count = 0, rank = 0;
    VK(vkEnumeratePhysicalDevices(d->instance, &count, NULL));
    VkPhysicalDevice *devices = calloc(count ? count : 1, sizeof(*devices));
    if (!devices) fatal("device inventory allocation");
    VK(vkEnumeratePhysicalDevices(d->instance, &count, devices));
    for (uint32_t i = 0; i < count; ++i) {
        VkPhysicalDeviceProperties props;
        vkGetPhysicalDeviceProperties(devices[i], &props);
        uint32_t priority = type_rank(props.deviceType, want);
        if (priority <= rank || props.apiVersion < VK_API_VERSION_1_2) continue;
        uint32_t n = 0;
        vkGetPhysicalDeviceQueueFamilyProperties(devices[i], &n, NULL);
        VkQueueFamilyProperties *queues = calloc(n ? n : 1, sizeof(*queues));
        if (!queues) fatal("queue inventory allocation");
        vkGetPhysicalDeviceQueueFamilyProperties(devices[i], &n, queues);
        for (uint32_t j = 0; j < n; ++j) {
            if ((queues[j].queueFlags & VK_QUEUE_COMPUTE_BIT) && queues[j].timestampValidBits) {
                d->physical = devices[i];
                d->family = j;
                d->timestamp_bits = queues[j].timestampValidBits;
                d->properties = props;
                rank = priority;
                break;
            }
        }
        free(queues);
    }
    free(devices);
    if (!rank) {
        fprintf(stderr, "MRG_GPU_UNAVAILABLE: %s Vulkan 1.2 device with compute timestamps\n", want);
        vkDestroyInstance(d->instance, NULL);
        exit(77);
    }
    d->driver.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DRIVER_PROPERTIES;
    VkPhysicalDeviceProperties2 props = {
        .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2, .pNext = &d->driver
    };
    vkGetPhysicalDeviceProperties2(d->physical, &props);
}

static VkShaderModule load_shader(VkDevice device, const char *path) {
    FILE *file = fopen(path, "rb");
    uint32_t words[16384];
    if (!file) fatal("open SPIR-V");
    size_t bytes = fread(words, 1, sizeof(words), file);
    if (ferror(file) || fgetc(file) != EOF || fclose(file) || bytes < 20 ||
        bytes % 4 || words[0] != 0x07230203u) fatal("invalid SPIR-V");
    VkShaderModuleCreateInfo info = {
        .sType = VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO, .codeSize = bytes, .pCode = words
    };
    VkShaderModule shader;
    VK(vkCreateShaderModule(device, &info, NULL, &shader));
    return shader;
}

Device device_open(const char *shader, const char *want) {
    Device d = {0};
    VkApplicationInfo app = {.sType = VK_STRUCTURE_TYPE_APPLICATION_INFO, .apiVersion = VK_API_VERSION_1_2};
    VkInstanceCreateInfo instance = {.sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, .pApplicationInfo = &app};
    VK(vkCreateInstance(&instance, NULL, &d.instance));
    choose(&d, want);
    float priority = 1.0f;
    VkDeviceQueueCreateInfo queue = {.sType = VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,
        .queueFamilyIndex = d.family, .queueCount = 1, .pQueuePriorities = &priority};
    VkDeviceCreateInfo device = {.sType = VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,
        .queueCreateInfoCount = 1, .pQueueCreateInfos = &queue};
    VK(vkCreateDevice(d.physical, &device, NULL, &d.device));
    vkGetDeviceQueue(d.device, d.family, 0, &d.queue);
    VkCommandPoolCreateInfo pool = {.sType = VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,
        .queueFamilyIndex = d.family};
    VK(vkCreateCommandPool(d.device, &pool, NULL, &d.commands));

    VkDescriptorSetLayoutBinding bindings[3] = {0};
    for (uint32_t i = 0; i < 3; ++i) bindings[i] = (VkDescriptorSetLayoutBinding){
        .binding = i, .descriptorType = VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,
        .descriptorCount = 1, .stageFlags = VK_SHADER_STAGE_COMPUTE_BIT
    };
    VkDescriptorSetLayoutCreateInfo descriptors = {.sType = VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,
        .bindingCount = 3, .pBindings = bindings};
    VK(vkCreateDescriptorSetLayout(d.device, &descriptors, NULL, &d.descriptors));
    VkPushConstantRange range = {.stageFlags = VK_SHADER_STAGE_COMPUTE_BIT, .size = sizeof(uint32_t)};
    VkPipelineLayoutCreateInfo layout = {.sType = VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,
        .setLayoutCount = 1, .pSetLayouts = &d.descriptors, .pushConstantRangeCount = 1, .pPushConstantRanges = &range};
    VK(vkCreatePipelineLayout(d.device, &layout, NULL, &d.layout));

    VkShaderModule module = load_shader(d.device, shader);
    VkComputePipelineCreateInfo pipeline = {.sType = VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,
        .stage = {.sType = VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,
            .stage = VK_SHADER_STAGE_COMPUTE_BIT, .module = module, .pName = "main"}, .layout = d.layout};
    VK(vkCreateComputePipelines(d.device, VK_NULL_HANDLE, 1, &pipeline, NULL, &d.pipeline));
    vkDestroyShaderModule(d.device, module, NULL);
    return d;
}

void device_close(Device *d) {
    vkDestroyPipeline(d->device, d->pipeline, NULL);
    vkDestroyPipelineLayout(d->device, d->layout, NULL);
    vkDestroyDescriptorSetLayout(d->device, d->descriptors, NULL);
    vkDestroyCommandPool(d->device, d->commands, NULL);
    vkDestroyDevice(d->device, NULL);
    vkDestroyInstance(d->instance, NULL);
}
