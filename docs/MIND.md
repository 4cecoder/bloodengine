# Minds: what works, what doesn't, what's next

`engine/mind` (`be.mind`) is what people know, want, decide, say and do together, and the places they do it in. The first milestone
is partly done. Try `blood run --release mind_demo.main -- apps/mind_demo/scenes/accident.txt --hours 2`.

## What works (tested)
- place.blood (self-contained, no dependence on the rest): rooms as polygons, walls with height and thickness, doors with hinge and
  width, windows, links, things; `level NAME floor= h=` storeys; `link kind=stairs|lift`; two-pass parse so doors and links can name
  rooms that come later; clear errors with line numbers. Old files (no `level`) read exactly as before (test).
- Routes: one binary-heap search per room (not all-pairs Floyd). Walking table and a "chair" table (bed/wheelchair: no stairs).
  Stairs cost = height / 0.3 m/s; lift = 20 s + 2 s a storey; both are added to route cost and are also served as `wait` seconds
  (`World.wait`, paid in `World.advance`; x1.5 if hurt). `World.chair[i]` picks the lift-only table.
  Measured on beasty (release): 1,500 rooms / 12 levels made-up place: parse 10 ms, routes 255-360 ms, tables 36 MB.
  The real assets/world/hospital.txt (1,237 rooms, 13 levels): parse 19 ms, routes 375 ms, 24 MB. Try:
  `blood run --release mind_demo.main -- --place assets/world/hospital.txt` and `-- --bigplace`.
- Tests for storeys (levels_tests.blood): stairs trip, lift trip for a bed, overlap in plan, bad link lines, old file unchanged,
  people on another level cannot see each other, 1,500-room routing, and the real hospital (data_tests.blood).
- Save/load (save.blood): versioned (1) little-endian, `MIND` magic, check number; `World.save() -> Vec<u8>`, `World.load(Vec<u8>)`
  fails `SaveError` (never traps: counts bounds-checked, floats must be finite). Tests: N ticks + save + load + M ticks gives the same
  bytes as N+M straight; truncated, flipped byte, wrong magic refused; loaded world makes nobody new.
  `apps/mind_demo --save FILE --load FILE` written (untried end to end). gen.blood: `make_person(seed, number, jobs)` is pure
  (test), household = number / 4, `World.populate(n, first)` for benchmarks.
- Steps 1-4 as in the brief (world as data, person, senses and facts, utility deciding with a kept "why"), plus code for steps 5-10
  (relations, talk, teams, LOD, director, scene parser, demo). Only steps 1-4, storeys, save and file loading have real tests.
- Demo: `blood run --release mind_demo.main -- apps/mind_demo/scenes/accident.txt --hours 2 [--why NAME] [--all] [--seed N]`;
  `--people N --bench` (prints best of 5 x 200 ticks, per-tick us). Scenes: accident.txt (13 people), hospital_day.txt (20 people, main),
  market_morning.txt (5, second). Place: apps/mind_demo/places/hospital.txt (a small one-storey test place).

## Missing or half done against the brief
- NOT done: tests for steps 5-9 (relations, talk templating, teams/takeover, LOD agreement, director, body/patient rules); the LOD
  agreement measurement; the 1,000-person benchmark has been written (`--people 1000 --bench`) but not run or tuned; the 10
  planted-bug exercise; docs/MIND.md (must document the place format incl. levels, catalogue, scene, save formats; no em dashes);
  `blood lint` clean-up; copying into the project.
- Generator `make_person` does not yet use a "short past" beyond two codes; family links are only numbers (household = n/4).
- Levels: people have no z; level is the level of their current room. Lifts do not hold a bed or limit capacity; no per-person old
  age. Carrying (`carry_op`) teleports a patient to the nearest bed regardless of level.
- Vision/hearing: same level only; sound between levels counts as three walls.

