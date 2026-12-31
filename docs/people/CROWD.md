# Crowds: what works, what doesn't, what's next

`engine/crowd` (`be.crowd`) draws many people: skinned on the graphics card, in three levels of detail. About half of the first
milestone is done. Try `blood run --release crowd_demo.main -- --people 20` on a Mac.

## Town crossing

The six campus walkers and the player share one crowd. Missing body assets leave the old block figures in place.
The same seed picks a GNM resident, hair, shirt, trousers and shoes. Under-18s always wear the complete street outfit.
Only some adults get an extra skirt, with the nearest twelve visible skirts moving as [cloth](CLOTH.md).
Hair cards sit over a closed scalp surface, follow the head matrix and cast a shadow even in first person.
The resident sampling uses the IBGE 2022 municipal counts in `engine/human/resident.blood` (SIDRA 9514 and 9605).
The town uses the GNM identity basis directly. The separate people.benet projection is optional in tests.

Run `blood run --release looks.main` with the body assets. The CPU raster writes `out/crossing.ppm`.
Rows show the six heads, their outfits at rest, then the middle and far hair on the full heads.
The preview uses flat eye colours. The initial cards floated above the temples and showed scalp.
The underlayer closes the gaps, though very short cuts still look like caps and the far strands are broad.
Age affects facial details, hair and clothing. The skeleton remains adult-sized.
Metal, walking intersections and first-person shadows still need Mac review. Older timings below predate these changes.

## What works (measured on the Mac, release, 1280x800, 120 frames, after 3 s warm-up)
| people | drawn L0/L1/L2 | processor ms | card ms | one after the other |
|---|---|---|---|---|
| 1 | 0/0/1 | 0.46 | 2.28 | 2.7 |
| 20 | 0/5/15 | 1.24 | 6.55 | 7.8 |
| 100 | 0/0/96 | 2.62 | 10.16 | 12.8 |
Targets (20 under 10 ms, 100 under 16 ms) are met, but the default camera (side*0.8+1 m) puts everyone far, so L0 is rarely drawn. Closer cameras cost far more: 20 people all at full body was about 27 ms; at L1 with skin shaders about 25 ms. Biggest cost is the card: skin and eye fragment shaders (levels under skin_below/eyes_below), then shadows (shadow pass now uses the L2 body via `Object.shadow`). Processor cost is small. Measure a close camera before claiming more.
Pictures seen: out/crowd20.png (early, all L1), out/c20_b.png (L0/L1/L2 mix: looked right, shadows fine, feet planted by eye). Not checked critically: seams between levels, popping, face updates, eyes at L0, near cameras (--shoulders ID), 100-person picture.
Step 1 picture test: out/crowd_posed_cpu.png vs out/crowd_posed_card.png (358 of 120,000 pixels differ, normals only; diff in out/diff.png).
LOD errors (mm, vs full body): 12k largest 1.82, mean 0.20; 3k largest 6.31, mean 0.86 (tool: tools/human/lod.py --measure; asset assets/human/body_lod.belod in the project, gitignored). No code ported from meshoptimizer, method only followed.

## Clothes, feet and your own body
- `cut.blood` and `cut_shoes.blood` cut a shirt and trousers from the body's own surface (straight hems, more ease towards the ankles) and lofts shoes round the feet. One pattern is cut per level from the average body, and sewn for each person's shape. Skin that's covered isn't drawn. The shirt, trousers and shoes follow the joints. A separate skirt moves over them.
- `stand.blood` puts each person's own soles on the floor and straightens the legs of an idle clip. Both feet share one height, so on stairs and slopes one still hangs or sinks.
- `Crowd.self_` is whoever the camera looks out of: always full detail, and their head isn't drawn. `apps/town/body.blood` uses it.

