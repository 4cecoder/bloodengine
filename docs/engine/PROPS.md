# Loose objects

`be.place.properties` maps all 64 finishes to representative substrates. Density is in
kg/m³, Young's modulus in GPa and strength in MPa. [Engineering data book](https://senior-secondary.scsa.wa.edu.au/__data/assets/pdf_file/0006/593898/2020-EST-Data-Book.PDF#page=5)
supplies structural steel, nylon, concrete and glass reference values. [Composite materials, table 1.1](https://beckassets.blob.core.windows.net/product/readingsample/210646/9780521388559_excerpt_001.pdf#page=4)
gives spruce along the grain. [Gypsum board assessment](https://www.rigips.ch/domains/rigips_ch/data/free_docs/ETA-16-0657%2C%20Riduro_2025-06-06-en%281%29.pdf#page=12)
gives a directional stiffness and compression reference. Strength is a failure scale,
using compression for plaster and concrete, bending for glass and pottery, tension for
wood and steel. Finishes inherit their substrate. The cloth, plant and other effective
values are estimates. There is no measurement of each asset.

[Dry pair data](https://public.websites.umich.edu/orr/160%20class%20readings/19%20Friction.pdf#page=7)
and [kinetic friction examples](https://lea-santos.scholar.uconn.edu/wp-content/uploads/sites/3599/2023/07/Chapter06_GP_friction.pdf#page=3)
anchor rubber on concrete, steel on wood and wood on wood. The remaining coefficients
and restitution are gameplay estimates. Unknown pairs use geometric means.

## In town

Face an object within reach. G picks up or drops, P pushes and X throws.
Run `town --script assets/scripts/loose.txt` for the hospital store room.
The mug should break on concrete, the ball should move and the tray should settle.

The catalogue multiplies bulk density by occupied volume, with a fill fraction for
hollow objects. The 60 Hz room keeps sleeping objects in a spatial index. With
nothing awake it skips the solver. Moving bodies bring nearby sleepers and static
surfaces into `be.physics`. Pair coefficients override the solver defaults there.
Castors use low sliding friction and upright bodies. Wheels have no separate joints.

## Impacts

A contact reports both finishes and mean force in newtons over one tick. The
sound event also records the selected voice. Playback is left to the sound system.
Loose glass, pottery, wood and plaster break when impact energy exceeds the
elastic energy of the loaded volume at failure. The volume fraction is tuned.
Fragments are rigid boxes and cannot break again. Fixed walls and windows stay intact.

Fragment motion adapts [Bloodshot](https://github.com/anomalyco/bloodshot)
([MIT](../../licenses/Bloodshot-MIT.txt)). The thrust test compares sample three
with the original cleave function.

## Snapshots

Both peers start from the same place and item order. Each snapshot includes every
id changed since load, including those asleep again. The 24-byte header identifies
the format, tick, page index, page count and total item count. Each page carries
up to 14 records (1,060 bytes including header at worst). Pose and flags cost 33
bytes, motion adds 24 and fragment dimensions, material and fill add 17.
Receive validates a complete ordered set before applying it. These pages carry
object state only. They omit solver caches and still need transport integration.

## Bars and kiosks

The kiosks' and the terrace's chairs, stools, light tables, glasses, cans, bottles and napkin holders are loose objects, not
scenery (`apps/town/bars.blood`). Their true sizes, masses and compound boxes (posts, seat, back slats, a glass's eight thin
wall boxes, a can as an octagon) are in `engine/props/bar.blood` and nowhere else: a wooden bar chair 4.85 kg, a tumbler 0.24 kg,
a full can 0.36 kg. Drawing a new look for them changes nothing there; `bar_model` in bars.blood only calls the drawing
functions of stalls.blood and hotelstreet.blood.

- They sleep outside the solver. `Room.walk` makes the player a kinematic capsule in the same solver while they are near
  something loose and moving, so a chair is pushed by contact: low and slow it slides, high or fast it tips. A table bumped
  at a walk topples a bottle; at a jog glasses leave the top and break on the deck.
- `Room.use_(id, true)` makes a seat or glass static. The town does it every 2 s for the places the crowd has taken (the same
  `seats_taken_at` and `table_taken` that seat people).
- `Room.digest()` hashes every pose and speed; two runs with the same inputs give the same digest.
- Not done: NPCs do not steer round a moved chair (the crowd's steering keeps its own list of fixed solids and would need a
  query of the room), the terrace tables stay fixed (pedestal tables), and the player is not stopped by a chair, only pushes it.
- Items beyond 90 m are not drawn (they were baked into the kiosk before); each near item is its own scene object, not batched.
