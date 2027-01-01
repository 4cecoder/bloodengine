// Blood Engine's graphics shim: a window, and a small flat Metal interface for Blood to call.
// Original code (no third-party source). Handles are small ints; 0 is "none" and failures return 0 or -1.
#import <Cocoa/Cocoa.h>
#import <Metal/Metal.h>
#import <MetalFX/MetalFX.h>
#import <QuartzCore/CAMetalLayer.h>
#import <ImageIO/ImageIO.h>
#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>
#include <string.h>
#include <libproc.h>

#define FRAMES 3

static id<MTLDevice> dev;
static id<MTLCommandQueue> queue;
static dispatch_semaphore_t inflight;
static int frame_no;
static char err[4096];
static double gpu_ms_last, wait_ms_total;

static double now_ms(void) { return CACurrentMediaTime() * 1000.0; }

static void fail(NSString *s) { strlcpy(err, s.UTF8String, sizeof err); if (getenv("BG_DEBUG")) fprintf(stderr, "gfx: %s\n", err); }

// Resources live in tables; the id is the index.
@interface BgBuf : NSObject
@property NSArray<id<MTLBuffer>> *slots;
@property int dynamic; @property long *wrote; @property long blocks;
@property long born;
@property int narrow;
@end
@implementation BgBuf
- (void)dealloc { free(_wrote); }
@end
@interface BgTex : NSObject
@property id<MTLTexture> tex;
@property int fmt, w, h;
@end
@implementation BgTex @end
@interface BgPipe : NSObject
@property id<MTLRenderPipelineState> state;
@property id<MTLDepthStencilState> depth;
@property int cull;
@end
@implementation BgPipe @end

static NSMutableArray *bufs, *texs, *pipes;
static NSMutableDictionary<NSString *, id<MTLLibrary>> *libs;

static int add(NSMutableArray *t, id o) { [t addObject:o]; return (int)t.count - 1; }

int bg_error(char *out, size_t n) { size_t k = strlcpy(out, err, n); return (int)(k < n ? k : n ? n - 1 : 0); }

int bg_init(void) {
    if (dev) return 1;
    dev = MTLCreateSystemDefaultDevice();
    if (!dev) { fail(@"no Metal device"); return 0; }
    queue = [dev newCommandQueue];
    inflight = dispatch_semaphore_create(FRAMES);
    bufs = [NSMutableArray arrayWithObject:[NSNull null]];
    texs = [NSMutableArray arrayWithObject:[NSNull null]];
    pipes = [NSMutableArray arrayWithObject:[NSNull null]];
    libs = [NSMutableDictionary new];
    return 1;
}

// ---- window ----
@interface BgView : NSView @end
@implementation BgView
- (CALayer *)makeBackingLayer { return [CAMetalLayer layer]; }
- (BOOL)wantsUpdateLayer { return YES; }
- (BOOL)acceptsFirstResponder { return YES; }
@end
@interface BgDelegate : NSObject <NSWindowDelegate> @end

static NSWindow *win;
static BgView *view;
static CAMetalLayer *layer;
static BgDelegate *delegate;
static int closed, buttons, held;
static int want_focus;   // polls left in which to ask for the keyboard again
static float sharpness = 8;
static float mouse_dx, mouse_dy, scroll_acc;
static unsigned char down[256], pressed[256];
@implementation BgDelegate
- (BOOL)windowShouldClose:(id)s { closed = 1; return NO; }
@end

static void hold(int on) {
    if (on == held) return;
    held = on;
    CGAssociateMouseAndMouseCursorPosition(!on);
    if (on) [NSCursor hide]; else [NSCursor unhide];
}
// Hides the pointer and keeps it still, so that looking round never runs out of desk.
void bg_hold_mouse(int on) { hold(on && win && win.isKeyWindow); }
// The most pixels a point gets, on screens that have several.
void bg_sharpness(float most) { if (most > 0) sharpness = most; }

