/* The window for Vulkan, through SDL3 (zlib licence, licenses/sdl3.txt), which speaks Wayland and X11 and is loaded while running:
 * without it everything draws offscreen as before. Window passes draw into a picture of our own (`screen`), and `bg_present` copies
 * that to whatever the swapchain hands out, so that a lost or resized swapchain never reaches a pass. */
#if __has_include(<SDL3/SDL.h>)
#include <SDL3/SDL.h>
#include <SDL3/SDL_vulkan.h>
#define HAS_SDL 1
#else
#define HAS_SDL 0
#endif

#define NEEDS_SDL "install SDL3 (the package is sdl3, libsdl3 or SDL3, with its -dev or -devel headers where those are apart)"

#if HAS_SDL
#define SDL_CALLS(X) X(SDL_Init) X(SDL_QuitSubSystem) X(SDL_GetError) X(SDL_SetHint) X(SDL_CreateWindow) X(SDL_DestroyWindow) X(SDL_RaiseWindow) \
    X(SDL_PollEvent) X(SDL_PumpEvents) X(SDL_HasEvent) X(SDL_GetWindowSize) X(SDL_GetWindowSizeInPixels) X(SDL_GetWindowPixelDensity) X(SDL_SetWindowRelativeMouseMode) \
    X(SDL_GetWindowFlags) X(SDL_SetWindowFullscreen) X(SDL_SetWindowSize) X(SDL_GetMouseState) X(SDL_Vulkan_CreateSurface) \
    X(SDL_GetHint) X(SDL_GetNumVideoDrivers) X(SDL_GetVideoDriver)
#define DECLARE_SDL(f) static __typeof__(f) *p_##f;
SDL_CALLS(DECLARE_SDL)

static int load_sdl(const char *name) {
    void *h = dlopen(name, RTLD_NOW | RTLD_LOCAL);
    if (!h) { fail("no window: " NEEDS_SDL); return 0; }
#define LOAD_SDL(f) if (!(p_##f = (__typeof__(f) *)dlsym(h, #f))) { fail("no window: this SDL3 is too old: " NEEDS_SDL); return 0; }
    SDL_CALLS(LOAD_SDL)
    return 1;
}

/* ---- what the player does, as shim.m tells it ---- */
typedef struct {
    unsigned char down[256], pressed[256];
    float dx, dy, scroll;
    int buttons, closed, focused, held, ctrl, shift, alt, fullscreen;
} Hands;

/* SDL's key numbers say where a key is, as macOS's virtual key codes do. -1: a key we don't pass on. */
static int mac_key(int scancode) {
    static const short letters[26] = { 0, 11, 8, 2, 14, 3, 5, 4, 34, 38, 40, 37, 46, 45, 31, 35, 12, 15, 1, 17, 32, 9, 13, 7, 16, 6 };
    static const short digits[10] = { 18, 19, 20, 21, 23, 22, 26, 28, 25, 29 };
    static const short fs[12] = { 122, 120, 99, 118, 96, 97, 98, 100, 101, 109, 103, 111 };
    /* From Return to CapsLock, in SDL's order. */
    static const short middle[18] = { 36, 53, 51, 48, 49, 27, 24, 33, 30, 42, -1, 41, 39, 50, 43, 47, 44, 57 };
    static const short moving[9] = { 114, 115, 116, 117, 119, 121, 124, 123, 125 };
    static const short pad[15] = { 75, 67, 78, 69, 76, 83, 84, 85, 86, 87, 88, 89, 91, 92, 82 };
    static const short mods[8] = { 59, 56, 58, 55, 62, 60, 61, 54 };
    if (scancode >= SDL_SCANCODE_A && scancode <= SDL_SCANCODE_Z) return letters[scancode - SDL_SCANCODE_A];
    if (scancode >= SDL_SCANCODE_1 && scancode <= SDL_SCANCODE_0) return digits[scancode - SDL_SCANCODE_1];
    if (scancode >= SDL_SCANCODE_RETURN && scancode <= SDL_SCANCODE_CAPSLOCK) return middle[scancode - SDL_SCANCODE_RETURN];
    if (scancode >= SDL_SCANCODE_F1 && scancode <= SDL_SCANCODE_F12) return fs[scancode - SDL_SCANCODE_F1];
    if (scancode >= SDL_SCANCODE_INSERT && scancode <= SDL_SCANCODE_DOWN) return moving[scancode - SDL_SCANCODE_INSERT];
    if (scancode == SDL_SCANCODE_UP) return 126;
    if (scancode >= SDL_SCANCODE_KP_DIVIDE && scancode <= SDL_SCANCODE_KP_0) return pad[scancode - SDL_SCANCODE_KP_DIVIDE];
    if (scancode == SDL_SCANCODE_KP_PERIOD) return 65;
    if (scancode >= SDL_SCANCODE_LCTRL && scancode <= SDL_SCANCODE_RGUI) return mods[scancode - SDL_SCANCODE_LCTRL];
    return -1;
}

/* A new poll: what moved and what was newly pressed start over. */
static void fresh(Hands *h) {
    memset(h->pressed, 0, sizeof h->pressed);
    h->dx = h->dy = h->scroll = 0;
}

