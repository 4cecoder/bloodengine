# Animation

`engine/anim` plays clips on the body from `engine/human`: sampling, crossfades (`mix`) and layers (`layer`).

```blood
let upper = be.anim.mask(body, ["spine_1"])?                    // This joint and all below it
let legs = clips.leg_ratio(body, shape)                         // Longer legs take longer steps
let walk = clips.sample(clips.clip("Walk_Loop") ?? 0, t, true)
let jab = clips.sample(clips.clip("Punch_Jab") ?? 0, t, true)
let pose = walk.layer(jab, upper, 1.0).stride(legs)
let vertices = body.pose(shape, pose.rotations(), pose.root)
```

`assets/anim/ual.beanim` holds 85 clips from Quaternius's free Universal Animation Library 1 and 2, CC0.
`tools/anim/build.sh` downloads and rebuilds it. `blood run --release anim_demo.main` writes a walk, and a walk with
punches, to `out/`.

## Limits

- Clips are fitted to the average body. Someone lying down can sink a few centimetres into the floor.
- No planted feet or hands (IK), ragdolls or eight-way walks yet.
