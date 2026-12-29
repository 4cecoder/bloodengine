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

`assets/anim/ual.beanim` holds 85 clips from Quaternius's free Universal Animation Library 1 and 2, CC0, and 18 from Carnegie Mellon's.
`tools/anim/build.sh` downloads and rebuilds it. `blood run --release anim_demo.main` writes a walk, and a walk with
punches, to `out/`.

## Walking and running

People walk and run in recordings of real people: 18 loops cut from Carnegie Mellon's motion capture library by
`tools/anim/mocap.py`, in three personal styles (`ClipNames.style`), each from a stroll at 1 m/s to a run at 3 to 4 m/s, and
then the drawn sprint. `Gaits.mix` blends the two nearest a speed. `be.movement` plays them by the ground covered
(`Gaits.stride`), so a foot stays where it lands, and keeps the recording's own hips, heel strike, push off the toes and
arms. It moves a foot only to hold it in place through a turn. Creeping, crawling, standing and going sideways or back
have feet that are put down by rule. `film` in [HARNESS.md](../start/HARNESS.md) takes the pictures to judge it by.

## IK

`engine/ik` changes a clip's pose to fit the world. Each step takes a weight, so it can fade in and out.

```blood
let ik = be.ik.Body.new(body, shape)?                           // This person's own bone lengths
let limits = be.ik.Limits.human()
pose = be.ik.plant_on(ik, limits, pose, mut feet, { x, z => ground(x, z) }, dt, 1.0)
pose = be.ik.look_at(ik, limits, pose, mut gaze, .Some(target), dt, 1.0)
pose = be.ik.reach(ik, limits, pose, .Right, be.ik.Goal { at: handle }, 1.0)
```

`feet` and `gaze` are a `PlantState` and a `LookState`: keep one of each for every person. All three take about 0.04 ms.
`blood run --release ik_demo.main` writes someone climbing steps, reaching and looking to `out/`.

## Limits

- Clips are fitted to the average body. Someone lying down can sink a few centimetres into the floor.
- No ragdolls or eight-way walks yet.
- On stairs, toes can cut up to 2 cm into the edge of a step. Hips go up and down with the feet, but don't tilt.

`Library.hold_first` adds a single-frame clip sharing the original rotation tracks.
Town holds the opening of LayToIdle for the scanner, beds and theatre. The fixture's
head and foot heights differ by about four centimetres. Individual bodies can sit
above or intersect the mattress, and entry and exit have no transfer animation.
