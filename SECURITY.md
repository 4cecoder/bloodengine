# Security

**Please don't write the details of a security fault in a public issue.** Private reports aren't switched on for this repository yet. Until they
are, open an issue that says only that you have found a security fault and which part of the engine it is in, and wait for a maintainer to
arrange a private way to send the rest.

In the private report, say what an attacker could do, how to make it happen, and the commit and system you saw it on. A short script or file that shows it helps most.
Please leave time for a fix before telling others. Fixes go to `main`; there are no older versions to mend yet.

## What counts

- A file, script, save or network message that makes the engine run code, or read or write what it shouldn't.
- A way for one player to take over, crash or spy on another's game.
- A change to the build or the checks on GitHub that could reach a contributor's machine.

A crash that needs you to break your own files is an ordinary bug: open an issue.

## Native code

Nearly everything is written in Blood. What isn't:

| Where | What it is for |
|---|---|
| `engine/gfx/native` | The window, input and graphics card |
| `engine/sound/native` | The loudspeakers |
| `apps/town/native` | Loading a new build of the game's own code while it runs, for developers ([how](docs/start/LIVE.md)) |
| `engine/props_timing/test_mode.c` | Tests only: whether they were built with optimisation |

No other package may contain native code without a line here, and `allow_ffi` is given only to the first two.