static void key(Hands *h, int scancode, int down, int repeat) {
    if (scancode >= SDL_SCANCODE_LCTRL && scancode <= SDL_SCANCODE_RGUI) {
        /* A bit for each side, so that letting one go doesn't let go of the other. */
        int bit = scancode < SDL_SCANCODE_RCTRL ? 1 : 2, what = (scancode - SDL_SCANCODE_LCTRL) % 4;
        int *m = what == 0 ? &h->ctrl : what == 1 ? &h->shift : what == 2 ? &h->alt : NULL;
        if (m) *m = down ? *m | bit : *m & ~bit;
    }
    int k = mac_key(scancode);
    /* F11 and Alt with Return fill the screen and give it back, as the green button does on a Mac. */
    if (down && !repeat && (scancode == SDL_SCANCODE_F11 || (scancode == SDL_SCANCODE_RETURN && h->alt))) h->fullscreen++;
    if (k >= 0 && !(down && repeat)) {
        h->down[k] = (unsigned char)down;
        if (down) h->pressed[k] = 1;
    }
    /* Either Control is Control. */
    h->down[59] = h->ctrl != 0;
}

static void hear(Hands *h, const SDL_Event *e) {
    switch (e->type) {
    case SDL_EVENT_KEY_DOWN: key(h, e->key.scancode, 1, e->key.repeat); break;
    case SDL_EVENT_KEY_UP: key(h, e->key.scancode, 0, 0); break;
    case SDL_EVENT_MOUSE_BUTTON_DOWN:
    case SDL_EVENT_MOUSE_BUTTON_UP: {
        int bit = e->button.button == SDL_BUTTON_LEFT ? 1 : e->button.button == SDL_BUTTON_RIGHT ? 2 : 0;
        h->buttons = e->type == SDL_EVENT_MOUSE_BUTTON_DOWN ? h->buttons | bit : h->buttons & ~bit;
        break;
    }
    case SDL_EVENT_MOUSE_MOTION: h->dx += e->motion.xrel; h->dy += e->motion.yrel; break;
    case SDL_EVENT_MOUSE_WHEEL: h->scroll += e->wheel.y; break;
    case SDL_EVENT_WINDOW_FOCUS_GAINED: h->focused = 1; break;
    case SDL_EVENT_WINDOW_FOCUS_LOST:
        /* Whoever turns to another window has let go of the keys, whether or not we're told. */
        h->focused = h->held = h->buttons = h->ctrl = h->shift = h->alt = 0;
        memset(h->down, 0, sizeof h->down);
        break;
    case SDL_EVENT_WINDOW_CLOSE_REQUESTED:
    case SDL_EVENT_QUIT: h->closed = 1; break;
    default: break;
    }
}
#else
static int load_sdl(const char *name) { (void)name; fail("no window: " NEEDS_SDL ", and build again"); return 0; }
#endif

/* The most pixels a point gets, on screens that have several. */
static float sharpness = 8;

/* How big a picture to draw for a window of so many points on a screen with `density` pixels a point. */
static void drawn_size(int pw, int ph, float density, float most, int *w, int *h, float *scale) {
    float s = density < most ? density : most;
    *scale = s;
    *w = (int)(pw * s + 0.5f); if (*w < 1) *w = 1;
    *h = (int)(ph * s + 0.5f); if (*h < 1) *h = 1;
}

/* What a swapchain's answer calls for: nothing, a new swapchain, a new surface under it, or giving the window up. */
enum { KEEP, REMAKE, RESURFACE, GIVE_UP };
static int after(VkResult r) {
    if (r == VK_SUCCESS || r == VK_TIMEOUT || r == VK_NOT_READY) return KEEP;
    if (r == VK_SUBOPTIMAL_KHR || r == VK_ERROR_OUT_OF_DATE_KHR) return REMAKE;
    if (r == VK_ERROR_SURFACE_LOST_KHR) return RESURFACE;
    return GIVE_UP;
}

#if HAS_SDL
#define SURFACE_CALLS(X) X(vkDestroySurfaceKHR) X(vkGetPhysicalDeviceSurfaceSupportKHR) X(vkGetPhysicalDeviceSurfaceCapabilitiesKHR) \
    X(vkGetPhysicalDeviceSurfaceFormatsKHR) X(vkGetPhysicalDeviceSurfacePresentModesKHR)
#define SWAP_CALLS(X) X(vkCreateSwapchainKHR) X(vkDestroySwapchainKHR) X(vkGetSwapchainImagesKHR) X(vkAcquireNextImageKHR) \
    X(vkQueuePresentKHR) X(vkCreateSemaphore) X(vkDestroySemaphore) X(vkDeviceWaitIdle)
#define DECLARE_VK(f) static PFN_##f f;
SURFACE_CALLS(DECLARE_VK)
SWAP_CALLS(DECLARE_VK)

