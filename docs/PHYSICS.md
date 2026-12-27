# Physics: Box3D's solver with Jolt's features

One physics engine, in Blood, in `engine/physics` (`be.physics`). **Box3D is the core** and Jolt supplies what Box3D lacks,
on top of the same solver: never two solvers. Both are MIT (`licenses/Box3D-MIT.txt`, `licenses/Jolt-MIT.txt`).
Havok is the bar for feel, and its code is never looked at.

Box3D is read from Cheetah's copy, `reference/cheetah/packages/box3d/box3d/src`. Jolt is `reference/jolt/Jolt`.

## Rules

- **Bit for bit with Box3D.** `tools/golden/physics.sh reference/cheetah` builds Box3D from source (scalar, one worker,
  `-fno-fast-math -ffp-contract=off`), runs `tools/golden/physics.c` and writes `engine/physics/golden_tests.blood`.
  Never edit that file by hand. Each scene hashes body positions, rotations and velocities through a whole simulation.
- **Box3D's data order is kept.** Contact order, graph colours, 4-wide groups and body order are part of the result.
- **Libm.** Box3D calls only `sqrtf` and `remainderf`, which are exact; everything else is `+ - * /` and `be.core`.
- **Private math.** `be.physics` has its own `Transform`, `Mat3`, `Aabb` and quaternion helpers where `be.core`'s do not
  round the same way (for example `b3MakeMatrixFromQuatW` in the wide solver and Box3D's `nlerp`).
- **Name the source.** Each ported file says which Box3D (or Jolt) file it came from.

## Milestone 1 (this one): what is done

| # | Piece | Box3D files | Lines | State |
|---|---|---|---|---|
| 1 | Bodies: static, kinematic, dynamic, mass, inertia, forces, damping, gravity scale | `body.c`, part of `physics_world.c` | 2,801 | Done for the step path (`world.blood`, `solver.blood`); no joints, events or user data |
| 1 | Continuous collision for fast bodies | `solver.c` (`b3SolveContinuous`), `distance.c` (TOI) | part of 2,547 | Done against static shapes, bit for bit; bullets against dynamic shapes are left |
| 2 | Shapes: sphere, capsule, convex hull, box helper | `shape.c`, `sphere.c`, `capsule.c`, `hull.c` | 6,496 | Done for box hulls; quickhull (`b3CreateHull`) is left, so general hulls only come from data |
| 2 | Materials and filters | `shape.c`, `contact.c` | | Done: friction (geometric mean), restitution (max), rolling resistance, tangent speed, category, mask, group |
| 3 | Dynamic tree, broad phase | `dynamic_tree.c`, `broad_phase.c` | 3,291 | Done (`tree.blood`, golden) |
| 3 | Distance, time of impact | `distance.c` | 1,924 | Done (`distance.blood`, golden); shape cast is left |
| 3 | Convex manifolds | `convex_manifold.c`, `manifold.c` | 1,796 | Done for sphere, capsule and box hull pairs (golden); hull data with a vertex count that is not a multiple of 4 is unproven |
| 3 | Contact lifetime, graph colouring, contact recycling | `contact.c`, `constraint_graph.c` | 1,245 | Done except the overflow colour (a contact that needs it is an `assert`) |
| 3 | Soft Step solver (wide contact solver, per lane) | `solver.c`, `contact_solver.c`, `contact_solver_wide.inl` | 5,123 | Done (golden: stack, pile with all three shape kinds, bounce, fast ball, spin) |
| 3 | Islands, sleeping | `island.c`, `solver_set.c` | 1,608 | **Left.** The golden scenes turn sleep off |
| 4 | Joints: spherical, revolute | `joint.c`, `spherical_joint.c`, `revolute_joint.c` | 3,373 | **Left.** Next in line, with the joint step of the solver (`b3PrepareJointsTask` and friends) and the collide-connected test in `bodies_should_collide` |
| 5 | Queries: ray cast, overlap | `shape.c`, `sphere.c`, `capsule.c`, `hull.c`, tree casts | | **Left.** `tree_ray_cast` and `tree_query` exist; the per-shape ray casts do not |
| 6 | World snapshot: save and restore | `world_snapshot.c` | 3,656 | **Left.** Needs sleeping and joints done first, so the state to save is complete |

The demo is `apps/physics_demo` (a wall of boxes and a fast ball, OBJ frames in `out/`). The chain on spherical joints
waits for joints.

## Later milestones

Order: finish milestone 1, then ragdolls, because animation-driven ragdolls are what the game needs first.

| # | Piece | Source files | Lines | State |
|---|---|---|---|---|
| 1 | Finish milestone 1: islands and sleep, joints, queries, snapshot | see above | about 9,000 | Next |
| 2 | Swing-twist limits, motors, springs on the Box3D joint solver | Jolt `SwingTwistConstraint.cpp`, `MotorSettings` | 546 + | |
| 3 | Skeleton, pose, mapper | Jolt `Skeleton.cpp`, `SkeletonPose.cpp`, `SkeletonMapper.cpp`, `SkeletalAnimation.cpp` | 82 + 87 + 237 + 165 | Joins `be.anim` and `be.human` |
| 4 | **Ragdolls driven by animation** (motors to the pose, blend to full ragdoll) | Jolt `Ragdoll.cpp` | 787 | After 2 and 3 |
| 5 | Character controller (virtual character, stairs, slopes, moving ground) | Jolt `CharacterVirtual.cpp` | 2,022 | Needs queries (cast shape) |
| 6 | Vehicles: wheeled, tracked, motorcycle | Jolt `Vehicle/`: `WheeledVehicleController.cpp` 866, `VehicleConstraint.cpp` 716, `TrackedVehicleController.cpp` 547, `MotorcycleController.cpp` 306 and the rest | about 3,100 | Needs ray cast and wheel constraints |
| 7 | Soft bodies | Jolt `SoftBodyMotionProperties.cpp` and friends | 1,504 + | Runs inside the Box3D step, as substeps of the same solve |
| 8 | Buoyancy | Jolt `Body` buoyancy in `MotionProperties` | small | After queries |
| 9 | General convex hulls | Box3D `hull.c` (quickhull) | 3,354 | |
| 10 | Mesh, compound, height field | Box3D `mesh.c`, `compound.c`, `height_field.c` | | |
| 11 | Overflow colour, bullets, more joint types | Box3D `contact_solver.c`, `solver.c`, `joint.c` family | | |
| 12 | Threads | Box3D `solver.c` stages | | The scalar result must not change |

## Known differences

- **Speed.** A wall of 64 boxes takes 1.05 million instructions a step, 1.7 times Box3D's scalar C build at `-O2` (0.61
  million) and 2.3 times its SIMD build (0.46 million). Most of it is the contact solver, which SIMD would help next.
- **Pair finding.** Box3D sorts new pairs by shape ids before it makes contacts, so the port finds the same pairs with a
  tree query per moved proxy and sorts them in the same way; the tree traversal order does not show in the result.