// flags: 1 take focus, 2 no vsync
int bg_window(int w, int h, const unsigned char *title, int flags) {
    if (!bg_init()) return 0;
    if (win) return 1;
    [NSApplication sharedApplication];
    [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
    [NSApp finishLaunching];
    win = [[NSWindow alloc] initWithContentRect:NSMakeRect(200, 200, w, h)
                                      styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskResizable | NSWindowStyleMaskMiniaturizable
                                        backing:NSBackingStoreBuffered defer:NO];
    win.title = [NSString stringWithUTF8String:(const char *)title];
    win.releasedWhenClosed = NO;
    view = [[BgView alloc] initWithFrame:NSMakeRect(0, 0, w, h)];
    view.wantsLayer = YES;
    layer = (CAMetalLayer *)view.layer;
    layer.device = dev;
    layer.pixelFormat = MTLPixelFormatBGRA8Unorm_sRGB;
    layer.framebufferOnly = YES;
    layer.displaySyncEnabled = !(flags & 2);
    delegate = [BgDelegate new];
    win.delegate = delegate;
    win.contentView = view;
    [win makeFirstResponder:view];
    if (flags & 1) { want_focus = 90; [NSApp activateIgnoringOtherApps:YES]; [win makeKeyAndOrderFront:nil]; }
    else [win orderFrontRegardless];
    return 1;
}

// st: width, height, scale, closed, mouse x, y, dx, dy, scroll, buttons, focused, shift
void bg_poll(float *st, unsigned char *keys) {
    if (!win) return;
    memset(pressed, 0, sizeof pressed);
    mouse_dx = mouse_dy = scroll_acc = 0;
    @autoreleasepool {
        NSEvent *e;
        while ((e = [NSApp nextEventMatchingMask:NSEventMaskAny untilDate:nil inMode:NSDefaultRunLoopMode dequeue:YES])) {
            switch (e.type) {
            case NSEventTypeKeyDown: if (!e.isARepeat && e.keyCode < 256) { down[e.keyCode] = 1; pressed[e.keyCode] = 1; } continue;
            case NSEventTypeKeyUp: if (e.keyCode < 256) down[e.keyCode] = 0; continue;
            case NSEventTypeLeftMouseDown: if (e.window == win) buttons |= 1; break;
            case NSEventTypeLeftMouseUp: buttons &= ~1; break;
            case NSEventTypeRightMouseDown: if (e.window == win) buttons |= 2; break;
            case NSEventTypeRightMouseUp: buttons &= ~2; break;
            case NSEventTypeLeftMouseDragged: case NSEventTypeRightMouseDragged: case NSEventTypeMouseMoved:
                mouse_dx += e.deltaX; mouse_dy += e.deltaY; break;
            case NSEventTypeScrollWheel:
                if (e.window == win) scroll_acc += e.hasPreciseScrollingDeltas ? e.scrollingDeltaY * 0.1 : e.scrollingDeltaY;
                break;
            default: break;
            }
            [NSApp sendEvent:e];
        }
    }
    // Asked while the world was still loading, the system may have said no: ask again for the first second or two, then leave it be.
    if (want_focus > 0) {
        want_focus--;
        if (win.isKeyWindow && NSApp.isActive) want_focus = 0;
        else if (want_focus % 15 == 0) { [NSApp activateIgnoringOtherApps:YES]; [win makeKeyAndOrderFront:nil]; }
    }
    // Whoever turns to another window has let go of the keys, whether or not we're told.
    if (!win.isKeyWindow) { hold(0); memset(down, 0, sizeof down); buttons = 0; }
    else down[59] = (NSEvent.modifierFlags & NSEventModifierFlagControl) != 0;
    float s = MIN((float)win.backingScaleFactor, sharpness);
    NSSize b = view.bounds.size;
    layer.contentsScale = s;
    layer.drawableSize = CGSizeMake(b.width * s, b.height * s);
    NSPoint p = win.mouseLocationOutsideOfEventStream;
    st[0] = b.width * s; st[1] = b.height * s; st[2] = s; st[3] = closed;
    st[4] = p.x * s; st[5] = (b.height - p.y) * s; st[6] = mouse_dx; st[7] = mouse_dy; st[8] = scroll_acc;
    st[9] = buttons; st[10] = win.isKeyWindow; st[11] = (NSEvent.modifierFlags & NSEventModifierFlagShift) != 0;
    st[12] = held;
    for (int i = 0; i < 256; i++) keys[i] = down[i] | (pressed[i] << 1);
}

void bg_close(void) { hold(0); if (win) { [win orderOut:nil]; win = nil; } }

// ---- resources ----
// What has been asked of the card since the start (`bg_stats`).
static double tally_draws, tally_triangles, tally_sent, tally_held;
// With BG_TALLY set, how many draws and triangles each pass had a frame is printed at the end: which pass the triangles go to.
static struct { char name[32]; double draws, triangles; } by_pass[64];
static int passes, tallying = -1;
static void print_passes(void) {
    double n = frame_no ? (double)frame_no : 1;
    for (int i = 0; i < passes; i++) fprintf(stderr, "PASS %-24s draws=%.0f triangles=%.0f\n", by_pass[i].name, by_pass[i].draws / n, by_pass[i].triangles / n);
}
static void tally_pass(const char *name, double triangles) {
    if (tallying < 0) { tallying = getenv("BG_TALLY") != NULL; if (tallying) atexit(print_passes); }
    if (!tallying) return;
    int i = 0;
    while (i < passes && strcmp(by_pass[i].name, name)) i++;
    if (i == 64) return;
    if (i == passes) { strlcpy(by_pass[i].name, name, sizeof by_pass[i].name); passes++; }
    by_pass[i].draws++; by_pass[i].triangles += triangles;
}
// `dynamic`: 1 has a copy for each frame that may be under way; 2 one more, so that the last picture's can still be read while the next is written.
int bg_buffer(int size, int dynamic) {
    int copies = dynamic == 2 ? FRAMES + 1 : dynamic ? FRAMES : 1;
    if (!bg_init() || size <= 0) { fail(@"bad buffer size"); return 0; }
    NSMutableArray *a = [NSMutableArray new];
    for (int i = 0; i < copies; i++) {
        id<MTLBuffer> b = [dev newBufferWithLength:size options:MTLResourceStorageModeShared];
        if (!b) { fail(@"out of memory for buffer"); return 0; }
        [a addObject:b];
    }
    tally_held += (double)size * copies;
    BgBuf *o = [BgBuf new]; o.slots = a; o.dynamic = dynamic; o.born = (long)frame_no;
    // Which frame each stretch that starts at a multiple of 256 bytes was last written in, for each copy: see bg_set_vertices_before.
    if (dynamic == 2) { o.blocks = size / 256 + 1; o.wrote = calloc((size_t)o.blocks * copies, sizeof(long)); }
    return add(bufs, o);
}

static id<MTLBuffer> slot(int ix) { BgBuf *b = bufs[ix]; return b.slots[frame_no % b.slots.count]; }
static BgBuf *getbuf(int ix) { return ix > 0 && ix < (int)bufs.count && [bufs[ix] isKindOfClass:BgBuf.class] ? bufs[ix] : nil; }
static MTLIndexType index_type(int ix) { return getbuf(ix).narrow ? MTLIndexTypeUInt16 : MTLIndexTypeUInt32; }
static BgTex *gettex(int ix) { return ix > 0 && ix < (int)texs.count && [texs[ix] isKindOfClass:BgTex.class] ? texs[ix] : nil; }
static BgPipe *getpipe(int ix) { return ix > 0 && ix < (int)pipes.count && [pipes[ix] isKindOfClass:BgPipe.class] ? pipes[ix] : nil; }

int bg_buffer_write(int ix, int offset, const void *data, int n) {
    BgBuf *b = getbuf(ix);
    if (!b) { fail(@"write to a missing buffer"); return 0; }
    if (offset < 0 || n < 0 || (size_t)offset + n > b.slots[0].length) { fail(@"write past the end of a buffer"); return 0; }
    tally_sent += n;
    // What's written in the frame a buffer is made in is there in all frames after it.
    if (b.dynamic && b.born == (long)frame_no) { for (id<MTLBuffer> one in b.slots) memcpy((char *)one.contents + offset, data, n); return 1; }
    if (b.wrote && offset % 256 == 0) b.wrote[(frame_no % b.slots.count) * b.blocks + offset / 256] = (long)frame_no + 1;
    memcpy((char *)slot(ix).contents + offset, data, n);
    return 1;
}

// A buffer of indices of 16 bits each, for triangles among no more than 65,535 vertices.
int bg_indices16(const unsigned *data, int n) {
    if (n <= 0) { fail(@"bad buffer size"); return 0; }
    uint16_t *narrow = malloc((size_t)n * 2);
    if (!narrow) { fail(@"out of memory for buffer"); return 0; }
    for (int i = 0; i < n; i++) {
        if (data[i] > 65534) { free(narrow); fail(@"an index too large for 16 bits"); return 0; }
        narrow[i] = (uint16_t)data[i];
    }
    int ix = bg_buffer(n * 2, 0);
    if (ix) { bg_buffer_write(ix, 0, narrow, n * 2); getbuf(ix).narrow = 1; }
    free(narrow);
    return ix;
}

// formats: 1 rgba8, 2 rgba8 sRGB, 3 bgra8 sRGB, 4 rgba16f, 5 depth32f, 6 r32f
static MTLPixelFormat pf(int f) {
    switch (f) {
    case 1: return MTLPixelFormatRGBA8Unorm; case 2: return MTLPixelFormatRGBA8Unorm_sRGB;
    case 3: return MTLPixelFormatBGRA8Unorm_sRGB; case 4: return MTLPixelFormatRGBA16Float;
    case 5: return MTLPixelFormatDepth32Float; case 6: return MTLPixelFormatR32Float;
    case 7: return MTLPixelFormatRG16Float;
    }
    return MTLPixelFormatInvalid;
}
static int bpp(int f) { return f == 4 ? 8 : 4; }

// usage: 1 sampled, 2 render target, 4 readable, 16 written by a kernel
int bg_texture(int w, int h, int fmt, int usage, int samples) {
    if (!bg_init()) return 0;
    if (w <= 0 || h <= 0 || w > 16384 || h > 16384 || pf(fmt) == MTLPixelFormatInvalid) { fail(@"bad texture size or format"); return 0; }
    // Colours that we write get smaller copies of themselves, for drawing them from afar.
    BOOL mips = (usage == 1 || (usage & 8)) && samples <= 1 && fmt <= 4;
    MTLTextureDescriptor *d = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:pf(fmt) width:w height:h mipmapped:mips];
    d.usage = ((usage & 1) ? MTLTextureUsageShaderRead : 0) | ((usage & 2) ? MTLTextureUsageRenderTarget : 0) | ((usage & 16) ? MTLTextureUsageShaderWrite : 0);
    if (samples > 1) { d.textureType = MTLTextureType2DMultisample; d.sampleCount = samples; }
    d.storageMode = (usage & 2) ? MTLStorageModePrivate : MTLStorageModeShared;
    id<MTLTexture> t = [dev newTextureWithDescriptor:d];
    if (!t) { fail(@"could not make texture"); return 0; }
    BgTex *o = [BgTex new]; o.tex = t; o.fmt = fmt; o.w = w; o.h = h;
    return add(texs, o);
}

