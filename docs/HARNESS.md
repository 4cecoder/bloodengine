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
| `jump [AHEAD]`, `wait S` | |
| `use` | E: the lift button looked at, or else the nearest door; a lift's door calls it |
| `press NAME` | In a lift: the button of that floor. On a landing: `up` or `down` |
| `up`, `down` | In a lift: a floor up or down |
| `expect room NAME`, `expect storey NAME`, `expect near X Z [R]`, `expect height Y [R]` | Fails if it isn't so |
| `state` | Prints where the player is, the room, the speed and the open doors close by |
| `clock HOURS` | Sets the time of day, 0 to 24 |
| `sky COVER SHEET VEIL` | Holds the clouds at an amount from 0 to 1: heaps, sheets, high wisps |
| `heard` | What each foot came down on since last asked, `!` for a landing |
| `shot FILE BACK` | A picture over the player's shoulder, from BACK metres or the nearest wall |
| `plan STYLE FILE` | Save a local place file for brick, colonial, barra or shop. |
| `street FILE` | CPU eye-height PPM of the architecture. See [SHAPES](SHAPES.md). |
| `shot FILE` | A picture through the player's eyes, as PNG. Needs a graphics card, and no window |
| `reflect 0` or `reflect 1` | Turns reflections off or on for the pictures that follow (on to begin with) |
| `shot FILE face D` | A picture of the player from D metres ahead, looking back at them |
| `time N` | The graphics card's time for a frame here, over N frames |

`--size WxH` sets the size of pictures. In a test, use `Script.act` and `Town.step` directly: see `apps/town/town_tests.blood`.

Never open a window to test something: whoever is at the screen may be playing in theirs.

## Changing things while it runs

The window reads the place, the grounds and `assets/materials.txt` again when they change, in place, without closing. A file with a
mistake in it is named and left out until it's right. `--keep FILE` writes where you stand twice a second and starts there next time,
so that a new build picks up where the old one was.

Split by how often things change: what changes hourly (places, materials) is files that are read again; what changes daily (play:
`apps/town/play.blood`) knows nothing of windows or the card; what hardly changes (the window, the card) is `engine/gfx`. Code itself
can't be swapped in a running window yet: that needs play as a library of its own, with its state kept outside of it.
