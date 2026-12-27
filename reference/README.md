# Reference projects

What Blood Engine ports from. `reference/fetch.sh` downloads each at the commit the port is based on; the
copies aren't in git.

| Folder | Project | Licence | We port |
|---|---|---|---|
| `cheetah/` | [PurrNet Cheetah](https://github.com/PurrNet/Cheetah) | MIT | All of the netcode, to `engine/core` and `engine/net`: see [PORTING.md](../docs/PORTING.md) |
| `gnm/` | [Google GNM](https://github.com/google/GNM) | Apache 2.0, code and model weights | The head and body models, to `engine/human` |
| `cheetah/packages/box3d` | [Box3D](https://github.com/erincatto/box3d) 0.1, with Cheetah's changes | MIT | The core of the physics, to `engine/physics` |
| `jolt/` | [Jolt Physics](https://github.com/jrouwe/JoltPhysics) 5.7.0 | MIT | What Box3D lacks, on the same solver: ragdolls first, then characters and vehicles |
| `treegen-native/` | [TreeGen, native](https://github.com/SamG-Coder/treegen-native) | MIT | Trees and plants, to `engine/trees`. C++ that its author tests against the original |
| `treegen/` | [TreeGen Studio](https://github.com/SamG-Coder/ProcThreeTree) 2.30.0 | MIT; its `src/studies` has a notice of its own | What the native one leaves out: levels of detail, wind, growth |

Left out of GNM: `gnm/prediction`, which fits heads to photos and video of real people.

## Next to port from

Only source code is downloaded. Clips, trained models and art in these projects often have other licences.

| Folder | Project | Licence | What for |
|---|---|---|---|
| **Graphics** | | | |
| `wgpu/` | [wgpu](https://github.com/gfx-rs/wgpu) | Apache 2.0 or MIT | How to drive Metal, Vulkan and D3D12 behind one interface like Blood's `gpu` package |
| `sokol/` | [Sokol](https://github.com/floooh/sokol) | Zlib | Window, input and graphics in small C headers Blood can call |
| `solstice/` | [Solstice](https://github.com/SamG-Coder/solstice) | MIT | Detail that scales itself and bounced light, like Unreal's Nanite and Lumen; clouds and night sky |
| `meshoptimizer/` | [meshoptimizer](https://github.com/zeux/meshoptimizer) | MIT | Simplifying and splitting meshes |
| `cluster-lod/` | [NVIDIA cluster LOD builder](https://github.com/nvpro-samples/nv_cluster_lod_builder) | Apache 2.0 | Seamless detail levels, a second opinion on Solstice |
| `tinybvh/` | [tinybvh](https://github.com/jbikker/tinybvh) | MIT | Fast ray casts |
| `surface-cascades/` | [Surface cascades](https://github.com/aevyrie/surface-cascades) | Apache 2.0 or MIT | Bounced light without noise, December 2026 |
| `src-dgi/` | [Surfel Radiance Cascades](https://github.com/mxcop/src-dgi) | MIT | The same idea with surface points |
| `kajiya/` | [kajiya](https://github.com/EmbarkStudios/kajiya) | Apache 2.0 or MIT | Bounced light with ray tracing hardware |
| `xegtao/` | [XeGTAO](https://github.com/GameTechDev/XeGTAO) | MIT | Soft contact shadows |
| `sky/` | [Sky Atmosphere](https://github.com/sebh/UnrealEngineSkyAtmosphere) | MIT | Sky and haze |
| `tree-impostors/` | [SmartImposter](https://github.com/SamG-Coder/SmartImposter) | MIT | Forests of far-off trees |
| `spark/` | [Spark](https://github.com/sparkjsdev/spark), World Labs | MIT | Gaussian splats: file formats, sorting, detail levels and drawing |
| `spz/` | [SPZ](https://github.com/nianticlabs/spz) | MIT | Small splat files |
| **Hair, cloth, water, destruction** | | | |
| `tressfx/` | [TressFX](https://github.com/GPUOpen-Effects/TressFX) | MIT | Hair movement |
| `strand-hair/` | [Frostbitten hair](https://github.com/Scthe/frostbitten-hair-webgpu) | MIT | Drawing hair strand by strand |
| `avbd/` | [AVBD](https://github.com/savant117/avbd-demo3d) | MIT | A newer solver for stacks, joints and soft bodies: compare with Box3D's |
| `opencloth/` | [OpenCloth](https://github.com/mmmovania/opencloth) | BSD 2-Clause | Many cloth methods side by side |
| `physx/` | [PhysX and Blast](https://github.com/NVIDIA-Omniverse/PhysX) | BSD 3-Clause | Breaking things (Blast); vehicles and joints to compare with |
| `newton/` | [Newton](https://github.com/newton-physics/newton) | Apache 2.0 | Physics on the GPU |
| `fluid/` | [WebGPU Ocean](https://github.com/matsuoka-601/WebGPU-Ocean) | MIT | Splashing water from particles |
| `ocean-waves/`, `web-ocean/` | [GodotOceanWaves](https://github.com/2Retr0/GodotOceanWaves), [web-ocean](https://github.com/Noniv/web-ocean) | MIT | Open sea |
| `grass/` | [GodotGrass](https://github.com/2Retr0/GodotGrass) | MIT | Grass blade by blade |
| **People** | | | |
| `motion-matching/` | [Learned Motion Matching](https://github.com/orangeduck/Motion-Matching) | MIT, code only | Movement picked from recorded clips every few frames |
| `env-motion-matching/` | [Environment-aware Motion Matching](https://github.com/UPC-ViRVIG/Environment-aware-Motion-Matching) | MIT, code only | The same, minding obstacles and crowds |
| `motionbricks/` | [MotionBricks](https://github.com/NVlabs/motionbricks), NVIDIA, SIGGRAPH 2026 | Apache 2.0, code only | Movement made by a neural network while the game runs |
| `kimodo/` | [Kimodo](https://github.com/nv-tlabs/kimodo), NVIDIA | Apache 2.0, code only | A tool for making clips from text |
| `ozz/` | [ozz-animation](https://github.com/guillaumeblanc/ozz-animation) | MIT | Compact clips, fast blending |
| `dem-bones/` | [Dem Bones](https://github.com/electronicarts/dem-bones), EA | BSD 3-Clause | Turning simulated shapes into bones |
| `recast/` | [Recast and Detour](https://github.com/recastnavigation/recastnavigation) | Zlib | Finding ways through a level, and crowds |
| `behavior-tree/` | [BehaviorTree.CPP](https://github.com/BehaviorTree/BehaviorTree.CPP) | MIT | What characters decide to do |
| **Worlds** | | | |
| `fast-noise/` | [FastNoiseLite](https://github.com/Auburn/FastNoiseLite) | MIT | Noise for terrain |
| `erosion/` | [Terrain erosion](https://github.com/dandrino/terrain-erosion-3-ways) | MIT | Rivers and worn mountains |
| `wfc/`, `markov-junior/` | [Wave Function Collapse](https://github.com/mxgmn/WaveFunctionCollapse), [MarkovJunior](https://github.com/mxgmn/MarkovJunior) | MIT | Towns and rooms from rules or an example |
| `infinigen/` | [Infinigen](https://github.com/princeton-vl/infinigen) | BSD 3-Clause; some folders have notices | Whole landscapes and houses, made in Blender |
| **Sound and files** | | | |
| `steam-audio/` | [Steam Audio](https://github.com/ValveSoftware/steam-audio) | Apache 2.0 | Sound that echoes and is blocked by walls |
| `miniaudio/` | [miniaudio](https://github.com/mackron/miniaudio) | Public domain or MIT-0 | Playing sound, in C Blood can call |
| `cgltf/` | [cgltf](https://github.com/jkuhlmann/cgltf) | MIT | Loading glTF models |

To add a project: check its licence covers what you need (models and art often have their own), pin a commit in
`fetch.sh`, add its licence to `licenses/`, and add a row here.

## Learn from or use, but don't copy

Licences checked 2026-12-27.

| Project | What we take | What we can't |
|---|---|---|
| [ActionForge](https://actionforge.app), the main reference for animation | Its features as a guide: clip layers, IK, retargeting, eight-way walks from one clip, ragdolls baked into clips. Its animation library, which is CC0, and what we export from it | Its code: "the app and its code are not open" |
| [Quaternius Universal Animation Library](https://quaternius.com/packs/universalanimationlibrary.html) [1 and 2](https://quaternius.com/packs/universalanimationlibrary2.html), where ActionForge's clips come from | Everything: CC0, with GLB files | |
| [RGB MoCap](https://github.com/toyxyz/toyxyz_RGBMocap), motion from ordinary video | Its own code, MIT. Its FBX and BVH exports, depending on the model that made them | ExMR, the model in its Model Manager, is non-commercial only. FlowHMR allows its motion in games we sell, but limits its weights to non-commercial work: ask its authors before relying on it |

### Tools for making assets

| Project | Use it for | Terms |
|---|---|---|
| [ZONOS3-Mini](https://github.com/Zyphra/ZONOS3-Mini) | Character voices. Runs on a Mac, and has a C++ version | Code MIT, weights Apache 2.0: fine for games we sell. Only clone a voice with its owner's permission |
| [TRELLIS Studio](https://github.com/yoslo59/TRELLIS-Studio) | Props and characters from pictures. The app is MIT and so is Microsoft's TRELLIS.2 | Not as it comes: all twelve profiles texture with FLUX.2 Klein 9B, whose weights are non-commercial |
| [MiniMax-H3-Image](https://huggingface.co/MiniMaxAI/MiniMax-H3-Image), and H3 Character Sheet Designer, which needs it | Nothing yet | The US, UK, EU and South Korea are excluded without written permission, and its pictures may not be used or shown there |