int bg_texture_write(int ix, const void *data, int n) {
    BgTex *t = gettex(ix);
    if (!t) { fail(@"write to a missing texture"); return 0; }
    if (t.tex.storageMode == MTLStorageModePrivate) { fail(@"render targets can't be written"); return 0; }
    if (n != t.w * t.h * bpp(t.fmt)) { fail(@"texture data is the wrong size"); return 0; }
    [t.tex replaceRegion:MTLRegionMake2D(0, 0, t.w, t.h) mipmapLevel:0 withBytes:data bytesPerRow:t.w * bpp(t.fmt)];
    if (t.tex.mipmapLevelCount > 1) {
        id<MTLCommandBuffer> c = [queue commandBuffer];
        id<MTLBlitCommandEncoder> bl = [c blitCommandEncoder];
        [bl generateMipmapsForTexture:t.tex];
        [bl endEncoding];
        [c commit]; [c waitUntilCompleted];
    }
    return 1;
}

static id<MTLCommandBuffer> cb;
static id<MTLRenderCommandEncoder> enc;
static id<CAMetalDrawable> drawable;

// ---- per-pass timing (`bg_timing`): each pass gets a command buffer of its own, committed and waited for, so its time is its own.
// Slower than a normal frame in all, so only for measuring. Times are summed by label over a frame, then over frames.
#define MAXLAB 40
#define MAXFRAMES 1024
static int timing, nlab, nframes;
static char label[32];
static char lab_name[MAXLAB][32];
static double lab_cur[MAXLAB], lab_sum[MAXLAB], frame_total[MAXFRAMES], lab_frame[MAXLAB][MAXFRAMES];
static void time_add(const char *name, double ms) {
    int i = 0;
    while (i < nlab && strcmp(lab_name[i], name)) i++;
    if (i == nlab) { if (nlab == MAXLAB) return; strlcpy(lab_name[nlab++], name, 32); }
    lab_cur[i] += ms;
}
// A card that refuses a frame shows black and goes on. Say so, a few times.
static _Atomic int faults = 0;
static void faulted(id<MTLCommandBuffer> c) {
    if (c.status != MTLCommandBufferStatusError || ++faults > 5) return;
    fprintf(stderr, "graphics: the card gave up on a frame: %s\n", c.error.localizedDescription.UTF8String);
    // With BG_DEBUG=1, which passes it was at.
    for (id<MTLCommandBufferEncoderInfo> e in c.error.userInfo[MTLCommandBufferEncoderInfoErrorKey])
        if (e.errorState != MTLCommandEncoderErrorStateCompleted) fprintf(stderr, "graphics:   pass %s: state %ld\n", e.label.UTF8String, (long)e.errorState);
}
// Commits what has been encoded and waits, adding its time under `name`.
static void time_commit(const char *name) {
    dispatch_semaphore_t s = inflight;
    __block double ms = 0;
    [cb addCompletedHandler:^(id<MTLCommandBuffer> c) { faulted(c); ms = (c.GPUEndTime - c.GPUStartTime) * 1000.0; dispatch_semaphore_signal(s); }];
    [cb commit]; [cb waitUntilCompleted]; cb = nil;
    time_add(name, ms);
}
void bg_timing(int on) { timing = on; nlab = 0; nframes = 0; memset(lab_cur, 0, sizeof lab_cur); memset(lab_sum, 0, sizeof lab_sum); memset(lab_frame, 0, sizeof lab_frame); }
void bg_label(const unsigned char *name) { strlcpy(label, (const char *)name, sizeof label); }
static int cmp_d(const void *a, const void *b) { double x = *(const double *)a, y = *(const double *)b; return x < y ? -1 : x > y; }
// Text: one line a label with its mean milliseconds a frame and its quickest tenth, then the same for the frame's total.
int bg_report(char *out, int n) {
    char *p = out; int left = n;
    double all = 0;
    out[0] = 0;
    for (int i = 0; i < nlab && nframes; i++) {
        double t[MAXFRAMES]; memcpy(t, lab_frame[i], nframes * sizeof(double)); qsort(t, nframes, sizeof(double), cmp_d);
        int w = snprintf(p, left, "%s mean %.2f quickest-tenth %.2f\n", lab_name[i], lab_sum[i] / nframes, t[nframes / 10]);
        if (w < 0 || w >= left) break; p += w; left -= w; all += lab_sum[i] / nframes;
    }
    if (nframes) {
        double t[MAXFRAMES]; memcpy(t, frame_total, nframes * sizeof(double)); qsort(t, nframes, sizeof(double), cmp_d);
        snprintf(p, left, "total mean %.2f quickest-tenth %.2f middle %.2f\n", all, t[nframes / 10], t[nframes / 2]);
    }
    return (int)strlen(out);
}

