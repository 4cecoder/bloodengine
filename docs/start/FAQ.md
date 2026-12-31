# FAQ

## What is Blood Engine?

An open source (MIT) 3D game engine for multiplayer games, written in the [Blood](https://github.com/anomalyco/blood)
programming language. Its game is a city where you can't tell which people are players and which are computer-controlled
characters (NPCs). It is early: [PORTING.md](../project/PORTING.md) and [ROADMAP.md](../project/ROADMAP.md) say what works and what does not.

## Can I make a game with it today?

Not yet, and we would rather say so. There is no published release, no editor and no tutorial for building your own game. You can read it,
run the demos, and change them. [RELEASES.md](../project/RELEASES.md) lists what the first version is meant to contain.

## What platforms does it run on?

macOS on Apple silicon, in full. Linux draws with Vulkan and has a window and sound through SDL3, which needs a card with Vulkan 1.3 and an
SDL3 built with Wayland or X11. The window, mouse and keys have been tried on one machine, on a compositor with no monitor. Not tried: a
real desktop, X11, a loudspeaker. See [Getting Started](GETTING_STARTED.md#on-linux) and [VULKAN.md](../engine/VULKAN.md).

## Is it a multiplayer game engine in the usual sense?

Multiplayer comes first, which is unusual. The netcode is a port of PurrNet Cheetah. Several pieces are done (addresses, wire formats,
deterministic maths, pages and deltas, a pretend network); the session with prediction and rollback is not yet. The table in
[PORTING.md](../project/PORTING.md) is exact.

## What is rollback netcode?

When a player's input arrives late, the game has already moved on using a guess. Rollback rewinds to the moment of the input,
applies it, and quickly replays forward. Players feel no delay. It only works if the game is deterministic.

## What does deterministic mean?

The same inputs always give the same result, on every machine, down to the last bit. That means no system clock, no system
random numbers and no iteration order that can differ. The engine's own maths and random numbers (`be.core`) exist for this.

## What is IK?

Inverse kinematics: working out how the joints must bend so that a foot lands on the ground, or a hand reaches a door handle.
See [ANIMATION.md](../people/ANIMATION.md).

## What are "realistic NPCs" here?

People that look and behave like the people around them: they blink, breathe, queue, sit, take lifts, and decide things from what they
have seen. How far this goes is in [PEOPLE.md](../people/PEOPLE.md), [MIND.md](../people/MIND.md) and [LIVES.md](../people/LIVES.md), including what does not work.

## Why Blood and not C++ or Rust?

Blood compiles to fast native code, checks ownership at compile time, and lists the services a function uses so tests can
replace them. It is also early (pre-alpha, per its own README). That is a real cost: expect changes and rough edges.

## Where do the people and places in the pictures come from?

The people are from Google's human body models. The land is Rio de Janeiro's Barra da Tijuca, from OpenStreetMap and Copernicus
height data. All licences and credits are in the [README](../../README.md#licence).

## How do I help?

Read [CONTRIBUTING.md](../../CONTRIBUTING.md). Stars on GitHub help others find the project.

## Good first things to try

1. Run `blood run loopback_demo.main` and change the seed or the packet loss: [Your first 10 minutes](GETTING_STARTED.md).
2. Read [PORTING.md](../project/PORTING.md) and pick a step in the table. Each one says which Cheetah files it comes from.
3. Read [ROADMAP.md](../project/ROADMAP.md) and tell us which part you would build first.
4. Look at [ART.md](../art/ART.md) and [LIVE.md](LIVE.md): how things are judged, and how changes are put into a running game.
5. Draw plants: `blood run --release plants_demo.main -- out/plants` ([PLANTS.md](../game/PLANTS.md)). It draws offscreen and opens no window. Needs a Mac; we did not run it for this page.
6. Find a sentence in the docs that confused you and send a fix. Documents are meant to be short and say what doesn't work.
