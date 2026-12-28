# Changing the game while it runs

    tools/live/live.py --place assets/world/windsor.txt --grounds assets/world/windsor_graded.txt

plays the game and watches the source. Save a file, and a few seconds later the running game goes on with the new code: you stand where
you stood, the same people walk on, the same hour passes.

## Split by how often things change

| Part | What's in it | How it changes |
|---|---|---|
| The program (`out/live/game`) | the window, the card, the sound, Blood's runtime, the loader (`apps/town/native/live.c`) | hardly ever: a new start |
| The module (`out/live/*.dylib`) | `Game.frame` and all it calls: the game, the engine's packages, the shaders' text | each time a source file is saved |
| The data (`assets/`) | places, grounds, materials | read again twice a second, by any build |

The module is Blood, compiled for release like the rest, and entered once a picture through a pointer, so the game runs as fast as in one
piece. The build that's handed out has no module: `Game.frame` is called directly.

`Game` (`apps/town/game.blood`) holds all that lasts between pictures. It lives in a box of `std.hot`, which belongs to neither part. A
type in there can't hold a function or a borrow (`std.Storable`), so nothing in it points into code that has been replaced.

## What shows when

- How things move and act: at the next picture.
- What makes the drawn world (shapes, buildings, plants): the world is shown again, about as long as at the start.
- The renderer and the shaders: the same, and the card's programs are made again.

`words` in `tools/live/live.py` decides by the file's place. A file that doesn't compile changes nothing: the error is printed and the
game plays on.

When a field is added to anything `Game` holds, its layout changes. The compiler writes a hash of the layout beside each module; if it
isn't the one the program started with, the game is closed, built and opened again at the same place, but the people begin anew.

## Measured (8-core M1, 2026-12-28, with other work going on)

- A line changed in the walkers' code: 3 to 5 s to build the module. Loading it: a third of a second.
- A shader changed: 5 s to build, then the world is shown again.
- Before this, each change cost a build and a new start of about 19 s to the first picture.

## Limits

- Modules that were replaced stay loaded, and the renderer that was replaced isn't freed: after some dozens of shader changes, start again.
- What's worked out once at the start (`Town.read`) is only worked out again when a data file changes.
- All of Blood's code is in one module. Splitting the renderer from the game would make each build shorter, and needs the two to agree on
  `Scene` across modules.

`--live FILE --shot x` plays with no window; `shot PATH` in FILE then saves a picture. That's how it's tried by scripts.