#define IMAGES 8
static struct {
    SDL_Window *win;
    VkSurfaceKHR surface;
    VkSwapchainKHR swap;
    VkImage image[IMAGES];
    VkSemaphore got[FRAMES], ready[IMAGES];
    uint32_t n;
    VkExtent2D size;
    int screen, w, h, vsync, stale, drawn, wants_focus, told_fullscreen, shown;
    float scale;
    Hands hands;
} W;

static void drop_swap(void) {
    if (!W.swap) return;
    vkDeviceWaitIdle(dev);
    for (int i = 0; i < FRAMES; i++) vkDestroySemaphore(dev, W.got[i], NULL);
    for (int i = 0; i < IMAGES; i++) if (W.ready[i]) vkDestroySemaphore(dev, W.ready[i], NULL);
    vkDestroySwapchainKHR(dev, W.swap, NULL);
    W.swap = VK_NULL_HANDLE;
    memset(W.ready, 0, sizeof W.ready);
}

/* The swapchain as the surface is now. None is made of a window with no size; it's tried again at the next frame. */
static void make_swap(void) {
    drop_swap();
    VkSurfaceCapabilitiesKHR caps;
    VkResult r = vkGetPhysicalDeviceSurfaceCapabilitiesKHR(gpu, W.surface, &caps);
    if (r != VK_SUCCESS) { W.stale = after(r); return; }
    VkExtent2D size = caps.currentExtent;
    if (size.width == 0xffffffffu) {
        int pw = 0, ph = 0;
        p_SDL_GetWindowSizeInPixels(W.win, &pw, &ph);
        size.width = (uint32_t)pw; size.height = (uint32_t)ph;
    }
    if (size.width < caps.minImageExtent.width) size.width = caps.minImageExtent.width;
    if (size.width > caps.maxImageExtent.width) size.width = caps.maxImageExtent.width;
    if (size.height < caps.minImageExtent.height) size.height = caps.minImageExtent.height;
    if (size.height > caps.maxImageExtent.height) size.height = caps.maxImageExtent.height;
    if (!size.width || !size.height) return;
    VkSurfaceFormatKHR formats[64];
    uint32_t nf = 64, nm = 8;
    vkGetPhysicalDeviceSurfaceFormatsKHR(gpu, W.surface, &nf, formats);
    if (!nf) { fail("no window: the surface takes no format"); return; }
    VkSurfaceFormatKHR format = formats[0];
    for (uint32_t i = 0; i < nf; i++)
        if (formats[i].format == VK_FORMAT_B8G8R8A8_SRGB || (format.format != VK_FORMAT_B8G8R8A8_SRGB && formats[i].format == VK_FORMAT_R8G8B8A8_SRGB)) format = formats[i];
    VkPresentModeKHR modes[8], mode = VK_PRESENT_MODE_FIFO_KHR;
    vkGetPhysicalDeviceSurfacePresentModesKHR(gpu, W.surface, &nm, modes);
    if (!W.vsync)
        for (uint32_t i = 0; i < nm; i++)
            if (modes[i] == VK_PRESENT_MODE_IMMEDIATE_KHR || (mode == VK_PRESENT_MODE_FIFO_KHR && modes[i] == VK_PRESENT_MODE_MAILBOX_KHR)) mode = modes[i];
    uint32_t n = caps.minImageCount + 1;
    if (caps.maxImageCount && n > caps.maxImageCount) n = caps.maxImageCount;
    VkCompositeAlphaFlagBitsKHR alpha = (caps.supportedCompositeAlpha & VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR) ? VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR : VK_COMPOSITE_ALPHA_INHERIT_BIT_KHR;
    VkSwapchainCreateInfoKHR info = { .sType = VK_STRUCTURE_TYPE_SWAPCHAIN_CREATE_INFO_KHR, .surface = W.surface, .minImageCount = n,
        .imageFormat = format.format, .imageColorSpace = format.colorSpace, .imageExtent = size, .imageArrayLayers = 1,
        .imageUsage = VK_IMAGE_USAGE_TRANSFER_DST_BIT, .preTransform = caps.currentTransform, .compositeAlpha = alpha, .presentMode = mode, .clipped = VK_TRUE };
    r = vkCreateSwapchainKHR(dev, &info, NULL, &W.swap);
    if (r != VK_SUCCESS) { W.swap = VK_NULL_HANDLE; W.stale = after(r); return; }
    W.size = size;
    W.n = IMAGES;
    vkGetSwapchainImagesKHR(dev, W.swap, &W.n, W.image);
    VkSemaphoreCreateInfo si = { .sType = VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO };
    for (int i = 0; i < FRAMES; i++) vkCreateSemaphore(dev, &si, NULL, &W.got[i]);
    for (uint32_t i = 0; i < W.n; i++) vkCreateSemaphore(dev, &si, NULL, &W.ready[i]);
    W.stale = KEEP;
}

static int make_surface(void) {
    drop_swap();
    if (W.surface) vkDestroySurfaceKHR(instance, W.surface, NULL);
    W.surface = VK_NULL_HANDLE;
    if (!p_SDL_Vulkan_CreateSurface(W.win, instance, NULL, &W.surface)) { fail("no window: the card can't draw to this display"); return 0; }
    VkBool32 can = VK_FALSE;
    vkGetPhysicalDeviceSurfaceSupportKHR(gpu, family, W.surface, &can);
    if (!can) { fail("no window: the card can't show on this display"); return 0; }
    W.stale = REMAKE;
    return 1;
}

