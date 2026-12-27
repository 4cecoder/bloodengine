# Reference projects

What Blood Engine ports from. `reference/fetch.sh` downloads each at the commit the port is based on; the
copies aren't in git.

| Folder | Project | Licence | We port |
|---|---|---|---|
| `cheetah/` | [PurrNet Cheetah](https://github.com/PurrNet/Cheetah) | MIT | All of the netcode, to `engine/core` and `engine/net`: see [PORTING.md](../docs/PORTING.md) |
| `gnm/` | [Google GNM](https://github.com/google/GNM) | Apache 2.0, code and model weights | The head and body models, to `engine/human` |
| `cheetah/packages/box3d` | [Box3D](https://github.com/erincatto/box3d) 0.1, with Cheetah's changes | MIT | Physics, compiled as C and called from `engine/physics` |
| `jolt/` | [Jolt Physics](https://github.com/jrouwe/JoltPhysics) 5.7.0 | MIT | What Box3D lacks, first the ragdolls |
| `treegen/` | [TreeGen Studio](https://github.com/SamG-Coder/ProcThreeTree) 2.30.0 | MIT; its `src/studies` has a notice of its own | Trees, to `engine/trees` |

Left out of GNM: `gnm/prediction`, which fits heads to photos and video of real people.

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