static void commit_wait(void) {
    if (cb) { [cb commit]; [cb waitUntilCompleted]; cb = nil; }
}

// Waits for the GPU, then copies a texture's pixels out.
int bg_texture_read(int ix, void *out, int n) {
    BgTex *t = gettex(ix);
    if (!t || t.tex.sampleCount > 1) { fail(@"read of a missing or multisampled texture"); return 0; }
    if (n != t.w * t.h * bpp(t.fmt)) { fail(@"read buffer is the wrong size"); return 0; }
    if (enc) { fail(@"read inside a pass"); return 0; }
    commit_wait();
    // A picture of a frame the card gave up on is no picture.
    if (faults) { fail(@"the card gave up on a frame"); return 0; }
    if (t.tex.storageMode == MTLStorageModeShared) {
        [t.tex getBytes:out bytesPerRow:t.w * bpp(t.fmt) fromRegion:MTLRegionMake2D(0, 0, t.w, t.h) mipmapLevel:0];
        return 1;
    }
    id<MTLBuffer> tmp = [dev newBufferWithLength:n options:MTLResourceStorageModeShared];
    id<MTLCommandBuffer> c = [queue commandBuffer];
    id<MTLBlitCommandEncoder> bl = [c blitCommandEncoder];
    [bl copyFromTexture:t.tex sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0, 0, 0) sourceSize:MTLSizeMake(t.w, t.h, 1)
               toBuffer:tmp destinationOffset:0 destinationBytesPerRow:t.w * bpp(t.fmt) destinationBytesPerImage:n];
    [bl endEncoding];
    [c commit]; [c waitUntilCompleted];
    memcpy(out, tmp.contents, n);
    return 1;
}

