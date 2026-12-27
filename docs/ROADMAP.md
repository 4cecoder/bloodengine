# Roadmap

What Blood Engine is going to have, and where each part comes from. Names in `code` are folders of
[reference/](../reference/README.md), whose licences allow porting. The order within a table is the order of work.

The game it's for: a beautiful world where you can't tell who is a player and who isn't. So a player's hands and an
NPC's mind steer the same body through the same few inputs (where to go, what to look at, what to do, what to say), and
glances, blinks, gait, hesitation and talk come from the body, the same for both. Nothing sent over the network says
which is which either.

Everything that affects play runs the same on every machine, since the netcode depends on it. Looks (cloth folds, jiggle,
sweat, hair) may differ, and run on the graphics card where they can.

## People

| Part | State | From |
|---|---|---|
| Body, face, 383 expressions, moods, blinks, breathing | Works: `engine/human`, `engine/life` | Google GNM |
| Eyes: iris, cornea, pupil size, colours, slits | Works: `engine/render/eye.blood` | Ours |
| Skin: tone, blood, pores, sweat from a sheen to running drops | Next | `neural-shaders` |
| Eyebrows, lashes, lips, nails | Next, with the skin | `neural-shaders` |
| Clothes: fitted ones, then cloth that hangs and swings | Cloth in progress | `nedo`, `tiny-nedo`, `open-cloth-sim` |
| Hair in strands | After the cloth: they share contact with the body | `strand-hair`, `tressfx`, `neural-shaders` |
| Ragdolls, then active ones that stagger, brace and get up | After joints | `jolt`, `emil-ragdoll` |
| Soft bodies: muscle and fat that move a little after the bones | After ragdolls | `physx`, `newton` |
| Lip sync and speech | Later | `rhubarb`, `audio2face` |
| Better walking, turning and stopping | Later | `motion-matching`, `motionbricks`, `ardy` |

## A living world

| Part | State | From |
|---|---|---|
| Finding the way: walkable ground, paths, crowds that step aside | Next | `recast` |
| Minds: needs, habits, memory, who they like, and what each place and thing lets them do | Next | `behavior-tree`, and ours |
| Talk: anyone can start one with anyone, players too; faces and eyes follow it | With the minds | `engine/life`, `engine/ik` |
| Director: watches the whole world, sets the pace, sends people and events where the story needs them | On top of the minds | Ours |
| Thinking less far away: near people every tick, far ones now and then, the furthest as numbers only | From the first day of the minds | Ours |

## Places

| Part | State | From |
|---|---|---|
| Trees: 406 kinds | Works: `engine/trees`. Bark and leaf pictures, distant versions and more kinds to come | TreeGen |
| Terrain to sketch with: shape, erosion and rivers in moments | Next | `terraforge`, `geotransport`, `rivers`, `fast-noise` |
| Grass and scattering | After the terrain | `grass` |
| Inside and outside: rooms joined by openings, which decide what is drawn, lit, heard and simulated | After the terrain | `occlusion`, `steam-audio` |
| Doors, drawers and gates | After hinge joints | Box3D |
| Towns and buildings | Later | `city-tour`, `city-gpu`, `wfc` |

## Water, fire and smoke

| Part | State | From |
|---|---|---|
| Sea, lakes and rivers: waves on a surface, with floating and wakes | Next | `web-ocean`, `ocean-waves`, `wavelets` |
| Liquid that pours and splashes, only near the camera | After the surface | `fluid`, `flip-sph`, `fast-vem` |
| Fire and smoke | After compute on the card | `fire`, `tiny-nedo` |

## Physics and vehicles

| Part | State | From |
|---|---|---|
| Rigid bodies, stacks, bullets | Works: `engine/physics` | Box3D |
| Sleep, hinges, ball joints, ray casts | In progress | Box3D |
| Vehicles: wheels, suspension, tyres, engine; getting in and out | After joints | `jolt`, `off-road` |

## Drawing

| Part | State | From |
|---|---|---|
| Window, materials, sun, soft shadows, sky, on Metal | Works: `engine/gfx`, `engine/render` | Ours |
| Drawing on the processor, for tests and servers | In progress | VROOOM |
| Compute shaders | In progress, with the cloth | Ours |
| Textures, skinning on the card, shadows to the horizon, ambient occlusion | Next | `xegtao` |
| Vulkan, for Windows and Linux | After compute | `iso-native` |
| Millions of triangles, light that bounces | Later | `nanite-webgpu`, `cluster-lod`, `kajiya`, `surface-cascades` |

## Netcode

See [PORTING.md](PORTING.md).
