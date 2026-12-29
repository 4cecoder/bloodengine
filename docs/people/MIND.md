# Minds and the hospital

This is a text simulation for a game. It is not medical advice. From the project root run

```sh
blood run --release mind_demo.main -- apps/mind_demo/scenes/cyclist.txt --hours 1.75
blood run --release mind_demo.main -- apps/mind_demo/scenes/hospital_day.txt --hours 2.5
blood run --release mind_demo.main -- apps/mind_demo/scenes/accident.txt --hours 1.5 --why Ana
```

The cyclist uses the full building. The other two use the small street fixture. Use
`--all` for routine work, bids, cuts and final positions. Change `window=3000` to
`window=90` for a survivor who loses the leg. Pain eases over time. The injury leaves
a persistent mobility penalty and lift-only routes. Anatomy, crutches and prostheses
are outside this package.

## Writing a scene

```text
scene Cyclist at the forecourt
place assets/world/hospital.txt
start 08:00
roster hospital
person Eva at=50,88 importance=1
person Leo at=51,88 importance=1
person Isa at=49,88 phone=0 importance=1
person Lia job=visitor at=1.waiting
event 08:00 injure Eva wound=0.95 window=3000
direct Eva stage=1.forecourt wait=attend_incident hurry=resus stage=1.trauma1 wait=transfer stage=3.theatre_a1 hurry=surgery wait=postop stage=4.recovery_a1 cut=admit stage=7.room01
```

Times use a 24-hour clock. The injury is discovered with some blood already lost.
`wound` ranges from 0 to 1. `window` gives the fictional limb viability budget in
seconds. Shock spends it faster. A short window is a story device, not a medical cutoff.

A person can start in a named room or at a ground-floor point. Optional fields include
`work=ROOM home=ROOM knows=all phone=0 traits=C:.8,A:.7 skills=aid:.6 values=care:.9`.
For a walk-in use `ailment=.5 wants=check_in:3` near a known reception desk. A scene can
add catalogue lines and `thing NAME kind=K at=x,y`. Use `seed 27` or `--seed 27` to
change the generated staff and keyed choices. The map stays fixed.

Each `direct` line appends ordered camera cues for one person. `stage` centres the
first watcher on a room. `wait` advances one tick per playback frame until that
person's named task finishes. `hurry` batches up to 30 ticks and `cut` up to 300,
hiding intervening lines in the normal timeline. Every tick still runs. A missing
clinician can leave a cue waiting until the run ends. This controls text playback
and detail allocation. There is no rendered camera or real-time player.

## How work moves

`roster hospital` builds 62 paired posts, changing at 07:00 and 19:00 with staggered
half-hour breaks. They cover all eight pods, theatre teams, ICU and ward stations,
ambulance, triage, imaging and support services. The roster is a sample, not full
staffing for 1,237 rooms. Staff at rest can wait at their posts. Ancillary rounds,
cleaning, meals, security and pharmacy checks are timed job counts and lines.
Off-duty staff remain on the map. A visitor role can take a bedside request.

A mind scores known actions from needs, traits, values, goals, relationships and
travel. Task roles stay out of free choice. A completed act can advertise more work.
The clinic ticket keeps triage priority and posting order. Bidders compete on route
cost, speed, skill and conscientiousness. A late bidder with a material advantage can
relieve a walker. Losing a holder reopens the slot. Treatment spends dressing packs.
Porters learn of an empty cabinet and can draw from a finite store.

This models one major incident per casualty. Requests deduplicate by task and person
for the life of the save. Care paths are authored in the catalogue. The people doing
the work are chosen at runtime. The ambulance travels in a straight line, and crew
members can arrive separately. Lifts have a wait but no capacity. On large maps routine
sight searches only the observer's room. Inactive and distant people miss observations.
The roster and room names assume this particular hospital.

## Clinical scope

