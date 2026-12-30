# Drawing on Linux (Vulkan)

`engine/gfx/native/vulkan.c` does what `shim.m` does, behind the same `bg_` functions, offscreen only. It needs Vulkan 1.3 and
`libshaderc_shared` (Apache 2.0, the system's own; nothing is linked or copied). With no card, no loader or no compiler it behaves
as `none.c`. `BG_VALIDATE=1` turns the validation layer on, `BG_SOFTWARE=1` takes llvmpipe, `BG_NONE=1` acts as if there were nothing.

## Shaders: one source, translated while running

The Metal text stays the only one written by hand. `native/msl.c` is a small compiler for the part of it we use: it types every
expression and writes GLSL 4.60, shaderc makes SPIR-V of that, and the result is kept in `~/.cache/bloodengine-gfx`. What it
doesn't know stops it with the line.

Turned down:
- **Macros over GLSL** (`#define float3 vec3`): no `auto`, references, methods on textures or textures in structs, and where C++ and
  GLSL differ quietly (`smoothstep` with its edges reversed, `%` of a negative, padding of `float3`) nothing would say so.
- **HLSL through glslang**: the same rewriting, plus HLSL's own differences.
- **Clang from C++ to SPIR-V**: needs a stand-in for all of `metal_stdlib` and a Clang where the game runs.
- **SPIRV-Cross, Slang**: go the other way, or aren't installed.

How what differs is carried over:
- `constant T&` of a struct bound whole, and `device`/`constant` pointers, are buffer references; constants are copied into a ring
  and their addresses pushed. So they pass to functions as they do in Metal.
- Textures and samplers are numbers into arrays (64 of colour, 64 of depth that alone may be compared, 32 samplers), so they can sit in structs and go to functions.
- Structs read from buffers are padded to Metal's sizes and alignments under the scalar layout. What can't be matched (a 3-row
  matrix or an array of `float3` in a buffer) is refused.
- The viewport is upside down, so up, winding and depth 0 to 1 are Metal's.
- `pow` of a negative number to a whole power gives that power; `clamp` and `saturate` are `min` of `max`; `round`, `fmod`, `smoothstep` and signed `%` are written out; `discard_fragment` demotes.

## Not the same, or not shown to be

- NaN: GLSL promises nothing about `min` and `max` of one. NVIDIA gives the other number, as Metal does; not tested. One NaN in
  the picture is spread by its smaller sizes into black blocks in every reflection, so look for those.
  `normalize` of nought gives nought for this reason.
- Derivatives after an early `return` that neighbouring pixels took (`box_edges`) are undefined in both, and NVIDIA gives
  nought: those edge pixels are darker than the Mac's. The mend belongs in the shader.
- Precision and fused sums are the driver's; pictures can differ by a level or two.
- The first run after a shader changes is slow: about a minute in NVIDIA's compiler for the town's pipelines, seconds after that.
  That is past a test's 30 s, so on a card **viewer tests time out until the pipelines are kept** (`pipelines.bin`, beside the
  shaders). Run `blood test --release apps/viewer` until it passes, three times at most here, then the gate. Compiling pipelines
  on several threads would mend it.
- `tools/perf/gate.py` has no limits of its own for Linux yet.
- No scaler (`can_steady` is no, so four samples a pixel), no window, no sound.
- Every image stays in the general layout and every pass waits for the one before. Simple and safe, and not the fastest.
