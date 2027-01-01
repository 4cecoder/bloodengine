# Playing without a window

`town` can play itself from a text file. It takes the same steps as the window does, a sixtieth of a second each, and no clock or
screen is involved, so a script always ends the same way. Use it to reproduce a bug, to check that a change didn't break a route, or
to look at a place without disturbing whoever is using the screen. It starts in under half a second.

```
blood build --release town.main -o town
./town --script assets/scripts/first_visit.txt
```

It prints what happened, a line each with the script's line number, and stops at the first thing that fails. It exits with 0 if
everything held and 1 if not.

| Command | What it does |
|---|---|
| `at X Y Z` | Stands there. |
| `look YAW [PITCH]` | Looks that way, in degrees. Yaw 0 looks to -z, 90 to -x; a positive pitch looks down. |
| `turn D` | Turns by so many degrees. |
| `go X Z [run]` | Walks straight to a point; fails if something is in the way for a second and a half. |
| `walk S [AHEAD] [SIDE]` | Holds the keys for S seconds; ahead and side are from -1 to 1. |
| `jog S` | Jogs for S seconds. |
| `run S` | Runs for S seconds. |
| `sprint S` | Sprints for S seconds. |
| `creep S` | Creeps, crouched, for S seconds. |
| `crawl S` | Crawls for S seconds. |
| `climb S [AHEAD] [SIDE]` | Seek a ledge; hold forward to pull up or side to traverse. |
| `jump [AHEAD]` | Jumps. |
| `wait S` | Lets S seconds pass. |
| `trip` | Trips forward; then advance with `wait S`. |
| `rise M` | Up by so many metres, flying, to look at roofs from where they can be seen. |
| `atworld X Z [HEIGHT]` | Stands at survey coordinates, HEIGHT metres above the map. |
| `ladders [METRES] [N] [DEGREES] [HEIGHT]` | So far from the Nth nearest ladder: in front (0 degrees), at its side (90) or behind (180), looking HEIGHT of the way up it (0 to 1). |
| `thing NAME [METRES] [N]` | In front of the Nth nearest thing of that name (a scan of `apps/town/things.blood`, or an alley model such as `pole`), looking at it. |
| `bicycles [METRES] [N]` | So far from the Nth nearest rack of bicycles along the front, looking at it. |
| `who N` | Who the player is from here on. |
| `eyes H` | Sets the standing eye height. |
| `use` | E: the lift button looked at, or else the nearest door; a lift's door calls it. |
| `press BUTTON` | In a lift: the button of that floor. On a landing: `up` or `down`. |
| `up` | In a lift: a floor up. |
| `down` | In a lift: a floor down. |
| `push X Z`, `push NAME [IMPULSE]` | A velocity change to the player, or a shove to a reachable object (9 N·s unless said). Advance with `wait S`. |
| `lift [NAME]` | Picks up a reachable object. |
| `drop` | Puts down what is held. |
| `throw [SPEED]` | Throws what is held, at 6 m/s unless said. |
| `prop NAME [STATE]` | Prints where an object is and may require it held, broken, awake or asleep. See docs/engine/PROPS.md. |
| `impacts` | Prints and clears the recent contact sounds. |
| `bars [X] [Z] [R]` | The first thing at each bar, or those within R metres of a point. |
| `enter [N]` | Gets into a free seat in reach. |
| `leave` | Gets out, once stopped and paid. |
| `hail` | Calls a taxi in reach. |
| `pay` | Pays the fare. |
| `drive AHEAD STEER S` | Drives from the driver's seat for S seconds; both from -1 to 1. |
| `route X Z ...` | Drives through these points. |
| `aircraft KIND` | A free aircraft of kind 0 to 5 where the player is. |
| `air S [AHEAD] [SIDE] [JUMP] [TURN]` | Flies for S seconds. |
| `aircheck SEATED [LOW] [HIGH]` | Fails unless seated or not (1, 0) and between these heights. |
| `clock HOURS` | Sets the time of day, 0 to 24. |
| `sky COVER [SHEET] [VEIL]` | Holds the clouds at an amount from 0 to 1: heaps, sheets, high wisps. |
| `expect speed V [SLACK]`, `expect room NAME`, `expect storey NAME`, `expect near X Z [R]`, `expect height Y [R]`, `expect discharged N` | Fails if it isn't so. |
| `state` | Prints where the player is, the room, the speed, the open doors close by and the hour. |
| `heard` | What each foot came down on since last asked, `!` for a landing. |
| `care` | Prints the hospital's rooms or destinations, positions, priorities and totals. |
| `care-day` | Times a whole day of care on a fresh hospital. |
| `scene NAME [RATE]` | Starts a hospital case and runs its timers 1 to 120 times as fast. |
| `reflect N` | Turns reflections off (0) or on for the pictures that follow. |
| `scale S` | Draws the pictures that follow at S (0.5 to 1) times their size and enlarges them. |
| `sight N` | 0 draws rooms that can't be seen too, to compare. |
| `lamps N` | 0 puts the lamps out, to compare. |
| `lasting N` | 1 keeps the sky going from picture to picture, as play does: for faults that only show in motion. |
| `settling N` | 0 takes a picture without first finishing what is streaming in: one step of a walk. |
| `lodeye off`, `lodeye X [Y] [Z]` | Chooses levels of detail from here rather than from the camera. |
| `without [PART] ...` | Leaves parts out of pictures and timings, to see what each costs, until the next `without`. |
| `cut N` | The haircut of whoever `who` chooses next; -1 for their own. |
| `feel NAME` | The face of that feeling on the next picture, or `none`. |
| `light` | What the sun and sky give now, and how many times darker open shade is than flat ground in the sun. |
| `probe X Z [REACH]` | Names the lots whose outline lies within REACH metres of X Z. |
| `bits` | A number of the exact bits of the player, vehicles, machines, things, people and time, to compare two builds. |
| `census` | Rooms, blocks and triangles of every storey. |
| `unseen` | Which groups of furniture are left out here, and their rooms. |
| `landcheck` | Checks the land and says what it finds. |
| `alleycost` | Times 100 selections of what stands in the alleys here. |
| `site NAME` | Loads `windsor` or `hospital` and its surroundings, afresh. |
| `plan STYLE FILE` | Saves a place file for brick, colonial, barra or shop. |
| `boxes FILE` | Every thing of every place with its blocks, for tools/art/boxy.py. |
| `stairs` | Every flight of stairs by kind, how many fail each limit, and the worst. |
| `streetdrive` | Times 600 steps of terrain and paving on the processor, east at 70 m/s. |
| `streetmesh FILE` | Writes the terrain and paving triangles about the player, for the checks in docs/game/STREETS.md. |
| `street FILE` | A processor-drawn picture of the architecture from eye height, as PPM. See docs/engine/SHAPES.md. |
| `shot FILE [BACK]`, `shot FILE face D`, `shot FILE body DIST TURN [HEIGHT] [PITCH]` | A PNG: through the player's eyes; over the shoulder from BACK metres or the nearest wall; of the face from D metres ahead; or of the body from DIST metres, TURN degrees round, looking at HEIGHT, PITCH degrees down. |
| `film FILE [N] [EVERY] [WAY] [D] [TURN] [HEIGHT]` | N pictures, FILE-100.png and on, one every EVERY sixtieths of a second, of the player going (`walk`, `jog`, `run`, `sprint`), from D metres at TURN degrees. |
| `drinks KIND FILL TILT AGE CHILL ...` | A still life of vessels on a table (beer, cola, can, coconut, bottle), each so full and so tipped. |
| `props X Y Z` | Rows of balls of each material, to judge them by. |
| `time N [face D]` | The graphics card's time for a frame here, over N frames. |
| `time all [NAME] [N] [passes]`, `time all NAME N speed V` | Walks N frames as in play and prints one `MEASURE` line, which the speed gate reads; `passes` adds each drawing pass, and `speed` goes at V metres a second as in a car. |
| `time cpu [N]` | The processor's time a frame by stage, walking. |
| `time what` | Where the triangles of this picture are. |
| `time passes [N]` | Each drawing pass alone on the card. |
| `time start` | How sharp the windowed game would find this computer can draw. |
| `time against [N] [face D]` | The whole picture and the one `without` something by turns: what it costs. |
| `throng auto`, `throng N` | So many small people about the player, whatever the hour and place hold; `auto` goes back. |
| `throng pin BODY CYCLE DISTANCE SIDE TURN [PHASE] [WARDROBE]` | One person set down ahead of the player; TURN 0 faces them. |
| `throng way N [DIST] [SIDE] [TURN] [WHO]` | Somebody sitting (N 0 to 2) or lying (3 to 6) on the ground ahead. |
| `throng seats REACH` | Somebody at every seat within so many metres. |
| `throng lineup FAR [WHICH] [TURN]` | Six of one wardrobe side by side at so many metres. |
| `throng ladder [FRACTION] [DIRECTION]` | The nearest walker put on the nearest ladder, so far up it, going up (1), down (-1) or still. |
| `throng ungrip` | Lets go of who `throng grip` holds still. |
| `throng weather [RAIN] [SEA]` | Everyone rained on and stood in the sea to that height; -1 -1000 is the day's own. |
| `throng unpin` | Takes away everyone `throng pin` set down. |
| `throng acts [where]` | What the people within 60 m are doing. |
| `throng count` | How many walk and are drawn, and the ground round the player. |
| `throng sipat N K DIST [WHERE]` | Beside the Nth drinker at a bar, at the Kth moment (0 to 5) of a sip; WHERE is `chair`, `stool` or `terrace`. |
| `throng fillat N FRACTION STAGE [DIST] [SEAT] [STRAW] [EYE]` | Like `sipat`, for a glass so full (0 to 1) with the sip at STAGE (0 down, 1 up, 2 at the lips). |
| `throng grip OBJECT N K [VIEW] [HAND]` | The Nth person standing about held still with a drink, phone or bag, at the Kth moment of a sip. |
| `help` | Lists the commands. |

