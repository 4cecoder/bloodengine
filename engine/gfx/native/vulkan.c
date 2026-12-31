/* Blood Engine's graphics on Linux: the same flat functions as shim.m, in Vulkan 1.3, offscreen only. Original code.
 *
 * Nothing is linked: the loader and the shader compiler (shaderc, Apache 2.0) are opened while running, so a machine without them,
 * or without a card, behaves as none.c does. Built without Vulkan's headers this file is none.c. See docs/engine/VULKAN.md.
 *
 * BG_DEBUG=1 says why calls fail, BG_VALIDATE=1 turns the validation layer on, BG_SOFTWARE=1 takes the software device
 * (llvmpipe) rather than a card, BG_NONE=1 acts as if there were no device, BG_CACHE names the compiled shaders' folder. */
#define _GNU_SOURCE
#if !__has_include(<vulkan/vulkan_core.h>) || !__has_include(<shaderc/shaderc.h>)
#include "none.c"
#else
#define VK_NO_PROTOTYPES
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/perf_event.h>
#include <pthread.h>
#include <shaderc/shaderc.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
#include <vulkan/vulkan_core.h>
#include "msl.h"
#include "steady.h"

#define FRAMES 3
#define BLOCK (64u << 20)
#define RING (8u << 20)
/* A desk's card is shared: beyond this much of its memory we say it is full. */
#define BUDGET (3500ull << 20)
/* Staging buffers waiting to be freed before the uploads are sent off to make room. */
#define STAGED (192ull << 20)

/* ---- the functions we call ---- */
#define INSTANCE_CALLS(X) X(vkDestroyInstance) X(vkEnumeratePhysicalDevices) X(vkGetPhysicalDeviceProperties) X(vkGetPhysicalDeviceFeatures2) \
    X(vkGetPhysicalDeviceMemoryProperties) X(vkGetPhysicalDeviceQueueFamilyProperties) X(vkCreateDevice) X(vkGetDeviceProcAddr)
#define DEVICE_CALLS(X) X(vkGetDeviceQueue) X(vkAllocateMemory) X(vkFreeMemory) X(vkMapMemory) X(vkCreateBuffer) X(vkDestroyBuffer) \
    X(vkGetBufferMemoryRequirements) X(vkBindBufferMemory) X(vkGetBufferDeviceAddress) X(vkCreateImage) X(vkDestroyImage) \
    X(vkGetImageMemoryRequirements) X(vkBindImageMemory) X(vkCreateImageView) X(vkDestroyImageView) X(vkCreateSampler) \
    X(vkCreateCommandPool) X(vkAllocateCommandBuffers) X(vkBeginCommandBuffer) X(vkEndCommandBuffer) X(vkResetCommandBuffer) \
    X(vkQueueSubmit) X(vkCreateFence) X(vkWaitForFences) X(vkResetFences) X(vkGetFenceStatus) X(vkCreateDescriptorSetLayout) \
    X(vkCreatePipelineLayout) X(vkCreateDescriptorPool) X(vkResetDescriptorPool) X(vkAllocateDescriptorSets) X(vkUpdateDescriptorSets) \
    X(vkCreateShaderModule) X(vkCreateGraphicsPipelines) X(vkCreatePipelineCache) X(vkGetPipelineCacheData) X(vkDestroyPipelineCache) X(vkDestroyPipeline) X(vkCreateQueryPool) X(vkGetQueryPoolResults) \
    X(vkCmdResetQueryPool) X(vkCmdWriteTimestamp) X(vkCmdPipelineBarrier) X(vkCmdCopyBuffer) X(vkCmdCopyBufferToImage) \
    X(vkCmdCopyImageToBuffer) X(vkCmdBlitImage) X(vkCmdBeginRendering) X(vkCmdEndRendering) X(vkCmdBindPipeline) X(vkCmdBindDescriptorSets) \
    X(vkCmdBindVertexBuffers) X(vkCmdBindIndexBuffer) X(vkCmdPushConstants) X(vkCmdDraw) X(vkCmdDrawIndexed) X(vkCmdSetViewport) \
    X(vkCmdSetScissor) X(vkCmdSetDepthBias) X(vkCmdFillBuffer) \
    X(vkCmdClearColorImage) X(vkCmdClearDepthStencilImage)
#define DECLARE(f) static PFN_##f f;
INSTANCE_CALLS(DECLARE)
DEVICE_CALLS(DECLARE)
static PFN_vkGetInstanceProcAddr vkGetInstanceProcAddr;

static __typeof__(shaderc_compiler_initialize) *sc_start;
static __typeof__(shaderc_compile_options_initialize) *sc_options;
static __typeof__(shaderc_compile_options_set_target_env) *sc_target;
static __typeof__(shaderc_compile_options_set_optimization_level) *sc_optimize;
static __typeof__(shaderc_compile_into_spv) *sc_compile;
static __typeof__(shaderc_result_get_compilation_status) *sc_status;
static __typeof__(shaderc_result_get_error_message) *sc_message;
static __typeof__(shaderc_result_get_length) *sc_length;
static __typeof__(shaderc_result_get_bytes) *sc_bytes;
static __typeof__(shaderc_result_release) *sc_release;
static shaderc_compiler_t compiler;

/* ---- errors ---- */
static char err[4096];
static void fail(const char *why) {
    snprintf(err, sizeof err, "%s", why);
    if (getenv("BG_DEBUG")) fprintf(stderr, "gfx: %s\n", err);
}
int bg_error(char *out, size_t n) {
    if (!n) return 0;
    size_t k = strlen(err) < n - 1 ? strlen(err) : n - 1;
    memcpy(out, err, k);
    out[k] = 0;
    return (int)k;
}
static double now_ms(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e3 + t.tv_nsec / 1e6; }

/* ---- the state ---- */
static int state; /* 0 not tried, 1 ready, -1 there is none */
static VkInstance instance;
static VkPhysicalDevice gpu;
static VkDevice dev;
static VkQueue queue;
static VkPhysicalDeviceMemoryProperties mems;
static VkPhysicalDeviceProperties props;
static VkDescriptorSetLayout set_layout;
static VkPipelineLayout layout;
static VkSampler samplers[MSL_SAMPLERS];
static uint32_t family;
static unsigned long long held_memory, staged;
static int lost;

/* Hears the window while the game is loading; see window.h. */
static void pulse(void);
static void loading_heard(int on);

/* ---- memory: big blocks, cut up first-fit ---- */
typedef struct Gap { VkDeviceSize at, size; struct Gap *next; } Gap;
typedef struct Slab { VkDeviceMemory mem; VkDeviceSize size; uint32_t type; int images; char *map; Gap *gaps; struct Slab *next; } Slab;
typedef struct { Slab *slab; VkDeviceSize at, size; } Mem;
static Slab *slabs;

static int memory_type(uint32_t bits, VkMemoryPropertyFlags want) {
    for (uint32_t i = 0; i < mems.memoryTypeCount; i++)
        if ((bits & (1u << i)) && (mems.memoryTypes[i].propertyFlags & want) == want) return (int)i;
    return -1;
}
static int take(Slab *s, VkDeviceSize size, VkDeviceSize align, Mem *out) {
    for (Gap **g = &s->gaps; *g; g = &(*g)->next) {
        VkDeviceSize at = ((*g)->at + align - 1) / align * align, end = (*g)->at + (*g)->size;
        if (at + size > end) continue;
        VkDeviceSize front = at - (*g)->at, back = end - at - size;
        if (back) {
            Gap *b = malloc(sizeof *b);
            *b = (Gap){ at + size, back, (*g)->next };
            (*g)->next = b;
        }
        if (front) (*g)->size = front;
        else { Gap *dead = *g; *g = dead->next; free(dead); }
        *out = (Mem){ s, at, size };
        return 1;
    }
    return 0;
}
/* Images and buffers have blocks of their own, so their granularity never matters. */
static int reserve(VkMemoryRequirements r, VkMemoryPropertyFlags want, int images, Mem *out) {
    /* Whole multiples of the least alignment: otherwise every buffer leaves a sliver too small to use in front of the next,
     * and first-fit walks all of them for each new one (a town is 80,000 buffers). */
    r.size = (r.size + 255) & ~(VkDeviceSize)255;
    int type = memory_type(r.memoryTypeBits, want);
    if (type < 0) return 0;
    VkDeviceSize align = r.alignment < 256 ? 256 : r.alignment;
    for (Slab *s = slabs; s; s = s->next)
        if (s->type == (uint32_t)type && s->images == images && take(s, r.size, align, out)) return 1;
    VkDeviceSize size = r.size > BLOCK ? r.size : BLOCK;
    int card = (mems.memoryTypes[type].propertyFlags & VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT) != 0;
    if (card && held_memory + size > BUDGET) {
        if (getenv("BG_DEBUG")) fprintf(stderr, "gfx: %llu MB of the card held, %llu MB more asked\n", held_memory >> 20, (unsigned long long)size >> 20);
        return 0;
    }
    VkMemoryAllocateFlagsInfo flags = { VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_FLAGS_INFO, NULL, VK_MEMORY_ALLOCATE_DEVICE_ADDRESS_BIT, 0 };
    VkMemoryAllocateInfo info = { VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO, images ? NULL : &flags, size, (uint32_t)type };
    Slab *s = calloc(1, sizeof *s);
    if (vkAllocateMemory(dev, &info, NULL, &s->mem) != VK_SUCCESS) { free(s); return 0; }
    s->size = size; s->type = (uint32_t)type; s->images = images;
    /* Memory we are to write into and can't map is no use: give it back rather than keep it. */
    if ((want & VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT) && vkMapMemory(dev, s->mem, 0, VK_WHOLE_SIZE, 0, (void **)&s->map) != VK_SUCCESS) {
        vkFreeMemory(dev, s->mem, NULL); free(s); return 0;
    }
    s->gaps = malloc(sizeof *s->gaps);
    *s->gaps = (Gap){ 0, size, NULL };
    s->next = slabs; slabs = s;
    if (card) held_memory += size;
    return take(s, r.size, align, out);
}
static void give_back(Mem m) {
    if (!m.slab) return;
    Gap **g = &m.slab->gaps;
    Gap *before = NULL;
    while (*g && (*g)->at < m.at) { before = *g; g = &(*g)->next; }
    Gap *n = malloc(sizeof *n);
    *n = (Gap){ m.at, m.size, *g };
    *g = n;
    if (n->next && n->at + n->size == n->next->at) { Gap *d = n->next; n->size += d->size; n->next = d->next; free(d); }
    if (before && before->at + before->size == n->at) { before->size += n->size; before->next = n->next; free(n); }
}

/* ---- raw buffers ---- */
typedef struct { VkBuffer b; Mem mem; VkDeviceAddress addr; char *map; VkDeviceSize size; } Raw;
#define HOST (VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT)
static int raw_new(Raw *r, VkDeviceSize size, VkMemoryPropertyFlags want) {
    VkBufferCreateInfo info = { .sType = VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO, .size = size,
        .usage = VK_BUFFER_USAGE_VERTEX_BUFFER_BIT | VK_BUFFER_USAGE_INDEX_BUFFER_BIT | VK_BUFFER_USAGE_STORAGE_BUFFER_BIT
            | VK_BUFFER_USAGE_SHADER_DEVICE_ADDRESS_BIT | VK_BUFFER_USAGE_TRANSFER_SRC_BIT | VK_BUFFER_USAGE_TRANSFER_DST_BIT };
    memset(r, 0, sizeof *r);
    if (vkCreateBuffer(dev, &info, NULL, &r->b) != VK_SUCCESS) return 0;
    VkMemoryRequirements req;
    vkGetBufferMemoryRequirements(dev, r->b, &req);
    if (!reserve(req, want, 0, &r->mem)) { vkDestroyBuffer(dev, r->b, NULL); r->b = VK_NULL_HANDLE; return 0; }
    vkBindBufferMemory(dev, r->b, r->mem.slab->mem, r->mem.at);
    VkBufferDeviceAddressInfo a = { VK_STRUCTURE_TYPE_BUFFER_DEVICE_ADDRESS_INFO, NULL, r->b };
    r->addr = vkGetBufferDeviceAddress(dev, &a);
    r->map = r->mem.slab->map ? r->mem.slab->map + r->mem.at : NULL;
    r->size = size;
    /* `reserve` has seen to it; this says so where the analyzer can read it. */
    if ((want & VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT) && !r->map) { vkDestroyBuffer(dev, r->b, NULL); r->b = VK_NULL_HANDLE; return 0; }
    return 1;
}