- The [WHO adult IITT](https://cdn.who.int/media/docs/default-source/integrated-health-services-%28ihs%29/csy/iitt/triage-and-treatment_adult.pdf)
  supplies red, yellow and green priorities. The subset covers response, extreme pulse,
  bleeding and threatened limb. Walk-in severity represents symptoms abstractly.
- The [Resuscitation Council UK ABCDE approach](https://www.resus.org.uk/library/abcde-approach)
  orders the survey. Staff estimate observations with skill-dependent error.
  [ATLS haemorrhage classes](https://www.ncbi.nlm.nih.gov/books/NBK470382/)
  inform blood loss bands. Continuous vital signs, initial loss, bleeding control
  and fracture findings are game approximations.
- [NICE NG39](https://www.nice.org.uk/guidance/ng39/chapter/recommendations)
  informs bleeding control, the early treatment window and limiting imaging in
  instability. Portable films can overlap blood replacement. The
  [CRASH-2 trial](https://pubmed.ncbi.nlm.nih.gov/21702233/) informs the timed
  tranexamic acid course. The game tracks delivered dose without modelling drug
  efficacy. Blood is an abstract volume. There is no compatibility testing,
  component protocol, full differential diagnosis or anaesthetic pharmacology.

## Data and replay

Place files use metres and plan coordinates x,z written as x,y. A `level NAME floor=0 h=4`
starts a storey. A `room NAME x,y x,y x,y ... kind=K group=G` defines a polygon.
Walls take endpoints and `h=`, `t=`. Windows take a point, width, heading and sill.
Doors use `door NAME rooms=A,B hinge=x,y width=1 heading=90`. A `link rooms=A,B at=x,y`
across floors requires `kind=stairs` or `kind=lift`. Beds use the lift-only route table.
Room references may precede definitions. Without levels the map has one ground floor.

The catalogue is ordered text. Styles set pace, directness, jargon and stress. Jobs
supply hours, breaks, skills and style. Acts supply seconds, target, preconditions
(`pre`), effects (`fx`) and a description (`does`, underscores for spaces, tilde for
the target). Kinds list acts and stock. Tasks use
`roles=NAME:COUNT:ACT:JOB:SKILL:MIN`. Numeric `post` effects index task lines from
zero. Keep their order when extending the catalogue.

`--save FILE` and `--load FILE` write and resume a self-contained little-endian
`MIND` version 5 snapshot. It carries seed, tick, place and catalogue text, things,
tasks, queue, events, log, cues, watchers, budgets and people including their current
actions, memories, relationships, shifts and bodies. The trailing 32-bit checksum
detects accidental damage. Use trusted local files. Earlier versions are refused.
A resumed demo prints only new lines. A 15-minute save followed by 90 more minutes
matched an uninterrupted 105-minute cyclist run byte for byte.

## Checks

`blood test --release engine/mind` includes the two outcomes and real lift journey.
Four clerks crossing a doorway were compared at one and two hours with near, mixed
and out-of-sight budgets. All rooms agreed, completed jobs differed by at most one
and every need differed by less than 0.005. This measures integration drift under
known work, not agreement in unsighted emergencies.

Twelve isolated mutations in a scratch copy were caught. The role test counts
candidates. Clinical tests caught lost limb priority, a raised pulse cutoff, flat
pressure, flat breathing, ineffective bleeding control and an accelerated loading
dose. Social tests caught missing listener and room checks and lost trust. Team
tests caught inverted conscientiousness and disabled takeover. The first pass
missed the role leak, early dose and bleeding rate. Direct assertions caught all
three on repetition.

Run `blood run --release mind_demo.main -- --people 1000 --bench`. For whole-process
figures build with `blood build mind_demo.main -o /tmp/mind_demo` and use
`/usr/bin/time -l /tmp/mind_demo --people 1000 --bench` on macOS or `-v` on Linux.
The tick timer excludes setup. It uses the small street map, logging off, two
watchers, 50 near, 166 mid, 400 far and 384 out, 300 warm-up ticks and five
consecutive blocks of 200. It does not measure a thousand simultaneous emergencies.
On this Linux x86-64 machine the release binary measured 1,685 microseconds per
tick at best and 1,739 microseconds on average.

### Town situations

`situation` selects nearby entrances from a seed and time slot. The town considers
one draw every 45 seconds when quiet, with four in five draws silent, within
36 metres on the ground floor. A case in progress suppresses further draws.
The [town scenes](../start/HARNESS.md) use short fixed care paths and the same urgency
function. The text demo's task catalogue, save files and procedural surgery
model remain separate.