/* The picture that window passes draw into, kept at the window's size. */
static void fit_screen(void) {
    int pw = 0, ph = 0, w, h;
    p_SDL_GetWindowSize(W.win, &pw, &ph);
    float density = p_SDL_GetWindowPixelDensity(W.win);
    drawn_size(pw, ph, density > 0 ? density : 1, sharpness, &w, &h, &W.scale);
    if (W.screen && w == W.w && h == W.h) return;
    if (W.screen) bg_free(1, W.screen);
    W.screen = bg_texture(w, h, 3, 2, 1);
    W.w = w; W.h = h;
}

static void shut_window(void) {
    if (!W.win) return;
    drop_swap();
    if (W.surface) vkDestroySurfaceKHR(instance, W.surface, NULL);
    if (W.screen) bg_free(1, W.screen);
    p_SDL_DestroyWindow(W.win);
    p_SDL_QuitSubSystem(SDL_INIT_VIDEO);
    memset(&W, 0, sizeof W);
}

/* SDL falls back by itself to drivers with no screen: the game would run unseen, and evdev reads the machine's keyboards and mice
 * whosever they are. So unless SDL_VIDEO_DRIVER names one, only the others are offered. 0 if this SDL3 has no others. */
static int screens_only(void) {
    const char *asked = p_SDL_GetHint(SDL_HINT_VIDEO_DRIVER);
    if (asked && *asked) return 1;
    char list[256] = "";
    size_t at = 0;
    for (int i = 0, n = p_SDL_GetNumVideoDrivers(); i < n; i++) {
        const char *d = p_SDL_GetVideoDriver(i);
        if (!strcmp(d, "offscreen") || !strcmp(d, "dummy") || !strcmp(d, "evdev")) continue;
        int k = snprintf(list + at, sizeof list - at, "%s%s", at ? "," : "", d);
        if (k < 0 || (size_t)k >= sizeof list - at) break;
        at += (size_t)k;
    }
    if (!at) return 0;
    p_SDL_SetHint(SDL_HINT_VIDEO_DRIVER, list);
    return 1;
}

static int sdl_loaded;
int bg_texture_read(int ix, void *out, int n);
static int open_the_window(int w, int h, const char *title, int flags) {
    if (!sdl_loaded && !load_sdl("libSDL3.so.0")) return 0;
    sdl_loaded = 1;
    if (!can_show) { fail("no window: this card or driver has no swapchain"); return 0; }
    if (W.win) return 1;
    if (!screens_only()) { fail("no window: this SDL3 was built without Wayland and X11; install one that has them"); return 0; }
#define SURFACE_LOAD(f) if (!(f = (PFN_##f)vkGetInstanceProcAddr(instance, #f))) { fail("no window: Vulkan has no surfaces here"); return 0; }
    SURFACE_CALLS(SURFACE_LOAD)
#define SWAP_LOAD(f) f = (PFN_##f)vkGetDeviceProcAddr(dev, #f);
    SWAP_CALLS(SWAP_LOAD)
    if (!(flags & 1)) p_SDL_SetHint(SDL_HINT_WINDOW_ACTIVATE_WHEN_SHOWN, "0");
    if (!p_SDL_Init(SDL_INIT_VIDEO)) { char why[300]; snprintf(why, sizeof why, "no window: %s", p_SDL_GetError()); fail(why); return 0; }
    W.win = p_SDL_CreateWindow(title, w, h, SDL_WINDOW_VULKAN | SDL_WINDOW_RESIZABLE | SDL_WINDOW_HIGH_PIXEL_DENSITY);
    if (!W.win) { char why[300]; snprintf(why, sizeof why, "no window: %s", p_SDL_GetError()); fail(why); p_SDL_QuitSubSystem(SDL_INIT_VIDEO); return 0; }
    W.vsync = !(flags & 2);
    if (flags & 1) p_SDL_RaiseWindow(W.win);
    if (!make_surface()) { shut_window(); return 0; }
    fit_screen();
    return W.screen != 0;
}

static int loading_on;
static double heard_at, worst_gap;
static double seconds(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return (double)t.tv_sec + (double)t.tv_nsec / 1e9; }
static void heard_now(void) {
    double now = seconds();
    if (loading_on && now - heard_at > worst_gap) worst_gap = now - heard_at;
    heard_at = now;
}
/* How long the window can go unheard while loading, in work and not in time, so that the same load gives the same answer on a slow or
 * busy machine: the most instructions the loading thread carried out between two chances to hear it. A thread that waits carries out
 * none, so whatever waits must go on calling `pulse`. 0 where instructions can't be counted. */