/* ---- frames in flight ---- */
typedef struct Trash { Raw raw; VkImage image; VkImageView view, target; Mem mem; VkPipeline pipeline; struct Trash *next; } Trash;
typedef struct Pool { VkDescriptorPool p; struct Pool *next; } Pool;
typedef struct Chunk { Raw raw; struct Chunk *next; } Chunk;
typedef struct {
    VkCommandBuffer cb, up;
    VkFence fence;
    int in_flight, cb_open, up_open, timed;
    Trash *trash;
    Pool *pools, *pool;
    Chunk *chunks, *chunk;
    VkDeviceSize used;
    VkQueryPool query;
} Slot;
static Slot slots[FRAMES];
static long frame_no;
static double gpu_ms_last, wait_ms_total;

static void barrier(VkCommandBuffer c) {
    VkMemoryBarrier m = { VK_STRUCTURE_TYPE_MEMORY_BARRIER, NULL, VK_ACCESS_MEMORY_WRITE_BIT, VK_ACCESS_MEMORY_READ_BIT | VK_ACCESS_MEMORY_WRITE_BIT };
    vkCmdPipelineBarrier(c, VK_PIPELINE_STAGE_ALL_COMMANDS_BIT, VK_PIPELINE_STAGE_ALL_COMMANDS_BIT, 0, 1, &m, 0, NULL, 0, NULL);
}
static void destroy(Trash *t) {
    if (t->pipeline) vkDestroyPipeline(dev, t->pipeline, NULL);
    if (t->target) vkDestroyImageView(dev, t->target, NULL);
    if (t->view) vkDestroyImageView(dev, t->view, NULL);
    if (t->image) { vkDestroyImage(dev, t->image, NULL); give_back(t->mem); }
    if (t->raw.b) { vkDestroyBuffer(dev, t->raw.b, NULL); give_back(t->raw.mem); }
}

/* Waits for what the card was last given from this slot, then clears it for use. */
static void settle(Slot *s) {
    if (!s->in_flight) return;
    double t = now_ms();
    /* In slices, so that a window being loaded is heard while a first picture takes the card long. */
    VkResult got = VK_TIMEOUT;
    for (int i = 0; i < 1000 && got == VK_TIMEOUT; i++) { got = vkWaitForFences(dev, 1, &s->fence, VK_TRUE, 20000000ull); pulse(); }
    if (got != VK_SUCCESS) { lost = 1; fprintf(stderr, "graphics: the card gave up on a frame\n"); }
    wait_ms_total += now_ms() - t;
    vkResetFences(dev, 1, &s->fence);
    s->in_flight = 0;
    uint64_t q[2];
    /* A slot that only sent uploads wrote no times, and asking for them would be a fault. */
    if (s->timed && vkGetQueryPoolResults(dev, s->query, 0, 2, sizeof q, q, sizeof q[0], VK_QUERY_RESULT_64_BIT) == VK_SUCCESS)
        gpu_ms_last = (double)(q[1] - q[0]) * props.limits.timestampPeriod / 1e6;
}
static Slot *slot_ready(void) {
    Slot *s = &slots[frame_no % FRAMES];
    settle(s);
    return s;
}
/* A new frame's worth of the slot: what was thrown away when it last ran can go. */
static void recycle(Slot *s) {
    for (Trash *t = s->trash; t;) { Trash *n = t->next; destroy(t); free(t); t = n; }
    s->trash = NULL;
    for (Pool *p = s->pools; p; p = p->next) vkResetDescriptorPool(dev, p->p, 0);
    s->pool = s->pools;
    s->chunk = s->chunks;
    s->used = 0;
}
static void begin(VkCommandBuffer c) {
    VkCommandBufferBeginInfo b = { .sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO, .flags = VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT };
    vkResetCommandBuffer(c, 0);
    vkBeginCommandBuffer(c, &b);
}
static VkCommandBuffer need_up(void) {
    Slot *s = slot_ready();
    if (!s->up_open) { begin(s->up); barrier(s->up); s->up_open = 1; }
    return s->up;
}
static VkCommandBuffer need_cb(void) {
    Slot *s = slot_ready();
    if (!s->cb_open) {
        begin(s->cb);
        s->cb_open = 1;
        vkCmdResetQueryPool(s->cb, s->query, 0, 2);
        vkCmdWriteTimestamp(s->cb, VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT, s->query, 0);
        barrier(s->cb);
    }
    return s->cb;
}
/* Gives the card what has been recorded, uploads first. With `wait` it is done on return and the slot can go on being used. */
static VkSemaphore wait_on, then_raise;
static void submit(int wait) {
    Slot *s = &slots[frame_no % FRAMES];
    if (!s->cb_open && !s->up_open) return;
    VkCommandBuffer list[2];
    uint32_t n = 0;
    if (s->up_open) { barrier(s->up); vkEndCommandBuffer(s->up); list[n++] = s->up; }
    if (s->cb_open) {
        barrier(s->cb);
        vkCmdWriteTimestamp(s->cb, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, s->query, 1);
        vkEndCommandBuffer(s->cb);
        list[n++] = s->cb;
    }
    s->timed = s->cb_open;
    s->up_open = s->cb_open = 0;
    const VkPipelineStageFlags from = VK_PIPELINE_STAGE_ALL_COMMANDS_BIT;
    VkSubmitInfo info = { .sType = VK_STRUCTURE_TYPE_SUBMIT_INFO, .commandBufferCount = n, .pCommandBuffers = list };
    if (wait_on) { info.waitSemaphoreCount = 1; info.pWaitSemaphores = &wait_on; info.pWaitDstStageMask = &from; }
    if (then_raise) { info.signalSemaphoreCount = 1; info.pSignalSemaphores = &then_raise; }
    VkResult sent = vkQueueSubmit(queue, 1, &info, s->fence);
    wait_on = then_raise = VK_NULL_HANDLE;
    if (sent != VK_SUCCESS) { lost = 1; fprintf(stderr, "graphics: the card refused a frame\n"); return; }
    s->in_flight = 1;
    if (wait) settle(s);
}
static void next_frame(void) {
    frame_no++;
    Slot *s = slot_ready();
    if (!s->cb_open && !s->up_open) recycle(s);
}
static Trash *trash(void) {
    Slot *s = &slots[frame_no % FRAMES];
    Trash *t = calloc(1, sizeof *t);
    t->next = s->trash; s->trash = t;
    return t;
}

/* ---- resources ---- */
typedef struct { int dynamic, copies; Raw r[FRAMES + 1]; int size; long born, blocks, *wrote; int narrow; } Buf;
typedef struct { VkImage image; VkImageView view, target; Mem mem; int fmt, w, h, mips, samples, usage; } Tex;
/* A pipeline is made by a thread of its own, and waited for only when first drawn with: the lit shaders take NVIDIA's compiler up to
 * a quarter of a minute each, and the town has eight of them. `v`, `f` and `d` say what it is, and `key` is the same for the same one in any
 * program. */
typedef struct Pipe { VkPipeline p; VkShaderModule v, f; int d[9 + 4 + 3 * 16], nd, done; unsigned long long key; struct Pipe *older; } Pipe;
static pthread_mutex_t making = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t made_one = PTHREAD_COND_INITIALIZER;
static Pipe *pipes_made;

static void wait_for(Pipe *p) {
    pthread_mutex_lock(&making);
    while (!p->done) {
        /* A first start waits seconds here for the driver. */
        struct timespec soon; clock_gettime(CLOCK_REALTIME, &soon);
        soon.tv_nsec += 50000000; if (soon.tv_nsec >= 1000000000) { soon.tv_nsec -= 1000000000; soon.tv_sec++; }
        pthread_cond_timedwait(&made_one, &making, &soon);
        pulse();
    }
    pthread_mutex_unlock(&making);
}

/* A program that ends with compilers still at work would take the driver down under them. */
static void wait_for_all(void) {
    for (Pipe *p = pipes_made; p; p = p->older) wait_for(p);
}

/* Others may be waiting on this one's work, so all of it is let finish before one is taken away. */
static void forget_pipeline(Pipe *p) {
    wait_for_all();
    for (Pipe **at = &pipes_made; *at; at = &(*at)->older)
        if (*at == p) { *at = p->older; return; }
}

typedef struct { void **at; int n, cap; } Table;
static Table bufs, texs, pipes;
static int add(Table *t, void *o) {
    for (int i = 1; i < t->n; i++) if (!t->at[i]) { t->at[i] = o; return i; }
    if (t->n == t->cap) { t->cap = t->cap * 2 + 64; t->at = realloc(t->at, (size_t)t->cap * sizeof *t->at); }
    if (!t->n) t->at[t->n++] = NULL;
    t->at[t->n] = o;
    return t->n++;
}
static void *get(Table *t, int ix) { return ix > 0 && ix < t->n ? t->at[ix] : NULL; }

/* What has been asked of the card since the start (`bg_stats`). */
static double tally_draws, tally_triangles, tally_sent, tally_held;
static Raw blank; /* what an unbound buffer reads: noughts, so that a mistake is wrong and not a lost card */
static int blank_tex, blank_depth;

static VkFormat pf(int f) {
    switch (f) {
    case 1: return VK_FORMAT_R8G8B8A8_UNORM; case 2: return VK_FORMAT_R8G8B8A8_SRGB; case 3: return VK_FORMAT_B8G8R8A8_SRGB;
    case 4: return VK_FORMAT_R16G16B16A16_SFLOAT; case 5: return VK_FORMAT_D32_SFLOAT; case 6: return VK_FORMAT_R32_SFLOAT;
    case 7: return VK_FORMAT_R16G16_SFLOAT;
    }
    return VK_FORMAT_UNDEFINED;
}
static int bpp(int f) { return f == 4 ? 8 : 4; }
static VkImageAspectFlags aspect(int f) { return f == 5 ? VK_IMAGE_ASPECT_DEPTH_BIT : VK_IMAGE_ASPECT_COLOR_BIT; }

int bg_buffer(int size, int dynamic);
int bg_buffer_write(int ix, int offset, const void *data, int n);
void bg_free(int kind, int ix);
int bg_texture(int w, int h, int fmt, int usage, int samples);
int bg_texture_write(int ix, const void *data, int n);
int bg_init(void);

/* ---- starting ---- */
static VkBool32 VKAPI_PTR complain(VkDebugUtilsMessageSeverityFlagBitsEXT sev, VkDebugUtilsMessageTypeFlagsEXT type,
                                   const VkDebugUtilsMessengerCallbackDataEXT *d, void *u) {
    static int said;
    (void)type; (void)u;
    if (sev >= VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT && said++ < 20) fprintf(stderr, "graphics: validation: %s\n", d->pMessage);
    return VK_FALSE;
}

static int open_compiler(void) {
    void *h = dlopen("libshaderc_shared.so.1", RTLD_NOW | RTLD_LOCAL);
    if (!h) h = dlopen("libshaderc_shared.so", RTLD_NOW | RTLD_LOCAL);
    if (!h) return 0;
#define SC(v, f) if (!(v = (__typeof__(v))dlsym(h, #f))) return 0;
    SC(sc_start, shaderc_compiler_initialize) SC(sc_options, shaderc_compile_options_initialize)
    SC(sc_target, shaderc_compile_options_set_target_env) SC(sc_optimize, shaderc_compile_options_set_optimization_level)
    SC(sc_compile, shaderc_compile_into_spv) SC(sc_status, shaderc_result_get_compilation_status)
    SC(sc_message, shaderc_result_get_error_message) SC(sc_length, shaderc_result_get_length)
    SC(sc_bytes, shaderc_result_get_bytes) SC(sc_release, shaderc_result_release)
    compiler = sc_start();
    return compiler != NULL;
}

