# Reference projects

What Blood Engine ports from. `reference/fetch.sh` downloads each at the commit the port is based on; the
copies aren't in git.

| Folder | Project | Licence | We port |
|---|---|---|---|
| `cheetah/` | [PurrNet Cheetah](https://github.com/PurrNet/Cheetah) | MIT | All of the netcode, to `engine/core` and `engine/net`: see [PORTING.md](../docs/project/PORTING.md) |
| `gnm/` | [Google GNM](https://github.com/google/GNM) | Apache 2.0, code and model weights | The head and body models, to `engine/human` |
| `cheetah/packages/box3d` | [Box3D](https://github.com/erincatto/box3d) 0.1, with Cheetah's changes | MIT | The core of the physics, to `engine/physics` |
| `jolt/` | [Jolt Physics](https://github.com/jrouwe/JoltPhysics) 5.7.0 | MIT | What Box3D lacks, on the same solver: ragdolls first, then characters and vehicles |
| `treegen-native/` | [TreeGen, native](https://github.com/SamG-Coder/treegen-native) | MIT | Trees and plants, to `engine/trees`. C++ that its author tests against the original |
| `treegen/` | [TreeGen Studio](https://github.com/SamG-Coder/ProcThreeTree) 2.30.0 | MIT; its `src/studies` has a notice of its own | What the native one leaves out: levels of detail, wind, growth |
| `vrooom/` | [VROOOM](https://github.com/google/vrooom), Google | Apache 2.0 | Drawing on the processor, with no graphics card, to `engine/raster`: triangles, depth, textures. Not its Vulkan driver, which needs a compiler that writes machine code while it runs |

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
| `iso-native/` | [iso-native](https://github.com/SamG-Coder/iso-native) | MIT | A small, readable engine on raw Vulkan, with ray tracing: the guide for a Vulkan layer under `be.gfx` |
| `nanite-webgpu/` | [Nanite WebGPU](https://github.com/Scthe/nanite-webgpu) | MIT | Another take on Unreal's Nanite, well explained |
| `occlusion/` | [Masked Occlusion Culling](https://github.com/GameTechDev/MaskedOcclusionCulling), Intel | Apache 2.0 | Skipping what is hidden, like Umbra |
| `fsr2/` | [FSR 2](https://github.com/GPUOpen-Effects/FidelityFX-FSR2), AMD | MIT | Drawing small and scaling up sharply, like DLSS |
| `material-maker/` | [Material Maker](https://github.com/RodZill4/material-maker) | MIT | Surfaces made from nodes, like Substance Designer |
| `effekseer/` | [Effekseer](https://github.com/effekseer/Effekseer) | MIT | Sparks, magic and other particle effects, like PopcornFX |
| **Hair, cloth, water, destruction** | | | |
| `tressfx/` | [TressFX](https://github.com/GPUOpen-Effects/TressFX) | MIT | Hair movement |
| `strand-hair/` | [Frostbitten hair](https://github.com/Scthe/frostbitten-hair-webgpu) | MIT | Drawing hair strand by strand |
| `avbd/` | [AVBD](https://github.com/savant117/avbd-demo3d) | MIT | A newer solver for stacks, joints and soft bodies: compare with Box3D's |
| `opencloth/` | [OpenCloth](https://github.com/mmmovania/opencloth) | BSD 2-Clause | Many cloth methods side by side |
| `physx/` | [PhysX and Blast](https://github.com/NVIDIA-Omniverse/PhysX) | BSD 3-Clause | Breaking things (Blast); vehicles and joints to compare with |
| `newton/` | [Newton](https://github.com/newton-physics/newton) | Apache 2.0 | Physics on the GPU |
| `fluid/` | [WebGPU Ocean](https://github.com/matsuoka-601/WebGPU-Ocean) | MIT | Splashing water from particles |
| `ocean-waves/`, `web-ocean/` | [GodotOceanWaves](https://github.com/2Retr0/GodotOceanWaves), [web-ocean](https://github.com/Noniv/web-ocean) | MIT | Open sea |
| `rivers/` | [Mountain River](https://github.com/SamG-Coder/MountainRIver) | MIT | Rivers and waterfalls that flow round rocks |
| `fire/` | [Real Fire](https://github.com/SamG-Coder/RealFireThreeJS) | MIT | Fire and smoke, simulated and drawn as a volume, like EmberGen. Small: about 600 lines |
| `splish/` | [SPlisHSPlasH](https://github.com/InteractiveComputerGraphics/SPlisHSPlasH) | MIT | Many kinds of liquid, to compare with |
| `ppf-contact/` | [ZOZO's contact solver](https://github.com/st-tech/ppf-contact-solver) | Apache 2.0; its Blender add-on is GPL and not fetched | Cloth that never passes through itself, like Marvelous Designer |
| `off-road/` | [Aussie Outback 4x4](https://github.com/SamG-Coder/aussie-outback-4x4) | MIT | A truck with low range and lockers, ruts and mud |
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
| `human-gen/` | [HumanGenProc](https://github.com/SamG-Coder/HumanGenProc) | MIT; some formulas from NumPy, BSD 3-Clause | Skin, muscle, bone and hair by code, to go with GNM |
| `mhr/` | [Momentum Human Rig](https://github.com/facebookresearch/MHR), Meta | Apache 2.0 | A second full human model, with levels of detail: compare with GNM |
| `audio2face/` | [Audio2Face-3D SDK](https://github.com/NVIDIA/Audio2Face-3D-SDK), NVIDIA | MIT, code only; the models have their own licence | Faces that speak from sound |
| `rhubarb/` | [Rhubarb Lip Sync](https://github.com/DanielSWolf/rhubarb-lip-sync) | MIT | Mouth shapes from speech without a neural network, like FaceFX |
| `mimickit/` | [MimicKit](https://github.com/xbpeng/MimicKit) | Apache 2.0 | Training bodies that balance and stumble by themselves, like Euphoria |
| `england-rpg/` | [EnglandRPG](https://github.com/SamG-Coder/EnglandRPG) | MIT, code only; its art and data have notices | A whole role-playing game in Rust and Vulkan: villagers, cloth, combat, falls |
| **Worlds** | | | |
| `fast-noise/` | [FastNoiseLite](https://github.com/Auburn/FastNoiseLite) | MIT | Noise for terrain |
| `erosion/` | [Terrain erosion](https://github.com/dandrino/terrain-erosion-3-ways) | MIT | Rivers and worn mountains |
| `wfc/`, `markov-junior/` | [Wave Function Collapse](https://github.com/mxgmn/WaveFunctionCollapse), [MarkovJunior](https://github.com/mxgmn/MarkovJunior) | MIT | Towns and rooms from rules or an example |
| `infinigen/` | [Infinigen](https://github.com/princeton-vl/infinigen) | BSD 3-Clause; some folders have notices | Whole landscapes and houses, made in Blender |
| `terraforge/` | [TerraForge3D](https://github.com/Jaysmito101/TerraForge3D) | MIT | Landscapes from nodes with erosion on the GPU, like Gaea and World Machine |
| `city-tour/` | [City Tour](https://github.com/jstrait/city-tour) | MIT | A road network that follows the land, lots and buildings, like CityEngine |
| `city-gpu/` | [Stratum](https://github.com/SamG-Coder/stratum) | MIT | A city made and drawn on the GPU |
| `smart-core/` | [Smart Core](https://github.com/SamG-Coder/SmartCore) | MIT | Endless land with drainage, lawns, clouds, and houses with roofs and joinery |
| `manifold/` | [Manifold](https://github.com/elalish/manifold) | Apache 2.0 | Cutting and joining solid shapes without cracks |
| `coacd/` | [CoACD](https://github.com/SarahWeiii/CoACD) | MIT | Splitting any shape into simple ones for physics |
| `xatlas/` | [xatlas](https://github.com/jpcy/xatlas) | MIT | Unfolding meshes so textures fit |
| **Sound, menus and files** | | | |
| `steam-audio/` | [Steam Audio](https://github.com/ValveSoftware/steam-audio) | Apache 2.0 | Sound that echoes and is blocked by walls |
| `miniaudio/` | [miniaudio](https://github.com/mackron/miniaudio) | Public domain or MIT-0 | Playing sound, in C Blood can call |
| `cgltf/` | [cgltf](https://github.com/jkuhlmann/cgltf) | MIT | Loading glTF models |
| `rmlui/` | [RmlUi](https://github.com/mikke89/RmlUi) | MIT | Menus and HUDs from HTML and CSS, like Scaleform |
| `msdfgen/` | [msdfgen](https://github.com/Chlumsky/msdfgen) | MIT | Text that stays sharp at any size |
| **People: skin, eyes, falling** | | | |
| `neural-shaders/` | [NeuralShaders](https://github.com/DragonLord1998/NeuralShaders) | Apache 2.0 | Skin coloured by melanin and blood, pores, goosebumps, sweat that beads and runs, wet skin, lips, nails, lashes, hair |
| `emil-ragdoll/` | [EMIL](https://github.com/temabot41-dev/emil-ragdoll) | MIT; `third_party`, left out, has its own | A ragdoll with muscles that balances, staggers, braces and shields itself |
| **Papers of 2025 and 2026, with code** | | | |
| `nedo/` | [NeDO](https://github.com/zhojyu/nedo), December 2026 | Apache 2.0, weights included | Cloth solved by a small network, with nothing passing through anything. To `engine/cloth` |
| `tiny-nedo/` | [TinyNeDO](https://github.com/wrong-nebula/tinyNeDO) | Apache 2.0 | The same on a web page's graphics card, with soft bodies, tearing and smoke |
| `newton-neural/` | [Newton Neural](https://github.com/newton-physics/newton-neural) | Apache 2.0 | NeDO inside NVIDIA's Newton, with rigid bodies |
| `fast-collision/` | [Fast Collision Detection](https://github.com/LuckyIYI/fast-collision-detection) | MIT | Cloth finding itself, in Metal |
| `avbd-web/` | [three-avbd](https://github.com/sbobyn/three-avbd) | MIT | Augmented Vertex Block Descent (SIGGRAPH 2025) in compute shaders |
| `open-cloth-sim/` | [openClothSim](https://github.com/ig-shadow-walker/openClothSim) | Apache 2.0 | Skirts, robes and coats on game characters |
| `mpm-lite/` | [MPM Lite](https://github.com/f1shel/mpm-lite), SIGGRAPH 2026 | Apache 2.0 | Snow, sand and mud with fewer sums |
| `fast-vem/` | [Fast VEM Fluid](https://github.com/oliver-zrz-cyber/FastVEM-Code), SIGGRAPH 2026 | Apache 2.0 | Liquid round awkward shapes |
| `gaussian-fluids/` | [Gaussian Fluids](https://github.com/xjr01/Gaussian-Fluids-Code) | MIT | Swirls without a grid. Slow: for baking |
| `geotransport/` | [Stochastic Geomorphological Transport](https://github.com/erosiv/geotransport) | MIT | Erosion that makes real-looking valleys |
| `ardy/` | [ARDY](https://github.com/nv-tlabs/ardy), NVIDIA | Code Apache 2.0; its weights aren't fetched, so check theirs | Movement made up as it goes, by where a character should be |
| `unirig/` | [UniRig](https://github.com/VAST-AI-Research/UniRig), SIGGRAPH 2025 | Code MIT; check the weights | Bones for any creature's mesh, as a tool |
| **Water, more** | | | |
| `wavelets/` | [Water Surface Wavelets](https://github.com/lecopivo/WaterSurfaceWavelets) | MIT | Waves that go round rocks and boats |
| `flip-sph/` | [Fluid](https://github.com/jeantimex/fluid) | MIT | Splashing liquid in compute shaders: SPH and FLIP |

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