static int own_work = -1;
static uint64_t own_last, own_worst;
static uint64_t worked(void) {
    uint64_t n = 0;
    if (own_work < 0 || read(own_work, &n, sizeof n) != sizeof n) return 0;
    return n;
}
static void stretch_ends(void) {
    uint64_t now = worked();
    if (now - own_last > own_worst) own_worst = now - own_last;
    own_last = now;
}
double bg_deaf(void) { return (double)own_worst / 1.0e6; }
/* While loading, the main thread is busy for seconds between the steps that read events: a desktop would take the game for
 * hung, and a close would wait for the end. So everything that does work for a load calls this, and a close ends the program. */
static void pulse(void) {
    if (loading_on) stretch_ends();
    if (!loading_on || !p_SDL_PumpEvents || seconds() - heard_at < 0.05) return;
    heard_now();
    p_SDL_PumpEvents();
    if (p_SDL_HasEvent(SDL_EVENT_QUIT) || p_SDL_HasEvent(SDL_EVENT_WINDOW_CLOSE_REQUESTED)) _exit(0);
}
static void loading_heard(int on) {
    if (on) {
        heard_at = seconds(); worst_gap = 0;
        if (own_work < 0) {
            /* This thread's alone: what the crowd's and the compilers' threads do keeps nobody from being heard. */
            struct perf_event_attr a = { .type = PERF_TYPE_HARDWARE, .size = sizeof a, .config = PERF_COUNT_HW_INSTRUCTIONS, .exclude_kernel = 1, .exclude_hv = 1 };
            own_work = (int)syscall(SYS_perf_event_open, &a, 0, -1, -1, PERF_FLAG_FD_CLOEXEC);
        }
        own_last = worked(); own_worst = 0;
    } else if (loading_on) {
        stretch_ends();
        if (getenv("BG_DEBUG")) { heard_now(); fprintf(stderr, "gfx: while loading, the window was heard every %.0f ms at the worst, after %.0f M instructions at the most\n", worst_gap * 1000, bg_deaf()); }
    }
    loading_on = on;
}

static void look(float *st, unsigned char *keys) {
    if (!W.win) return;
    Hands *h = &W.hands;
    fresh(h);
    SDL_Event e;
    heard_now();
    while (p_SDL_PollEvent(&e)) hear(h, &e);
    if (h->fullscreen != W.told_fullscreen) {
        if ((h->fullscreen - W.told_fullscreen) & 1)
            p_SDL_SetWindowFullscreen(W.win, !(p_SDL_GetWindowFlags(W.win) & SDL_WINDOW_FULLSCREEN));
        W.told_fullscreen = h->fullscreen;
    }
    if (!h->focused) p_SDL_SetWindowRelativeMouseMode(W.win, false);
    fit_screen();
    float mx = 0, my = 0;
    p_SDL_GetMouseState(&mx, &my);
    float s = W.scale;
    st[0] = (float)W.w; st[1] = (float)W.h; st[2] = s; st[3] = (float)h->closed;
    st[4] = mx * s; st[5] = my * s; st[6] = h->dx; st[7] = h->dy; st[8] = h->scroll;
    st[9] = (float)h->buttons; st[10] = (float)h->focused; st[11] = h->shift != 0;
    st[12] = (float)h->held;
    for (int i = 0; i < 256; i++) keys[i] = (unsigned char)(h->down[i] | (h->pressed[i] << 1));
}