/* The card must have what the translated shaders need. */
static int able(VkPhysicalDevice g) {
    VkPhysicalDeviceProperties p;
    vkGetPhysicalDeviceProperties(g, &p);
    if (p.apiVersion < VK_API_VERSION_1_3 || p.limits.maxPushConstantsSize < MSL_ADDRS * 8) return 0;
    VkPhysicalDeviceVulkan13Features f13 = { .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_FEATURES };
    VkPhysicalDeviceVulkan12Features f12 = { .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES, .pNext = &f13 };
    VkPhysicalDeviceFeatures2 f = { .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2, .pNext = &f12 };
    vkGetPhysicalDeviceFeatures2(g, &f);
    return f13.dynamicRendering && f13.shaderDemoteToHelperInvocation && f12.bufferDeviceAddress && f12.scalarBlockLayout
        && f.features.shaderInt64 && f.features.dualSrcBlend && f.features.samplerAnisotropy && f.features.shaderSampledImageArrayDynamicIndexing;
}

static int can_show; /* the card has swapchains */
static int start(void) {
    if (getenv("BG_NONE")) { fail("no graphics device (BG_NONE)"); return 0; }
    void *h = dlopen("libvulkan.so.1", RTLD_NOW | RTLD_LOCAL);
    if (!h || !(vkGetInstanceProcAddr = (PFN_vkGetInstanceProcAddr)dlsym(h, "vkGetInstanceProcAddr"))) { fail("no Vulkan loader"); return 0; }
    if (!open_compiler()) { fail("no shader compiler (libshaderc_shared)"); return 0; }
    PFN_vkCreateInstance create = (PFN_vkCreateInstance)vkGetInstanceProcAddr(NULL, "vkCreateInstance");
    VkApplicationInfo app = { .sType = VK_STRUCTURE_TYPE_APPLICATION_INFO, .apiVersion = VK_API_VERSION_1_3 };
    const char *validation = "VK_LAYER_KHRONOS_validation", *debug = VK_EXT_DEBUG_UTILS_EXTENSION_NAME;
    VkDebugUtilsMessengerCreateInfoEXT messenger = { .sType = VK_STRUCTURE_TYPE_DEBUG_UTILS_MESSENGER_CREATE_INFO_EXT,
        .messageSeverity = VK_DEBUG_UTILS_MESSAGE_SEVERITY_ERROR_BIT_EXT,
        .messageType = VK_DEBUG_UTILS_MESSAGE_TYPE_VALIDATION_BIT_EXT | VK_DEBUG_UTILS_MESSAGE_TYPE_GENERAL_BIT_EXT,
        .pfnUserCallback = complain };
    VkInstanceCreateInfo info = { .sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, .pApplicationInfo = &app };
    int validate = getenv("BG_VALIDATE") != NULL;
    /* What a window would need is asked for wherever it is to be had; nothing offscreen uses it. */
    const char *exts[8];
    uint32_t next = 0;
    PFN_vkEnumerateInstanceExtensionProperties list = (PFN_vkEnumerateInstanceExtensionProperties)vkGetInstanceProcAddr(NULL, "vkEnumerateInstanceExtensionProperties");
    VkExtensionProperties have[64];
    uint32_t nh = 64;
    if (list && list(NULL, &nh, have) >= VK_SUCCESS) {
        /* The last is a surface nobody sees: the window tests use it. */
        static const char *const want[5] = { "VK_KHR_surface", "VK_KHR_wayland_surface", "VK_KHR_xlib_surface", "VK_KHR_xcb_surface", "VK_EXT_headless_surface" };
        for (int w = 0; w < 5; w++)
            for (uint32_t i = 0; i < nh; i++)
                if (!strcmp(have[i].extensionName, want[w])) { exts[next++] = want[w]; break; }
    }
    if (validate) {
        info.enabledLayerCount = 1; info.ppEnabledLayerNames = &validation;
        exts[next++] = debug;
    }
    info.enabledExtensionCount = next; info.ppEnabledExtensionNames = exts;
    if (!create || create(&info, NULL, &instance) != VK_SUCCESS) { fail("no Vulkan instance"); return 0; }
#define IGET(f) f = (PFN_##f)vkGetInstanceProcAddr(instance, #f);
    INSTANCE_CALLS(IGET)
    if (validate) {
        PFN_vkCreateDebugUtilsMessengerEXT make = (PFN_vkCreateDebugUtilsMessengerEXT)vkGetInstanceProcAddr(instance, "vkCreateDebugUtilsMessengerEXT");
        VkDebugUtilsMessengerEXT m;
        if (make) make(instance, &messenger, NULL, &m);
        fprintf(stderr, "graphics: validation is on\n");
    }
    VkPhysicalDevice all[8];
    uint32_t n = 8;
    vkEnumeratePhysicalDevices(instance, &n, all);
    int software = getenv("BG_SOFTWARE") != NULL, best = 0;
    for (uint32_t i = 0; i < n; i++) {
        VkPhysicalDeviceProperties p;
        vkGetPhysicalDeviceProperties(all[i], &p);
        int rank = p.deviceType == VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU ? 3 : p.deviceType == VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU ? 2
            : p.deviceType == VK_PHYSICAL_DEVICE_TYPE_VIRTUAL_GPU ? 1 : 0;
        /* A software device is no card: only when asked for. */
        if (software) rank = p.deviceType == VK_PHYSICAL_DEVICE_TYPE_CPU ? 4 : 0;
        if (rank > best && able(all[i])) { best = rank; gpu = all[i]; props = p; }
    }
    if (!best) { fail("no graphics device"); return 0; }
    vkGetPhysicalDeviceMemoryProperties(gpu, &mems);
    VkQueueFamilyProperties fam[16];
    uint32_t nf = 16;
    vkGetPhysicalDeviceQueueFamilyProperties(gpu, &nf, fam);
    for (family = 0; family < nf && !(fam[family].queueFlags & VK_QUEUE_GRAPHICS_BIT); family++) {}
    if (family == nf) { fail("no graphics queue"); return 0; }
    float priority = 0.5f;
    VkDeviceQueueCreateInfo q = { .sType = VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO, .queueFamilyIndex = family, .queueCount = 1, .pQueuePriorities = &priority };
    VkPhysicalDeviceVulkan13Features f13 = { .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_FEATURES, .dynamicRendering = 1, .shaderDemoteToHelperInvocation = 1 };
    VkPhysicalDeviceVulkan12Features f12 = { .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES, .pNext = &f13, .bufferDeviceAddress = 1, .scalarBlockLayout = 1 };
    VkPhysicalDeviceFeatures2 f = { .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2, .pNext = &f12,
        .features = { .shaderInt64 = 1, .dualSrcBlend = 1, .samplerAnisotropy = 1, .shaderSampledImageArrayDynamicIndexing = 1 } };
    VkDeviceCreateInfo di = { .sType = VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO, .pNext = &f, .queueCreateInfoCount = 1, .pQueueCreateInfos = &q };
    static const char *const chain = "VK_KHR_swapchain";
    static VkExtensionProperties of_card[512];
    uint32_t nc = 512;
    PFN_vkEnumerateDeviceExtensionProperties card = (PFN_vkEnumerateDeviceExtensionProperties)vkGetInstanceProcAddr(instance, "vkEnumerateDeviceExtensionProperties");
    if (card && card(gpu, NULL, &nc, of_card) >= VK_SUCCESS)
        for (uint32_t i = 0; i < nc && !can_show; i++) can_show = !strcmp(of_card[i].extensionName, chain);
    if (can_show) { di.enabledExtensionCount = 1; di.ppEnabledExtensionNames = &chain; }
    if (vkCreateDevice(gpu, &di, NULL, &dev) != VK_SUCCESS) { fail("the graphics device could not be opened"); return 0; }
#define DGET(f) f = (PFN_##f)vkGetDeviceProcAddr(dev, #f);
    DEVICE_CALLS(DGET)
    vkGetDeviceQueue(dev, family, 0, &queue);
    VkDescriptorSetLayoutBinding bind[3] = {
        { 0, VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE, MSL_TEXTURES, VK_SHADER_STAGE_ALL_GRAPHICS, NULL },
        { 1, VK_DESCRIPTOR_TYPE_SAMPLER, MSL_SAMPLERS, VK_SHADER_STAGE_ALL_GRAPHICS, NULL },
        { 2, VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE, MSL_TEXTURES, VK_SHADER_STAGE_ALL_GRAPHICS, NULL } };
    VkDescriptorSetLayoutCreateInfo sl = { .sType = VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO, .bindingCount = 3, .pBindings = bind };
    vkCreateDescriptorSetLayout(dev, &sl, NULL, &set_layout);
    VkPushConstantRange push = { VK_SHADER_STAGE_ALL_GRAPHICS, 0, MSL_ADDRS * 8 };
    VkPipelineLayoutCreateInfo pl = { .sType = VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO, .setLayoutCount = 1, .pSetLayouts = &set_layout,
        .pushConstantRangeCount = 1, .pPushConstantRanges = &push };
    vkCreatePipelineLayout(dev, &pl, NULL, &layout);
    VkCommandPool pool;
    VkCommandPoolCreateInfo cp = { .sType = VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO, .flags = VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT, .queueFamilyIndex = family };
    vkCreateCommandPool(dev, &cp, NULL, &pool);
    for (int i = 0; i < FRAMES; i++) {
        VkCommandBuffer two[2];
        VkCommandBufferAllocateInfo a = { .sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO, .commandPool = pool, .commandBufferCount = 2 };
        vkAllocateCommandBuffers(dev, &a, two);
        slots[i].cb = two[0]; slots[i].up = two[1];
        VkFenceCreateInfo fc = { .sType = VK_STRUCTURE_TYPE_FENCE_CREATE_INFO };
        vkCreateFence(dev, &fc, NULL, &slots[i].fence);
        VkQueryPoolCreateInfo qp = { .sType = VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO, .queryType = VK_QUERY_TYPE_TIMESTAMP, .queryCount = 2 };
        vkCreateQueryPool(dev, &qp, NULL, &slots[i].query);
    }
    return 1;
}

int bg_init(void) {
    if (state) { if (state < 0) fail("no graphics device"); return state > 0; }
    state = start() ? 1 : -1;
    if (state < 0) return 0;
    /* Stand-ins for what is not bound. */
    if (!raw_new(&blank, 65536, HOST)) { state = -1; fail("out of memory"); return 0; }
    memset(blank.map, 0, 65536);
    blank_tex = bg_texture(1, 1, 1, 1, 1);
    const unsigned char none[4] = { 0 };
    bg_texture_write(blank_tex, none, 4);
    blank_depth = bg_texture(1, 1, 5, 1, 1);
    return 1;
}