// Fills a texture's smaller sizes from its biggest. Between passes only.
static void need_cb(void);

// Small pictures handed over later: the copy is part of the frame being drawn, and nobody waits for it.
#define FETCHES 4
static id<MTLBuffer> fetch_buf[FETCHES];
static int fetch_size[FETCHES], fetch_ticket[FETCHES], fetch_last;
static _Atomic int fetch_done[FETCHES];   // the ticket whose copy is whole
int bg_fetch(int ix) {
    BgTex *t = gettex(ix);
    if (!t || t.tex.sampleCount > 1 || enc) return 0;
    int ticket = fetch_last + 1, k = ticket % FETCHES, n = t.w * t.h * bpp(t.fmt);
    if (fetch_ticket[k] && fetch_done[k] != fetch_ticket[k] && fetch_done[k] != -fetch_ticket[k]) return 0;  // the card is still at that one
    need_cb();
    if (!cb) return 0;
    if (fetch_size[k] < n) { fetch_buf[k] = [dev newBufferWithLength:n options:MTLResourceStorageModeShared]; fetch_size[k] = n; }
    id<MTLBlitCommandEncoder> bl = [cb blitCommandEncoder];
    [bl copyFromTexture:t.tex sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0, 0, 0) sourceSize:MTLSizeMake(t.w, t.h, 1)
               toBuffer:fetch_buf[k] destinationOffset:0 destinationBytesPerRow:t.w * bpp(t.fmt) destinationBytesPerImage:n];
    [bl endEncoding];
    fetch_last = ticket; fetch_ticket[k] = ticket;
    [cb addCompletedHandler:^(id<MTLCommandBuffer> c) { fetch_done[k] = c.status == MTLCommandBufferStatusError ? -ticket : ticket; }];
    return ticket;
}
int bg_fetched(int ticket, void *out, int n) {
    int k = ticket % FETCHES;
    if (ticket <= 0 || fetch_ticket[k] != ticket || fetch_done[k] != ticket || n > fetch_size[k]) return 0;
    memcpy(out, fetch_buf[k].contents, n);
    return 1;
}
int bg_mipmaps(int ix) {
    BgTex *t = gettex(ix);
    if (!t || t.tex.mipmapLevelCount < 2) { fail(@"no smaller sizes to make"); return 0; }
    if (enc) { fail(@"mipmaps inside a pass"); return 0; }
    need_cb();
    id<MTLBlitCommandEncoder> bl = [cb blitCommandEncoder];
    [bl generateMipmapsForTexture:t.tex];
    [bl endEncoding];
    if (timing) time_commit("mips");
    return 1;
}

void bg_free(int kind, int ix) {
    NSMutableArray *t = kind == 0 ? bufs : kind == 1 ? texs : pipes;
    if (kind == 0 && getbuf(ix)) { BgBuf *b = getbuf(ix); tally_held -= (double)b.slots[0].length * b.slots.count; }
    if (ix > 0 && ix < (int)t.count) t[ix] = [NSNull null];
}