A line with a command that isn't in the table, or with the wrong things after it, stops the script and says what was expected.
`--size WxH` sets the size of pictures. In a test, use `Script.act` and `Town.step` directly: see `apps/town/town_tests.blood`.

To add a command: a function in the file of its subject under `apps/town/script/`, and a line in the list in
`apps/town/script/table.blood`. One that needs the graphics card or files also takes a name in `Device` and a line in
`Script.on_device`. The table above is that list: `tools/ci/commands.py --write` makes it anew, and `static.sh` fails when they differ.

Never open a window to test something: whoever is at the screen may be playing in theirs.

## The performance gate

What is measured is the game as players get it, made by `tools/build [OUT]`: a release build optimised across its units at link time,
which takes a clang with an `ld.lld` of the same major version (on a Mac, Apple's clang and linker). The compiler builds the game in
many units; a plain `blood build` can't inline from one into another, takes a few per cent more work, and by how much moves whenever
any function does. `tools/build` says which compiler it took and checks that the linker did it. For
everyday work `blood build` is enough.

Each limits file says what it was taken from: with `"built": "lto"` the gate judges only what `tools/build` made; without it, the limits
came from plain builds (the Mac's still do) and `--accept` with a `tools/build` binary moves them on.

`python3 tools/perf/gate.py BINARY` walks through the scenes in `tools/perf/scenes.txt` twice and fails if anything is over
`tools/perf/budgets.json`. It takes under a minute, needs a Mac and opens no window. Making something faster, or adding something that costs:

1. **Red.** Lower the limit in `budgets.json` to what it should be, or add a scene that shows the trouble, and see the gate fail for that reason.
2. **Green.** Change the code until it passes. The `MEASURE` line names the stage, the frame and the job to look at.
3. **Keep it.** `gate.py BINARY --accept "why"` writes the new limits, and the reason goes into the file and the commit. Raising a limit
   is a decision with a reason, never a way to get past the gate.

Draws, triangles and memory are the same on every run and may rise by 3%. `work` is millions of instructions a frame: time changes with how fast and
hot the processor runs (a third, from one run to the next), this doesn't. It may rise by 5%, and by six tenths in the worst frame (one in the street jumps about for a reason not found yet). Times are
only judged with `--against OTHER_BINARY`, both builds by turns. Goals for 60 pictures a second are in `gate.py`; those not met yet are printed.
Where the work can be counted without a card (strands a step, points sent), count it in an ordinary test too: that runs anywhere.

## Changing things while it runs

The window reads the place, the grounds and `assets/materials.txt` again when they change, in place, without closing. A file with a
mistake in it is named and left out until it's right. `--keep FILE` writes where you stand twice a second and starts there next time,
so that a new build picks up where the old one was.

Split by how often things change: what changes hourly (places, materials) is files that are read again; what changes daily (play:
`apps/town/play.blood`) knows nothing of windows or the card; what hardly changes (the window, the card) is `engine/gfx`. Code itself
can't be swapped in a running window yet: that needs play as a library of its own, with its state kept outside of it.

## Watch a hospital case

Build the default hospital through at least level 7. Try `--script assets/scripts/rounds.txt`
for two arrivals or `--script assets/scripts/operation.txt` for the lift journey and discharge.
Insert `shot` at the camera stops on a Mac. `care` prints the current rooms or destinations,
positions, priorities and totals. `expect discharged 1` checks one completed exit.

`scene courier 60` starts a case and runs service timers at 60 times normal speed.
The optional integer is 1 to 120 and applies to all active cases. Doors, walking and
cars keep their normal speed. Starting a scripted case silences automatic scene selection.
A full entrance refuses the command. The window accelerates care while N is down.

Edit `assets/world/rounds.txt` with one row per scene. The columns are
`scene NAME WHO ENTRANCE CARE COMPLICATION`. WHO labels the chart. Use `walk` or
`ambulance`, then `routine`, `urgent` or `surgery`. The last word can be `none`,
`together` for two arrivals, `retake` for a second film or `worse` for a priority change.
The supplied cases are runner, twins, courier, keeper and visitor.

Run `--script assets/scripts/clinical_day.txt` on a fresh town for the [clinical day](../people/PEOPLE.md).
## Outdoor survey

`assets/scripts/walk.txt` makes 40 PNGs in the working directory. `eyes 1.6` sets standing eye height after a stop.
`site windsor` and `site hospital` load the named plan and its own surroundings, resetting that simulation.
`alleycost` measures 100 instance selections at the eye and prints their mean in microseconds. It excludes uploads.
For CPU-only runs, replace the shot lines with `alleycost`. See [Alleys](../game/ALLEYS.md).

- `light` says what the sun and sky give now, and how many times darker open shade is than flat ground in the sun (5 to 8 on a clear day).
- `time start` does what the windowed game does before play to find how sharp this computer can draw.