/* ---- buffers ---- */
int bg_buffer(int size, int dynamic) {
    pulse();
    if (!bg_init()) return 0;
    if (size <= 0) { fail("bad buffer size"); return 0; }
    Buf *b = calloc(1, sizeof *b);
    b->dynamic = dynamic; b->size = size; b->born = frame_no;
    b->copies = dynamic == 2 ? FRAMES + 1 : dynamic ? FRAMES : 1;
    for (int i = 0; i < b->copies; i++) {
        int ok = raw_new(&b->r[i], (VkDeviceSize)size, dynamic ? HOST : VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
        if (!ok) { fail("out of memory for buffer"); for (int k = 0; k < i; k++) trash()->raw = b->r[k]; free(b); return 0; }
        if (dynamic) memset(b->r[i].map, 0, (size_t)size);
    }
    /* Metal's buffers begin as noughts; memory on the card begins as it was left. */
    if (!dynamic) vkCmdFillBuffer(need_up(), b->r[0].b, 0, VK_WHOLE_SIZE, 0);
    tally_held += (double)size * b->copies;
    if (dynamic == 2) { b->blocks = size / 256 + 1; b->wrote = calloc((size_t)b->blocks * b->copies, sizeof(long)); }
    return add(&bufs, b);
}
static int current(Buf *b) { return (int)(frame_no % b->copies); }

/* What has been uploaded keeps its staging buffer until the card has copied it. Outside a pass, a lot of them is reason
 * enough to send the work off now and wait. */
static int in_pass;
static void sent_off(VkDeviceSize n) {
    staged += n;
    if (staged < STAGED || in_pass) return;
    submit(1);
    recycle(slot_ready());
    staged = 0;
}
/* A buffer on the card is written by way of one the processor can reach. */
static int upload(Raw *to, VkDeviceSize offset, const void *data, VkDeviceSize n) {
    Raw from;
    if (!raw_new(&from, n, HOST)) return 0;
    memcpy(from.map, data, n);
    VkCommandBuffer c = need_up();
    VkBufferCopy r = { 0, offset, n };
    barrier(c);
    vkCmdCopyBuffer(c, from.b, to->b, 1, &r);
    trash()->raw = from;
    sent_off(n);
    return 1;
}

int bg_buffer_write(int ix, int offset, const void *data, int n) {
    pulse();
    Buf *b = get(&bufs, ix);
    if (!b) { fail("write to a missing buffer"); return 0; }
    if (offset < 0 || n < 0 || (long)offset + n > b->size) { fail("write past the end of a buffer"); return 0; }
    if (!n) return 1;
    tally_sent += n;
    if (!b->dynamic) {
        if (!upload(&b->r[0], (VkDeviceSize)offset, data, (VkDeviceSize)n)) { fail("out of memory for an upload"); return 0; }
        return 1;
    }
    slot_ready();
    /* What's written in the frame a buffer is made in is there in all frames after it. */
    if (b->born == frame_no) { for (int i = 0; i < b->copies; i++) memcpy(b->r[i].map + offset, data, (size_t)n); return 1; }
    if (b->wrote && offset % 256 == 0) b->wrote[current(b) * b->blocks + offset / 256] = frame_no + 1;
    memcpy(b->r[current(b)].map + offset, data, (size_t)n);
    return 1;
}

/* A buffer of indices of 16 bits each, for triangles among no more than 65,535 vertices. */
int bg_indices16(const unsigned *data, int n) {
    if (n <= 0) { fail("bad buffer size"); return 0; }
    uint16_t *narrow = malloc((size_t)n * 2);
    if (!narrow) { fail("out of memory for buffer"); return 0; }
    for (int i = 0; i < n; i++) {
        if (data[i] > 65534) { free(narrow); fail("an index too large for 16 bits"); return 0; }
        narrow[i] = (uint16_t)data[i];
    }
    int ix = bg_buffer(n * 2, 0);
    if (ix && !bg_buffer_write(ix, 0, narrow, n * 2)) { bg_free(0, ix); ix = 0; }
    free(narrow);
    if (ix) ((Buf *)get(&bufs, ix))->narrow = 1;
    return ix;
}

/* ---- textures ---- */
static void to_general(VkCommandBuffer c, VkImage image, VkImageAspectFlags a) {
    VkImageMemoryBarrier b = { .sType = VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER, .dstAccessMask = VK_ACCESS_MEMORY_READ_BIT | VK_ACCESS_MEMORY_WRITE_BIT,
        .oldLayout = VK_IMAGE_LAYOUT_UNDEFINED, .newLayout = VK_IMAGE_LAYOUT_GENERAL, .srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED,
        .dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED, .image = image, .subresourceRange = { a, 0, VK_REMAINING_MIP_LEVELS, 0, 1 } };
    vkCmdPipelineBarrier(c, VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT, VK_PIPELINE_STAGE_ALL_COMMANDS_BIT, 0, 0, NULL, 0, NULL, 1, &b);
}

int bg_texture(int w, int h, int fmt, int usage, int samples) {
    pulse();
    if (!bg_init()) return 0;
    if (w <= 0 || h <= 0 || w > 16384 || h > 16384 || pf(fmt) == VK_FORMAT_UNDEFINED) { fail("bad texture size or format"); return 0; }
    int mips = 1;
    /* Colours that we write get smaller copies of themselves, for drawing them from afar. */
    if ((usage == 1 || (usage & 8)) && samples <= 1 && fmt <= 4) while ((w >> mips) || (h >> mips)) mips++;
    VkImageCreateInfo info = { .sType = VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO, .imageType = VK_IMAGE_TYPE_2D, .format = pf(fmt),
        .extent = { (uint32_t)w, (uint32_t)h, 1 }, .mipLevels = (uint32_t)mips, .arrayLayers = 1,
        .samples = samples > 1 ? (VkSampleCountFlagBits)samples : VK_SAMPLE_COUNT_1_BIT,
        .usage = VK_IMAGE_USAGE_TRANSFER_SRC_BIT | VK_IMAGE_USAGE_TRANSFER_DST_BIT };
    if ((usage & 1) || (usage & 16)) info.usage |= VK_IMAGE_USAGE_SAMPLED_BIT;
    if (usage & 2) info.usage |= fmt == 5 ? VK_IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT : VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT;
    Tex *t = calloc(1, sizeof *t);
    t->fmt = fmt; t->w = w; t->h = h; t->mips = mips; t->samples = samples > 1 ? samples : 1; t->usage = usage;
    if (vkCreateImage(dev, &info, NULL, &t->image) != VK_SUCCESS) { free(t); fail("could not make texture"); return 0; }
    VkMemoryRequirements req;
    vkGetImageMemoryRequirements(dev, t->image, &req);
    if (!reserve(req, VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT, 1, &t->mem)) { vkDestroyImage(dev, t->image, NULL); free(t); fail("could not make texture"); return 0; }
    vkBindImageMemory(dev, t->image, t->mem.slab->mem, t->mem.at);
    VkImageViewCreateInfo v = { .sType = VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO, .image = t->image, .viewType = VK_IMAGE_VIEW_TYPE_2D,
        .format = pf(fmt), .subresourceRange = { aspect(fmt), 0, (uint32_t)mips, 0, 1 } };
    if (info.usage & (VK_IMAGE_USAGE_SAMPLED_BIT | VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT | VK_IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT)) {
        vkCreateImageView(dev, &v, NULL, &t->view);
        v.subresourceRange.levelCount = 1;
        if (usage & 2) vkCreateImageView(dev, &v, NULL, &t->target);
    }
    /* Metal's textures begin as noughts. Memory on the card begins as it was left, and one NaN in a picture that the next
     * frame reflects spreads through its smaller sizes and stays. */
    VkCommandBuffer up = need_up();
    to_general(up, t->image, aspect(fmt));
    VkImageSubresourceRange all = { aspect(fmt), 0, (uint32_t)mips, 0, 1 };
    VkClearColorValue black = { 0 };
    VkClearDepthStencilValue far_off = { 0 };
    if (fmt == 5) vkCmdClearDepthStencilImage(up, t->image, VK_IMAGE_LAYOUT_GENERAL, &far_off, 1, &all);
    else vkCmdClearColorImage(up, t->image, VK_IMAGE_LAYOUT_GENERAL, &black, 1, &all);
    barrier(up);
    return add(&texs, t);
}

static void make_mips(VkCommandBuffer c, Tex *t) {
    for (int m = 1; m < t->mips; m++) {
        barrier(c);
        VkImageBlit b = { .srcSubresource = { aspect(t->fmt), (uint32_t)m - 1, 0, 1 },
            .srcOffsets = { { 0, 0, 0 }, { t->w >> (m - 1) ? t->w >> (m - 1) : 1, t->h >> (m - 1) ? t->h >> (m - 1) : 1, 1 } },
            .dstSubresource = { aspect(t->fmt), (uint32_t)m, 0, 1 },
            .dstOffsets = { { 0, 0, 0 }, { t->w >> m ? t->w >> m : 1, t->h >> m ? t->h >> m : 1, 1 } } };
        vkCmdBlitImage(c, t->image, VK_IMAGE_LAYOUT_GENERAL, t->image, VK_IMAGE_LAYOUT_GENERAL, 1, &b, VK_FILTER_LINEAR);
    }
    barrier(c);
}

int bg_texture_write(int ix, const void *data, int n) {
    pulse();
    Tex *t = get(&texs, ix);
    if (!t) { fail("write to a missing texture"); return 0; }
    if (t->usage & 2) { fail("render targets can't be written"); return 0; }
    if (n != t->w * t->h * bpp(t->fmt)) { fail("texture data is the wrong size"); return 0; }
    Raw from;
    if (!raw_new(&from, (VkDeviceSize)n, HOST)) { fail("out of memory for an upload"); return 0; }
    memcpy(from.map, data, (size_t)n);
    VkCommandBuffer c = need_up();
    VkBufferImageCopy r = { .imageSubresource = { aspect(t->fmt), 0, 0, 1 }, .imageExtent = { (uint32_t)t->w, (uint32_t)t->h, 1 } };
    barrier(c);
    vkCmdCopyBufferToImage(c, from.b, t->image, VK_IMAGE_LAYOUT_GENERAL, 1, &r);
    make_mips(c, t);
    trash()->raw = from;
    sent_off((VkDeviceSize)n);
    return 1;
}

/* ---- the pass that's open and what is bound in it ---- */
static int pass_w, pass_h;
static uint64_t addrs[MSL_ADDRS];
static int bound_tex[MSL_TEXTURES];
static int set_dirty, push_dirty, have_pipeline;

static void copy_out(VkCommandBuffer c, Tex *t, Raw *to) {
    VkBufferImageCopy r = { .imageSubresource = { aspect(t->fmt), 0, 0, 1 }, .imageExtent = { (uint32_t)t->w, (uint32_t)t->h, 1 } };
    barrier(c);
    vkCmdCopyImageToBuffer(c, t->image, VK_IMAGE_LAYOUT_GENERAL, to->b, 1, &r);
    barrier(c);
}

int bg_texture_read(int ix, void *out, int n) {
    Tex *t = get(&texs, ix);
    if (!t || t->samples > 1) { fail("read of a missing or multisampled texture"); return 0; }
    if (n != t->w * t->h * bpp(t->fmt)) { fail("read buffer is the wrong size"); return 0; }
    if (in_pass) { fail("read inside a pass"); return 0; }
    Raw to;
    if (!raw_new(&to, (VkDeviceSize)n, HOST)) { fail("out of memory for a read"); return 0; }
    copy_out(need_cb(), t, &to);
    submit(1);
    /* A picture of a frame the card gave up on is no picture. */
    if (lost) { fail("the card gave up on a frame"); return 0; }
    memcpy(out, to.map, (size_t)n);
    trash()->raw = to;
    return 1;
}

/* Small pictures handed over later: the copy is part of the frame being drawn, and nobody waits for it. */
#define FETCHES 4
static Raw fetch_buf[FETCHES];
static int fetch_ticket[FETCHES], fetch_last;
static long fetch_frame[FETCHES];
static int fetch_done(int k) {
    if (fetch_frame[k] < 0) return 1;
    if (fetch_frame[k] + FRAMES <= frame_no) return 1;
    Slot *s = &slots[fetch_frame[k] % FRAMES];
    if (s->cb_open) return 0;
    return !s->in_flight || vkGetFenceStatus(dev, s->fence) == VK_SUCCESS;
}
int bg_fetch(int ix) {
    Tex *t = get(&texs, ix);
    if (!t || t->samples > 1 || in_pass) return 0;
    int ticket = fetch_last + 1, k = ticket % FETCHES, n = t->w * t->h * bpp(t->fmt);
    if (fetch_ticket[k] && !fetch_done(k)) return 0; /* the card is still at that one */
    VkCommandBuffer c = need_cb();
    if (fetch_buf[k].size < (VkDeviceSize)n) {
        if (fetch_buf[k].b) trash()->raw = fetch_buf[k];
        if (!raw_new(&fetch_buf[k], (VkDeviceSize)n, HOST)) return 0;
    }
    copy_out(c, t, &fetch_buf[k]);
    fetch_last = ticket; fetch_ticket[k] = ticket; fetch_frame[k] = frame_no;
    return ticket;
}
int bg_fetched(int ticket, void *out, int n) {
    int k = ticket % FETCHES;
    if (ticket <= 0 || fetch_ticket[k] != ticket || !fetch_done(k) || (VkDeviceSize)n > fetch_buf[k].size) return 0;
    memcpy(out, fetch_buf[k].map, (size_t)n);
    return 1;
}

static void time_commit(const char *name);
static int timing;
static char label[32];
int bg_mipmaps(int ix) {
    Tex *t = get(&texs, ix);
    if (!t || t->mips < 2) { fail("no smaller sizes to make"); return 0; }
    if (in_pass) { fail("mipmaps inside a pass"); return 0; }
    make_mips(need_cb(), t);
    if (timing) time_commit("mips");
    return 1;
}

static void forget_steady(int out);
void bg_free(int kind, int ix) {
    if (state <= 0) return;
    if (kind == 0) {
        Buf *b = get(&bufs, ix);
        if (!b) return;
        tally_held -= (double)b->size * b->copies;
        for (int i = 0; i < b->copies; i++) trash()->raw = b->r[i];
        free(b->wrote); free(b); bufs.at[ix] = NULL;
    } else if (kind == 1) {
        Tex *t = get(&texs, ix);
        if (!t || ix == blank_tex || ix == blank_depth) return;
        forget_steady(ix);
        Trash *d = trash();
        d->image = t->image; d->view = t->view; d->target = t->target; d->mem = t->mem;
        for (int i = 0; i < MSL_TEXTURES; i++) if (bound_tex[i] == ix) { bound_tex[i] = 0; set_dirty = 1; }
        free(t); texs.at[ix] = NULL;
    } else {
        Pipe *p = get(&pipes, ix);
        if (!p) return;
        forget_pipeline(p);
        trash()->pipeline = p->p;
        free(p); pipes.at[ix] = NULL;
    }
}

/* ---- shaders ---- */
static unsigned long long hash(const char *s) {
    unsigned long long h = 0xcbf29ce484222325ull;
    for (; *s; s++) h = (h ^ (unsigned char)*s) * 0x100000001b3ull;
    return h;
}
static const char *cache_dir(void) {
    static char dir[512];
    if (dir[0]) return dir;
    const char *c = getenv("BG_CACHE"), *x = getenv("XDG_CACHE_HOME"), *home = getenv("HOME");
    if (c) snprintf(dir, sizeof dir, "%s", c);
    else if (x) snprintf(dir, sizeof dir, "%s/bloodengine-gfx", x);
    else if (home) { snprintf(dir, sizeof dir, "%s/.cache", home); mkdir(dir, 0700); snprintf(dir, sizeof dir, "%s/.cache/bloodengine-gfx", home); }
    else snprintf(dir, sizeof dir, "/tmp/bloodengine-gfx-%u", (unsigned)getuid());
    mkdir(dir, 0700);
    return dir;
}

/* The module for one stage, from the cache of compiled ones or compiled now. */
static VkShaderModule module(const char *glsl, int stage) {
    char path[600], tmp[640];
    snprintf(path, sizeof path, "%s/%016llx-%zu-%d.spv", cache_dir(), hash(glsl), strlen(glsl), stage);
    uint32_t *code = NULL;
    size_t size = 0;
    FILE *f = fopen(path, "rb");
    if (f) {
        fseek(f, 0, SEEK_END);
        long n = ftell(f);
        rewind(f);
        if (n > 20 && n % 4 == 0) {
            code = malloc((size_t)n);
            if (fread(code, 1, (size_t)n, f) == (size_t)n && code[0] == 0x07230203) size = (size_t)n;
        }
        fclose(f);
    }
    if (!size) {
        free(code); code = NULL;
        shaderc_compile_options_t o = sc_options();
        sc_target(o, shaderc_target_env_vulkan, shaderc_env_version_vulkan_1_3);
        sc_optimize(o, shaderc_optimization_level_zero);
        shaderc_compilation_result_t r = sc_compile(compiler, glsl, strlen(glsl), stage ? shaderc_fragment_shader : shaderc_vertex_shader, "shader", "main", o);
        if (sc_status(r) != shaderc_compilation_status_success) {
            char why[900];
            snprintf(why, sizeof why, "shader: %s", sc_message(r));
            fail(why);
            sc_release(r);
            return VK_NULL_HANDLE;
        }
        size = sc_length(r);
        code = malloc(size);
        memcpy(code, sc_bytes(r), size);
        sc_release(r);
        snprintf(tmp, sizeof tmp, "%s.%d", path, (int)getpid());
        if ((f = fopen(tmp, "wb"))) {
            int whole = fwrite(code, 1, size, f) == size;
            if (fclose(f) == 0 && whole) rename(tmp, path);
            else remove(tmp);
        }
    }
    VkShaderModuleCreateInfo info = { .sType = VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO, .codeSize = size, .pCode = code };
    VkShaderModule m = VK_NULL_HANDLE;
    if (vkCreateShaderModule(dev, &info, NULL, &m) != VK_SUCCESS) fail("the card refused a shader");
    free(code);
    return m;
}

/* The translation of a stage is kept beside the compiled ones: it is a second and a half of the loading thread's time at every start.
 * It is filed under the source, its functions and this very program (its size and when it was written), so that a change to the
 * translator is never served by what an older one made. A translation names samplers by their places in the list of all that have been
 * met, so the list as it stood is filed with it: the kept one is taken only if its places are free or hold the same samplers here.
 * NULL, with `why` filled, when it can't be translated. */
static char *kept_translation(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) return NULL;
    MslSampler had[MSL_SAMPLERS];
    int count = 0;
    fseek(f, 0, SEEK_END);
    long size = ftell(f);
    rewind(f);
    int fine = fread(&count, sizeof count, 1, f) == 1 && count >= 0 && count <= MSL_SAMPLERS && fread(had, sizeof *had, (size_t)count, f) == (size_t)count;
    for (int i = 0; fine && i < count && i < msl_sampler_count; i++) fine = !memcmp(&had[i], &msl_samplers[i], sizeof *had);
    long n = fine ? size - ftell(f) : 0;
    char *glsl = n > 0 ? malloc((size_t)n + 1) : NULL;
    fine = glsl && fread(glsl, 1, (size_t)n, f) == (size_t)n;
    fclose(f);
    if (!fine) { free(glsl); return NULL; }
    glsl[n] = 0;
    for (; msl_sampler_count < count; msl_sampler_count++) msl_samplers[msl_sampler_count] = had[msl_sampler_count];
    return glsl;
}
static char *translated(const char *source, const char *vs, const char *fs, int stage, char *why, size_t n) {
    struct stat me;
    if (stat("/proc/self/exe", &me) != 0) return msl_to_glsl(source, vs, fs, stage, why, n);
    unsigned long long h = hash(source);
    h = (h ^ hash(vs)) * 0x100000001b3ull;
    h = (h ^ hash(fs)) * 0x100000001b3ull;
    h = (h ^ (unsigned long long)me.st_size) * 0x100000001b3ull;
    h = (h ^ (unsigned long long)me.st_mtim.tv_sec) * 0x100000001b3ull;
    h = (h ^ (unsigned long long)me.st_mtim.tv_nsec) * 0x100000001b3ull;
    char path[600], tmp[640];
    snprintf(path, sizeof path, "%s/%016llx-%zu-%d.glsl", cache_dir(), h, strlen(source), stage);
    char *glsl = kept_translation(path);
    if (glsl || !(glsl = msl_to_glsl(source, vs, fs, stage, why, n))) return glsl;
    /* The thread too: two tests of one program may be here at once. */
    snprintf(tmp, sizeof tmp, "%s.%d.%lx", path, (int)getpid(), (unsigned long)pthread_self());
    FILE *f = fopen(tmp, "wb");
    if (f) {
        int count = msl_sampler_count;
        int whole = fwrite(&count, sizeof count, 1, f) == 1 && fwrite(msl_samplers, sizeof *msl_samplers, (size_t)count, f) == (size_t)count
            && fwrite(glsl, 1, strlen(glsl), f) == strlen(glsl);
        if (fclose(f) != 0 || !whole || rename(tmp, path) != 0) remove(tmp);
    }
    return glsl;
}

