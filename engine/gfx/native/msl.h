/* The translator from the Metal Shading Language we write to GLSL 4.60 for Vulkan. See docs/engine/VULKAN.md. */
#ifndef BG_MSL_H
#define BG_MSL_H
#include <stddef.h>

/* What the generated shaders expect the card to have bound. */
#define MSL_TEXTURES 64
#define MSL_SAMPLERS 32
#define MSL_VERTEX_ADDRS 12   /* Metal's vertex buffers 0 to 11: 0 to 3 are vertex buffers, 4 and on constants */
#define MSL_FRAGMENT_ADDRS 8
#define MSL_ADDRS (MSL_VERTEX_ADDRS + MSL_FRAGMENT_ADDRS)

typedef struct {
    int linear, mip /* 0 none, 1 nearest, 2 linear */, address /* 0 clamp, 1 repeat, 2 mirror */, compare /* 0 none, 1 less-equal */;
    int aniso;
    float lod_min, lod_max;
} MslSampler;

/* The samplers that any shader translated so far names; a shader calls one by its index here. */
extern MslSampler msl_samplers[MSL_SAMPLERS];
extern int msl_sampler_count;

/* One stage (0 vertex, 1 fragment) of `source` as GLSL, to be freed by the caller, or NULL with the reason and the line in `err`.
 * `vertex` is named for the fragment stage too: what it sends decides the places the fragment reads from. */
char *msl_to_glsl(const char *source, const char *vertex, const char *fragment, int stage, char *err, size_t errlen);

#endif
