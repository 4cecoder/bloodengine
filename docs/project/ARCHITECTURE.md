# How the code is put together

The aim: hard to break, easy to add to. Someone new should find the one place a thing belongs, add it without touching much else, and be
told by a check, not by a reviewer, when it's in the wrong place. This page is the plan as well as the rules; [Where it stands](#where-it-stands)
says what isn't true yet.

## Layers

Each layer may use those above it in this table, never those below. Within a layer there are no loops.

| Layer | Folder | What it is | Knows about |
|---|---|---|---|
| Ground | `engine/core` | Maths, hashes, random numbers, the same on every machine | nothing |
| Parts | `engine/*` | One subject each: physics, cloth, roads, trees, sound | `be.core`, and parts under it |
| The game | `game/*` | Rio: its land, streets, buildings, people, and the rules of play | the engine |
| Programs | `apps/*` | A window, a command line, a demo. Thin | anything |

The engine holds nothing about Rio, the hotel or the hospital. A game package that would serve another game belongs in the engine.

## What each package owes the rest

- **One subject**, said in one sentence at the top of `package.blood`. If the sentence needs "and", it's two packages.
- **A small front door.** Only what others call is public; the rest is private, so it can change freely.
- **Its own tests**, that run without the rest of the game.
- **Deciding apart from drawing.** What players share is worked out in one place, with no card; how it looks is worked out from that.
- **Names say the subject**, not the kind of code: `kiosk`, never `utils`, `common` or `helpers`.
- **A type and its methods live together.** Blood finds `value.name()` only in the type's own package: a function another package hangs on a
  type is called `Type.name(value)`, so there is no adding to a type from outside.

## Adding something

Adding a thing of a kind that exists should mean one new file and one line in a list: a script command, a piece of furniture, a plant, an
outfit, a surface, a package (`tools/new`). Where it takes more, that's a fault in the design: open an issue.

## Checked, not hoped for

`tools/ci/static.sh` refuses a use against the layers, a loop, a function or file over its limit, and a package with no sentence or no tests.
What was over a limit when the check came in is on a list that may only get shorter.

## Where it stands

- The checks for layers, loops and sizes above are being written; `static.sh` doesn't make them yet.
- The engine's packages keep to the layers. Some functions in them are far too long.
- The game is mostly still one package, `apps/town`: 58 files, of which 47 use each other in a ring (counted from the compiler's lists of
  callers, tests apart). It is being taken apart into `game/`: `streets`, `land`, `bridges`, `furniture`, `facades`, `sites`, `traffic`,
  `beachfront` and `homes` are out. The ground is `rio.land.Land` now, and many of the town's functions take it and their own data. The ring stays while subjects' files
  name `Landscape`, which holds every subject's data, or `Town`, which holds it.
- Moving code to a package can change what the compiler inlines elsewhere, and so the work a frame takes: run the speed gate on each move.
  The hospital's rooms stayed in the town because as a package of their own they cost up to 6 per cent.
- The scripts' commands are one function of 800 lines.