// desc: color fmt, depth fmt, samples, depth test (0 off, 1 less, 2 less-equal), depth write, cull (0 none, 1 back,
// 2 front), blend, vertex buffer count (up to 4), attribute count, a stride per buffer, then per attribute:
// format (1..4 floats, 5 unorm8x4), offset, buffer.
int bg_pipeline(const unsigned char *src, const unsigned char *vs, const unsigned char *fs, const int *d, int nd) {
    if (!bg_init()) return 0;
    if (nd < 9 || d[7] < 0 || d[7] > 4 || d[8] < 0 || nd != 9 + d[7] + 3 * d[8]) { fail(@"bad pipeline description"); return 0; }
    NSString *source = [NSString stringWithUTF8String:(const char *)src];
    id<MTLLibrary> lib = libs[source];
    if (!lib) {
        NSError *e = nil;
        lib = [dev newLibraryWithSource:source options:nil error:&e];
        if (!lib) {
            // The compiler lists its warnings with its errors; what stopped it comes first here, in case the rest is cut off.
            NSString *said = e.localizedDescription; NSRange at = [said rangeOfString:@" error: "];
            if (at.location != NSNotFound) said = [said substringFromIndex:[said lineRangeForRange:at].location];
            fail([NSString stringWithFormat:@"shader: %@", said]); return 0;
        }
        libs[source] = lib;
    }
    id<MTLFunction> v = [lib newFunctionWithName:[NSString stringWithUTF8String:(const char *)vs]];
    id<MTLFunction> f = fs[0] ? [lib newFunctionWithName:[NSString stringWithUTF8String:(const char *)fs]] : nil;
    if (!v || (fs[0] && !f)) { fail(@"shader function not found"); return 0; }
    MTLRenderPipelineDescriptor *p = [MTLRenderPipelineDescriptor new];
    p.vertexFunction = v; p.fragmentFunction = f;
    if (d[0]) {
        p.colorAttachments[0].pixelFormat = pf(d[0]);
        if (d[6] == 2) {
            // Dual-source: the fragment sends what to add and, per colour, how much of what's behind stays (tinted glass).
            p.colorAttachments[0].blendingEnabled = YES;
            p.colorAttachments[0].sourceRGBBlendFactor = MTLBlendFactorOne;
            p.colorAttachments[0].destinationRGBBlendFactor = MTLBlendFactorSource1Color;
        } else if (d[6]) {
            p.colorAttachments[0].blendingEnabled = YES;
            p.colorAttachments[0].sourceRGBBlendFactor = MTLBlendFactorSourceAlpha;
            p.colorAttachments[0].destinationRGBBlendFactor = MTLBlendFactorOneMinusSourceAlpha;
        }
    }
    if (d[1]) p.depthAttachmentPixelFormat = pf(d[1]);
    p.rasterSampleCount = d[2] > 1 ? d[2] : 1;
    if (d[8] > 0) {
        MTLVertexDescriptor *vd = [MTLVertexDescriptor vertexDescriptor];
        static const MTLVertexFormat vf[] = { MTLVertexFormatInvalid, MTLVertexFormatFloat, MTLVertexFormatFloat2, MTLVertexFormatFloat3, MTLVertexFormatFloat4, MTLVertexFormatUChar4Normalized };
        for (int i = 0; i < d[7]; i++) vd.layouts[i].stride = d[9 + i];
        for (int i = 0; i < d[8]; i++) {
            const int *a = d + 9 + d[7] + 3 * i;
            if (a[0] < 1 || a[0] > 5 || a[2] < 0 || a[2] >= d[7]) { fail(@"bad vertex attribute"); return 0; }
            vd.attributes[i].format = vf[a[0]]; vd.attributes[i].offset = a[1]; vd.attributes[i].bufferIndex = a[2];
        }
        p.vertexDescriptor = vd;
    }
    NSError *e = nil;
    BgPipe *o = [BgPipe new];
    o.state = [dev newRenderPipelineStateWithDescriptor:p error:&e];
    if (!o.state) { fail([NSString stringWithFormat:@"pipeline: %@", e.localizedDescription]); return 0; }
    MTLDepthStencilDescriptor *ds = [MTLDepthStencilDescriptor new];
    ds.depthCompareFunction = d[3] == 0 ? MTLCompareFunctionAlways : d[3] == 1 ? MTLCompareFunctionLess : MTLCompareFunctionLessEqual;
    ds.depthWriteEnabled = d[4] != 0;
    o.depth = [dev newDepthStencilStateWithDescriptor:ds];
    o.cull = d[5];
    return add(pipes, o);
}

// ---- passes ----
static void need_cb(void) {
    if (cb) return;
    double t = now_ms();
    dispatch_semaphore_wait(inflight, DISPATCH_TIME_FOREVER);
    wait_ms_total += now_ms() - t;
    MTLCommandBufferDescriptor *cd = [MTLCommandBufferDescriptor new];
    if (getenv("BG_DEBUG")) cd.errorOptions = MTLCommandBufferErrorOptionEncoderExecutionStatus;
    cb = [queue commandBufferWithDescriptor:cd];
}

static id<MTLTexture> swap(void) {
    if (!drawable) { double t = now_ms(); drawable = layer ? [layer nextDrawable] : nil; wait_ms_total += now_ms() - t; }
    return drawable.texture;
}

// clear: r, g, b, a, depth. flags: 1 clear color, 2 clear depth, 4 keep depth, 8 resolve into the window
// (color 0 draws straight to the window).
int bg_pass_begin(int color, int resolve, int depth, const float *clear, int flags) {
    if (!bg_init()) return 0;
    if (enc) { fail(@"a pass is already open"); return 0; }
    MTLRenderPassDescriptor *rp = [MTLRenderPassDescriptor renderPassDescriptor];
    need_cb();
    int w = 0, h = 0; (void)h;
    if (color || (flags & 8) || resolve) {
        id<MTLTexture> ct = nil, rt = nil;
        if (color) { BgTex *t = gettex(color); if (!t) { fail(@"missing colour target"); return 0; } ct = t.tex; w = t.w; h = t.h; }
        if (resolve) { BgTex *t = gettex(resolve); if (!t) { fail(@"missing resolve target"); return 0; } rt = t.tex; }
        else if (flags & 8) { rt = swap(); if (!rt) { fail(@"no window to draw to"); return 0; } }
        if (!color) { ct = rt; rt = nil; w = (int)ct.width; h = (int)ct.height; }
        rp.colorAttachments[0].texture = ct;
        rp.colorAttachments[0].loadAction = (flags & 1) ? MTLLoadActionClear : MTLLoadActionLoad;
        rp.colorAttachments[0].clearColor = MTLClearColorMake(clear[0], clear[1], clear[2], clear[3]);
        if (rt) { rp.colorAttachments[0].resolveTexture = rt; rp.colorAttachments[0].storeAction = MTLStoreActionMultisampleResolve; }
        else rp.colorAttachments[0].storeAction = MTLStoreActionStore;
    }
    if (depth) {
        BgTex *t = gettex(depth);
        if (!t) { fail(@"missing depth target"); return 0; }
        rp.depthAttachment.texture = t.tex;
        rp.depthAttachment.loadAction = (flags & 2) ? MTLLoadActionClear : MTLLoadActionLoad;
        rp.depthAttachment.clearDepth = clear[4];
        rp.depthAttachment.storeAction = (flags & 4) ? MTLStoreActionStore : MTLStoreActionDontCare;
        if (!w) { w = t.w; h = t.h; }
    }
    enc = [cb renderCommandEncoderWithDescriptor:rp];
    if (!enc) { fail(@"could not begin a pass"); return 0; }
    enc.label = [NSString stringWithFormat:@"%s (%d by %d)", label, w, h];
    if (timing && !label[0]) strlcpy(label, "unnamed", sizeof label);
    [enc setFrontFacingWinding:MTLWindingCounterClockwise];
    return 1;
}

