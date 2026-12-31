# Drawing on Linux (Vulkan)

`engine/gfx/native/vulkan.c` does what `shim.m` does, behind the same `bg_` functions. It needs Vulkan 1.3 and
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

## Steady pictures

A Mac has MetalFX; here `native/steady.h` gathers the small, shaken pictures itself, from published work (named beside each
formula): last frame's picture is read where each pixel came from, drawn in to what its neighbours now allow, and dropped where
last frame had something there that moved otherwise. The town looks near the Mac's, and the specks and beaded joints of drawing
every pixel at once are gone. What doesn't work:

- Distant window grids still shimmer a little with the camera still.
- A person walking close by has grainy edges, where what they uncover has had one frame to be drawn from.
- A shadow moving over a busy ground may lag: nothing says that it moved. Not looked for closely.
- Not compared with MetalFX in motion: only stills of the Mac's were there to compare.

## A window, and sound

**Tried only on a compositor with no monitor** (sway, Wayland, one NVIDIA card), with virtual mouse and keyboard.

- `native/window.h`: SDL3 (zlib), loaded while running, makes the window on Wayland or X11. Window passes draw into a picture of
  our own, and `bg_present` copies it to the swapchain, so a resize or a lost surface never reaches a pass. F11 or Alt+Return fills
  the screen. Keys carry macOS's numbers, by where they are on the keyboard. Vsync off takes immediate, else mailbox.
- `engine/sound/native/sdl.c`: the Mac's mixer, copied from `shim.c` (it is C, so a change there is wanted here too), into SDL3's
  audio stream. No SDL3 or no device is silence.
- SDL is never left to fall back on a driver with no screen (offscreen, dummy, evdev) unless `SDL_VIDEO_DRIVER` names it.
- With no SDL3 there is no window, one sentence says what to install, and drawing offscreen is as before.

The tests feed events to the window's own code, and run its swapchain on a surface nobody sees (`VK_EXT_headless_surface`, on
llvmpipe where the card can't) with every SDL call answered by a stand-in. The sound tests use SDL's silent device.

Seen working there: opening, resizing, full screen, scale 2, turning, walking, running, E, Escape, focus lost and regained, closing.
Not tried: a real desktop, X11, a minimised window, sound from a loudspeaker. While the town is made the window is heard only between
its parts, up to 16 s apart, so a desktop may call it not responding.

## Not the same, or not shown to be

- NaN: GLSL promises nothing about `min` and `max` of one. NVIDIA gives the other number, as Metal does; not tested. One NaN in
  the picture is spread by its smaller sizes into black blocks in every reflection, so look for those.
  `normalize` of nought gives nought for this reason.
- Derivatives after an early `return` that neighbouring pixels took are undefined, and NVIDIA gives nought. `box_edges` and
  `wear` take theirs first; keep it so.
- Precision and fused sums are the driver's; pictures can differ by a level or two.
- Cold start: the lit shaders take NVIDIA's compiler up to 14 s each, so pipelines are made on threads of their own, one cache
  file and lock each (`*.pipeline`), and one program compiles what many want. A cold picture from the viewer takes 15 s, a warm
  one 7. Tests that draw are given 120 s for this; from an empty cache the 13 viewer tests passed three times running, in 27 to
  61 s with the build, at loads of 37 to 51. Smaller or split lit shaders would shorten it; asking the driver not to inline halved
  the wait and made every frame five times dearer.
- Relief can tip a normal past the eye, and `shade` then took the face for a thin thing's back and turned it over: black dots
  along paving joints. Such a normal is now held just short of edge-on where the face itself is turned to the eye.
- Derivatives after branches in `facade.blood`, `surface.blood`, `skin_shader.blood` and others are not audited.
- `tools/perf/gate.py` keeps Linux's limits in `budgets_linux.json`; they were taken on a loaded machine and are provisional. At
  1440x900, the town's own size, on a GTX 1070 the card takes 14 ms a frame in the street and 8 in the lobby and at the beach
  (27, 14 and 15 before the upscaler); 1.1 GB is held. Triangles are over their old limits.
- Every image stays in the general layout and every pass waits for the one before. Simple and safe, and not the fastest.

## With no driver

With no Vulkan headers `vulkan.c` is `none.c`. With headers but no driver, a software driver only, or no loader, the same
happens while running: the program links nothing but libc, and SDL3 is opened only for a window or a sound.
