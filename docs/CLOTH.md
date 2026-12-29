# Cloth: NeDO's solver, on the CPU

`engine/cloth` (`be.cloth`) is cloth for the engine: a triangle mesh that falls, drapes and slides on a body without
going through it. It ports **NeDO** (Neural Deformable Optimizer, Zhou et al.), which solves each step by running a
small graph network (96 wide, one block, 113,574 weights) a few dozen times as an optimiser, and truncating each move
so that no vertex can cross a triangle. NeDO and its checkpoint are Apache 2.0 (`licenses/NeDO-Apache-2.0.txt`); two
Warp routines are Apache 2.0 too (`licenses/Warp-Apache-2.0.txt`).

## State

- Done: the CPU solver, proven against NeDO's own code (below).
- **Not done: the GPU solver, compute in `engine/gfx`, and `apps/cloth_demo`.** Nothing there was started, so there are
  no pictures, no milliseconds a frame on the card and no cloth on the walking person yet. The CPU solver takes about 0.9 s
  a step on 81 vertices (30 iterations, a release build on an M1): it is a reference, not something to run a game on.

## What is in it

| File | What | Ported from (nedo/) |
|---|---|---|
| `mesh.blood` | rest shape, edges, hinges, shape matrices, masses, pins, rings of neighbours | `model.py`, `collision/topology.py`, `nn/network.py` |
| `energy.blood` | gradient of inertia, stretching, bending, gravity, body contact and friction, cloth contact and friction | `energy/kernels.py`, `energy/physical.py` |
| `contact.blood` | contact potential, friction work, closest points (triangle, edge to edge) | `energy/contact.py`, `collision/body.py`, Warp `intersect.h` |
| `separators.blood`, `truncate.blood` | divide and truncate: planes between each pair, how far each vertex may go | `collision/separators.py`, `collision/dat.py` |
| `detect.blood` | the contact search: a hashed grid, all pairs nearer than the query radius, not neighbours | stands in for `collision/counting.py` |
| `body.blood` | the body as spheres, capsules and a floor, and the planes they give | stands in for `collision/body.py` queries |
| `net.blood` | the network's forward pass and history | `nn/network.py` |
| `bundle.blood` | the `.becloth` reader (weights and test fixtures) | ours |
| `solver.blood` | predict, prepare, iterate, finish | `solver/solver.py` |

Everything uses `be.core` and `+ - * / sqrt` only: `exp`, `tanh` and `erf` are done in f64 from `be.core`, and a product
of two f32s is exact in f64 (that is how Warp's fused `diff_product` is reproduced), so every machine gets the same
bits.

Settings are NeDO's `config.yaml` (30 iterations, a step of 1/300 s, a query radius of 0.02 m, gamma 0.85). The network
was trained for those. Pinned vertices follow `Control.pins`. The body collider is **capsules and a floor**, not a closed
mesh: NeDO asks a mesh for the nearest point, its motion and its normal, and a capsule gives the same three things by
formula. A person is a set of capsules along the skeleton.

## The weights

`assets/cloth/nedo.becloth` (about 450 KB) is NeDO's `checkpoints/2026-12-08.pt`, converted by `tools/cloth/export.py`
(f32 tensors under their own names; format in `tools/cloth/becloth.py`). The checkpoint has no licence of its own; the
repository's README says NeDO is Apache 2.0. It was trained on HOOD, ContourCraft and VTO-Dataset garments, which have
their own terms: look at them before shipping a product made from it.

**tinyNeDO was not used.** `reference/tiny-nedo` is Apache 2.0, but its `weights/` folder is not in this checkout, so
its weights could be neither used nor checked. It is also a different network (a multigrid V-cycle, 32 wide).

## Proof

`tools/cloth/reference.py` runs NeDO's own code (PyTorch for the network, Warp on the CPU for the energy, separators and
truncation) on small meshes and writes the answers to `engine/cloth/fixtures/*.becloth`; `engine/cloth/cloth_tests.blood`
compares. The machine has no NVIDIA card, so `tools/cloth/original.py` replaces three things, none of them a formula: the
Triton contact search (every pair looked at, f64), the body (capsules), and the fused network (the plain PyTorch
`LearnedOptimizer`). Warp is 1.20.1 here and NeDO says 1.18.0; the edge-edge routine is the same in both.