/* A stage of a source is translated once; most sources are shared by many pipelines. */
typedef struct Made { char *source, *vs, *fs; int stage; VkShaderModule m; struct Made *next; unsigned long long key; } Made;
static Made *made_list;
static VkShaderModule shader(const char *source, const char *vs, const char *fs, int stage) {
    const char *other = stage ? fs : "";
    for (Made *m = made_list; m; m = m->next)
        if (m->stage == stage && !strcmp(m->vs, vs) && !strcmp(m->fs, other) && !strcmp(m->source, source)) return m->m;
    char why[900];
    char *glsl = translated(source, vs, fs, stage, why, sizeof why);
    if (!glsl) { char all[1000]; snprintf(all, sizeof all, "shader: %s", why); fail(all); return VK_NULL_HANDLE; }
    VkShaderModule mod = module(glsl, stage);
    unsigned long long key = hash(glsl);
    free(glsl);
    if (!mod) return VK_NULL_HANDLE;
    Made *m = calloc(1, sizeof *m);
    *m = (Made){ strdup(source), strdup(vs), strdup(other), stage, mod, made_list, key };
    made_list = m;
    return mod;
}

static VkSampler sampler(int i) {
    if (samplers[i]) return samplers[i];
    const MslSampler *s = &msl_samplers[i < msl_sampler_count ? i : 0];
    VkSamplerAddressMode a = s->address == 1 ? VK_SAMPLER_ADDRESS_MODE_REPEAT : s->address == 2 ? VK_SAMPLER_ADDRESS_MODE_MIRRORED_REPEAT : VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;
    float most = props.limits.maxSamplerAnisotropy;
    VkSamplerCreateInfo info = { .sType = VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,
        .magFilter = s->linear ? VK_FILTER_LINEAR : VK_FILTER_NEAREST, .minFilter = s->linear ? VK_FILTER_LINEAR : VK_FILTER_NEAREST,
        .mipmapMode = s->mip == 2 ? VK_SAMPLER_MIPMAP_MODE_LINEAR : VK_SAMPLER_MIPMAP_MODE_NEAREST,
        .addressModeU = a, .addressModeV = a, .addressModeW = a, .anisotropyEnable = s->aniso > 1, .maxAnisotropy = s->aniso > most ? most : (float)s->aniso,
        .compareEnable = s->compare, .compareOp = VK_COMPARE_OP_LESS_OR_EQUAL,
        /* Without a mip filter the biggest size alone is read; a quarter keeps the choice between its two filters. */
        .minLod = s->lod_min, .maxLod = s->mip ? s->lod_max : 0.25f };
    if (i >= msl_sampler_count) { static VkSampler spare; if (!spare) vkCreateSampler(dev, &info, NULL, &spare); return spare; }
    vkCreateSampler(dev, &info, NULL, &samplers[i]);
    return samplers[i];
}

static void build(Pipe *p, VkPipelineCache cache);

/* The driver keeps what it compiles for each program apart, so every new test binary would compile the town from cold. So each pipeline has a
 * file of its own, and a lock: of all the programs that want one at once, as a run of the tests does, one compiles it and the rest load it. */
static void build_shared(Pipe *p) {
    char path[600], lock[640], tmp[640];
    snprintf(path, sizeof path, "%s/%016llx.pipeline", cache_dir(), p->key);
    snprintf(lock, sizeof lock, "%s.lock", path);
    int held = open(lock, O_CREAT | O_RDWR | O_CLOEXEC, 0600);
    if (held >= 0) while (flock(held, LOCK_EX) != 0 && errno == EINTR) {}
    void *had = NULL;
    size_t size = 0;
    FILE *f = fopen(path, "rb");
    if (f) {
        fseek(f, 0, SEEK_END);
        long n = ftell(f);
        rewind(f);
        if (n > 32 && (had = malloc((size_t)n)) && fread(had, 1, (size_t)n, f) == (size_t)n) size = (size_t)n;
        fclose(f);
    }
    VkPipelineCacheCreateInfo ci = { .sType = VK_STRUCTURE_TYPE_PIPELINE_CACHE_CREATE_INFO, .initialDataSize = size, .pInitialData = had };
    VkPipelineCache cache = VK_NULL_HANDLE;
    if (vkCreatePipelineCache(dev, &ci, NULL, &cache) != VK_SUCCESS) cache = VK_NULL_HANDLE;
    build(p, cache);
    size_t now = 0;
    if (cache && p->p && vkGetPipelineCacheData(dev, cache, &now, NULL) == VK_SUCCESS) {
        void *data = malloc(now);
        if (data && vkGetPipelineCacheData(dev, cache, &now, data) == VK_SUCCESS && (now != size || !had || memcmp(data, had, now))) {
            /* The thread too: with no lock to be had, two alike in one program may be here at once. */
            snprintf(tmp, sizeof tmp, "%s.%d.%lx", path, (int)getpid(), (unsigned long)pthread_self());
            if ((f = fopen(tmp, "wb"))) {
                int whole = fwrite(data, 1, now, f) == now;
                if (fclose(f) != 0 || !whole || rename(tmp, path) != 0) remove(tmp);
            }
        }
        free(data);
    }
    free(had);
    if (cache) vkDestroyPipelineCache(dev, cache, NULL);
    if (held >= 0) close(held);
}

