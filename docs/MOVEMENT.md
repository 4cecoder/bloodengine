# Ground movement

Town and the crowd share `be.movement.State` for everyone without an explicit clip.
Call `advance` with the new foot origin, heading in radians, elapsed seconds, leg ratio and posture.
Sample `base`, layer mood and breathing if needed, then call `pose` before gaze.
The input position already includes collision response. Turning also advances the feet.
A skipped interval over 250 ms or a move over a metre resets the contacts.

Town uses WASD with J for jog, Shift for run, F for sprint, C to toggle crouch and Z held for crawl.
See [the harness](HARNESS.md) for scripts.

## Checking the motion

Run `blood run --release movement_demo.main` with the built body and animation assets.
The [CPU strips](../apps/movement_demo/steps.png) show idle, start, walk, jog, run, sprint, stop,
turn, crouch, crawl, reverse and sideways travel from top to bottom. Teal is left, orange right.
The demo measures 4,000 walking samples in sequence. A batch of 200 averaged 2.12 ms here,
including clip sampling and IK, excluding face, clothing, rendering and the crowd scheduler.

With the local body asset the release test compares each solved ankle and toe in world space
to its first contact throughout each stance on nine paths at 60 Hz. Peak displacement was
0.0011 mm on the neutral shape. The test rejects 20 mm. Without the body asset the separate
cadence, stop and recovery test still runs.

These measurements cover flat ground and sampled poses. Distant mesh interpolation, shoe
deformation and Metal playback are unmeasured. Crawl hands follow the body and can slide.
Feet still share a ground height. Jumping, climbing and impacts need separate solves.

The upper body uses the existing Quaternius Universal Animation Library clips (CC0, see
[animation](ANIMATION.md)). Step timing, contact prediction and pose offsets are original.
