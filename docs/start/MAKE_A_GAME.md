# Make a game

[Install Blood and clone the engine](GETTING_STARTED.md) first. With Python 3 on your path,
run these commands at the top of the checkout. No models or other downloads are needed.

```sh
tools/new night_walk
blood run --release night_walk.main
```

A window opens on a square full of walkers, on a Mac with Metal or on Linux with Vulkan and SDL3
([what Linux needs](GETTING_STARTED.md)). Without a window, run the replay below. You own the copy in `apps/night_walk`.

## Find yourself without giving yourself away

Share one keyboard. Try a short turn, then stop. Which of the 24 strangers obeyed?
Hold the blend key to let your walker wander again. Everyone walks the same way.

| Player | Move | Tag | Blend in | Score |
|---|---|---|---|---|
| One | WASD | Space | E | Red, left |
| Two | Arrows | Return | Right Shift | Blue, right |

The far stripe counts down 20 seconds to study the crowd. When the rim turns green,
you have 25 seconds to tap Tag beside the other player. It picks the nearest person
within 1.5 metres. A wrong guess or empty reach shows your colour and disables tagging
for two seconds. A simultaneous success or timeout is a draw. Both colours appear for
1.5 seconds between rounds. Light all three balls on your side to win, then press Tag
to play again. Escape closes the window.

## Five edits

Open `apps/night_walk/main.blood`. Try one edit at a time, save and run again.
`step` gets two inputs 60 times a second. `draw` gets the fraction between steps
so it can smooth the motion. Keep decisions in `step` so a replay can repeat them.

1. Change `SPEED` from 42 to 60. Everyone crosses the square faster.
2. Replace the coat colour `0x2b4a6b` with `0x994466`. All coats turn berry red.
3. Change `COUNT` from 24 to 12. There are fewer strangers to hide behind.
4. In `tag`, change `1500 * 1500` to `3000 * 3000`. Tags reach twice as far.
5. Give the third button a rule. Just after `walk(mut s.people[i], k)` add
   `if i < 2 && keys[i].c { s.people[i].shown = 30 }`.
   F or period now flashes your colour for half a second, at the cost of a tag delay.

## Replay without a window

```sh
printf '60 ur l\n1140 B B\n1 A -\n' > walk.txt
blood run --release night_walk.main -- --script walk.txt --steps 1201
blood test --release apps/night_walk
```

Each line holds both players' controls for a number of steps. Combine `u d l r` for
directions and `A B C` for buttons. A dash releases everything. Here both move, blend
in, then player one tries a tag. Repeat to compare the printed state hash. If you add
state, include it in `digest`. Tests describe the original rules, so update them too.

Without `--steps` the replay ends with the script. A step count cuts it short or adds
idle steps. On Mac append `--shot square.png` to save the final picture.
This starter has local play only. Either Shift works because the window reports them
together. The walkers can overlap. Only people playing can tell how convincing they are.