/* Ends a frame by showing `screen`: the frame's commands get the copy to a swapchain image at their end. */
static void show(void) {
    if (W.stale == RESURFACE && !make_surface()) W.stale = GIVE_UP;
    if (W.stale == GIVE_UP) { W.hands.closed = 1; submit(0); return; }
    VkSurfaceCapabilitiesKHR caps;
    /* X11 says what size the surface is, and a swapchain of another is to be made again; Wayland leaves it to us. */
    if (W.swap && vkGetPhysicalDeviceSurfaceCapabilitiesKHR(gpu, W.surface, &caps) == VK_SUCCESS) {
        uint32_t wide = caps.currentExtent.width, high = caps.currentExtent.height;
        if (wide == 0xffffffffu) { int pw = 0, ph = 0; p_SDL_GetWindowSizeInPixels(W.win, &pw, &ph); wide = (uint32_t)pw; high = (uint32_t)ph; }
        if (wide != W.size.width || high != W.size.height) W.stale = REMAKE;
    }
    if (!W.swap || W.stale == REMAKE) make_swap();
    if (!W.swap) { submit(0); return; }
    VkSemaphore got = W.got[frame_no % FRAMES];
    uint32_t at = 0;
    VkCommandBuffer c = need_cb();
    VkResult r = vkAcquireNextImageKHR(dev, W.swap, 1000000000ull, got, VK_NULL_HANDLE, &at);
    /* A suboptimal picture is still handed over, and its semaphore raised. */
    if (r != VK_SUCCESS && r != VK_SUBOPTIMAL_KHR) { W.stale = after(r); submit(0); return; }
    Tex *t = get(&texs, W.screen);
    VkImageMemoryBarrier b = { .sType = VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER, .dstAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT,
        .oldLayout = VK_IMAGE_LAYOUT_UNDEFINED, .newLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, .srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED,
        .dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED, .image = W.image[at], .subresourceRange = { VK_IMAGE_ASPECT_COLOR_BIT, 0, 1, 0, 1 } };
    barrier(c);
    vkCmdPipelineBarrier(c, VK_PIPELINE_STAGE_ALL_COMMANDS_BIT, VK_PIPELINE_STAGE_TRANSFER_BIT, 0, 0, NULL, 0, NULL, 1, &b);
    VkImageBlit whole = { .srcSubresource = { VK_IMAGE_ASPECT_COLOR_BIT, 0, 0, 1 }, .srcOffsets = { { 0, 0, 0 }, { W.w, W.h, 1 } },
        .dstSubresource = { VK_IMAGE_ASPECT_COLOR_BIT, 0, 0, 1 }, .dstOffsets = { { 0, 0, 0 }, { (int)W.size.width, (int)W.size.height, 1 } } };
    vkCmdBlitImage(c, t->image, VK_IMAGE_LAYOUT_GENERAL, W.image[at], VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, 1, &whole, VK_FILTER_LINEAR);
    b.srcAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT; b.dstAccessMask = 0;
    b.oldLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL; b.newLayout = VK_IMAGE_LAYOUT_PRESENT_SRC_KHR;
    vkCmdPipelineBarrier(c, VK_PIPELINE_STAGE_TRANSFER_BIT, VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT, 0, 0, NULL, 0, NULL, 1, &b);
    wait_on = got; then_raise = W.ready[at];
    submit(0);
    VkPresentInfoKHR p = { .sType = VK_STRUCTURE_TYPE_PRESENT_INFO_KHR, .waitSemaphoreCount = 1, .pWaitSemaphores = &W.ready[at],
        .swapchainCount = 1, .pSwapchains = &W.swap, .pImageIndices = &at };
    r = vkQueuePresentKHR(queue, &p);
    W.shown += r == VK_SUCCESS || r == VK_SUBOPTIMAL_KHR;
    if (after(r) != KEEP) W.stale = after(r);
}
#else
static void pulse(void) {}
static void loading_heard(int on) { (void)on; }
double bg_deaf(void) { return 0; }
#endif

/* ---- a window that isn't there ---- */
/* For the tests: every call to SDL answered here, with a surface nobody sees, so that the window, its swapchain and all that happens to
 * them run with no window system and nothing on anyone's screen. */
#if HAS_SDL
void bg_present(void);
void bg_hold_mouse(int on);
void bg_sharpness(float most);
void bg_pass_end(void);
int bg_pass_begin(int color, int resolve, int depth, const float *clear, int flags);
static int window_picture(void);
static struct { int w, h, surfaces, fills, held, full, events, at, inits; SDL_Event queue[8]; const char *built[6]; int nbuilt; const char *asked; char offered[256]; } F;
static bool SDLCALL f_init(SDL_InitFlags f) { (void)f; F.inits++; return true; }
static void SDLCALL f_quit(SDL_InitFlags f) { (void)f; }
static const char *SDLCALL f_error(void) { return "none"; }
static bool SDLCALL f_hint(const char *a, const char *b) { if (!strcmp(a, SDL_HINT_VIDEO_DRIVER)) snprintf(F.offered, sizeof F.offered, "%s", b); return true; }
static const char *SDLCALL f_get_hint(const char *a) { return !strcmp(a, SDL_HINT_VIDEO_DRIVER) ? F.asked : NULL; }
static int SDLCALL f_drivers(void) { return F.nbuilt; }
static const char *SDLCALL f_driver(int i) { return F.built[i]; }
static SDL_Window *SDLCALL f_create(const char *t, int w, int h, SDL_WindowFlags f) { (void)t; (void)f; F.w = w; F.h = h; return (SDL_Window *)&F; }
static void SDLCALL f_destroy(SDL_Window *w) { (void)w; }
static bool SDLCALL f_raise(SDL_Window *w) { (void)w; return true; }
static bool SDLCALL f_poll(SDL_Event *e) { if (F.at >= F.events) return false; *e = F.queue[F.at++]; return true; }
static bool SDLCALL f_size(SDL_Window *x, int *w, int *h) { (void)x; *w = F.w; *h = F.h; return true; }
static bool SDLCALL f_pixels(SDL_Window *x, int *w, int *h) { (void)x; *w = F.w * 2; *h = F.h * 2; return true; }
static float SDLCALL f_density(SDL_Window *x) { (void)x; return 2; }
static bool SDLCALL f_relative(SDL_Window *x, bool on) { (void)x; F.held = on; return true; }
static SDL_WindowFlags SDLCALL f_flags(SDL_Window *x) { (void)x; return F.full ? SDL_WINDOW_FULLSCREEN : 0; }
static bool SDLCALL f_full(SDL_Window *x, bool on) { (void)x; F.full = on; F.fills++; return true; }
static bool SDLCALL f_resize(SDL_Window *x, int w, int h) { (void)x; F.w = w; F.h = h; return true; }
static SDL_MouseButtonFlags SDLCALL f_mouse(float *x, float *y) { *x = 10; *y = 20; return 0; }
static bool SDLCALL f_surface(SDL_Window *x, VkInstance i, const struct VkAllocationCallbacks *a, VkSurfaceKHR *out) {
    (void)x;
    PFN_vkCreateHeadlessSurfaceEXT make = (PFN_vkCreateHeadlessSurfaceEXT)vkGetInstanceProcAddr(i, "vkCreateHeadlessSurfaceEXT");
    VkHeadlessSurfaceCreateInfoEXT info = { .sType = VK_STRUCTURE_TYPE_HEADLESS_SURFACE_CREATE_INFO_EXT };
    if (!make || make(i, &info, a, out) != VK_SUCCESS) return false;
    F.surfaces++;
    return true;
}

