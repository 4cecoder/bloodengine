# People on foot

## Wiring town

1. Add a capability-free dependency on `be.people`. In Town.read pass the same
   `text = be.people.aligned(raw)?` to `be.mind.World.new` and `be.place.storeys`.
   This repairs 24 ward hinges outside the wall shared by the two rooms. Without
   it 48 rooms are cut off. The file on disk is unchanged.
2. Build `mesh = be.people.building(all)` and `bank = be.people.bank(all)` once.
   Replace town's Door and Car definitions and vectors with `bank.doors` and
   `bank.cars`. Draw and collide with `door.leaf.body(door.now)` and the car at
   `car.y`. Gate g owns leaves `first[g]..first[g+1]` in storey and plan order.
   Manual use calls `bank.request(g,id,feet)` until ready. Use `leaf.use_from`
   for a manual close. A lift ticket belongs to the first id in `lines[j]`.
   Set its car goal to the requested floor and release the ticket on exit or
   cancellation. Remove town's separate closer and car updates.
3. Give each mind the same dense index in `People.bodies`. Spawn with
   `people.add(be.people.trip([stop],mode,speed,be.people.IDLE))` at a free,
   unoccupied cell. Use `mesh.near(level,point,mode,reach)` and `mesh.position(k)`.
   Storey indices start at zero. Mind y is world z. Heading zero faces +Z.
4. Every sixth 60 Hz step call `people.tick(mesh,mut bank,mut world)` once.
   It runs World.step, holds abstract walking with World.wait, routes new choices
   and writes feet, facing and room back for perception. It owns pedestrian waits.
   World still owns vehicles. For commands supplied by town, set ordinary trips
   in id order, call `people.step(mesh,mut bank)` and `people.sync(mut world)`
   instead, then build the sense grid. Keep the input source outside this package.
   Use `Line.slot(id,front,unitBack)` for desk or landing approaches, route to
   the slot, serve rank zero and call `leave` on departure. Use `People.pair`
   for two companions. For a bed, draw both `trip.handler(pose,front)` samples.
5. `mesh.route(start,end,mode,lifts)` returns an empty path on failure. Never
   start an empty trip. Cache `flood` fields for repeated starts. One hospital
   predecessor array costs 16 MiB. Build `outside(grounds,bounds)` per tile.
   Town must connect tile edges and thresholds and invalidate routes on edits.
6. For a clear reserved trip, use `trip.at(seconds)` directly. For known delays
   record the before/after route clock with `Schedule.record` each tick during
   booking or rehearsal, then use `trip.at(schedule.elapsed(seconds))`. Resume
   at that route time. Rebook on changes. Unscheduled encounters need live
   steering. The timetable preserves holds, not lateral avoidance offsets.

## Drawing

Call `frames.write(i,body,seat,dt)` in dense order. Interpolate positions between
ticks. Each row in `Frames.data` has 29 floats. Vectors are world xyz.

| Offset | Value |
|---|---|
| 0, 3, 4, 5 | feet, heading in radians, m/s, rad/s |
| 6, 7 | leg or action phase, transition weight |
| 8, 11, 14 | gaze, left and right hand targets |
| 17, 20, 23 | seat contact, left and right tread contacts |
| 26, 27, 28 | seated or prone weight, left and right hand weights |

Feed 0, 3, 4 and 8 to `Crowd.set` as Intent.at, heading, speed and look with
looking enabled. Use NO_CLIP for gait. For timed actions extend Crowd.frame
before skinning. Map the byte arrays `previous` and `activity` to clips,
sample `Library.sample(clip,phase*duration,false)`, mix poses by 7, align the
pelvis to 17 by 26, then solve gaze, hands and feet. Town supplies furniture
orientation and maps acts to SIT, LIE or PHONE. The rail and phone are estimated
targets. Existing crowd playback alone cannot apply these contacts.

## What was measured

Run `blood build --release people_demo.main -o /tmp/people && /tmp/people`
from the root. On a Threadripper 1950X, building 4,212,564 cells took 0.47 s.
The forecourt flood reached 1,224 usable rooms, excluding shafts and the void.
At 1,000 bodies, 160 ticks averaged 0.652 ms live and 0.014 ms sampled, excluding
mind, path search and drawing. The day checks 1,440,000 scheduled 3.5 m out-and-back
walks on disjoint swept segments, 900 indoors and 100 outside. Minimum centre
separation was 1.125 m. No deadlines missed. The live cycle stalled at most 0.1 s.
This does not establish a jam bound for a day of changing mind decisions.

The PNGs show the last 2.4 s of motion, with gold rings for chairs. All 28 shift,
16 rush and 48 evacuation trips finished. Minimum body gap was 3.5 cm and longest
stop 1.3 s. The lanes look regimented because their starting files are prescribed.
The evacuation covers two exits only. In bed.png follow the arrows between the
gold lift rings. Both handlers cleared the sampled cells in 151.1 s. The bed
uses a centre disc and two handlers, so rigid corner sweep remains approximate.

## Basis