static void *make_pipeline(void *arg) {
    Pipe *p = arg;
    build_shared(p);
    pthread_mutex_lock(&making);
    p->done = 1;
    pthread_cond_broadcast(&made_one);
    pthread_mutex_unlock(&making);
    return NULL;
}

/* What a module was made from, as a number. */
static unsigned long long made_from(VkShaderModule mod) {
    for (Made *m = made_list; m; m = m->next)
        if (m->m == mod) return m->key;
    return 0;
}

int bg_pipeline(const unsigned char *src, const unsigned char *vs, const unsigned char *fs, const int *d, int nd) {
    pulse();
    if (!bg_init()) return 0;
    if (nd < 9 || d[7] < 0 || d[7] > 4 || d[8] < 0 || d[8] > 16 || nd != 9 + d[7] + 3 * d[8]) { fail("bad pipeline description"); return 0; }
    VkShaderModule v = shader((const char *)src, (const char *)vs, (const char *)fs, 0), f = VK_NULL_HANDLE;
    if (!v) return 0;
    if (fs[0] && !(f = shader((const char *)src, (const char *)vs, (const char *)fs, 1))) return 0;
    for (int i = 0; i < d[8]; i++) {
        const int *a = d + 9 + d[7] + 3 * i;
        if (a[0] < 1 || a[0] > 5 || a[2] < 0 || a[2] >= d[7]) { fail("bad vertex attribute"); return 0; }
    }
    static int started;
    if (!started) { started = 1; cache_dir(); atexit(wait_for_all); }
    Pipe *p = calloc(1, sizeof *p);
    p->v = v; p->f = f; p->nd = nd;
    memcpy(p->d, d, (size_t)nd * sizeof *d);
    p->key = 0xcbf29ce484222325ull;
    for (int i = 0; i < nd; i++) p->key = (p->key ^ (unsigned)d[i]) * 0x100000001b3ull;
    p->key = (p->key ^ made_from(v)) * 0x100000001b3ull;
    p->key = (p->key ^ (f ? made_from(f) : 0)) * 0x100000001b3ull;
    p->older = pipes_made;
    pipes_made = p;
    pthread_t thread;
    if (pthread_create(&thread, NULL, make_pipeline, p) == 0) pthread_detach(thread);
    else { build_shared(p); p->done = 1; }
    return add(&pipes, p);
}

static void build(Pipe *p, VkPipelineCache cache) {
    const int *d = p->d;
    VkShaderModule v = p->v, f = p->f;
    VkPipelineShaderStageCreateInfo stages[2] = {
        { .sType = VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO, .stage = VK_SHADER_STAGE_VERTEX_BIT, .module = v, .pName = "main" },
        { .sType = VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO, .stage = VK_SHADER_STAGE_FRAGMENT_BIT, .module = f, .pName = "main" } };
    VkVertexInputBindingDescription binds[4];
    VkVertexInputAttributeDescription attrs[16];
    static const VkFormat vf[] = { VK_FORMAT_UNDEFINED, VK_FORMAT_R32_SFLOAT, VK_FORMAT_R32G32_SFLOAT, VK_FORMAT_R32G32B32_SFLOAT, VK_FORMAT_R32G32B32A32_SFLOAT, VK_FORMAT_R8G8B8A8_UNORM };
    for (int i = 0; i < d[7]; i++) binds[i] = (VkVertexInputBindingDescription){ (uint32_t)i, (uint32_t)d[9 + i], VK_VERTEX_INPUT_RATE_VERTEX };
    for (int i = 0; i < d[8]; i++) {
        const int *a = d + 9 + d[7] + 3 * i;
        attrs[i] = (VkVertexInputAttributeDescription){ (uint32_t)i, (uint32_t)a[2], vf[a[0]], (uint32_t)a[1] };
    }
    VkPipelineVertexInputStateCreateInfo vi = { .sType = VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO,
        .vertexBindingDescriptionCount = (uint32_t)d[7], .pVertexBindingDescriptions = binds,
        .vertexAttributeDescriptionCount = (uint32_t)d[8], .pVertexAttributeDescriptions = attrs };
    VkPipelineInputAssemblyStateCreateInfo ia = { .sType = VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO, .topology = VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST };
    VkPipelineViewportStateCreateInfo vp = { .sType = VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO, .viewportCount = 1, .scissorCount = 1 };
    /* The viewport is upside down so that up is up as in Metal, which also keeps the winding's meaning. */
    VkPipelineRasterizationStateCreateInfo rs = { .sType = VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO, .polygonMode = VK_POLYGON_MODE_FILL,
        .cullMode = d[5] == 0 ? VK_CULL_MODE_NONE : d[5] == 1 ? VK_CULL_MODE_BACK_BIT : VK_CULL_MODE_FRONT_BIT,
        .frontFace = VK_FRONT_FACE_COUNTER_CLOCKWISE, .depthBiasEnable = VK_TRUE, .lineWidth = 1.0f };
    VkPipelineMultisampleStateCreateInfo ms = { .sType = VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO,
        .rasterizationSamples = d[2] > 1 ? (VkSampleCountFlagBits)d[2] : VK_SAMPLE_COUNT_1_BIT };
    VkPipelineDepthStencilStateCreateInfo ds = { .sType = VK_STRUCTURE_TYPE_PIPELINE_DEPTH_STENCIL_STATE_CREATE_INFO,
        .depthTestEnable = d[1] && (d[3] || d[4]), .depthWriteEnable = d[1] && d[4],
        .depthCompareOp = d[3] == 0 ? VK_COMPARE_OP_ALWAYS : d[3] == 1 ? VK_COMPARE_OP_LESS : VK_COMPARE_OP_LESS_OR_EQUAL };
    VkPipelineColorBlendAttachmentState at = { .colorWriteMask = f ? 0xf : 0,
        .srcAlphaBlendFactor = VK_BLEND_FACTOR_ONE, .dstAlphaBlendFactor = VK_BLEND_FACTOR_ZERO };
    if (d[6] == 2) {
        /* Dual-source: the fragment sends what to add and, per colour, how much of what's behind stays (tinted glass). */
        at.blendEnable = VK_TRUE; at.srcColorBlendFactor = VK_BLEND_FACTOR_ONE; at.dstColorBlendFactor = VK_BLEND_FACTOR_SRC1_COLOR;
    } else if (d[6]) {
        at.blendEnable = VK_TRUE; at.srcColorBlendFactor = VK_BLEND_FACTOR_SRC_ALPHA; at.dstColorBlendFactor = VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA;
    }
    VkPipelineColorBlendStateCreateInfo cb = { .sType = VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO, .attachmentCount = d[0] ? 1 : 0, .pAttachments = &at };
    VkDynamicState dyn[] = { VK_DYNAMIC_STATE_VIEWPORT, VK_DYNAMIC_STATE_SCISSOR, VK_DYNAMIC_STATE_DEPTH_BIAS };
    VkPipelineDynamicStateCreateInfo dy = { .sType = VK_STRUCTURE_TYPE_PIPELINE_DYNAMIC_STATE_CREATE_INFO, .dynamicStateCount = 3, .pDynamicStates = dyn };
    VkFormat color = pf(d[0]);
    VkPipelineRenderingCreateInfo rc = { .sType = VK_STRUCTURE_TYPE_PIPELINE_RENDERING_CREATE_INFO, .colorAttachmentCount = d[0] ? 1 : 0,
        .pColorAttachmentFormats = &color, .depthAttachmentFormat = d[1] ? pf(d[1]) : VK_FORMAT_UNDEFINED };
    VkGraphicsPipelineCreateInfo info = { .sType = VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO, .pNext = &rc, .stageCount = f ? 2 : 1, .pStages = stages,
        .pVertexInputState = &vi, .pInputAssemblyState = &ia, .pViewportState = &vp, .pRasterizationState = &rs, .pMultisampleState = &ms,
        .pDepthStencilState = &ds, .pColorBlendState = &cb, .pDynamicState = &dy, .layout = layout };
    if (vkCreateGraphicsPipelines(dev, cache, 1, &info, NULL, &p->p) != VK_SUCCESS) p->p = VK_NULL_HANDLE;
}

/* ---- passes ---- */
#include "window.h"
static int window_picture(void) {
#if HAS_SDL
    if (W.win) W.drawn = 1;
    return W.win ? W.screen : 0;
#else
    return 0;
#endif
}

int bg_pass_begin(int color, int resolve, int depth, const float *clear, int flags) {
    if (!bg_init()) return 0;
    if (in_pass) { fail("a pass is already open"); return 0; }
    if (flags & 8) {
        int screen = window_picture();
        if (!screen) { fail("no window to draw to"); return 0; }
        if (color) resolve = screen; else color = screen;
    }
    Tex *ct = get(&texs, color), *rt = get(&texs, resolve), *dt = get(&texs, depth);
    if (color && (!ct || !ct->target)) { fail("missing colour target"); return 0; }
    if (resolve && (!rt || !rt->target)) { fail("missing resolve target"); return 0; }
    if (depth && (!dt || !dt->target)) { fail("missing depth target"); return 0; }
    if (!color && resolve) { ct = rt; rt = NULL; }
    if (!ct && !dt) { fail("a pass with nothing to draw to"); return 0; }
    VkCommandBuffer c = need_cb();
    barrier(c);
    pass_w = ct ? ct->w : dt->w; pass_h = ct ? ct->h : dt->h;
    VkRenderingAttachmentInfo ca = { .sType = VK_STRUCTURE_TYPE_RENDERING_ATTACHMENT_INFO, .imageLayout = VK_IMAGE_LAYOUT_GENERAL };
    VkRenderingAttachmentInfo da = ca;
    VkRenderingInfo info = { .sType = VK_STRUCTURE_TYPE_RENDERING_INFO, .renderArea = { { 0, 0 }, { (uint32_t)pass_w, (uint32_t)pass_h } }, .layerCount = 1 };
    if (ct) {
        ca.imageView = ct->target;
        ca.loadOp = (flags & 1) ? VK_ATTACHMENT_LOAD_OP_CLEAR : VK_ATTACHMENT_LOAD_OP_LOAD;
        ca.storeOp = VK_ATTACHMENT_STORE_OP_STORE;
        memcpy(ca.clearValue.color.float32, clear, 16);
        if (rt) {
            ca.resolveMode = VK_RESOLVE_MODE_AVERAGE_BIT; ca.resolveImageView = rt->target; ca.resolveImageLayout = VK_IMAGE_LAYOUT_GENERAL;
            ca.storeOp = VK_ATTACHMENT_STORE_OP_DONT_CARE;
        }
        info.colorAttachmentCount = 1; info.pColorAttachments = &ca;
    }
    if (dt) {
        da.imageView = dt->target;
        da.loadOp = (flags & 2) ? VK_ATTACHMENT_LOAD_OP_CLEAR : VK_ATTACHMENT_LOAD_OP_LOAD;
        da.storeOp = (flags & 4) ? VK_ATTACHMENT_STORE_OP_STORE : VK_ATTACHMENT_STORE_OP_DONT_CARE;
        da.clearValue.depthStencil.depth = clear[4];
        info.pDepthAttachment = &da;
    }
    vkCmdBeginRendering(c, &info);
    in_pass = 1;
    if (timing && !label[0]) snprintf(label, sizeof label, "unnamed");
    /* Nothing is carried from one pass to the next, as in Metal. */
    for (int i = 0; i < MSL_ADDRS; i++) addrs[i] = blank.addr;
    memset(bound_tex, 0, sizeof bound_tex);
    set_dirty = push_dirty = 1; have_pipeline = 0;
    VkViewport vp = { 0, (float)pass_h, (float)pass_w, -(float)pass_h, 0, 1 };
    VkRect2D sc = { { 0, 0 }, { (uint32_t)pass_w, (uint32_t)pass_h } };
    vkCmdSetViewport(c, 0, 1, &vp);
    vkCmdSetScissor(c, 0, 1, &sc);
    vkCmdSetDepthBias(c, 0, 0, 0);
    return 1;
}
static VkCommandBuffer pass_cb(void) { return slots[frame_no % FRAMES].cb; }

