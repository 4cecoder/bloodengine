// Loads a new version of the game's code into the running program (docs/start/LIVE.md).
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>

typedef int32_t (*frame_fn)(uint64_t);
static frame_fn frame;

// Each version needs a file name of its own, since the system goes by names. Versions before stay loaded: something they made, such as
// a piece of text, may still be in use.
int32_t town_live_load(const char *path) {
    void *image = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    frame_fn f = image ? (frame_fn)dlsym(image, "town_live_frame") : 0;
    if (!f) { const char *why = dlerror(); fprintf(stderr, "live: %s\n", why ? why : "no frame in it"); return 0; }
    frame = f;
    return 1;
}

int32_t town_live_call(uint64_t game) { return frame ? frame(game) : 0; }