## Tests
- No tests yet for: Crowd (levels, hysteresis, culling, shadow-only, intervals, face update only touching head vertices), level carry-over (keep gather equals full shape, weights equal model's), eye spot via matrices vs EyeRig.spot. FaceRegion untested.
- Planted-bug study NOT done (required 8 bugs). Candidates: joint byte order, matrix row/col swap, twist dropped, palette slot offset, keep-index off by one, stale ring write, hysteresis removed, cull inverted, face run off by one.

## Missing against the brief
docs/people/CROWD.md not written; tools/human/build.sh not edited (add `python tools/human/lod.py assets/human/gnm_body.npz assets/human/base.obj assets/human/body_lod.belod`, run from repo root; check lod.py argument order and that feet.give_feet is applied); blood lint cleanup; critical picture review; Crowd tests above. docs/engine/RENDERING.md has no note about posed meshes.

## Design choices not obvious from code
- gfx unchanged. Slots: 0 rest positions, 1 rest normals (per person), 2 shared Rig buffer (72 B/vertex), 3 palette `device const float4*` bound with offset. Matrices are 12 floats per joint, 96 joints per person, 4608 B stride.
- gfx dynamic buffers have 3 ring copies; write palette EVERY frame a body is drawn, and face rest data for 3 frames (`Person.writing`). Forgetting this gave empty pictures.
- Max 8 influences per vertex (model has 6). Skeleton.read parses the BEHUMAN2 file itself because Model's skin data is private.
- Object gained `visible` (shadow-only people) and `shadow: Option<Mesh>` (cheaper shadow caster). Both defaulted, so other apps compile.
- Levels: collapse onto an endpoint, so level vertices are a subset of the body's and basis/weights carry by `keep`. Eye interiors dropped. Parts per level: skin, two eye outsides, teeth, tongue.
- Level choice by pixel height of a 1.8 m person: full 450, middle 260, 20 percent hysteresis margin. Skin and eye shaders only below `skin_below`/`eyes_below` = 1 (full body only); others use flat colour from `skin_colour`.
- Far people move every 2 or 4 frames with matrix lerp; life is run ahead by the interval. Culled people lose their pose (`have_pose` false) and re-sample on return. L0 meshes freed after 4 s far.
- Mesh of level 2 is made for every person who casts a shadow (shared as shadow caster).
- Brows and lashes move with the head. IK look-at only at L0. No foot IK on uneven ground.
- Demo flags: --people --bench --shot --frames --size --dist --yaw --pitch --look --time --shoulders --novsync --no-shadows --skin N --eyes N --full-px --middle-px.

## Known bugs and doubts
- Objects added to the scene after `Crowd.frame` are lost unless `Crowd.leave` is called first.
- Face updates for L0 never visually checked; FaceRegion runs may be off.
- The L2 shadow mesh is created for everyone in range, costing memory at 100+ people (about 3k vertices each, fine).
- Pose clock for `intent.clip` plays from random start; speed only used when no clip.
- Timings use `Gpu.stats().gpu_ms`; "processor" is the frame call minus card time, so it is approximate.

## Next steps in order
1. Make the normal test skip without the real body; add `bg_buffer_write`/`bg_texture_read` (and any other bg_ in shim.m) to none.c if missing, so crowd_demo and viewer link on Linux.
2. Write Crowd tests (no GPU): levels vs keep, hysteresis, culling, shadow-only, interval, face touches head only; eye spot test.
3. Mac: run crowd_demo with `--shoulders 0`, near cameras, `--people 100` pictures; look for seams, popping, normals, floating feet; benchmark a close camera and tune thresholds.
4. Planted-bug study (8 bugs), add tests for misses.
5. Edit build.sh, write docs/people/CROWD.md (British English, no em dashes), clean lint.
6. Run full gates: blood check, blood lint, tests of be.render, be.crowd, crowd_demo, viewer.

## The public (`apps/town/passersby.blood`)

Up to 32 people walk the pavements within 95 m of the player, fewer at night. They keep to what the survey paved for feet, steer
round trees, posts, each other and the player, stop now and then, and one in three walks with a friend. They come and go out of
sight. Not there yet: crossing the road, shops and doors to go to, sitting, phones, carrying things, being hit by a car, the
promenade at Windsor.

## The throng (`engine/render/throng.blood`, `engine/crowd/{bake,mob,gather}.blood`)

A crowd of hundreds, with the present people kept for those who are near. Needs `assets/human/body_throng.belod`
(`tools/human/build.sh`); without it the town has no throng and nothing else changes.

- **Bodies.** `pick_bodies` takes 16 people of the street, two for each of four ages (child, under 40, under 60, older) and
  each sex, children dressed like anybody. `Baker` dresses each at two levels (about 1,200 and 225 triangles) as one mesh: skin,
  shirt, trousers and a coat from the same `cut`, hair painted on the crown, shoes painted on the foot, four joints a vertex and a
  part number for colour.
- **Cycles.** Stand, walk, jog, run, talk, sit, crouch, lie (the bed-rest hold) and dance, 32 frames each, baked once from the
  same code that moves people near (`sample`'s). Walk, jog and run are cut by distance, so `advance_phase` keeps a planted foot
  still. The card reads two frames and blends them.
- **Drawing.** One instanced draw per body and list (near, far beyond 30 m, fading, shadow). Colours, skin, hair and print are in
  the instance, so 192 wardrobe entries share 16 meshes. Shadows are cast by the simple body within the shadow range, and the
  motion pass has the throng too.
- **Hand-over.** Within 13 m a walker is given one of 32 bodies of the crowd's own, of the same kind, with their skin, hair and
  clothes and the same point in their step. The small body is dithered away over 0.18 s (`discard_fragment`, in that pipeline
  only); beyond 17 m it is the other way round. Shape differs a little where the walker's own wardrobe differs from the baked
  body's, which the dither hides.
- **Walkers** (`mob.blood`): a 2 m grid for neighbours; a decision every frame within 30 m, every 4th within 90 m and every 16th
  beyond; the count follows the hour and the place (pavement, sand and grass each hold so many m² a person at the busiest);
  on the sand 28% lie, 18% sit, 12% stand and 12% play.
- **Script.** `throng N` puts N about the player (`throng auto` goes back to the hour and place, `throng count` says what there is),
  and `without throng` leaves it out of a picture.

Not done: skirts and dresses (people who wear them are left out of the 16); sitting on sand (the sit clips are for chairs, so a
sitter on the beach crouches or floats); towels, parasols, sunbeds, ball games, swimming (no clips or props); beach clothes
(the beach has the street's wardrobe); sitting on benches, shops and doors to go into; changing from one cycle to another is a
cut, not a blend; the far body has no face; the half-depth shading pass does not include the throng; lying people float a
few centimetres; the hand-over runs one person a frame and has no test (it needs the card).

## Flesh and muscle

`flesh.blood` gives each adult 15 pads: belly, chest, seat, front and back of the thighs, calves, front and back of the upper arms. A pad is a
joint more in the palette (`be.render.JOINTS` is 128 for them) whose matrix holds only what it adds to the bones: the swing of a damped spring, and
the bulge of a muscle. The skin and any clothes over it follow it as well as their bones, so a new garment needs nothing done. Hamstrings, calves and biceps also thicken as the joint they work bends.

| | Swings a second (women, men) | Furthest, mm (women, men) | From |
|---|---|---|---|
| Thigh | 13 to 14, 15 to 16 | 6 to 7, 5 | One runner's estimates of 15 to 21 Hz (ISB 2005 abstract), softened |
| Calf | 18, 20 | 4, 4 | 7 to 40 Hz reported for the calf |
| Belly, seat, chest, upper arm | 6, 5.5, 4, 8 to 9; 6.5, 7, 9, 11 | 7, 12, 18, 4 to 5; 6, 8, 4, 3 | Assumed: small, for people in supporting clothes |

The test: the bones' weights still sum to 1; stiff pads leave the skin within 0.5 mm of where it was; nothing goes past its limit at a jog; all of it is under
0.6 mm a second and a half after the last step; a bent arm's muscle stands out by 5 to 25 mm; nobody under 18 has any.

## Sweat

`sweat.blood` keeps how wet each person's skin is. It rises within a minute or so with the hour's heat and damp (`be.weather`, through
`Crowd.climate`) and with how hard they go, and takes four minutes and more to dry. Men sweat about half as much again as women, people of one sex
differ by a third or so, and young children hardly sweat. The skin's shader spreads it as it was measured on runners (Smith and Havenith 2011,
2012): the forehead and upper lip most, then the middle of the back and chest, little on cheeks, arms and legs. Rain can wet skin in the same way, but
nothing sets it yet, as rain isn't drawn. Clothes don't take sweat up yet.