void bg_set_pipeline(int ix) {
    Pipe *p = get(&pipes, ix);
    if (!in_pass || !p) return;
    wait_for(p);
    if (!p->p) { fail("pipeline: the card refused it"); have_pipeline = 0; return; }
    vkCmdBindPipeline(pass_cb(), VK_PIPELINE_BIND_POINT_GRAPHICS, p->p);
    have_pipeline = 1;
}
static void bind_vertices(int idx, Buf *b, int copy, int offset) {
    if (offset < 0 || offset >= b->size) return;
    VkDeviceSize o = (VkDeviceSize)offset;
    vkCmdBindVertexBuffers(pass_cb(), (uint32_t)idx, 1, &b->r[copy].b, &o);
    addrs[idx] = b->r[copy].addr + o;
    push_dirty = 1;
}
/* The same stretch as the picture before had it: from the copy that was written then, or this picture's own if it wasn't. */
void bg_set_vertices_before(int idx, int ix, int offset) {
    Buf *b = get(&bufs, ix);
    if (!in_pass || idx < 0 || idx > 3 || !b) return;
    long last = frame_no - 1, k = last < 0 ? 0 : last % b->copies;
    int was = b->wrote && last >= 0 && offset % 256 == 0 && b->wrote[k * b->blocks + offset / 256] == last + 1;
    bind_vertices(idx, b, was ? (int)k : current(b), offset);
}
void bg_set_vertices(int idx, int ix, int offset) {
    Buf *b = get(&bufs, ix);
    if (in_pass && idx >= 0 && idx < 4 && b) bind_vertices(idx, b, current(b), offset);
}
/* Room for `n` bytes of small constants that last as long as the frame. */
static int ring(const void *data, int n, uint64_t *addr) {
    Slot *s = &slots[frame_no % FRAMES];
    if (!s->chunk || s->used + (VkDeviceSize)n > RING) {
        Chunk **next = s->chunk ? &s->chunk->next : &s->chunks;
        if (!*next) {
            Chunk *k = calloc(1, sizeof *k);
            if (!raw_new(&k->raw, RING, HOST)) { free(k); return 0; }
            *next = k;
        }
        s->chunk = *next;
        s->used = 0;
    }
    memcpy(s->chunk->raw.map + s->used, data, (size_t)n);
    *addr = s->chunk->raw.addr + s->used;
    s->used += ((VkDeviceSize)n + 15) / 16 * 16;
    return 1;
}
/* stage 0 vertex, 1 fragment. Vertex constants start at Metal's buffer 4: 0 to 3 are vertex buffers. */
void bg_set_uniforms(int stage, int idx, const void *data, int n) {
    int at = stage == 0 ? idx + 4 : MSL_VERTEX_ADDRS + idx;
    if (!in_pass || idx < 0 || n <= 0 || n > (int)RING || at >= (stage == 0 ? MSL_VERTEX_ADDRS : MSL_ADDRS)) return;
    if (ring(data, n, &addrs[at])) push_dirty = 1;
}
void bg_set_texture(int idx, int ix) {
    Tex *t = get(&texs, ix);
    if (in_pass && idx >= 0 && idx < MSL_TEXTURES && t && t->view && t->samples == 1 && (t->usage & 17) && bound_tex[idx] != ix) { bound_tex[idx] = ix; set_dirty = 1; }
}
void bg_set_bias(float constant, float slope) { if (in_pass) vkCmdSetDepthBias(pass_cb(), constant, 0, slope); }
void bg_set_viewport(int x, int y, int w, int h) {
    if (!in_pass || x < 0 || y < 0 || w <= 0 || h <= 0) return;
    VkViewport vp = { (float)x, (float)(y + h), (float)w, -(float)h, 0, 1 };
    VkRect2D sc = { { x, y }, { (uint32_t)w, (uint32_t)h } };
    vkCmdSetViewport(pass_cb(), 0, 1, &vp);
    vkCmdSetScissor(pass_cb(), 0, 1, &sc);
}

static int new_set(VkDescriptorSet *out) {
    Slot *s = &slots[frame_no % FRAMES];
    for (;;) {
        if (s->pool) {
            VkDescriptorSetAllocateInfo a = { .sType = VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO, .descriptorPool = s->pool->p, .descriptorSetCount = 1, .pSetLayouts = &set_layout };
            if (vkAllocateDescriptorSets(dev, &a, out) == VK_SUCCESS) return 1;
            if (s->pool->next) { s->pool = s->pool->next; continue; }
        }
        VkDescriptorPoolSize sizes[2] = { { VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE, 512 * MSL_TEXTURES }, { VK_DESCRIPTOR_TYPE_SAMPLER, 256 * MSL_SAMPLERS } };
        VkDescriptorPoolCreateInfo info = { .sType = VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO, .maxSets = 256, .poolSizeCount = 2, .pPoolSizes = sizes };
        Pool *p = calloc(1, sizeof *p);
        if (vkCreateDescriptorPool(dev, &info, NULL, &p->p) != VK_SUCCESS) { free(p); return 0; }
        if (s->pool) s->pool->next = p; else s->pools = p;
        s->pool = p;
    }
}

/* What is bound goes to the card just before a draw that needs it. */
static int ready(void) {
    if (!in_pass || !have_pipeline) return 0;
    VkCommandBuffer c = pass_cb();
    if (set_dirty) {
        VkDescriptorSet set;
        if (!new_set(&set)) return 0;
        VkDescriptorImageInfo images[MSL_TEXTURES], depths[MSL_TEXTURES], sams[MSL_SAMPLERS];
        for (int i = 0; i < MSL_TEXTURES; i++) {
            Tex *t = get(&texs, bound_tex[i] ? bound_tex[i] : blank_tex);
            images[i] = (VkDescriptorImageInfo){ VK_NULL_HANDLE, t->view, VK_IMAGE_LAYOUT_GENERAL };
            Tex *d = t->fmt == 5 ? t : get(&texs, blank_depth);
            depths[i] = (VkDescriptorImageInfo){ VK_NULL_HANDLE, d->view, VK_IMAGE_LAYOUT_GENERAL };
        }
        for (int i = 0; i < MSL_SAMPLERS; i++) sams[i] = (VkDescriptorImageInfo){ sampler(i), VK_NULL_HANDLE, VK_IMAGE_LAYOUT_UNDEFINED };
        VkWriteDescriptorSet w[3] = {
            { .sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, .dstSet = set, .dstBinding = 0, .descriptorCount = MSL_TEXTURES, .descriptorType = VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE, .pImageInfo = images },
            { .sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, .dstSet = set, .dstBinding = 1, .descriptorCount = MSL_SAMPLERS, .descriptorType = VK_DESCRIPTOR_TYPE_SAMPLER, .pImageInfo = sams },
            { .sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, .dstSet = set, .dstBinding = 2, .descriptorCount = MSL_TEXTURES, .descriptorType = VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE, .pImageInfo = depths } };
        vkUpdateDescriptorSets(dev, 3, w, 0, NULL);
        vkCmdBindDescriptorSets(c, VK_PIPELINE_BIND_POINT_GRAPHICS, layout, 0, 1, &set, 0, NULL);
        set_dirty = 0;
    }
    if (push_dirty) { vkCmdPushConstants(c, layout, VK_SHADER_STAGE_ALL_GRAPHICS, 0, sizeof addrs, addrs); push_dirty = 0; }
    return 1;
}

/* With BG_TALLY set, how many draws and triangles each pass had a frame is printed at the end. */
static struct { char name[32]; double draws, triangles; } by_pass[64];
static int passes, tallying = -1;
static void print_passes(void) {
    double n = frame_no ? (double)frame_no : 1;
    for (int i = 0; i < passes; i++) fprintf(stderr, "PASS %-24s draws=%.0f triangles=%.0f\n", by_pass[i].name, by_pass[i].draws / n, by_pass[i].triangles / n);
}
static void tally(double triangles) {
    tally_draws++; tally_triangles += triangles;
    if (tallying < 0) { tallying = getenv("BG_TALLY") != NULL; if (tallying) atexit(print_passes); }
    if (!tallying) return;
    int i = 0;
    while (i < passes && strcmp(by_pass[i].name, label)) i++;
    if (i == 64) return;
    if (i == passes) { snprintf(by_pass[i].name, sizeof by_pass[i].name, "%s", label); passes++; }
    by_pass[i].draws++; by_pass[i].triangles += triangles;
}
static void indexed(Buf *b, int first, int count, int copies) {
    if (first < 0 || (long)(first + (long)count) * (b->narrow ? 2 : 4) > b->size || !ready()) return;
    vkCmdBindIndexBuffer(pass_cb(), b->r[current(b)].b, 0, b->narrow ? VK_INDEX_TYPE_UINT16 : VK_INDEX_TYPE_UINT32);
    vkCmdDrawIndexed(pass_cb(), (uint32_t)count, (uint32_t)copies, (uint32_t)first, 0, 0);
}
void bg_instances(int index, int count, int copies) {
    Buf *b = get(&bufs, index);
    if (!in_pass || !b || copies <= 0 || count <= 0) return;
    tally((double)count / 3 * copies);
    indexed(b, 0, count, copies);
}
void bg_draw(int index, int first, int count) {
    if (!in_pass || count <= 0) return;
    tally((double)count / 3);
    if (index) { Buf *b = get(&bufs, index); if (b) indexed(b, first, count, 1); }
    else if (ready()) vkCmdDraw(pass_cb(), (uint32_t)count, 1, (uint32_t)first, 0);
}

/* ---- timing (`bg_timing`): each pass is given to the card alone and waited for, so its time is its own. ---- */
#define MAXLAB 40
#define MAXFRAMES 1024
static int nlab, nframes;
static char lab_name[MAXLAB][32];
static double lab_cur[MAXLAB], lab_sum[MAXLAB], frame_total[MAXFRAMES], lab_frame[MAXLAB][MAXFRAMES];
static void time_commit(const char *name) {
    submit(1);
    int i = 0;
    while (i < nlab && strcmp(lab_name[i], name)) i++;
    if (i == nlab) { if (nlab == MAXLAB) return; snprintf(lab_name[nlab++], 32, "%s", name); }
    lab_cur[i] += gpu_ms_last;
}
void bg_timing(int on) { timing = on; nlab = 0; nframes = 0; memset(lab_cur, 0, sizeof lab_cur); memset(lab_sum, 0, sizeof lab_sum); memset(lab_frame, 0, sizeof lab_frame); }
void bg_label(const unsigned char *name) {
    /* "load:begin" and "load:end" bracket the making of the town, "load:pulse" is a moment inside it with no drawing to do. */
    if (!strncmp((const char *)name, "load:", 5)) {
        if (!strcmp((const char *)name, "load:begin")) loading_heard(1);
        else if (!strcmp((const char *)name, "load:end")) loading_heard(0);
        else pulse();
        return;
    }
    snprintf(label, sizeof label, "%s", (const char *)name);
}
static int cmp_d(const void *a, const void *b) { double x = *(const double *)a, y = *(const double *)b; return x < y ? -1 : x > y; }
int bg_report(char *out, int n) {
    char *p = out;
    int left = n;
    double all = 0;
    out[0] = 0;
    for (int i = 0; i < nlab && nframes; i++) {
        double t[MAXFRAMES]; memcpy(t, lab_frame[i], (size_t)nframes * sizeof(double)); qsort(t, (size_t)nframes, sizeof(double), cmp_d);
        int w = snprintf(p, (size_t)left, "%s mean %.2f quickest-tenth %.2f\n", lab_name[i], lab_sum[i] / nframes, t[nframes / 10]);
        if (w < 0 || w >= left) break;
        p += w; left -= w; all += lab_sum[i] / nframes;
    }
    if (nframes) {
        double t[MAXFRAMES]; memcpy(t, frame_total, (size_t)nframes * sizeof(double)); qsort(t, (size_t)nframes, sizeof(double), cmp_d);
        snprintf(p, (size_t)left, "total mean %.2f quickest-tenth %.2f middle %.2f\n", all, t[nframes / 10], t[nframes / 2]);
    }
    return (int)strlen(out);
}