Measured errors, and the limits the tests hold (about 1.5 times the measurement):

| What | Measured | Limit |
|---|---|---|
| Edges, hinges, neighbour lists, contact filters | identical | identical |
| Shape matrix, area, mass, bend weight (relative) | 1.1e-6, 1.0e-7, 8.5e-8, 0 | 2e-6, 2e-7, 2e-7, 1e-7 |
| Gradient: inertia, gravity, bending, body contact and friction (relative to the term's peak, at least 0.05) | 7.5e-8, 1.9e-8, 9.3e-9, 0 | 1.5e-7, 1e-7, 1e-7, 1e-7 |
| Gradient: stretching | 1.0e-5 | 2e-5 |
| Gradient: cloth contact and friction (about 1,150 pairs a sample) | 0 (bit for bit) | 1e-7 |
| Sum of all terms (relative to its peak) | 7.0e-7 | 1.2e-6 |
| Body planes (points, motion, normals) | 1.5e-8, 0, 1.2e-7 | 1e-7, 1e-7, 3e-7 |
| Contact pairs against NeDO's list | identical, 5 meshes | identical |
| Truncation, 3 cases, 50 to 72 vertices held | 0 (bit for bit) | 1e-7 |
| One network step, update (relative, at least 1e-6), 3 cases | 8.6e-5, 1.4e-5, 1.1e-5 | 1.5e-4 |
| Network: kept gradient, log scale | 0, 1.9e-6 | 1e-7, 4e-6 |
| silu, tanh, gelu | 1.2e-7, 6e-8, 9e-6 (PyTorch's own GELU loses digits) | 1.5e-5 |
| First step of a sheet on a sphere: guess, candidate, gradient, one iteration | 0, 0, 1.5e-7, 3e-8 | 1e-7, 1e-7, 3e-7, 1e-7 |
| 40 steps of a 9 by 9 sheet falling on a sphere over a floor, worst position, metres | 1.1e-4 | 2e-4 |

The frame error grows from 6e-8 at the first step to 7e-6 by step 30, and jumps to 1e-4 when the sheet lands (step 34 or
so): contact is a switch, and a few f32 ulps decide which side of it a vertex is on. That is 0.1 mm on a sheet half a metre
across, and it does not grow after the landing. The error comes from the network (3 to 8e-5 per step), not the energies.

### Bugs planted, and caught

Three copies in the scratch folder, each with one bug, each run through the whole suite:

1. The sign of one weight in the edge-edge contact (`st.t - 1.0` became `1.0 - st.t`): the gradient test fails (the sum is off by 0.8).
2. LayerNorm's epsilon, 1e-5 to 1e-4: the network step fails (28 percent off) and so does the first step of the sheet.
3. The reach of a vertex in truncation, 0.5 to 0.6 of gamma times the radius: the truncation test fails (1.3e-3 against 1e-7).

## How to rerun

```
export PATH="$HOME/.blood/bin:$PATH"
blood test engine/cloth --release     # about a minute; the 40-step test is tagged "slow" and wants --timeout
```

To remake the fixtures: set up a Python environment with torch, numpy, scipy, trimesh, pyyaml and warp-lang (CPU is
enough), then `python -B tools/cloth/reference.py reference/nedo engine/cloth/fixtures reference/nedo/checkpoints/2026-12-08.pt`.
Never run NeDO's own scripts into `reference/`.

## What should come next

1. Compute in `engine/gfx`: pipelines, storage buffers, dispatch, readback, a compute result used as vertices.
2. The solver in Metal: atomic gradient scatter, two global reductions (the gradient's RMS and the pooled scale head), the
   network as simdgroup matrix products (about 110K multiply-adds a vertex a round: 2.2 G a round at 20K vertices, so
   30 rounds will not run at 60 fps there; fewer rounds and fewer sub-steps are the plan), tested against this port.
3. `apps/cloth_demo`, then cloth on the walking person with capsules fitted to the skeleton.
4. NeDO runs 5 sub-steps of 30 rounds for a 60 fps frame; how few the checkpoint tolerates is a measurement to make.

## Cloth that swings: `swing.blood`

Skirts in the town are `be.cloth.Swing`: a tube of 48 threads by 16 rows held at the waist, XPBD with small steps (at most 4.2 ms, one pass each).

- **Its own speed.** Points are kept along the world's axes from a place that goes with the wearer, so cloth is left behind, swings on and flares.
- **Air.** Each piece is pushed by how fast the air meets it: skirt cotton of 250 g/m2, and air near someone that goes along with them. A hinged sheet
  at 3.2 m/s should lift about 24 degrees by hand (0.46 v2 cos2 = g sin); the hem came to 0.61 to 0.65 m against 0.64.
- **Limbs.** Each thread belongs to its own side of the wearer, and must be past every limb on that side, not only outside it: a limb that has
  got through is otherwise never caught. Friction is against the limb's own motion; against the ground's it bunched the front up over the waist.
- **Fit.** `engine/crowd/skirt.blood` cuts each skirt to the wearer's waist, and measures legs and seat on their own body.

| Measured in a test | Limit |
|---|---|
| A limb seen in front of the cloth, at 1.4, 1.75 and 3.2 m/s | under 6 mm |
| Drawn flesh outside the limbs that cloth lies on, in three poses | under 10 mm |
| Hem trails a walk; swings on after a stop | over 15 mm; over 12 mm |
| Folds at the hem, standing | 6 turns or more, 3 cm deep |
| At rest: stretch at most, on average; fastest point | 6%, 1.2%; 0.15 m/s |
| Hem at a jog and a run (hangs at 0.6 m, waist at 1.0 m) | 0.80 m on average |

Loose shirts and coats use it too (`engine/crowd/shirt.blood`): a coarse tube (24 by 9) held at the armpits lies on the wearer's own trunk, seat and
thighs, and the drawn garment follows it at 24 places by joints that only add to the bones. A new top needs nothing done, at any level of
detail, and no more is sent for each vertex. The nearest twelve within 14 m swing; the rest keep the way they last hung. A test walks one: the hem trails
by more than 4 mm, swings on by more than 4 mm, and no place goes into the trunk.

Left: cloth doesn't meet itself, hands go through it, sitting isn't tested, sleeves and trousers only follow the bones, and cloth is never wet.

## Quick panels

The separate CPU solver in `quick.blood` uses Macklin et al., *XPBD* (2016) and *Small Steps in Physics Simulation* (2019).
After contacts it solves a quadratic for each stretched edge and takes the smallest allowed fraction of the displacement
from the target. The bound is 1.049 times rest length. This limits extension, not compression. An already overstretched
target falls back to translated rest geometry, so incompatible pins can slip. The projection can also give up some
contact clearance. The town no longer uses it: see below.

`blood run --release looks.main` times four runs of 300 frames at each size and samples the final strain of each run.
The crowd test checks every edge on every step of a separate 120-step sequence with a swinging capsule and gusts.
Removing the limiter fails that test. Changing the age gate and the twelve-panel limit also failed the crowd tests.

Quick uses the side test from [Bloodshot](https://github.com/anomalyco/bloodshot/blob/bb6c29a/src/sim/xpbd/self_collision.blood)
(MIT, bb6c29a). Overlapping particles that traded sides separate along their previous normal.
The spatial hash still misses particles that pass completely through between samples.
At a 10 mm gap, displacements of -3 and +3 mm along the old normal gave the same
13 and 7 mm corrections as the original routine in a separate Blood harness.
