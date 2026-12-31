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

## What a mesh takes on the card

- A vertex is 24 bytes: its place and its normal, three floats each. Indices are 16 bits where the mesh has no more than 65,535
  vertices, else 32.
- A `dynamic` mesh keeps a copy for each frame under way. Where only places move, `Mesh.sliding` and `move_points` keep the normals once.
- Normals are not packed. Their lengths and small leans carry what a face is (finishes, facade codes, box edges: see `solid_of` and
  `walls.blood`), some in steps of a few millionths, which 4 bytes cannot hold. The Metal side of the 16-bit indices has not been run.

## A frame

1. Shadow pass: the sun's orthographic view of a 7 m box around the figure into a 2048 depth map.
2. Main pass at 4x multisampling: sky (a gradient plus sun glow), floor, objects; resolved into the window or a texture.
   Shading is GGX with Smith visibility and Schlick Fresnel, sun plus a sky hemisphere (diffuse) and the sky in the
   mirror direction (specular, Karis's environment BRDF fit). Shadows are PCSS: a blocker search sets the penumbra
   width (sharp at the feet, softer further up), then a rotated 40-tap compare filter. Receivers are offset along
   the normal and biased by slope. The floor fades into the horizon colour with distance.
   Tone mapping (ACES fit) happens in the shader, before the resolve, then a little noise, then the sRGB target encodes.

## Steady pictures

`Renderer.steady(w, h, offscreen, 0.67)` draws one sample a pixel at 0.67 of the width, each frame moved by part of a pixel (Halton's
2 and 3), and the card gathers them into one full-size picture by depth and `fs_motion` (how far each pixel has come). On macOS that
is MetalFX's temporal scaler (`Gpu.steady`); `Renderer.new` still draws with four samples, as does a card that can't. RCAS
(`fs_crisp`, AMD, MIT) sharpens the result. Grain in shaders must move on with `Frame.still.x`, and photographs take a finer size
(`bias`). At the model street: 20 ms of the card to 14, main pass 18 to 9.6, scaler 1.9. A picture on its own takes 24 frames to
settle, which `shot` does. In the window the share drawn follows the card (`sharpness_for`, apps/town/pace.blood); `--pace FILE`
writes down pictures a second, the slowest and what the card took, each half second.

Not there: motion of things that move by themselves (people, cars, leaves), which only the scaler's own guard keeps from smearing;
FSR 2 (`reference/fsr2`, MIT) for cards without MetalFX.

## Cost (M-series, 2560x1600 offscreen, machine busy)

Posing the body on the CPU is 2.5 to 3.5 ms (`Model.pose` plus normals), upload 0.07 ms, encoding about 2 ms, the card
10 ms at retina size and 2.7 ms at 1280x800. The card is the limit, not posing.

## Surfaces, soft shade and grass

- **Surfaces** (`surface.blood`): wood, brick, stone, asphalt, tile, cloth and so on are worked out from where a point is, so they
  need no pictures and never repeat. Each gives colour, roughness and small relief, which fades out before it's finer than a pixel.
  A material names one: `Material.srgb(...).with(.Planks)`. A place's materials are in `assets/materials.txt`.
- **Soft shade** (`shade_shader.blood`): GTAO, "Practical Realtime Strategies for Accurate Indirect Occlusion", Jimenez et al. 2016,
  at half resolution, smoothed without crossing edges. It darkens sky and room light only, never the sun.
- **Indoors**: up to 8 boxes a frame say where sky light gives way to a room's own. A stand-in until light really bounces.
- **Grass** (`grass.blood`): blades made on the card from a map of where grass grows, in three rings. They sway, bend under feet
  and tyres (`Scene.treads`), and let the sun through. One lawn, on level ground.
- **What isn't seen isn't drawn**: every still mesh has a ball round it, tested against the view and the sun's box. Make big things in
  tiles, or the test can't help. Objects are drawn nearest first.
- **Measured** in the town, 1440 x 900, M-series: 28 ms of the card at the lawn before the hospital, 13 ms in a corridor. Too slow
  for 60 frames a second outside: shadows are half of it.

## Reflections: `mirror`

One shader function says what a glossy thing shows (`shaders.blood`, in `LIGHT_MSL`):

```metal
float3 mirror(float3 world, float3 n, float3 v, float rough, float sky_vis, float2 frag, constant Frame& f, Maps mp);
```

`world` is the point, `n` the unit normal on the side the viewer is, `v` the unit vector from the point to the eye, `rough` the
perceptual roughness (0 a mirror, 1 chalk), `sky_vis` 0 to 1 darkens only the sky and cube part for shut-in places (pass 1.0 if unsure),
`frag` is `in.clip.xy` (it breaks up the ray-march's steps). It returns radiance before tone mapping, **without Fresnel or BRDF**: the
caller multiplies by its own (`shade` uses `f0 * ab.x + ab.y`, glass 2F/(1+F), a lake its Fresnel of the water's surface). What it looks
up, in order, until something is found:

1. **Screen space**: the ray is marched 26 steps over the picture's depth (half size, the one soft shade uses, drawn each frame when
   `Scene.reflections` or `soft_shade` is on), pinned by 5 halvings (McGuire & Mara 2014). At the hit it reads the **last frame's**
   picture, read at a smaller mip level the rougher the surface and the longer the ray, found by reprojecting the
   hit with `prev_view_proj` and undoing the tone curve. The picture has no glass in it; water drawn in the main pass is in the *next*
   frame's picture. Fades at the screen edge and for rays pointing back at the eye.
2. **Environment cube**: 6 faces of 128 px in a 3x2 map, centred on the camera, one face redrawn a frame (all six after a cut), only
   meshes with a ball of 2.5 m or more (no posed or moving-vertex meshes), sun-lit and shadowed like the picture but with no reflections of
   their own, windows as a dark mirror. Looked up through a ball of 70 m round the camera (`CUBE_RADIUS`) as a cheap parallax.
3. **The sky map** (`sky_at`) or the plain gradient, ground below the horizon, and the room's colour indoors.

Rough surfaces fade to step 3 alone between roughness 0.45 and 0.7, so only glossy pixels pay for the march.

To use it in a new fragment shader declare the same textures as `fs_main` and bind them in the main pass (the renderer does):
`texture(3)` the sky map, `texture(4)` the last picture (mipped), `texture(5)` the half-size depth, `texture(6)` the cube, and build
`Maps mp = { past, hdepth, cube, heaven };`. A pipeline that draws in the main pass after the opaque objects gets them for free. `Scene.reflections`
turns it all off (the picture's depth, the cube, the march): `mirror` then gives the sky, ground and room alone. Script: `reflect 0`.

The renderer now resolves each frame into one of two pictures (`hist_a`, `hist_b`), and a window gets a final pass that copies the
new one over. `Renderer.frame` takes `mut r`. After a cut (first frame, a move of more than 2 m, a turn of 25 degrees in a frame) it
draws twice, so the picture that's kept always had a last picture to read.

## Metals, paint and glass

All in `shade` and `fs_glass` (`shaders.blood`) and `paint` (the same file), written from the papers; no code copied.

- **Specular**: GGX (Walter et al. 2007) with height-correlated Smith visibility (Heitz 2014), Schlick Fresnel. The sun's width widens the
  lobe (`al`, Karis 2013) so the sharpest highlights don't fall between pixels. Rough metals get their lost light back: multiple scattering
  compensation `1 + f0 (1/E - 1)` with E from Karis's environment BRDF fit (Turquin 2019; Fdez-Aguera 2019).
- **Metals** take their colour as the measured reflectance at normal incidence, with metalness 1 (`assets/materials.txt`: steel 0.59, aluminium
  0.91 0.92 0.92, chromium 0.55, copper 0.955 0.638 0.538, brass 0.91 0.78 0.42; Hoffman, SIGGRAPH 2013 course; Real-Time Rendering 4th ed.
  table 9.2). **Brushed** (`Surface.Brushed` with metalness over 0.5) is anisotropic GGX (Burley 2012; Heitz 2014), grooves along the first
  axis of the pattern, the reflection bent along them as Filament's documentation describes.
- **Car paint** is `Surface.Solid`, `Metallic`, `Pearl` over a base colour, `Lacquer` for painted plastic and `Lens` for lamp covers. A clear
  coat (index 1.5, roughness 0.045) with its own sun highlight and `mirror` call lies over the base and takes its Fresnel share of the light.
  Orange peel is a height field of 5 mm and 6 cm waves bumped by screen derivatives (Mikkelsen 2010) that fades when a pixel is wider
  than the wave. Metallic and pearl paints have flakes: 2 mm cells of the mesh's own space, each with a normal 30 degrees at most off the
  surface's, one flake per pixel, so a few glint in the sun and move as you do; they fade out beyond 16 to 45 m. A pearl's colour turns
  with the angle (a cosine palette on 1 - n.v). Dust gathers low down (mesh height under 0.8 m) in streaks, and clears the coat. `metalness`
  in the file says how much of a metallic paint's colour is flake. Cars use `CarWhite` (pearl), `CarBlack`, `CarSilver`, `CarBlue` (metallic),
  `CarRed` (solid); rims are `Aluminium`, trim `Chrome`, rear lamps `TailLens`.
- **Glass** is blended with a second colour (`PipelineDesc.tint`): what the pane sends (its mirror images) is added, and what comes through
  is the glass's colour to the power 1/cos of the angle, so thick and slanting panes tint, times what the two faces don't mirror. Fresnel
  is the exact unpolarised one for index 1.5, both faces and the bounces between them (2F/(1+F)). It mirrors with `mirror` from either
  side: by day the sky and what stands opposite, and from indoors the room. Hand marks and a streaky film blur what's mirrored and
  catch light faintly. `Frosted` has a blurred mirror too.
- **Test pictures**: `props X Y Z` in a town script puts three rows of balls there (chrome by roughness, the metals, the paints) and
  `reflect 0` turns reflections off, `time N` times it: see `docs/start/HARNESS.md`.

## Known flaws and what's next

- The head has no hair yet, only brows and lashes. Skin, lips and fingernails work; toenails
  have their shape but are still drawn as skin.
- Shadows cover a 3.5 m radius around the figure: one map, no cascades. Long shadows are cut off past it.
- Materials have no textures or normal maps yet. Only skin has one, for its pores.
- Reflections: the picture's glass and posed people are not in the depth the march reads, so a reflection never shows them (the cube
  shows glass as a dark mirror and no people); what is behind the camera shows only through the cube (up to 70 m away, with a
  parallax of a ball); the cube's faces lag by up to 12 frames; the march is left out beyond 30 to 70 m. Flakes shimmer by design.
  The window path (a final pass that copies the picture over) has not been run: no window was opened.
- Next: skinning on the card (upload bone matrices, not vertices); cascades; a real sky model (`reference/sky`);
  ambient occlusion; a depth pre-pass and cheaper shadow filtering; a Vulkan or D3D `Gpu` layer; keyboard-held camera.
- Tests that draw live in `apps/viewer/render_tests.blood`: a library package could not provide `Gpu.Metal` in its own
  tests, an app can.

### Things that move, and places far from the middle

The steady picture is gathered from the last ones, so it has to know where each pixel was. The camera's own move comes from the depth
(`fs_motion`); whatever moves by itself is drawn over that with where it was in the last picture (`Renderer.movers`): people with their
last joints (`Palette.write`'s `before`), cars, doors. Without it they smear until they're near enough to be large.

Every shader puts a place on the screen with `on_screen`, which takes it from the eye first. The city is kilometres wide, and a matrix
that also holds the eye's place leaves depth wrong by centimetres: paint sank into roads and grass came up through them.


## One shader can grow too big

On 2026-12-28 walls and worn metal, each fine alone, gave black pictures together: the card stopped with a memory fault in the reflection
cube's pass. Neither the number of samplers nor the textures of the rust were at fault: with its textures taken out it still failed, and
with the code of the wear left out it didn't. We take it that the function had outgrown what the card keeps for one, though nothing says so
outright. Car paint, lacquer and lenses now have their own function, `fs_paint` (`Draw.Paint`), and `fs_main` and `fs_solid` don't hold it.
A new family of materials should have its own too.

`BG_DEBUG=1` names the pass in which the card gave up, and saving a picture fails once it has: before that, a script said "ok" to a black one.

## Lamps indoors

A room has an even light (`Scene.room_light`), and the six lamps nearest the viewer light their own rooms over that (`Scene.lamps`,
`lamp_light` in the shaders). They come from the buildings' own `.Lamp` blocks (`apps/town/lamps.blood`), are kept to the room's box so that
nothing shines through a wall, throw no shadows, and fade out before they are dropped for a nearer one. `lamps 0` in a script puts them
out; `without lamps` and `time against 60` say what they cost.

## What is hidden

What stands wholly behind other things isn't drawn (`engine/render/hidden.blood`). The small depth picture is boiled down to 96 by 60
tiles, each with the farthest depth in it, and the card hands them over a picture or two later (`Gpu.fetch`, `Gpu.fetched`); nobody waits.
A thing is left out if its box, let out by as far as the eye has come since and 25 cm more, is beyond every tile it covers. What the older
picture didn't show is always drawn. People need `Object.about`, for the card poses them and their mesh doesn't know where they are.
Shadows and the environment cube are drawn whole. `without hiding` in a script draws everything, to compare pictures or time.
