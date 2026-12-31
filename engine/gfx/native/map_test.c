/* A buffer whose memory can't be mapped is refused, not written into. The card's calls are stood in for, so no card is needed.
 * Built and run by tools/ci/native.sh where the Vulkan headers are. */
#include "vulkan.c"

static int freed;
static VkResult VKAPI_CALL made(VkDevice d, const VkBufferCreateInfo *i, const VkAllocationCallbacks *a, VkBuffer *out) {
    (void)d; (void)i; (void)a; *out = (VkBuffer)1; return VK_SUCCESS;
}
static void VKAPI_CALL gone(VkDevice d, VkBuffer b, const VkAllocationCallbacks *a) { (void)d; (void)b; (void)a; }
static void VKAPI_CALL needs(VkDevice d, VkBuffer b, VkMemoryRequirements *r) {
    (void)d; (void)b; *r = (VkMemoryRequirements){ 65536, 256, 1 };
}
static VkResult VKAPI_CALL given(VkDevice d, const VkMemoryAllocateInfo *i, const VkAllocationCallbacks *a, VkDeviceMemory *out) {
    (void)d; (void)i; (void)a; *out = (VkDeviceMemory)1; return VK_SUCCESS;
}
static void VKAPI_CALL back(VkDevice d, VkDeviceMemory m, const VkAllocationCallbacks *a) { (void)d; (void)m; (void)a; freed++; }
static VkResult VKAPI_CALL unmappable(VkDevice d, VkDeviceMemory m, VkDeviceSize o, VkDeviceSize n, VkMemoryMapFlags f, void **out) {
    (void)d; (void)m; (void)o; (void)n; (void)f; (void)out; return VK_ERROR_MEMORY_MAP_FAILED;
}
static VkResult VKAPI_CALL bound(VkDevice d, VkBuffer b, VkDeviceMemory m, VkDeviceSize at) {
    (void)d; (void)b; (void)m; (void)at; return VK_SUCCESS;
}
static VkDeviceAddress VKAPI_CALL address(VkDevice d, const VkBufferDeviceAddressInfo *i) { (void)d; (void)i; return 4096; }

int main(void) {
    vkCreateBuffer = made; vkDestroyBuffer = gone; vkGetBufferMemoryRequirements = needs; vkAllocateMemory = given;
    vkFreeMemory = back; vkMapMemory = unmappable; vkBindBufferMemory = bound; vkGetBufferDeviceAddress = address;
    mems.memoryTypeCount = 1;
    mems.memoryTypes[0].propertyFlags = HOST;
    Raw r;
    if (raw_new(&r, 65536, HOST)) { fprintf(stderr, "map_test: a buffer that can't be mapped was handed out\n"); return 1; }
    if (freed != 1) { fprintf(stderr, "map_test: its memory was not given back\n"); return 1; }
    return 0;
}