void bg_set_pipeline(int ix) {
    BgPipe *p = getpipe(ix);
    if (!enc || !p) return;
    [enc setRenderPipelineState:p.state];
    [enc setDepthStencilState:p.depth];
    [enc setCullMode:p.cull == 0 ? MTLCullModeNone : p.cull == 1 ? MTLCullModeBack : MTLCullModeFront];
}
// The same stretch as the picture before had it: from the copy that was written then, or this picture's own if it wasn't written then.
// (For a buffer of kind 2.)
void bg_set_vertices_before(int idx, int ix, int offset) {
    BgBuf *b = getbuf(ix);
    if (!enc || idx < 0 || idx > 3 || !b) return;
    long last = (long)frame_no - 1, k = last < 0 ? 0 : last % (long)b.slots.count;
    int was = b.wrote && last >= 0 && offset % 256 == 0 && b.wrote[k * b.blocks + offset / 256] == last + 1;
    [enc setVertexBuffer:(was ? b.slots[k] : slot(ix)) offset:offset atIndex:idx];
}
void bg_set_vertices(int idx, int ix, int offset) { if (enc && idx >= 0 && idx < 4 && getbuf(ix)) [enc setVertexBuffer:slot(ix) offset:offset atIndex:idx]; }
// stage 0 vertex, 1 fragment. Vertex constants start at index 4: 0 to 3 are vertex buffers.
void bg_set_uniforms(int stage, int idx, const void *data, int n) {
    if (!enc) return;
    if (stage == 0) [enc setVertexBytes:data length:n atIndex:idx + 4];
    else [enc setFragmentBytes:data length:n atIndex:idx];
}
void bg_set_texture(int idx, int ix) { BgTex *t = gettex(ix); if (enc && t) { [enc setFragmentTexture:t.tex atIndex:idx]; [enc setVertexTexture:t.tex atIndex:idx]; } }
void bg_set_bias(float constant, float slope) { if (enc) [enc setDepthBias:constant slopeScale:slope clamp:0]; }
void bg_set_viewport(int x, int y, int w, int h) {
    if (!enc) return;
    [enc setViewport:(MTLViewport){ x, y, w, h, 0, 1 }];
    [enc setScissorRect:(MTLScissorRect){ x, y, w, h }];
}
// index buffer 0 draws `count` vertices without indices.
void bg_instances(int index, int count, int copies) {
    if (!enc || !getbuf(index) || copies <= 0 || count <= 0) return;
    tally_draws++; tally_triangles += (double)count / 3 * copies;
    tally_pass(label, (double)count / 3 * copies);
    [enc drawIndexedPrimitives:MTLPrimitiveTypeTriangle indexCount:count indexType:index_type(index)
                   indexBuffer:slot(index) indexBufferOffset:0 instanceCount:copies];
}
void bg_draw(int index, int first, int count) {
    // A freed buffer draws nothing, as in `bg_instances`.
    if (!enc || (index && !getbuf(index))) return;
    tally_draws++; tally_triangles += (double)count / 3;
    tally_pass(label, (double)count / 3);
    // The offset is in bytes, a whole number of indices.
    if (index) [enc drawIndexedPrimitives:MTLPrimitiveTypeTriangle indexCount:count indexType:index_type(index) indexBuffer:slot(index) indexBufferOffset:first * (getbuf(index).narrow ? 2 : 4)];
    else [enc drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:first vertexCount:count];
}
void bg_pass_end(void) {
    if (!enc) return;
    [enc endEncoding]; enc = nil;
    if (timing && cb) { time_commit(label); label[0] = 0; }
}

// Ends the frame: shows the window's picture, or (offscreen) waits for the GPU.
void bg_present(void) {
    if (enc) bg_pass_end();
    if (!cb) return;
    if (drawable) [cb presentDrawable:drawable];
    dispatch_semaphore_t s = inflight;
    [cb addCompletedHandler:^(id<MTLCommandBuffer> c) { faulted(c); gpu_ms_last = (c.GPUEndTime - c.GPUStartTime) * 1000.0; dispatch_semaphore_signal(s); }];
    [cb commit];
    cb = nil; drawable = nil;
    frame_no++;
}