static void say_event(Uint32 type, int scancode) {
    SDL_Event e = { 0 };
    e.type = type; e.key.scancode = (SDL_Scancode)scancode;
    F.queue[F.events++] = e;
}

/* `n` window passes cleared to green, each shown. */
static void paint(int n, float *st, unsigned char *keys) {
    const float green[5] = { 0, 1, 0, 1, 1 };
    for (int i = 0; i < n; i++) {
        look(st, keys);
        F.events = F.at = 0;
        if (!bg_pass_begin(0, 0, 0, green, 8 | 1)) return;
        bg_pass_end();
        bg_present();
    }
}

static void stand_in(void) {
    p_SDL_Init = f_init; p_SDL_QuitSubSystem = f_quit; p_SDL_GetError = f_error; p_SDL_SetHint = f_hint; p_SDL_CreateWindow = f_create;
    p_SDL_DestroyWindow = f_destroy; p_SDL_RaiseWindow = f_raise; p_SDL_PollEvent = f_poll; p_SDL_GetWindowSize = f_size;
    p_SDL_GetWindowSizeInPixels = f_pixels; p_SDL_GetWindowPixelDensity = f_density; p_SDL_SetWindowRelativeMouseMode = f_relative;
    p_SDL_GetWindowFlags = f_flags; p_SDL_SetWindowFullscreen = f_full; p_SDL_SetWindowSize = f_resize; p_SDL_GetMouseState = f_mouse;
    p_SDL_Vulkan_CreateSurface = f_surface; p_SDL_GetHint = f_get_hint; p_SDL_GetNumVideoDrivers = f_drivers; p_SDL_GetVideoDriver = f_driver;
    memset(&F, 0, sizeof F);
    F.built[0] = "wayland"; F.nbuilt = 1;
}

/* Which drivers SDL would be offered: `in` is whether one is asked for by name, then those it was built with (0 wayland, 1 x11,
 * 2 kmsdrm, 3 offscreen, 4 dummy, 5 evdev). `out`: whether it may start, whether SDL was started, and a bit for each offered. */
static int drivers(const int *in, int n, int *out, int m) {
    static const char *const names[6] = { "wayland", "x11", "kmsdrm", "offscreen", "dummy", "evdev" };
    if (m < 3 || n < 1 || n > 7) return 0;
#define KEEP_SDL(f) __typeof__(f) *real_##f = p_##f;
    SDL_CALLS(KEEP_SDL)
    stand_in();
    F.nbuilt = n - 1;
    for (int i = 1; i < n; i++) F.built[i - 1] = names[in[i] >= 0 && in[i] < 6 ? in[i] : 4];
    F.asked = in[0] ? "offscreen" : NULL;
    out[0] = screens_only();
    out[1] = F.inits;
    out[2] = 0;
    for (int d = 0; d < 6; d++) if (strstr(F.offered, names[d])) out[2] |= 1 << d;
    /* With none to offer, opening a window stops before SDL is started. */
    if (!out[0] && W.win == NULL && can_show) { int was = sdl_loaded; sdl_loaded = 1; open_the_window(100, 100, "none", 1); sdl_loaded = was; out[1] = F.inits; }
#define GIVE_BACK(f) p_##f = real_##f;
    SDL_CALLS(GIVE_BACK)
    return 1;
}