The 12.5 cm cells use inflated oriented boxes, shared edges and a simple-polygon
funnel. No Recast code was copied. Steering projects once per neighbour using
[reciprocal velocity obstacles](https://gamma-web.iacs.umd.edu/ORCA/), then checks
relative sweeps. It can stop in a bottleneck. Speeds use
[adult decade means](https://www.physicaltherapy.utoronto.ca/sites/default/files/assets/files/11walking-speed-age-and-sex-specific-normative-values-final.pdf),
[a fast pace ratio](https://www.ipts.org.il/_Uploads/dbsAttachedFiles/Fal.pdf#page=37)
and a [load energy approximation](https://www.dst.defence.gov.au/sites/default/files/publications/documents/DSTO-TR-2765.pdf#page=49).
[Injury slows gait](https://pubmed.ncbi.nlm.nih.gov/30890177/). The linear pain
multiplier is a game assumption.

## Hospital routines in town

Six workers share a west-side flat and take turns on reception, security and porter shifts.
`apps/town/rounds.blood` uses the mind director, needs, shift and speech systems, the pedestrian
mesh and door bank, and the crowd's Life playback. Choices run once a second and movement at 10 Hz.
The window and scripts feed Rio time and rain. The mesh joins level one to the pavement and the brick flat.
The trip test checks a route into the flat, then walks a clerk to work, interrupts for food and checks resumption.
The shop line uses the same Line as the lifts. The clock can run faster than walking.

Crossing walkers keep their traffic and casualty roles. Up to eight local memories record the actor,
place and tick of horns, impacts, falls and help. A noise redirects gaze without cancelling a trip.
Conversations use mind speech acts and gaze, without audible dialogue. Chair contact uses the sitting
clip without pelvis IK. Indoor staff and street walkers are still separate groups.

## Contested trips

Book takes a ticket for the destination and every door and lift on a mesh route together.
An older conflicting ticket wins. Waiting spots and destinations must clear thresholds.
Pass the same place number for different approaches to one seat. Dispatch when requests
or arrivals change, then cancel or rebook after use. A route that never finishes can
block its followers. This deliberately trades lift throughput for predictable progress.

Run the release people_demo with `--conflicts`. In two generated storeys with ten lifts,
100 people competed for chairs and beds every two hours for 24 simulated hours.
All 1,200 visits and returns finished, zero stuck at the two-hour deadline. The longest
queue was 642.9 simulated seconds. Setup and 85,776 active 10 Hz steps took 6.432 s here
(75 microseconds per active step). Empty periods skip ahead once everyone is back and
the doors shut. This measures movement and arbitration without drawing or minds.

The distinction between hearing an event and witnessing it follows the perception and
response ideas in the founder's GuardPerception, PoliceMechanic and npc_behaviour_engine
notes (read only, no code copied). A fall or aid requires sight through the street's
static barrier grid. A horn or crash carries through walls. The two closest eligible
witnesses within 28 metres call and help. The sight test approximates solids by boxes,
ignores moving cars and treats panes and sheers as transparent.

## Clinical day

[Script controls](../start/HARNESS.md) drive the same Care as the window. Two forecourt
and two ambulance positions feed triage. The existing [IITT subset](MIND.md)
orders ready cases, then ticket age breaks ties. Red skips the seats. Roles cover
triage, examination, radiography, treatment, surgery with anaesthesia and scrub,
ward and discharge. Durations are fictional. Care checks room fixtures at load.
It reserves the destination and conflicting routes before moving. Other departments
continue during treatment. There is one theatre and one ward bed in this scenario.

The town supplies live lift positions and physical door openings. Its extra cubicle
doors are skipped when matching bank indices. Routes include open hinged leaves,
closed bolted panels and clearance for other stations. The player and separately
stepped pedestrians supply the same guest positions to collision and gaze checks.
A blocked passage can still delay work indefinitely. Crowd pace uses the easing
polynomial from [Bloodshot](https://github.com/anomalyco/bloodshot/blob/bb6c29a/src/character/rig/style.blood)
(MIT). Isolated original samples at 0.25 and 0.75 agreed with the port.

The 24-hour test runs 864,000 steps at 10 Hz with 150 registered bodies. Four
patient slots are reused for 130 arrivals. Ten fixed posts have two shifts.
Another 136 bodies on other floors each walk one clear return route every hour.
The audit counts unfinished discharges and missed returns, checking patient
separation and walkability. Time to triage starts at scheduled arrival, including
any wait outside. Timing includes scheduling, care and pedestrian updates. It
excludes setup, validation, rendering and the rest of town. The audit uses the
pedestrian door bank. A separate integration test uses town's lifts and leaves.

The ambulance scene begins at a parked vehicle. A bystander's call schedules an
arrival without transferring the actual street body. Patients walk, including
surgical cases. Furniture poses use an occupied approach cell and a separate
display position. Getting onto a bed is a pose change. Staff use generic gestures,
share a visible body between shifts and take interruptible breaks at their posts.
There is no instrument manipulation, uniform assignment or audio dialogue.

On this Linux machine the release run finished 130 discharges, four operations
and 3,264 local rounds with zero stuck. Mean time to triage was 88 simulated
seconds and the maximum was 317. Mean clinical step time was 11.5 microseconds.
The slowest was 0.882 ms, with zero over 2 ms in this run. Machine load can
change wall times. This does not measure the complete rendered frame.