void bg_finish(void) {
    if (enc) bg_pass_end();
    if (timing && !cb) {
        double sum = 0;
        for (int i = 0; i < nlab; i++) sum += lab_cur[i];
        if (sum == 0) return;  // a second finish with nothing drawn in between
        if (nframes == MAXFRAMES) return;
        for (int i = 0; i < nlab; i++) { lab_sum[i] += lab_cur[i]; lab_frame[i][nframes] = lab_cur[i]; lab_cur[i] = 0; }
        frame_total[nframes++] = sum;
        gpu_ms_last = sum;
        frame_no++;
        return;
    }
    if (!cb) return;
    dispatch_semaphore_t s = inflight;
    [cb addCompletedHandler:^(id<MTLCommandBuffer> c) { faulted(c); gpu_ms_last = (c.GPUEndTime - c.GPUStartTime) * 1000.0; dispatch_semaphore_signal(s); }];
    commit_wait();
    drawable = nil;
    frame_no++;
}

int bg_png(const unsigned char *path, const void *rgba, int w, int h) {
    CGColorSpaceRef cs = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
    CGContextRef c = CGBitmapContextCreate((void *)rgba, w, h, 8, w * 4, cs, (CGBitmapInfo)kCGImageAlphaNoneSkipLast);
    CGImageRef img = c ? CGBitmapContextCreateImage(c) : NULL;
    NSURL *u = [NSURL fileURLWithFileSystemRepresentation:(const char *)path isDirectory:NO relativeToURL:nil];
    CGImageDestinationRef dst = img ? CGImageDestinationCreateWithURL((__bridge CFURLRef)u, (__bridge CFStringRef)UTTypePNG.identifier, 1, NULL) : NULL;
    int ok = 0;
    if (dst) { CGImageDestinationAddImage(dst, img, NULL); ok = CGImageDestinationFinalize(dst); CFRelease(dst); }
    if (img) CGImageRelease(img);
    if (c) CGContextRelease(c);
    CGColorSpaceRelease(cs);
    if (!ok) fail(@"could not write the PNG");
    return ok;
}

// Timing: the last finished frame's time on the card, and the total time CPU calls spent waiting for the card or the
// window, both in milliseconds.
// One clean, full-size picture out of many small, shaky ones: MetalFX's temporal scaler. `jx`, `jy` are how far this picture was
// moved, in its own pixels; `motion` holds how far each pixel has come since the last one, as a share of the picture.
static id<MTLFXTemporalScaler> scaler;
static int scaler_is[4];
int bg_can_steady(void) { return bg_init() && [MTLFXTemporalScalerDescriptor supportsDevice:dev]; }
int bg_steady(int color, int depth, int motion, int out, float jx, float jy, int reset) {
    BgTex *c = gettex(color), *d = gettex(depth), *m = gettex(motion), *o = gettex(out);
    if (!c || !d || !m || !o) { fail(@"steady: a missing texture"); return 0; }
    if (enc) { fail(@"steady: a pass is open"); return 0; }
    if (!scaler || scaler_is[0] != c.w || scaler_is[1] != c.h || scaler_is[2] != o.w || scaler_is[3] != o.h) {
        MTLFXTemporalScalerDescriptor *q = [MTLFXTemporalScalerDescriptor new];
        q.colorTextureFormat = pf(c.fmt); q.depthTextureFormat = pf(d.fmt); q.motionTextureFormat = pf(m.fmt); q.outputTextureFormat = pf(o.fmt);
        q.inputWidth = c.w; q.inputHeight = c.h; q.outputWidth = o.w; q.outputHeight = o.h;
        scaler = [q newTemporalScalerWithDevice:dev];
        if (!scaler) { fail(@"steady: no scaler for these sizes"); return 0; }
        scaler_is[0] = c.w; scaler_is[1] = c.h; scaler_is[2] = o.w; scaler_is[3] = o.h;
        reset = 1;
    }
    need_cb();
    scaler.colorTexture = c.tex; scaler.depthTexture = d.tex; scaler.motionTexture = m.tex; scaler.outputTexture = o.tex;
    scaler.inputContentWidth = c.w; scaler.inputContentHeight = c.h;
    scaler.jitterOffsetX = jx; scaler.jitterOffsetY = jy;
    scaler.motionVectorScaleX = c.w; scaler.motionVectorScaleY = c.h;
    scaler.depthReversed = NO; scaler.reset = reset != 0;
    [scaler encodeToCommandBuffer:cb];
    if (timing && cb) { time_commit("steady"); label[0] = 0; }
    return 1;
}

// How hot the computer is: 0 as usual, 1 warm, 2 hot, 3 too hot; at least 1 while it saves its battery.
int bg_heat(void) {
    NSProcessInfo *p = NSProcessInfo.processInfo;
    int t = (int)p.thermalState;
    return t < 1 && p.lowPowerModeEnabled ? 1 : t;
}

/* The window is kept by the Mac itself while loading; nothing is counted here. */
double bg_deaf(void) { return 0; }
void bg_stats(double *out) {
    out[0] = gpu_ms_last; out[1] = wait_ms_total;
    out[2] = tally_draws; out[3] = tally_triangles; out[4] = tally_sent; out[5] = tally_held;
    out[6] = clock_gettime_nsec_np(CLOCK_THREAD_CPUTIME_ID) / 1.0e6;
    struct rusage_info_v4 use = {0};
    proc_pid_rusage(getpid(), RUSAGE_INFO_V4, (rusage_info_t *)&use);
    out[7] = use.ri_instructions / 1.0e6;
}
