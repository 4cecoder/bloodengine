# Rendering

A window on the Mac showing a person walking on a lit ground: `blood run --release viewer.main` (after
`tools/human/build.sh` and `tools/anim/build.sh`). Drag to orbit, scroll to zoom, space for the next clip, Escape to quit.
`--frames N` quits after N frames and prints the average frame time split into pose, upload and draw.
`--shot out.png` draws one frame with no window (`--yaw --pitch --dist --look --time --clip --size WxH` pick the view),
and `--bench N` times N offscreen frames.

## How it works

Blood owns the main loop, so a frame is Blood calling down, never C calling up:

```
viewer (Blood)  ->  be.render (Blood)  ->  be.gfx.Gpu service (Blood)  ->  native/shim.m (Objective-C, Metal)
```

- `engine/gfx` (`be.gfx`): the `Gpu` service, shaped like the `gpu` package of Blood itself (buffers, textures, pipelines,
  passes, submit), plus a window with `poll`. `Gpu.Metal` implements it over `native/shim.m`, about 400 lines that
  open an NSWindow with a CAMetalLayer and wrap Metal in flat calls on integer handles. `Gpu.None` is a card that is
  not there (servers, tests): everything that can fail does. Every resource call returns `GpuError`; none crashes.
  Offscreen needs no window: render to a texture, `read_texture`, `save_png`.
- `engine/render` (`be.render`): `Mesh` (positions and normals in separate buffers, so a posed body uploads two lists
  straight from `Model.pose` and `Model.normals`), `Camera` (orbit), `Material` (base colour, roughness, metalness),
  `Scene` (objects, sun, sky), `Renderer` (one `frame` call).
- Right-handed, +Y up, metres; the camera looks down -z; clip depth is 0 to 1.

Why not sokol: sokol_app owns the loop and calls back into the program, but a Blood `@export` can't reach program
state, and sokol_gfx takes large descriptor structs we would flatten in C anyway, with no way to read pixels back. Direct
Metal was less code and gave readback and MSAA resolve for free. The `Gpu` interface is what a Vulkan or D3D backend
would implement.

## A frame

1. Shadow pass: the sun's orthographic view of a 7 m box around the figure into a 2048 depth map.
2. Main pass at 4x multisampling: sky (a gradient plus sun glow), floor, objects; resolved into the window or a texture.
   Shading is GGX with Smith visibility and Schlick Fresnel, sun plus a sky hemisphere (diffuse) and the sky in the
   mirror direction (specular, Karis's environment BRDF fit). Shadows are PCSS: a blocker search sets the penumbra
   width (sharp at the feet, softer further up), then a rotated 40-tap compare filter. Receivers are offset along
   the normal and biased by slope. The floor fades into the horizon colour with distance.
   Tone mapping (ACES fit) happens in the shader, before the resolve, then a little noise, then the sRGB target encodes.

## Cost (M-series, 2560x1600 offscreen, machine busy)

Posing the body on the CPU is 2.5 to 3.5 ms (`Model.pose` plus normals), upload 0.07 ms, encoding about 2 ms, the card
10 ms at retina size and 2.7 ms at 1280x800. The card is the limit, not posing.

## Known flaws and what's next

- The head has no hair yet, only brows and lashes. Skin, lips and fingernails work; toenails
  have their shape but are still drawn as skin.
- Shadows cover a 3.5 m radius around the figure: one map, no cascades. Long shadows are cut off past it.
- Materials have no textures or normal maps yet. Only skin has one, for its pores.
- Next: skinning on the card (upload bone matrices, not vertices); cascades; a real sky model (`reference/sky`);
  ambient occlusion; a depth pre-pass and cheaper shadow filtering; a Vulkan or D3D `Gpu` layer; keyboard-held camera.
- Tests that draw live in `apps/viewer/render_tests.blood`: a library package could not provide `Gpu.Metal` in its own
  tests, an app can.
