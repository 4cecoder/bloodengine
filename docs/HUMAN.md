# Humans

`engine/human` is a port of [Google GNM](https://github.com/google/GNM) v4 at
`69a73d4e70c0daacdb2af9e71cc8e52260868781`: a body (37,105 vertices, 64 joints) and a more detailed set of
identities for a head alone (17,821 vertices, 4 joints).

GNM's feet end like mittens. `tools/human/feet.py` cuts them just behind the toes and sews on the toes of MakeHuman's body (CC0),
in more detail. How GNM's feet differ between people carries over to them. The other 35,884 vertices are GNM's, unmoved; the body
the engine loads has 62,042. Toes bend together, at GNM's one toe joint: they have no joints of their own yet.

```blood
let shape = body.shape(body.random_identity(mut random, 0.8))      // Once a person
body.express(mut shape, faces.sample(mut random, [Amount { of: "happy", is: 1.0 }])?)
let vertices = body.pose(shape, rotations, at)                     // Every frame
let normals = body.normals(vertices)
```

`express` adds to the shape. To change a face, start again from a copy of the shape without one.
`body.bones(...)` gives only the joints, for hitboxes and held items.

## Files

`tools/human/build.sh` makes these in `assets/human`:

| File | Loaded with | What it holds |
|---|---|---|
| `body.behuman`, `head.behuman` | `Model.load` | The models |
| `faces.benet` | `Net.load` | 20 named expressions, for both models |
| `people.benet` | `Net.load` | Identities by kind of person, for the head only |
| `headset.benet` | `Net.load`, then `run` | OpenXR face tracking to expressions, for both models |

## Not ported

- Expressions to OpenXR: Google does it with a TensorFlow Lite model.
- `gnm/prediction`, which fits heads to photos of people, and GNM's renderers and its JAX, PyTorch and TensorFlow versions.
- Pose correctives: Google's are all zero in v4. Converting a model that has any is refused.

## Limits

- Shape only: no skin textures, hair or clothes.
- Google calls the body a preview. Hard bends can lose volume.
- Most of the people Google scanned were adults in North America and Europe.
- `pose` runs on the CPU, on one core.

## Tests

`tools/human/golden.py` runs Google's own code to make `engine/human/fixtures`: models cut down to a few hundred
vertices, with where Google puts them. Run it again if the file format changes. It needs `reference/gnm`, and numpy,
etils, jaxtyping, absl-py, typeguard and immutabledict.

## Hair and speech in the crowd

The near groom adds 48 short flyaways to the cap, 192 triangles per head.
[Bloodshot](https://github.com/anomalyco/bloodshot/tree/bb6c29a/src/sim/organic)
(MIT, bb6c29a) supplies the triangle sampling, tangent frame and three knots from
`groom_fuzz.blood` and `groom3d.blood`. The knots become ribbons at build time.
We sample a fixed set of scalp triangles and skip the film renderer's density tables.
For a (0.6, 0.8, 0) normal, the original frame routine and the port both give
(0, 0, -1) and (-0.8, 0.6, 0).

The speech timing is in Bloodshot's [rig/viseme.blood](https://github.com/anomalyco/bloodshot/blob/bb6c29a/src/character/rig/viseme.blood).
Life maps weighted cues to the existing face network and adds a blink at a pause.
A scratch harness ran the original sampling and scoring maths. The regression test
checks all 30 frames and the blink at zero-based frame 14. The town plays one silent
greeting pattern per turn. Mouth shapes use whole-face expressions, so brows can move too.
There is no audio alignment. Gaits.find now takes named clips in ClipNames.

## Bodies by sex and build

`tools/human/builds.py` picks people from the ANSUR II survey (US Army, 2012, public: 4,082 men and 1,986 women, 93 measures each) who are lean,
athletic, average or heavy, and finds the most likely body of the GNM model with their mean height, shoulders, chest, waist, belly, hips, seat, neck and
limbs. For each it also finds the six ways in which such people differ most from each other, so that what goes together in people goes together here.
The result is `builds.blood`, and `resident()` draws from it: 38 lean, 42 athletic, 16 average and 4 heavy in a hundred adults up to 50, more
of the last two after. Nobody goes further than 1.8 standard deviations along any of the ways.

| Middle of the athletic build, mm | Men, survey | Men, model | Women, survey | Women, model |
|---|---|---|---|---|
| Height | 1745 | 1746 | 1634 | 1634 |
| Shoulder to shoulder | 419 | 415 | 370 | 366 |
| Round the chest | 994 | 1000 | 867 | 874 |
| Round the waist | 790 | 785 | 719 | 713 |
| Round the seat | 952 | 931 | 947 | 926 |
| Across the hips | 323 | 340 | 326 | 344 |

Assumed: soldiers stand for residents of Rio, a loose upper arm is 6% less round than a flexed one, and how far a belly hangs out (the survey doesn't
have it). Children are still drawn as before. To see many people at once, use `who N` before each `shot` in one script.

## Bearing

`be.ik.hold_upright` corrects the clips people stand and walk with, once, when the town loads them, so it costs nothing in a frame. The clip for standing was drawn
as a fighter waiting for the bell: one foot 39 cm before the other, knees bent, shoulders rolled forward, bobbing. Now the ankles are 18 cm apart, the toes turn out
by 7 degrees each, the hips stand 4 to 5 cm before the ankles on nearly straight legs, and the back is as the body has it at rest. Walks keep 40% of the clip's
mean stoop. The test in `engine/crowd/stature.blood` holds people of several builds to a plumb line from the side.
