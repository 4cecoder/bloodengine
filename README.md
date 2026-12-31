<p align="center">
  <img src="docs/pictures/hero.jpg" alt="Evening on the beach at Barra da Tijuca: people on the sand and on a mosaic promenade, two palms, and towers in low sun, drawn by the engine" width="860">
</p>

# Blood Engine

[![Checks on Linux and macOS](https://github.com/4cecoder/bloodengine/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/4cecoder/bloodengine/actions/workflows/check.yml)
[![MIT licence](https://img.shields.io/badge/licence-MIT-dc1f3a)](LICENSE)

**A free, open source 3D engine for believable people and places. It is multiplayer from the start and written in
[Blood](https://github.com/anomalyco/blood).**

The first game made with it is set in a seaside part of Rio de Janeiro. You can walk around it, and the goal is that you can't tell the
players from the locals.

[Make your own two-player game](docs/start/MAKE_A_GAME.md) with `tools/new night_walk`.

<table>
  <tr>
    <td><img src="docs/pictures/sunset.jpg" alt="Two people on the red cycle path at sunset, a woman in a straw hat sitting on the verge"></td>
    <td><img src="docs/pictures/coast.jpg" alt="The coast from the air: waves, the beach, towers and mountains"></td>
  </tr>
  <tr>
    <td><img src="docs/pictures/dusk.jpg" alt="The promenade at dusk with lit windows and a street lamp"></td>
    <td><img src="docs/pictures/rooftop.jpg" alt="A hotel roof terrace with sofas, looking along the coast into the evening sun"></td>
  </tr>
</table>

Every picture is straight from the engine, only cropped. All of them show work in progress.

**What works today**

- A town to walk around in, with a beach, a hotel, a hospital and a shopping mall
- People with faces, hair, clothes and everyday behaviour: they walk, chat, sit down and have a drink
- Physics for objects, joints, cloth and hair
- Realistic light, shadows, sky and weather
- Cars, buses, bicycles and boats
- Scripts that play the game and take pictures, for testing and for AI coding agents

**What is still to come:** online matches between real players, a packaged download, Linux proven on real desktops, Windows, a visual editor, and a guide to
making your own game. The [roadmap](docs/project/ROADMAP.md) has the details.

It runs on a Mac with Apple silicon. On Linux it now draws with Vulkan and opens a window through SDL3, but that has only been tried on a
compositor with no monitor, and its sound has never been heard: see [VULKAN.md](docs/engine/VULKAN.md#a-window-and-sound). It is early, so expect rough edges. If you like where it is going,
[a star on GitHub](https://github.com/4cecoder/bloodengine) helps others find it.

## Quick start

New to this? [Your first 10 minutes](docs/start/GETTING_STARTED.md) explains each step. In short:

```sh
curl -fsSL https://blood-lang.org/install.sh | sh   # Installs Blood, the language: see https://github.com/anomalyco/blood
export PATH="$HOME/.blood/bin:$PATH"
git clone https://github.com/4cecoder/bloodengine && cd bloodengine
blood run loopback_demo.main                        # Plays two machines over a bad connection and checks they agree
```

Then try the tests and the demos with people in them:

```sh
blood test                              # Runs every test

tools/human/build.sh                    # Once: downloads the human models, 170 MB
blood run --release viewer.main         # Opens a window with someone walking. Drag to look around, F for the face
```

## Docs

- [Your first 10 minutes](docs/start/GETTING_STARTED.md)
- [FAQ and good first things to try](docs/start/FAQ.md)
- [All docs, by topic](docs/README.md), also on the [website](https://4cecoder.github.io/bloodengine/)
- [Roadmap](docs/project/ROADMAP.md) and [releases](docs/project/RELEASES.md)
- [Contributing](CONTRIBUTING.md)

## What is in the folders

The whole repository is mapped in [CONTRIBUTING.md](CONTRIBUTING.md#where-things-are). Here are the engine packages.

### Netcode and engine core

| Folder | What it holds |
|---|---|
| `engine/core` | Hashes, random numbers, deterministic math, entity keys: what machines must agree on |
| `engine/net` | Addresses, wire formats, the loopback network |
| `engine/state` | Pages of game state, and deltas that send only what changed |
| `engine/physics` | Rigid bodies, exactly as Box3D moves them, with joints, sleep and ray casts: see [docs/engine/PHYSICS.md](docs/engine/PHYSICS.md) |
| `engine/raster` | Draws triangles without a graphics card, the same on every machine: see [docs/engine/RASTER.md](docs/engine/RASTER.md) |

### People

| Folder | What it holds |
|---|---|
| `engine/human` | People of any shape, face and pose: see [docs/people/HUMAN.md](docs/people/HUMAN.md) |
| `engine/anim` | Animation clips, blended and layered: see [docs/people/ANIMATION.md](docs/people/ANIMATION.md) |
| `engine/ik` | Feet on any ground, eyes and head that follow, hands that reach: see [docs/people/ANIMATION.md](docs/people/ANIMATION.md) |
| `engine/cloth` | Cloth that can't pass through a body or itself; on the processor so far, so a reference and not yet fast: see [docs/people/CLOTH.md](docs/people/CLOTH.md) |
| `engine/life` | What makes people seem alive: moods, blinks, breathing, small eye movements, walk to sprint |
| `engine/mind` | What people know, want, decide and say, alone and in teams; partly done: see [docs/people/MIND.md](docs/people/MIND.md) |
| `engine/crowd` | Many people at once, skinned on the graphics card; partly done: see [docs/people/CROWD.md](docs/people/CROWD.md) |
| `engine/sound` | Footsteps made from numbers for eight kinds of floor, a mixer and room echo: see [docs/engine/SOUND.md](docs/engine/SOUND.md) |
| `engine/people` | People on foot: ways through a whole building, doors, lifts, queues and crowds: see [docs/people/PEOPLE.md](docs/people/PEOPLE.md) |

### Drawing

| Folder | What it holds |
|---|---|
| `engine/light` | Sun, sky and lamps in real units, light that bounces through a building's rooms, and a path tracer to check them by: see [docs/engine/LIGHTING.md](docs/engine/LIGHTING.md) |
| `engine/gfx` | A window and the graphics card, on Metal so far: see [docs/engine/RENDERING.md](docs/engine/RENDERING.md) |
| `engine/render` | Meshes, materials, eyes, skin that sweats, sun, soft shadows and sky, on top of `gfx` |

### Land, plants and buildings

| Folder | What it holds |
|---|---|
| `engine/place` | Buildings in 3D from a text file, storey on storey, with [doors, windows, blinds and lifts of many kinds](docs/engine/BUILDING.md), and walking about in them |
| `engine/shape` | An architect's kit: curved walls, arches, vaults, shells, stairs and ramps, and 15 kinds of building from Rio grown from a seed: see [docs/engine/SHAPES.md](docs/engine/SHAPES.md) |
| `assets/world/mall.txt` | A big shopping mall on the real outline of BarraShopping: five storeys, 150 shops, a food court and a car park; made by `tools/world/mall.py`, see [docs/game/MALL.md](docs/game/MALL.md) |
| `engine/land` | The real land of Barra da Tijuca: heights, rock, forest, streams, bridges and water pipes: see [docs/game/LAND.md](docs/game/LAND.md) |
| `engine/trees` | 406 kinds of tree, grown from a seed exactly as TreeGen grows them: see [docs/engine/TREES.md](docs/engine/TREES.md) |
| `engine/plants` | 21 plants of Rio de Janeiro (palms, trees, ferns, bromeliads, bamboo), four levels of detail each, with scatter by habitat and a wind reference: see [docs/game/PLANTS.md](docs/game/PLANTS.md) |

### Vehicles

| Folder | What it holds |
|---|---|
| `engine/drive`, `engine/traffic` | Cars, buses, bikes and boats with tyres, springs and hulls, and thousands of commuters on Rio's own roads: see [docs/game/DRIVING.md](docs/game/DRIVING.md) |

### Apps and tools

| Folder | What it holds |
|---|---|
| `reference/` | The projects we port from, fetched by `reference/fetch.sh` |
| `apps/` | Runnable demos (`apps/plants_demo` draws every plant to a picture, offscreen) |
| `tools/golden` | Runs Cheetah's C code to generate the tests the port must pass |
| `tools/human` | Builds the human models from Google's weights, and the tests from Google's code |
| `tools/anim` | Fits Quaternius's CC0 clips and Carnegie Mellon's recorded walks and runs to the body |
| `tools/life` | Makes the test data for `engine/life`, and draws its pictures |
| `game/streets` | The paving of Rio's survey, found by the point under it |
| `game/land` | The ground of the map as it is walked on |
| `game/bridges` | The survey's ways made into bridges that clear what is under them: see [docs/game/BRIDGES.md](docs/game/BRIDGES.md) |
| `game/furniture` | The shapes of what stands on Barra's pavements and sand |
| `game/facades` | How a house's or a block's front and roof are built from its lot |
| `apps/town` | The hospital and its campus, to walk about in, with a script to play it by: see [docs/start/HARNESS.md](docs/start/HARNESS.md) |
| `tools/live` | Plays the game and puts each saved change into it while it runs: see [docs/start/LIVE.md](docs/start/LIVE.md) |
| `tools/world` | Lays out the hospital, all 13 levels of it, checks that every room can be reached, and lays out the roads, garages, lots and buildings round it |

Versions and what is in each: [docs/project/RELEASES.md](docs/project/RELEASES.md).

## Licence

Blood Engine is [MIT licensed](LICENSE). Parts of it are ported from other projects, which keep their own licences:

| Project | What came from it | Licence |
|---|---|---|
| PurrNet Cheetah | Netcode, game state, deterministic math | [MIT](licenses/PurrNet-Cheetah-MIT.txt) |
| osm2streets | Sidewalk inference adapted from osm2lanes/src/algorithm.rs | [Apache 2.0](licenses/osm2streets-Apache-2.0.txt) |
| Google GNM | The human models and their code | [Apache 2.0](licenses/Google-GNM-Apache-2.0.txt) |
| MakeHuman | The toes, from its body mesh | [CC0](licenses/MakeHuman-assets-CC0-1.0.txt) |
| NeuralShaders | Skin, sweat and water on it | [Apache 2.0](licenses/NeuralShaders-Apache-2.0.txt) |
| VROOOM | The rasterizer in `engine/raster` | [Apache 2.0](licenses/VROOOM-Apache-2.0.txt) |
| [Bloodshot](https://github.com/anomalyco/bloodshot) | Cloth contact, hair and speech animation | [MIT](licenses/Bloodshot-MIT.txt) |
| NeDO | Cloth, and the weights of its network | [Apache 2.0](licenses/NeDO-Apache-2.0.txt) |
| Warp | Two routines in the cloth | [Apache 2.0](licenses/Warp-Apache-2.0.txt) |
| [Bloodshot](https://github.com/anomalyco/bloodshot) | Movement mechanics, contact scoring, swept collision and prop fracture | [MIT](licenses/Bloodshot-MIT.txt) |
| Box3D | Physics | [MIT](licenses/Box3D-MIT.txt) |
| [Bloodshot](https://github.com/anomalyco/bloodshot) | Parts of simulation, materials and shapes, as each file says | [MIT](licenses/Bloodshot-MIT.txt) |
| NASA HEASARC BSC5P | 300 brightest stars | [Public-domain catalogue facts](licenses/BSC5P.txt) |
| OpenStreetMap | The outline of the hospital and what stands round it, in `assets/world` | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), © OpenStreetMap contributors |
| OpenStreetMap | Barra's coast, water and roads in `assets/world/land.*` | © OpenStreetMap contributors, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) |
| [Bloodshot](https://github.com/anomalyco/bloodshot) | Building profile offsets, extrusion and tree wind | [MIT](licenses/Bloodshot-MIT.txt) |
| OpenStreetMap | Directed roads and commuter routes in `assets/world/traffic.bin` | © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) |
| OpenStreetMap | Building footprints, infill and street surfaces in `assets/world/city.bin`, `assets/world/streets.bin`, `assets/world/clearance.bin` and `assets/world/yards.bin` (adapted database) | © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) |
| OpenStreetMap | Building footprints, infill and street surfaces in `assets/world/city.bin`, `assets/world/streets.bin`, `assets/world/clearance.bin`, `streets.grade` and the [street CSVs](docs/game/STREETS.md) (adapted database) | © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) |
| OpenStreetMap | What the land is used for and its playing fields, in `assets/world/landuse.bin` (adapted database, baked by `tools/world/landuse.py`) | © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) |
| Copernicus WorldDEM-30 | Rio's heights, adapted, in `assets/world/land.bin` | [GLO-30 licence](licenses/Copernicus-GLO-30.pdf) and [required notices](docs/game/LAND.md#sources) |
| Khronos PBR Neutral | The tone curve in `engine/light` | [Apache 2.0](licenses/Khronos-ToneMapping-Apache-2.0.txt) |
| [SDL 3](https://github.com/libsdl-org/SDL) | The window and sound on Linux: loaded while running, not copied | [zlib](licenses/SDL3-Zlib.txt) |
| Anton, Open Mono | The fonts of the website in `site/`, copied from the [Blood project](https://github.com/anomalyco/blood)'s site files (Open Mono is built on Iosevka by Renzhi Li) | [SIL OFL 1.1](site/vendor/landing-base/public/fonts/anton-OFL.txt), [Open Mono notes](site/vendor/landing-base/public/fonts/OpenMono-OFL.txt) |
