# Raster: a software rasterizer from Google's VROOOM

`engine/raster` (`be.raster`) draws triangles on the CPU, in Blood: no card, no window, the same picture on every machine.
It is a port of the drawing core of VROOOM (Google's software Vulkan driver in Rust, Apache 2.0, `licenses/VROOOM-Apache-2.0.txt`).
Each ported file says which VROOOM file it came from and that it was changed. `apps/raster_demo` draws the walking person with it.

## How a triangle gets drawn (`draw.blood` ties it together)

1. `clip.blood`: cut the triangle against the view volume (guard band of 8 times w; a triangle inside it is kept whole).
2. `setup.blood`: snap the corners to 24.8 fixed point, make the three edge equations (exact, `i64`; the determinant is exact
   too, `wide.blood`), keep the top-left rule, cull, depth plane, perspective-correct gradients.
3. `edge.blood`: coverage of each 8x8 tile, one sample at the pixel centre or four (`(96,32) (224,96) (32,160) (160,224)` 256ths),
   lanes in Z-order like VROOOM's.
4. `hiz.blood`: a depth range per tile and per 64x64 block; a triangle whose depth range cannot pass is skipped.
5. `interp.blood`: perspective-correct values for the shader, fused multiply-add like VROOOM's.
6. `rop.blood`: depth compare, RGBA8 or sRGB write, blend (opaque, over, premultiplied over, additive), 4x MSAA resolve.
7. `tex.blood`, `bc.blood`: nearest / bilinear / trilinear, repeat / mirror / clamp, mip level from the slopes, BC1 BC3 BC5 BC7.

A "shader" is a plain Blood function `fn(Vec<f32>, Vec<f32>) -> Rgba` given the interpolated values and some uniforms.

## What is proven, and how

`tools/golden/raster.sh PATH_TO_VROOOM` builds `tools/golden/raster` (Rust, path dependencies on VROOOM's crates), runs it on
seeded random input (thin, tiny, huge, off-screen, near-plane-crossing and shared-edge triangles, random blocks and textures) and
writes `engine/raster/golden_tests.blood` (the hashes) and the generated tables (`tables.blood`, `bc_tables.blood`). The Blood tests
hash the same words. Never edit those files by hand.

| Section | VROOOM code it is checked against | Result |
|---|---|---|
| fixed, setup, clip, cover | `Fixed24_8`, `build_with_opts`, clipper, tile and super-tile coverage (1x, 4x, conservative) | bit for bit |
| depth, interp | `tile_z_plane`, depth evaluation, box depth bounds, `eval_wave_persp_varyings` | bit for bit |
| hiz | `HiZTable` (reset, tests for all compare operators, updates) | bit for bit |
| rop, msaa_resolve, msaa_write, compare | `resolve_rt_wave_fn`, `write_rt_tile_msaa4_u32`, `resolve_tile_msaa4_to_u32`, `depth_compare` | bit for bit |
| bc | `decode_bc_texel` | bit for bit |
| tex | `vrooom_sample_wave_fallback` with a LOD bias (per-lane scalar path) | bit for bit |

Properties, in `raster_tests.blood`: a convex quad cut along either diagonal covers every pixel once with no gap and no double
hit; Hi-Z saves work and never changes colour or depth (1x and 4x); near-plane crossing; interpolation; MSAA edges.

## What differs from VROOOM, and why

- **Fused multiply-add.** VROOOM's SIMD `mul_add` is fused on NEON, AVX2+FMA and AVX-512 but may not be on SSE2/SSE4.2, so its own
  output can differ between CPU levels. The goldens were made on aarch64 (fused) and Blood uses `std.f32.fma`, which is exact.
  That `fma` is `std`, not `be.core`; it is the only std operation besides `+ - * /` and `sqrt` the maths uses.
- **RGBA8 blend has two formulas in VROOOM**: whole interior 8x8 tiles use fused `fma` arithmetic, edge tiles and sRGB use plain float
  arithmetic. `blend_px` is the plain one, `blend_px_fused` the other; the draw loop uses the fused one for RGBA8 opaque and over
  everywhere, so an edge pixel can differ from VROOOM's edge tile by one level.
- **Texture RGBA8 kernels.** VROOOM's prepared RGBA8 kernels differ from its scalar path by 1e-7 (with a LOD bias) and up to
  3e-4 (without: the quad shares one LOD there). Blood follows the scalar per-lane path (the proof uses an RGBX swizzle to select it).
- `det_i128_slow` is replaced by `wide.blood` (an exact 128-bit determinant); overflow wraps like Rust release.
- The driver loop that uses Hi-Z lives in VROOOM's Linux-only ICD crate, so `draw.blood` is new code; it only calls ported parts.
- Not ported: Vulkan API, SPIR-V, JIT, WSI, tracing, user clip and cull distances, flat and noperspective varyings, points and lines,
  custom sample locations, clamp-to-border, anisotropy, depth compare sampling, cube and 3D textures, other formats, BC2/4/6H, ETC2, ASTC.

## What is left

- **Workers.** Blood has `std.tasks.par_for_chunks_mut` (disjoint slices), so row bands of tiles could be drawn by several workers
  and give the same picture, if each triangle is set up once and every band draws the triangles in order. It is not built: one worker.
- Speed: setup allocates (`Vec` per vertex) and coverage tests all 64 lanes of a tile; see the timings in the report of the demo.
