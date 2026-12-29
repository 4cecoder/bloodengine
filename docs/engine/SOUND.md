# Sound

`engine/sound` (`be.sound`) makes sounds from numbers, with no recordings, and plays them.

- `step(under, hurry, seed)` is one footstep: a heel's thump and click, the sole's drag, and the push of the toes. Stone, vinyl, wood and metal ring with a few decaying tones; grass, gravel and water are many small grains, thickest when the foot bears most. `landing` is both feet at once.
- `Speaker` is the loudspeakers: 48 voices and a room's echo (Schroeder's combs and all-passes). On Linux it's silent.
- `Feet` keeps six variants of each step and never plays one twice running.

In the town, `Ground.under` says which material is under the feet. Echo comes from the size of the room: none outside. The `heard` command of a [script](../start/HARNESS.md) lists the footfalls, so this can be tested without ears.

The idea of synthesised steps in two parts comes from Light Speed Mars, by the same author. The grains follow Cook, "Physically Informed Sonic Modeling" (1997).

Missing: other people's steps, doors, lifts, wind, rain, traffic, voices; sound that walls muffle; wet floors. Nobody has compared the steps with recordings.

## Recorded steps

Feet in the town sound from `assets/sound/steps.bin`: public domain (CC0 1.0) recordings from opengameart.org, thanks to
TinyWorlds (["Different steps on wood, stone, leaves, gravel and mud"](https://opengameart.org/content/different-steps-on-wood-stone-leaves-gravel-and-mud)),
Fantozzi (["Fantozzi's Footsteps"](https://opengameart.org/content/fantozzis-footsteps-grasssand-stone)) and
HaelDB (["Footsteps Leather, Cloth, Armor"](https://opengameart.org/content/footsteps-leather-cloth-armor)).
`tools/sound/steps.py` trims, levels and packs them. Vinyl is the stone set with its highs taken off. A floor that has no
recording sounds from numbers, as above. No step sounds twice in a row; pitch and loudness vary a little each time.

[Loose objects](PROPS.md) emit contact events with both materials, force and voice. Town records them for scripts. Playback is pending.