/* 0 if this machine has no surface of that kind, or a real window is open. */
static int pretend(int *out, int m) {
    static float st[16];
    static unsigned char keys[256];
    /* Not every card can show on such a surface; the software one can, so ask for it if no card has been taken yet. */
    int chose = state == 0 && !getenv("BG_SOFTWARE") && !getenv("BG_NONE");
    if (chose) setenv("BG_SOFTWARE", "1", 1);
    int up = W.win == NULL && bg_init();
    if (chose) unsetenv("BG_SOFTWARE");
    if (!up || !can_show || m < 24 || !vkGetInstanceProcAddr(instance, "vkCreateHeadlessSurfaceEXT")) return 0;
    SDL_CALLS(KEEP_SDL)
    int was_loaded = sdl_loaded;
    float was_sharp = sharpness;
    stand_in();
    sdl_loaded = 1;
    sharpness = 8;
    memset(out, 0, (size_t)m * sizeof *out);
    out[0] = open_the_window(400, 300, "pretend", 1);
    if (out[0]) {
#define SIZES(at) out[at] = W.w; out[at + 1] = W.h; out[at + 2] = (int)W.size.width; out[at + 3] = (int)W.size.height;
        say_event(SDL_EVENT_WINDOW_FOCUS_GAINED, 0);
        paint(5, st, keys);
        SIZES(1)
        out[5] = W.shown;
        unsigned char *px = malloc((size_t)W.w * W.h * 4);
        if (px && bg_texture_read(W.screen, px, W.w * W.h * 4)) out[6] = px[1] * 1000 + px[0] + px[2];
        free(px);
        p_SDL_SetWindowSize(W.win, 350, 200);
        paint(3, st, keys);
        SIZES(7)
        out[11] = (int)st[4];
        bg_sharpness(1);
        paint(3, st, keys);
        out[12] = W.w; out[13] = (int)(W.scale * 100);
        W.stale = RESURFACE;
        int before = W.shown;
        paint(3, st, keys);
        out[14] = F.surfaces; out[15] = W.shown - before;
        W.stale = REMAKE;
        before = W.shown;
        paint(3, st, keys);
        out[16] = W.shown - before;
        bg_hold_mouse(1);
        out[17] = F.held;
        say_event(SDL_EVENT_KEY_DOWN, SDL_SCANCODE_F11);
        paint(1, st, keys);
        out[18] = F.full;
        say_event(SDL_EVENT_WINDOW_FOCUS_LOST, 0);
        paint(1, st, keys);
        out[19] = F.held; out[20] = (int)st[12];
        W.stale = GIVE_UP;
        paint(2, st, keys);
        out[21] = (int)st[3];
        shut_window();
        out[22] = W.win == NULL;
        out[23] = F.fills;
    }
    SDL_CALLS(GIVE_BACK)
    sdl_loaded = was_loaded;
    sharpness = was_sharp;
    return out[0];
}
#endif

/* For the tests, which can't open a window or type at one: the parts of the above that need neither. 0 where there is no SDL to
 * speak of at build time.
 *   0: `in` is (what, a, b) for each event: 1 key down (SDL's number, repeated), 2 key up, 3 button down, 4 up, 5 mouse moved,
 *      6 wheel, 7 focus lost, 8 gained, 9 close, 10 the next poll. `out`: closed, buttons, dx, dy, wheel, focused, fullscreen
 *      asked, shift, then 256 keys.
 *   1: `in` is a window's points, the screen's density and the sharpness, both in hundredths. `out`: the picture's size, its scale.
 *   2: what a swapchain's answer `in[0]` calls for.
 *   3: opening with no SDL3 to be had says so.
 *   5: which of SDL's drivers may be tried (`drivers`).
 *   4: the window that isn't there, opened, painted, resized, its surface lost, closed: `out` says what was seen. */
int bg_window_probe(int what, const int *in, int n, int *out, int m) {
    if (!HAS_SDL) return 0;
    if (what == 1 && n == 4 && m >= 3) {
        float s;
        drawn_size(in[0], in[1], in[2] / 100.0f, in[3] / 100.0f, &out[0], &out[1], &s);
        out[2] = (int)(s * 100 + 0.5f);
        return 1;
    }
    if (what == 2 && n == 1 && m >= 1) { out[0] = after((VkResult)in[0]); return 1; }
    if (what == 3) { load_sdl("libSDL3-that-is-not-there.so"); return 1; }
#if HAS_SDL
    if (what == 4) return pretend(out, m);
    if (what == 5) return drivers(in, n, out, m);
    if (what == 0 && m >= 8 + 256) {
        Hands h = { 0 };
        for (int i = 0; i + 2 < n; i += 3) {
            int w = in[i], a = in[i + 1], b = in[i + 2];
            SDL_Event e = { 0 };
            if (w == 10) { fresh(&h); continue; }
            if (w == 1 || w == 2) { e.type = w == 1 ? SDL_EVENT_KEY_DOWN : SDL_EVENT_KEY_UP; e.key.scancode = (SDL_Scancode)a; e.key.repeat = b != 0; }
            else if (w == 3 || w == 4) { e.type = w == 3 ? SDL_EVENT_MOUSE_BUTTON_DOWN : SDL_EVENT_MOUSE_BUTTON_UP; e.button.button = (Uint8)a; }
            else if (w == 5) { e.type = SDL_EVENT_MOUSE_MOTION; e.motion.xrel = (float)a; e.motion.yrel = (float)b; }
            else if (w == 6) { e.type = SDL_EVENT_MOUSE_WHEEL; e.wheel.y = (float)a; }
            else e.type = w == 7 ? SDL_EVENT_WINDOW_FOCUS_LOST : w == 8 ? SDL_EVENT_WINDOW_FOCUS_GAINED : SDL_EVENT_WINDOW_CLOSE_REQUESTED;
            hear(&h, &e);
        }
        const int head[8] = { h.closed, h.buttons, (int)h.dx, (int)h.dy, (int)h.scroll, h.focused, h.fullscreen, h.shift != 0 };
        memcpy(out, head, sizeof head);
        for (int i = 0; i < 256; i++) out[8 + i] = h.down[i] | (h.pressed[i] << 1);
        return 1;
    }
#endif
    return 0;
}
