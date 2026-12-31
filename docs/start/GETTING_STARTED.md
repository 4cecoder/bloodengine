# Your first 10 minutes

Blood Engine is an early, open source, multiplayer-first 3D game engine. This page takes you from nothing to a running demo,
then one small change. You need a Mac or a Linux machine, and a terminal. You do not need to know Blood (the programming language it is written in)
yet: you will read about 60 lines of it.

Be honest with yourself about the size of this: it is a young project, and Blood itself is early too. Some steps download a lot,
and the window has so far only been seen on macOS. The first run below needs no graphics at all.

## What you need

- A Mac with Apple Silicon, macOS 15 or newer, and the Xcode Command Line Tools (`xcode-select --install`); or Linux on x86-64 with
  Clang. For the game itself see [On Linux](#on-linux). If Blood warns there that your Clang compiles loops wrongly, point `BLOOD_CC` at another version.
- `git` and `curl`.

## 1. Install Blood

Blood is the language the engine is written in. Its installer puts the `blood` command in `~/.blood/bin`:

```sh
curl -fsSL https://blood-lang.org/install.sh | sh
export PATH="$HOME/.blood/bin:$PATH"
blood --version
```

The last line should print a version. The engine pins Blood `0.0.28` in `workspace.blood`; Blood downloads that version for you if
you have another.

## 2. Get the engine

```sh
git clone https://github.com/4cecoder/bloodengine
cd bloodengine
```

Ready to build your own game? [Make a game](MAKE_A_GAME.md) starts with a playable two-player example.

## 3. First run: two machines that agree

```sh
blood run loopback_demo.main
```

The first run compiles, so it takes a little longer. It printed this when we ran it, in about three seconds:

```text
machine 1: 12142581969140745543
machine 2: 12142581969140745543
120 of 120 remote inputs, same world: true
```

What that shows. Two pretend computers play 120 steps of a game over a bad network that delays and drops one datagram in five.
Each one sends its player's inputs to the other. At the end both build the same "world hash", a single big number that
summarises the whole game state. Equal numbers mean both machines ended up with exactly the same game.

That is the core idea of the engine, and it is called being **deterministic**: given the same inputs, every machine computes
the same result, bit for bit. When machines agree like this, a game only has to send inputs, not the whole world.
(Blood Engine's netcode is a port of [PurrNet Cheetah](https://github.com/PurrNet/Cheetah), which works this way. It also
**predicts** (plays ahead before the other player's input arrives) and does a **rollback** (rewinds and replays when the guess
was wrong).)

If you see something different, see "If it doesn't work" at the bottom.

## 4. Read the code

Open `apps/loopback_demo/main.blood` in any editor. It is short. The top comment says what it does, `Loopback.new(7)` makes a
pretend network, and `set_conditions` is where the bad network is set up.

## 5. Make one change, see the result

Change the numbers that seed each player's random inputs. In `apps/loopback_demo/main.blood`, find

```blood
let random: Vec<be.core.Random> = [be.core.Random.seeded(1), be.core.Random.seeded(2)]
```

and change `seeded(1)` to `seeded(5)`. Run it again:

```sh
blood run loopback_demo.main
```

We did this, and got:

```text
machine 1: 6951613066807708162
machine 2: 6951613066807708162
120 of 120 remote inputs, same world: true
```

Different players, different game, so a different number. Both machines still agree, which is the point. Then try
`loss: 0.2` in the same file: we set it to `0.6` and to `0.95` and the number did not change at all. The network got far worse
and the game did not care, because every datagram repeats the inputs that are not yet confirmed.

To undo your changes: `git checkout apps/loopback_demo/main.blood`.

## 6. Run the tests

```sh
blood test
```

This runs every test in the engine. We did not run it while writing this page, so we can't tell you how long it takes on your Mac.
Run only one `blood test` at a time in a folder: a second one cancels the first.

## 7. Seeing people (needs a Mac and a download)

The people in the pictures come from Google's human body models. They are not in the repository. One command fetches them (170 MB,
and it needs [uv](https://docs.astral.sh/uv)):

```sh
tools/human/build.sh
blood run --release viewer.main
```

The second command opens a window with a person walking: drag to look around, press `F` for the face. We have not run these two
for this page, because we were not allowed to open a window. If a step here fails, please [open an issue](https://github.com/4cecoder/bloodengine/issues).

## On Linux

You need a card with Vulkan 1.3, and from your distribution: SDL3, shaderc, and the Vulkan loader and headers, with the `-dev` or
`-devel` packages where headers are apart (for instance `libsdl3-dev libshaderc-dev libvulkan-dev`, or `sdl3 shaderc
vulkan-headers vulkan-icd-loader`; names differ, and these were not checked). Without the headers at build time there is no window.
SDL3 must be built with Wayland or X11: some source builds have neither, and then the game says so and stops (or, for sound without
PipeWire, PulseAudio or ALSA, stays silent).
Then, in the engine's folder:

```sh
blood run --release town.main
```

Click to take the mouse, Escape to let it go, W A S D to walk, F11 for the whole screen; the rest is at the top of
`apps/town/main.blood`. The window shows a bar while the town is made, about a minute on a busy machine; the first start also compiles shaders. Without `tools/human/build.sh` (step 7) there are no people.

**Hardly tried:** the window, mouse and keys work on a compositor with no monitor; nobody has played on a real desktop or heard it. See
[VULKAN.md](../engine/VULKAN.md#a-window-and-sound), and please report what happens.

## If it doesn't work

- `blood: command not found`: run the `export PATH=...` line again, or add it to your shell's startup file.
- Different numbers on the first line of output: that would be a real bug in determinism. Please report it with your Mac model.
- A build error: run `blood check` and send us the first message it prints.

## Next

- [Good first things to try](FAQ.md#good-first-things-to-try)
- [FAQ](FAQ.md)
- [Porting Cheetah's netcode](../project/PORTING.md): what works and what is left in the netcode
- [Roadmap](../project/ROADMAP.md): where this is going
- [All docs](../README.md)
