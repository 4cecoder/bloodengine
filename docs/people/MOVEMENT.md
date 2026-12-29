# Ground movement

Town and the crowd share `be.movement.State` for everyone without an explicit clip.
Call `advance` with the new foot origin, heading in radians, elapsed seconds, leg ratio and posture.
Sample `base`, layer mood and breathing if needed, then call `pose` before gaze.
The input position already includes collision response. Turning also advances the feet.
A skipped interval over 250 ms or a move over a metre resets the contacts.

Town uses WASD with J for jog, Shift for run, F for sprint, C to toggle crouch and Z held for crawl.
See [the harness](../start/HARNESS.md) for scripts.

## Checking the motion

Run `blood run --release movement_demo.main` with the built body and animation assets.
The [CPU strips](../../apps/movement_demo/steps.png) show idle, start, walk, jog, run, sprint, stop,
turn, crouch, crawl, reverse and sideways travel from top to bottom. Teal is left, orange right.
The demo measures 4,000 walking samples in sequence. A batch of 200 averaged 2.26 ms here,
including clip sampling and IK, excluding face, clothing, rendering and the crowd scheduler.
A second timing pass in a scratch copy included planting on the rolling surface and took 4.03 ms per 200.

With the local body asset the release test compares each solved ankle and toe in world space
to its first contact throughout each stance on nine paths at 60 Hz. Peak displacement was
0.00096 mm on the neutral shape. The test rejects 20 mm. Without the body asset the separate
cadence, stop and recovery test still runs.

These measurements cover flat ground and sampled poses. Distant mesh interpolation, shoe
deformation and Metal playback are unmeasured. Crawl hands follow the body and can slide.


The upper body uses the existing Quaternius Universal Animation Library clips (CC0, see
[animation](ANIMATION.md)). The procedural gait uses the adaptations below.

## Separate foot support

`Crowd.frame_on` accepts a world height query. Town uses the same indexed blocks, excavation
and land heights as walking, sampled at a point without the collision radius. The movement
solver rotates ankle and toe probes to world space and passes local height and normal to
`be.ik.plant_on`. World stance locks remain in the gait. A fresh model-space solve avoids
dragging those locks along with the body. The ordinary `frame` path retains flat support.
[CPU strips](../../apps/movement_demo/terrain.png) show rolling ground, incline, kerb and stairs.
Green is the surface. Probes limit the correction to 36 cm and omit moving door and lift geometry.

## Flight and impact

`Air.step` follows the collider's vertical velocity and peak height. Its one-shot wound feeds
the town player's `be.mind.Body`. Forward speed selects a roll for intermediate impacts.
At 9 m/s and above, nine linked rigid bodies in the existing Box3D port drive the pose.
Spring joints brace the neck and limbs. Hand IK covers the head. Recovery blends through
a prone or seated pose according to approach direction. The physics island has a local
floor and does not push scene objects. There is no limb-specific injury or treatment UI.
[CPU strips](../../apps/movement_demo/air.png) show take-off and flight relative to the body
origin, bracing, stumble, roll and two hard landings.

## Climbing

Press K facing a block, use A/D along a high lip, W to pull up or C to release.
[CPU strips](../../apps/movement_demo/climb.png) show step, vault, mantle, hang, ladder,
fence and sideways traverse. Green marks the edge relative to the moving root.
The probe tests near faces within 74 cm and tops up to 2.08 m, with space for both hands
and standing room at the destination. Four or more aligned thin blocks identify a rung
stack. The solver assumes regular rung spacing and a straight continuous lip.
It checks static blocks at entry. Moving obstacles along a climb are not swept.

## Ladders

`engine/movement/ladder.blood`: `Ladder` (foot, top, heading, width, rung spacing, rails above the landing, cage, one user and a queue),
`Ladder.build` (round rungs, rails 1 m over the landing, wall brackets, cage hoops over 6 m), `Ladder.find` (from four or more rungs in blocks)
and `Rider`, whose pose is a function of one number `s`, so going down is going up backwards and getting on from the top is getting off in reverse.
The gait is three-point: right hand, left foot, left hand, right foot, one limb free at a time, hips rising 0.35 m/s. Sources for the numbers:
OSHA 29 CFR 1926.1053 (rungs 25 to 36 cm, rails 91 cm over a landing, cages for tall climbs) and the three-point rule; no measured gait study was read.
The test in `engine/crowd/ladder_tests.blood` runs six adults up and down: three holds each frame, palm and ball on rungs, no sink, limb speed under 3 m/s.
Not done: arms are about 90 degrees bent on average (goal: nearly straight), the head does not look at the hands, the top and foot are untested for
smoothness, and nothing here is wired into the town, the crowd, the player or NPC hops yet.

## Regaining balance

A swinging door pushes, a fast collision knocks back and running into a raised step can trip.
`Balance.hit` accepts a world velocity change, `step` returns displacement to feed through
normal world collision, and the crowd applies the matching pose before planting.
[CPU strips](../../apps/movement_demo/balance.png) show a side push, bump and trip.
The response is a single catch and recovery, with no chain reaction between people.

## Bloodshot adaptations

[Bloodshot](https://github.com/anomalyco/bloodshot) (MIT, [notice](../../licenses/Bloodshot-MIT.txt))
supplies the shoulder elevation and reach rules, sole confidence, muscle activation and
fatigue model, and adaptive rigid-body subdivision. The real-time version uses one sample
of world-space foot motion, stored muscle state and already eased arm targets. There is
no clip-wide smoothing or landmark reconstruction. The activation test uses output from
the original `perf_dyn_effort` for a two-second effort and half-second rest.