void bg_pass_end(void) {
    if (!in_pass) return;
    vkCmdEndRendering(pass_cb());
    in_pass = 0;
    if (timing) { time_commit(label); label[0] = 0; }
}
void bg_present(void) {
    if (in_pass) bg_pass_end();
    if (state <= 0) return;
    Slot *s = &slots[frame_no % FRAMES];
#if HAS_SDL
    if (W.win && W.drawn) { W.drawn = 0; show(); next_frame(); return; }
#endif
    if (!s->cb_open) return;
    submit(0);
    next_frame();
}
int bg_window(int w, int h, const unsigned char *title, int flags) {
#if HAS_SDL
    if (!bg_init()) return 0;
    return open_the_window(w, h, (const char *)title, flags);
#else
    (void)w; (void)h; (void)title; (void)flags;
    return load_sdl("");
#endif
}
void bg_poll(float *st, unsigned char *keys) {
#if HAS_SDL
    look(st, keys);
#else
    (void)st; (void)keys;
#endif
}
void bg_close(void) {
#if HAS_SDL
    shut_window();
#endif
}
void bg_hold_mouse(int on) {
#if HAS_SDL
    if (!W.win) return;
    W.hands.held = on && W.hands.focused;
    p_SDL_SetWindowRelativeMouseMode(W.win, W.hands.held != 0);
#else
    (void)on;
#endif
}
void bg_sharpness(float most) { if (most > 0) sharpness = most; }
void bg_finish(void) {
    if (in_pass) bg_pass_end();
    if (state <= 0) return;
    Slot *s = &slots[frame_no % FRAMES];
    if (timing && !s->cb_open) {
        double sum = 0;
        for (int i = 0; i < nlab; i++) sum += lab_cur[i];
        if (sum == 0 || nframes == MAXFRAMES) return; /* a second finish with nothing drawn in between */
        for (int i = 0; i < nlab; i++) { lab_sum[i] += lab_cur[i]; lab_frame[i][nframes] = lab_cur[i]; lab_cur[i] = 0; }
        frame_total[nframes++] = sum;
        gpu_ms_last = sum;
        next_frame();
        return;
    }
    if (!s->cb_open) return;
    submit(1);
    next_frame();
}

/* ---- the steady picture (steady.h) ---- */
/* The last clean picture is kept beside each target made clean, to be read while the next is drawn over it. */
#define STEADIES 4
static struct { int out, past, before, w, h, sw, sh; } kept[STEADIES];
static int steady_pipe;
static void forget_steady(int out) {
    for (int k = 0; k < STEADIES; k++)
        if (kept[k].out == out) { int past = kept[k].past, before = kept[k].before; memset(&kept[k], 0, sizeof kept[k]); bg_free(1, past); bg_free(1, before); }
}
/* A copy of a whole colour texture to another of its size, for the next frame. */
static void keep(VkCommandBuffer cb, Tex *from, Tex *to) {
    VkImageBlit whole = { .srcSubresource = { VK_IMAGE_ASPECT_COLOR_BIT, 0, 0, 1 }, .srcOffsets = { { 0, 0, 0 }, { from->w, from->h, 1 } },
        .dstSubresource = { VK_IMAGE_ASPECT_COLOR_BIT, 0, 0, 1 }, .dstOffsets = { { 0, 0, 0 }, { to->w, to->h, 1 } } };
    barrier(cb);
    vkCmdBlitImage(cb, from->image, VK_IMAGE_LAYOUT_GENERAL, to->image, VK_IMAGE_LAYOUT_GENERAL, 1, &whole, VK_FILTER_NEAREST);
    barrier(cb);
}
/* 2, where MetalFX answers 1: the scaler is the engine's own, and steady_tests.blood judges only that one. */
int bg_can_steady(void) { return bg_init() ? 2 : 0; }
int bg_steady(int color, int depth, int motion, int out, float jx, float jy, int reset) {
    if (!bg_init()) return 0;
    Tex *c = get(&texs, color), *d = get(&texs, depth), *m = get(&texs, motion), *o = get(&texs, out);
    if (!c || !d || !m || !o || !o->target) { fail("steady: a missing texture"); return 0; }
    if (in_pass) { fail("steady: a pass is open"); return 0; }
    if (!steady_pipe) {
        const int desc[9] = { 4, 0, 1, 0, 0, 0, 0, 0, 0 };
        steady_pipe = bg_pipeline((const unsigned char *)STEADY, (const unsigned char *)"vs_steady", (const unsigned char *)"fs_steady", desc, 9);
        if (!steady_pipe) return 0;
    }
    int k = 0;
    while (k < STEADIES && kept[k].out != out) k++;
    if (k == STEADIES) for (k = 0; k < STEADIES - 1 && kept[k].out; k++) {}
    int w = o->w, h = o->h;
    int sw = m->w, sh = m->h;
    if (kept[k].out != out || kept[k].w != w || kept[k].h != h || kept[k].sw != sw || kept[k].sh != sh) {
        if (kept[k].past) bg_free(1, kept[k].past);
        if (kept[k].before) bg_free(1, kept[k].before);
        kept[k].past = bg_texture(w, h, 4, 19, 1);
        kept[k].before = bg_texture(sw, sh, 7, 19, 1);
        kept[k].out = out; kept[k].w = w; kept[k].h = h; kept[k].sw = sw; kept[k].sh = sh;
        if (!kept[k].past || !kept[k].before) { kept[k].out = 0; return 0; }
        o = get(&texs, out);
        m = get(&texs, motion);
        reset = 1;
    }
    const float none[5] = { 0, 0, 0, 1, 1 }, with[4] = { jx, jy, reset ? 1.0f : 0.0f, 0 };
    if (timing) snprintf(label, sizeof label, "steady");
    if (!bg_pass_begin(out, 0, 0, none, 0)) return 0;
    bg_set_pipeline(steady_pipe);
    bg_set_texture(0, color); bg_set_texture(1, depth); bg_set_texture(2, motion); bg_set_texture(3, kept[k].past); bg_set_texture(4, kept[k].before);
    bg_set_uniforms(1, 0, with, sizeof with);
    bg_draw(0, 0, 3);
    bg_pass_end();
    VkCommandBuffer cb = need_cb();
    keep(cb, o, get(&texs, kept[k].past));
    keep(cb, m, get(&texs, kept[k].before));
    if (timing) time_commit("steady");
    return 1;
}
int bg_heat(void) { return 0; }

/* Instructions this program has carried out, if the system lets us count them; else 0 (containers, virtual machines, a stricter system).
 * Opened before `main`: a counter is inherited only by threads started after it, and the crowd's and the compilers' are to be counted. */
static int counter = -1;
__attribute__((constructor)) static void start_counting(void) {
    struct perf_event_attr a = { .type = PERF_TYPE_HARDWARE, .size = sizeof a, .config = PERF_COUNT_HW_INSTRUCTIONS, .exclude_kernel = 1, .exclude_hv = 1, .inherit = 1 };
    counter = (int)syscall(SYS_perf_event_open, &a, 0, -1, -1, PERF_FLAG_FD_CLOEXEC);
}
static double instructions(void) {
    uint64_t n = 0;
    if (counter < 0 || read(counter, &n, sizeof n) != sizeof n) return 0;
    return (double)n;
}
void bg_stats(double *out) {
    struct timespec t;
    clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t);
    out[0] = gpu_ms_last; out[1] = wait_ms_total;
    out[2] = tally_draws; out[3] = tally_triangles; out[4] = tally_sent; out[5] = tally_held;
    out[6] = t.tv_sec * 1e3 + t.tv_nsec / 1e6;
    out[7] = instructions() / 1e6;
}

/* ---- PNG: deflate by zlib where it is, else stored as it is ---- */
static uint32_t crc(uint32_t c, const unsigned char *p, size_t n) {
    static uint32_t table[256];
    if (!table[1]) for (uint32_t i = 0; i < 256; i++) { uint32_t v = i; for (int k = 0; k < 8; k++) v = v & 1 ? 0xedb88320u ^ (v >> 1) : v >> 1; table[i] = v; }
    for (size_t i = 0; i < n; i++) c = table[(c ^ p[i]) & 255] ^ (c >> 8);
    return c;
}
static void be32(unsigned char *p, uint32_t v) { p[0] = v >> 24; p[1] = v >> 16; p[2] = v >> 8; p[3] = v; }
static int chunk(FILE *f, const char *kind, const unsigned char *data, size_t n) {
    unsigned char head[8], tail[4];
    be32(head, (uint32_t)n);
    memcpy(head + 4, kind, 4);
    uint32_t c = crc(0xffffffffu, head + 4, 4);
    if (n) c = crc(c, data, n);
    be32(tail, ~c);
    return fwrite(head, 1, 8, f) == 8 && (!n || fwrite(data, 1, n, f) == n) && fwrite(tail, 1, 4, f) == 4;
}
static unsigned char *deflate_(const unsigned char *raw, size_t n, size_t *out_n) {
    static int (*compress2_)(unsigned char *, unsigned long *, const unsigned char *, unsigned long, int);
    static unsigned long (*bound_)(unsigned long);
    void *z = dlopen("libz.so.1", RTLD_NOW | RTLD_LOCAL);
    if (z) { *(void **)&compress2_ = dlsym(z, "compress2"); *(void **)&bound_ = dlsym(z, "compressBound"); }
    if (compress2_ && bound_) {
        unsigned long len = bound_(n);
        unsigned char *out = malloc(len);
        if (compress2_(out, &len, raw, n, 6) == 0) { *out_n = len; return out; }
        free(out);
    }
    unsigned char *out = malloc(n + n / 65535 * 5 + 16), *p = out;
    *p++ = 0x78; *p++ = 0x01;
    uint32_t a = 1, b = 0;
    for (size_t at = 0; at < n;) {
        size_t k = n - at > 65535 ? 65535 : n - at;
        *p++ = at + k == n;
        *p++ = k & 255; *p++ = k >> 8; *p++ = ~k & 255; *p++ = (~k >> 8) & 255;
        memcpy(p, raw + at, k); p += k;
        for (size_t i = 0; i < k; i++) { a = (a + raw[at + i]) % 65521; b = (b + a) % 65521; }
        at += k;
    }
    be32(p, (b << 16) | a); p += 4;
    *out_n = (size_t)(p - out);
    return out;
}
int bg_png(const unsigned char *path, const void *rgba, int w, int h) {
    if (w <= 0 || h <= 0) { fail("could not write the PNG"); return 0; }
    /* Three bytes a pixel: the fourth is not the picture's. */
    size_t line = (size_t)w * 3 + 1, n = line * (size_t)h;
    unsigned char *raw = malloc(n);
    for (int y = 0; y < h; y++) {
        unsigned char *to = raw + (size_t)y * line;
        const unsigned char *from = (const unsigned char *)rgba + (size_t)y * w * 4;
        *to++ = 0;
        for (int x = 0; x < w; x++, to += 3, from += 4) memcpy(to, from, 3);
    }
    size_t zn;
    unsigned char *z = deflate_(raw, n, &zn);
    free(raw);
    FILE *f = fopen((const char *)path, "wb");
    int ok = 0;
    if (f) {
        unsigned char ihdr[13] = { 0 }, srgb = 0;
        be32(ihdr, (uint32_t)w); be32(ihdr + 4, (uint32_t)h); ihdr[8] = 8; ihdr[9] = 2;
        ok = fwrite("\x89PNG\r\n\x1a\n", 1, 8, f) == 8 && chunk(f, "IHDR", ihdr, 13) && chunk(f, "sRGB", &srgb, 1) && chunk(f, "IDAT", z, zn) && chunk(f, "IEND", NULL, 0);
        if (fclose(f)) ok = 0;
    }
    free(z);
    if (!ok) fail("could not write the PNG");
    return ok;
}
#endif
