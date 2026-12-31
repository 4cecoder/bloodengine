# Working on Blood Engine

A multiplayer-first 3D engine in [Blood](https://github.com/anomalyco/blood), and the game it's for: an ordinary-looking city where
you can't tell who is a player. No HUD, no hand-holding, no fast travel. Read [docs/project/ROADMAP.md](docs/project/ROADMAP.md) before choosing work.
One permanent map: Rio around Barra da Tijuca, with a hospital on the mountain (`assets/world/hospital.txt`) as the showpiece and
Windsor Tower second and the BarraShopping mall third. The seed varies people and situations, never the map.

## Two buildings, two places: never mix them up

| | Mission Hospital | Windsor Tower |
|---|---|---|
| What it's like in life | A hospital in Asheville, North Carolina | A tall hotel by the beach in Barra da Tijuca, Rio de Janeiro (the Windsor Tower Hotel) |
| Where it is in the game | **Moved** to a mountain in Rio: 2,681 m east and 2,329 m north of the map's origin, about 80 m up | **Stays where it really is**: Rua Martinho de Mesquita 150, second row from the beach, 118 m north and 27 m east of the map's origin (0, 0), which is the hotel in front of it |
| What stands round it | The garages, lots, roads and buildings of its own campus, which move with it as one piece | Its real neighbours in Barra |
| Work on it | First | Second |
| Files | `assets/world/hospital.txt`, `assets/world/grounds.txt` | `assets/world/windsor.txt`, made by `tools/world/windsor.py` |

The third is **BarraShopping**, the mall on Avenida das Américas in Barra. Like Windsor Tower it stays where it really is, about 3.9 km
west of the origin (`assets/world/mall.txt`, `tools/world/mall.py`).

- The hospital never stands on or replaces Windsor Tower, and neither borrows the other's rooms, looks or neighbours.
- `hospital.txt` and `grounds.txt` are in the hospital's own metres: (0, 0) there is a corner of the hospital, not the map's origin.
- The land is all Rio. Only the hospital's campus is shaped like Asheville, blended into the mountainside.
- "The tower" in the hospital's files means the hospital's own north tower. In writing, say "Windsor Tower" or "the hospital's north tower".

## Rules

- Blood's own guide: `~/.blood/default/share/skill/SKILL.md`. Put `~/.blood/bin` on the PATH.
- Before a commit: `tools/ci/static.sh` (types, lint, dead code, native code, leaks, docs: what GitHub runs) and `blood test --release` in full. A second
  `blood test` in the same folder cancels the first.
- Tests come with the code. Try a few planted bugs in a scratch copy, and see that the tests catch them.
- Play must give the same bits on every machine: use `be.core` for maths (`be.core.sin`, not the system's), its hashes and its random
  numbers, and no clocks, addresses or map order. Pictures may differ; anything that players share may not.
- Right-handed, +Y up, metres; bodies face +Z. Place files write plan points as `x,y`, where y is the world's z.
- Port only from code whose licence allows it (MIT, Apache 2.0, BSD, CC0, CC BY). Put the licence in `licenses/`, a row in
  `README.md`, and check the port against the original's own output. No GPL, no non-commercial, no unlicensed code.
- Papers may be implemented from their formulas; name the paper beside the formula.
- Drawing is Metal, so it's drawn and judged on a Mac. Elsewhere `engine/gfx/native/none.c` stands in and those tests pass over; a new
  `bg_` function goes in both.
- Try things in the town with a script, never by opening a window: [docs/start/HARNESS.md](docs/start/HARNESS.md).
- Comments say what a reader can't see from the code. Documents are short, and say what doesn't work.
- No names, emails, home folders or keys in anything committed. The hospital and the hotel get invented names in the game.
- Characters' clothes come off in layers down to underwear, which stays.
- One package a commit where possible. Stage files by name.

## Judged from eye height

What matters most is what a person walking sees: alleys, pavements, doorways, corridors, rooms. Before handing in anything that can be
seen, look at it from 1.6 m up, at 1 m, 3 m and 10 m, by day and at dusk. Ask of every place: who uses it, what have they left there,
what is worn, stained, mended, written on, growing or humming? A wall wants a foot, a head, pipes, meters, vents, stains and a reason; a
floor wants joints, drains, dirt in its corners and something put down on it. No bare stretch longer than 4 m where people walk. Things are
placed for a reason and never scattered. Detail is instanced and drops away with distance, so that it costs little.