## Known bugs (found reading the demo, not fixed)
1. FREE-CHOICE LEAK: acts that exist only for tasks (`attend`, `park_ambulance`, `lift_patient`, `receive_patient`, `unload_patient`,
   `call_ahead`...) have `target=person`, so decide.blood builds ordinary K_ACT candidates for them once people know of other people
   (scenes now give `knows=all`). Result in hospital_day: "Ben parks the ambulance and brings Lena out" with no patient. Fix: mark
   acts used in any task's roles (`ActDef.in_task`, set in Catalogue.finish) and skip them in the K_ACT loops in `choose`
   (decide.blood around line 240-256). Do this first.
2. The ambulance chain in accident.txt runs to the hospital door (call, press, measure, lift, drive, unload, receive) but the
   patient then sits in the waiting room with a crowd of bystanders still pressing the wound; triage/doctor/surgeon part never
   reached in the runs I saw. Needs tuning: bystanders should stop when staff take over; `wheel_to_bed` after `receive_patient`.
3. People mostly stay at home in market_morning (company need builds slowly, they do not know each other, wander was lowered).
   Few visible differences between traits in a short run.
4. `--why` prints a line at every re-decision (noisy); print only when the top choice changes.
5. Long runs: hospital_day for 3.5 h took more than a minute wall-clock on a loaded machine; profile before the 1,000-person bench.
6. The ambulance drives in a straight line (no road graph).
7. No central dispatcher by design: `call_ambulance` posts the task straight to the paramedic audience.

## Non-obvious design choices
- Decision is the pure function `choose(me, cat, routes, needs, traits, values, skills, facts, rels, goals)`: it receives no World, so
  "never read the world directly" is enforced by the types. `World.decide` is the only bridge and passes slices of that person's memory.
- Randomness is keyed (`Random.place(seed, tick, entity, field)`), never a shared stream, so draws do not depend on detail level or order.
- `advance` sub-steps and re-decides whenever one thing ends, so coarse LOD steps behave like fine ones (LOD intervals: near 1, mid 4,
  far 30, out 300 ticks; DT 0.1 s; 864000 ticks a day).
- Tasks: `post_task` dedupes on (def, target), forever (done tasks too). Each role slot has a holder and a `finished` flag; a holder who
  finishes zeroes their own F_TASK fact so they do not bid again. Holders are the nearest bidder, lower index on ties, recomputed
  every tick; a leaver's slot reopens.
- Catalogue data is text (acts, kinds, jobs, styles, tasks) in catalogue.blood `DEFAULT_CATALOGUE`; `does=` text uses `_` for space
  and `~` for the target name; `story=1` puts an act in the timeline, others are "minor" (shown with `--all`).
- Scenes: `knows=all` gives a person the whole place; `ailment=`, `wants=ACT:WEIGHT`; events `event HH:MM injure NAME wound= window=`.
- Static texts (place, catalogue) are stored in the save, so a save is self-contained; a loaded world never regenerates people.
- Gotchas hit: `priv` is file scoped; `replace` in python edits can silently do nothing (check); tests that read files need
  `provide { std.sys.Host } { ... }`; a test cannot stop a person deciding, so movement tests call `w.advance(i, secs)` directly.

## Exact next steps
1. Fix bug 1 (in_task), rerun hospital_day and accident, read the timeline critically.
2. Fix bug 2 so the story reaches triage, transfusion, surgery and the ward; check the leg-lost branch with a late `window`.
3. Write tests for steps 5-9 (see missing list), each with a planted-bug check; add the LOD agreement test (all near vs mixed vs out:
   location by the hour, needs, jobs done close) and measure.
4. Run `--people 1000 --bench`, report best of several and `/usr/bin/time -l` instructions; optimise to under 2 ms/tick.
5. Make the 20-person hospital day interesting on an ordinary day (queue by triage, breaks, supplies running out).
6. Plant at least 10 bugs one at a time, record which tests catch them, add tests for misses.
7. Write docs/MIND.md; clean lint; `blood check`, `blood lint engine/mind apps/mind_demo`, `blood test --release engine/mind apps/mind_demo`.
