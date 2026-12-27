#include <stdio.h>

// The same first eligible device per class as the execution backend.
#include "../gpu/device.c"

int main(int argc, char **argv) {
    if (argc != 2) return 1;
    Device d = {0};
    VkApplicationInfo app = {.sType = VK_STRUCTURE_TYPE_APPLICATION_INFO, .apiVersion = VK_API_VERSION_1_2};
    VkInstanceCreateInfo init = {.sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, .pApplicationInfo = &app};
    VK(vkCreateInstance(&init, NULL, &d.instance));
    choose(&d, argv[1]);
    printf("%s\n%u\n", d.properties.deviceName, d.properties.driverVersion);
    vkDestroyInstance(d.instance, NULL);
    return 0;
}
