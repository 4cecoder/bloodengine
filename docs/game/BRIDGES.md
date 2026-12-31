# Bridges

## Kinds

Every deck gets one role, in `engine/land/role.blood` (`classify`, `Role.rules`), from facts the map holds: width, OSM layer, the trail table, and the nearest aligned street of the traffic network (lanes, limit, avenue). The raw OSM extract is not on disk, so highway, foot, bicycle and railway tags cannot be re-read; the facts above stand in for them.

| Kind | Start grade | Clearance beneath | Barrier | Who may use it |
| --- | --- | --- | --- | --- |
| Foot | 6% (steps to 10%) | 2.5 m over a path, 5.0 over a road | rail on a low plinth | walkers anywhere, no cars |
| Cycle | 5% | as above | rail | walkers and bikes, no cars |
| Local | 6% | 5.0 m over a road | rail, or parapet on a slab | cars, walkers on the pavement |
| Arterial | 6% | 5.0 m | 1.0 m concrete barrier | cars, walkers on the pavement |
| Ramp | 6% | 5.0 m | concrete barrier | cars only |
| Rail | 2.5% | 6.0 m | concrete | none (no such ways in the data) |

Ramp (one lane, 3.0 to 3.6 m wide, limit 25 or more) and Rail (none mapped) have no or few instances. Stairs at path ends (`rules.stairs`) are a flag only; no stair geometry yet (the stairs audit is next).

## The conflict check

`blood test game/bridges -k "the decks"` (game/bridges/conflicts.blood) lists every pair of decks that cross or run together, and decks against parcels. Fixes by rule, in `design_bridges` (game/bridges/culverts.blood): parallel decks of one real bridge are merged and a footway mapped beside a road deck is joined to it (game/bridges/tidy.blood); where a deck crosses over another on a different layer with too little room it is raised (up to three passes); piers keep off other decks (`Roads.add_deck`); an own-culvert deck that runs along a survey deck is dropped.

Counts, before (the tidy, raise and pier rules switched off) and after, both under today's definitions of the checks (the earlier table used the first definitions, which counted same-layer pairs in check 1 and a looser footprint in check 3):

| Check | Before | After |
| --- | --- | --- |
| 1 crossing at one height, layers differ | 4 of 8 | 1 of 8 |
| 1b same layer at one height (junctions, informational) | 23 of 33 | 18 of 31 |
| 1 old definition (1 + 1b) | 27 | 19 |
| 2 headroom | 18 of 41 | 11 of 39 |
| 3 doubled decks (0.6 of touching) | 30 of 33 | 13 of 16 |
| 3b side by side, 0.6 to 0.9 (informational) | 41 of 45 | 16 of 21 |
| 3 old definition (3 + 3b) | 71 | 29 |
| 4 pavement bridged on its own | 1 of 1 | 0 of 0 |
| 5 pier on another deck | 48 of 840 | 40 of 750 |
| 6 deck through a building | 16 | 16 (parcels) |

Audit (a to g, `blood test -k "town.the audit"`): a 1929 to 1926, b 28 to 17, c 50054 to 49989, d 62 (unchanged), e 3313 to 3265, f 12, g 1929 to 1926.

Remaining, and why: headroom and doubled pairs are mostly stacked local streets at interchanges (near 2415,150 and -4452,-3731) where the data puts two layers 0.3 to 3 m apart; a rule cannot lift them without breaking the grade limit. The 62 same-height crossings of audit d are flat-land edges at exactly 4.0 m (x -4200..-4400, z -4000..-5600) with no junction in the network. The 16 parcels with a deck through them stay because `alleys.bin` hangs meters and wires on them; dropping them needs regenerated alley data. No data file of map errors was needed.

## Colliders

`blood test game/bridges -k "every bridge"` (game/bridges/bridge_walk.blood) walks each bridge end to end down the middle and both edges, checks parapets, walks under, and looks for car lanes on decks that do not carry cars, by kind. `Terrain.guards` supplies parapet, barrier and pier boxes to `play.blood` through `Landscape.guards`. Standing failures (ceilings in the test): feet not on the drawn deck 8 foot and 8 local; lip over 3 cm 6 foot, 14 local, 6 arterial. They are where the land is higher than the deck at an approach, or the deck sits a few centimetres under the ground.
