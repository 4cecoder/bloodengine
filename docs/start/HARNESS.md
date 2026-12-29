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
| `at X Y Z` | Stands there |
| `look YAW PITCH`, `turn D` | Looks that way, in degrees. Yaw 0 looks to -z, 90 to -x; a positive pitch looks down |
| `go X Z [run]` | Walks straight to a point; fails if something is in the way for a second and a half |
| `walk S [AHEAD] [SIDE]`, `jog S`, `run S`, `sprint S`, `creep S`, `crawl S` | Holds the keys for S seconds; ahead and side are from -1 to 1 |
| `climb S [AHEAD] [SIDE]` | Seek a ledge, hold forward to pull up or side to traverse |
| `push X Z`, `trip` | Apply a world velocity change or trip forward, then advance with `wait S` |
| `push NAME [IMPULSE]`, `lift [NAME]`, `drop`, `throw [SPEED]` | Move a reachable object. Push defaults to 9 N·s and throw to 6 m/s. Advance with `wait S`. |
| `prop NAME [STATE]`, `impacts` | Print position and optionally require held, broken, awake or asleep. The second command prints and clears recent contact sounds. See [Loose objects](../engine/PROPS.md). |
| `jump [AHEAD]`, `wait S` | |
| `use` | E: the lift button looked at, or else the nearest door; a lift's door calls it |
| `press NAME` | In a lift: the button of that floor. On a landing: `up` or `down` |
| `up`, `down` | In a lift: a floor up or down |
| `expect room NAME`, `expect storey NAME`, `expect near X Z [R]`, `expect height Y [R]` | Fails if it isn't so |
| `state` | Prints where the player is, the room, the speed and the open doors close by |
| `clock HOURS` | Sets the time of day, 0 to 24 |
| `sky COVER SHEET VEIL` | Holds the clouds at an amount from 0 to 1: heaps, sheets, high wisps |
| `heard` | What each foot came down on since last asked, `!` for a landing |
| `film FILE N EVERY WAY D TURN` | N pictures, FILE-100.png and on, one every EVERY sixtieths of a second, of the player going (`walk`, `jog`, `run`, `sprint`), from D metres at TURN degrees: 0 behind, 90 their right |
| `shot FILE BACK` | A picture over the player's shoulder, from BACK metres or the nearest wall |
| `plan STYLE FILE` | Save a local place file for brick, colonial, barra or shop. |
| `thing NAME METRES N` | In front of the Nth nearest thing of that name (a scan of `apps/town/things.blood`, or an alley model such as `pole`), looking at it |
| `bicycles METRES N` | So far from the Nth nearest rack of bicycles along the front, looking at it |
| `atworld X Z HEIGHT` | Stand at survey coordinates, HEIGHT metres above the map |
| `streetmesh FILE` | Export the drawn terrain and paving triangles around the observer for the [street checks](../game/STREETS.md) |
| `streetdrive` | Time 600 CPU terrain and paving steps east at 70 m/s, without GPU upload |
| `street FILE` | CPU eye-height PPM of the architecture. See [SHAPES](../engine/SHAPES.md). |
| `shot FILE` | A picture through the player's eyes, as PNG. Needs a graphics card, and no window |
| `lasting 1` | Keeps the sky going from picture to picture, as in play, where each picture draws it anew otherwise: for faults that only show in motion |
| `reflect 0` or `reflect 1` | Turns reflections off or on for the pictures that follow (on to begin with) |
| `scale S` | Draws the pictures that follow at S (0.5 to 1) times their size and enlarges them with a cubic filter; 1 to begin with |
| `shot FILE face D` | A picture of the player from D metres ahead, looking back at them |
| `shot FILE body DIST TURN HEIGHT PITCH` | A picture of the player from DIST metres, TURN degrees round (0 behind, 90 their right, 180 in front), looking at HEIGHT metres up their body, PITCH degrees down (default 0) |
| `time N` | The graphics card's time for a frame here, over N frames |
| `time all NAME N` | Walks N frames as in play and prints one `MEASURE` line: draws, triangles, kilobytes sent a frame, megabytes held, the card's time, the thread's own processor time by stage, the worst frame, its stage and the crowd's longest job in it |
| `time all NAME N passes` | The same, and what each drawing pass costs as it goes |
| `lasting 1` first | Without it, scripts draw the whole sky anew for each picture, which play doesn't |

`--size WxH` sets the size of pictures. In a test, use `Script.act` and `Town.step` directly: see `apps/town/town_tests.blood`.

Never open a window to test something: whoever is at the screen may be playing in theirs.

## The performance gate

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
