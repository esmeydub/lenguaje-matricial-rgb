/* Probe the Vulkan loader without creating a logical device or submitting work. */
#include "../device.c"

int main(void) {
    Device d = {0};
    VkApplicationInfo app = {
        .sType = VK_STRUCTURE_TYPE_APPLICATION_INFO, .apiVersion = VK_API_VERSION_1_2
    };
    VkInstanceCreateInfo info = {
        .sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, .pApplicationInfo = &app
    };
    VK(vkCreateInstance(&info, NULL, &d.instance));
    choose(&d, "discrete");
    int compatible = d.properties.deviceType == VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU &&
                     d.properties.vendorID == 0x10de &&
                     d.driver.driverID == VK_DRIVER_ID_NVIDIA_PROPRIETARY;
    vkDestroyInstance(d.instance, NULL);
    return compatible ? 0 : 77;
}
