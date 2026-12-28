# Plants of Rio de Janeiro

Package `be.plants`, in `engine/plants`. It grows plants from a seed. The same seed gives the same plant on every machine. Only `be.core` maths is used. Every leaf is geometry: a curved strip with a fold along the midrib. There are no texture files.

Try it: `blood run --release plants_demo.main -- out/plants` writes two pictures per species to `out/plants` (git ignores that folder). `_near.png` shows the near level beside a 1.7 m post. `_levels.png` shows all four levels side by side. Add species numbers to draw only some. It draws offscreen and opens no window.

## What each level holds

`grow(id, seed, level)` returns a `Lod`. All arrays are plain, one entry per corner (three numbers for vectors):

- `positions`, `normals`, `colours`, `uvs`, `index`.
- `under`: the colour of the underside of a leaf or petal (embaúba is silver below, green above).
- `bend`: 0 at the root, 1 at the tip. A shader moves a corner by this much.
- `phase`: 0 to 1, one value per leaf, so leaves do not all flutter together.
- `stem`: the point on the stem where the leaf is fixed, in the plant's own frame. Leaves turn about this point.
- `spans`: index ranges for wood, leaves and flowers, so a renderer can give each its own material.

Levels: 0 near, 1 middle, 2 far (about 100 to 650 triangles), 3 last (a few crossed cards or a handful of large sheets). Far trees use cards coloured with the mean colour of the near level, so the colour does not jump at the switch. A test checks height, spread and colour against level 0.

## Species

Heights and counts are from `catalogue.blood` and a seed of 7. Triangle budgets are in the catalogue and are tested. "Native" means native to the Atlantic forest of the state of Rio.

| id | Plant | Native | Height grown | Triangles L0 / L1 / L2 / L3 |
|---|---|---|---|---|
| 0 | jerivá, Syagrus romanzoffiana | yes | 14.5 m | 17264 / 3114 / 208 / 88 |
| 1 | juçara, Euterpe edulis | yes | 13.7 m | 10146 / 1302 / 174 / 78 |
| 2 | royal palm, Roystonea regia | no | 23.7 m | 14990 / 2610 / 258 / 114 |
| 3 | coconut, Cocos nucifera | no | 22.7 m | 17928 / 3240 / 320 / 136 |
| 4 | embaúba, Cecropia hololeuca | yes | 10.6 m | 6692 / 1486 / 284 / 36 |
| 5 | quaresmeira, Pleroma granulosum | yes | 10.4 m | 23262 / 5348 / 377 / 36 |
| 6 | pau-brasil, Paubrasilia echinata | yes | 11.1 m | 32686 / 5212 / 284 / 36 |
| 7 | yellow ipê in flower, Handroanthus chrysotrichus | yes | 10.0 m | 17667 / 5030 / 377 / 36 |
| 8 | sea almond, Terminalia catappa | no | 18.7 m | 11174 / 1828 / 656 / 36 |
| 9 | clusia, Clusia fluminensis | yes | 5.0 m | 8422 / 1692 / 346 / 36 |
| 10 | tree fern, Cyathea delgadii | yes | 6.5 m | 10896 / 1500 / 292 / 124 |
| 11 | heliconia, Heliconia angusta | yes | 2.4 m | 1968 / 1152 / 270 / 42 |
| 12 | philodendron on a post | yes | 4.0 m | 823 / 540 / 141 / 45 |
| 13 | monstera-like aroid on a post | yes | 4.0 m | 2551 / 760 / 141 / 45 |
| 14 | bromeliad on the ground, Aechmea nudicaulis | yes | 0.63 m | 511 / 188 / 78 / 18 |
| 15 | bromeliad on a rock, Alcantarea imperialis | yes | 1.0 m | 644 / 232 / 104 / 46 |
| 16 | bromeliad on a branch, Vriesea | yes | 0.19 m | 402 / 155 / 76 / 31 |
| 17 | bamboo clump, Bambusa vulgaris | no | 9.8 m | 13968 / 2412 / 540 / 141 |
| 18 | beach morning glory, Ipomoea pes-caprae | yes | 0.21 m | 2682 / 900 / 42 / 16 |
| 19 | sword fern, Nephrolepis | yes | 0.45 m | 5388 / 1708 / 348 / 148 |
| 20 | low hedge, Murraya paniculata | no | 1.2 m | 4690 / 670 / 10 / 10 |

Budgets are not met in the way the brief hoped for three groups. Palms are 10 to 18 thousand near, as asked. Trees are 7 to 33 thousand: pau-brasil is over the 25 thousand I aimed at, because its leaf is bipinnate. The last level of the hedge and of beach morning glory is 10 to 16 triangles because they are boxes or flat mats.

## Sources actually read, and what I took from them

I read these pages while writing. Nothing was copied as code or data. Only numbers (sizes, counts) were used.

- Embrapa, "Especies Arbóreas Brasileiras" (Carvalho), pages for jerivá, embaúba-prateada (Cecropia hololeuca), pau-brasil and ipê (Tabebuia alba page, used as a stand-in for the yellow ipê). Jerivá: up to 30 m, trunk 60 cm, leaves up to 5 m, narrow leaflets set in several planes, fruit 3 to 5 cm. Embaúba: 6 to 12 m, trunk 20 to 30 cm, round peltate leaves to 60 cm with 6 to 10 lobes, white underside. Pau-brasil: 5 to 15 m, short crooked prickly trunk, 6 to 10 pairs of pinnae with 10 to 20 leaflets, yellow flower with a red mark. Ipê: 5 to 15 m usual, leaves of 5 to 7 leaflets, flowers 4 to 10 cm, leafless in flower.
- Wikipedia pages: Roystonea regia (15 to 24 m, about 15 fronds up to 4 m), Cocos nucifera (leaves 4 to 6 m, leaflets 60 to 90 cm), Terminalia catappa (tiered branches, leaves 15 to 25 cm by 10 to 14 cm), Cecropia (candelabrum shape), Heliconia (0.5 to 4.5 m), Ipomoea pes-caprae (runners several metres long), Pleroma granulosum, Cyathea delgadii (trunk 1.5 to 10 m, fronds 1.5 to 3 m).
- Henderson and Galeano (New York Botanical Garden), through a search snippet: juçara has 38 to 62 pinnae a side, rachis 1.5 to 3 m. I did not read the full page.
- Search snippets only, for quaresmeira (8 to 12 m, leaves 15 to 20 cm by 5 to 7 cm) and Alcantarea imperialis (leaves 1 to 1.5 m by 7 to 15 cm).

## Estimates, not read

These sizes are my estimates. Check them before anyone relies on them: Clusia leaf size, bamboo (culm width, height, leaf size), Philodendron and Monstera leaf sizes and climbing height, Aechmea and Vriesea sizes, Nephrolepis, the Murraya hedge, Heliconia angusta sizes, juçara trunk width. The Embrapa juçara file was not read.

## Scatter

`be.plants.scatter` in `scatter.blood`.

- `habitat(id)` gives hard ranges for height above sea, slope, wetness, distance to sea and shade, and the land uses allowed (open, garden, street, forest).
- `suitability(habitat, site)` is 0 outside any range, else 0 to 1.
- `scatter(id, world_seed, x0, z0, x1, z1, sample)` walks a jittered grid that belongs to the world, not to the square asked for. Two touching squares place exactly the plants of one big square. Each placement has a position, yaw, scale and a seed for `grow`.
- `bent_position(...)` is the reference for the user's later vertex shader. It places a corner (origin, yaw, scale), leans it with the wind (more with `bend`, squared, and with height), flutters it about its `stem` point by `phase`, and pushes it away from each walker (x, z, radius) inside reach. Walkers push low plants more than high ones. A corner with `bend` 0 never moves.

## What is still poor

Be honest about it. These are things I saw in the pictures.

- Trees are the weakest. At level 0 the crowns are thin: a few leaf clusters on bare branches, not a full leafy crown. At level 2 and 3 the cards look like polygon balls and are wider than the near crown. The silhouette and mean colour match in tests, but not the look. Sea almond and pau-brasil are the worst. Quaresmeira far colour is a grey lilac.
- Palm trunks are plain beige. Jerivá should be grey with ring scars. Fronds are stiff.
- Aroids (philodendron and monstera) have a thick bare post and too few leaves.
- Bamboo leaves are small. The far cards are hexagons that float at the top of the culms.
- The hedge at level 0 is a green block with specks.
- Rock bromeliad: the rock is large against the plant.
- No tree is checked against a photograph. I judged them by eye only.

## What I would want from `be.render`

Nothing here was changed in `engine/render`. The demo works around the gaps.

- Two-sided drawing (cull none) for leaves, with the `under` colour on the back. Now the demo duplicates each leaf flipped (`Lod.two_sided`).
- Per-vertex colours. Now the demo sorts triangles into colour buckets, one material each, which costs many parts.
- Extra vertex arrays: `bend`, `phase`, `stem`, and a vertex shader that follows `bent_position`.
- Cards with alpha cut-out or alpha to coverage, so far trees can have ragged edges.
- Instancing: thousands of one plant at one level with a per-instance origin, yaw, scale.
- Impostors (pictures of the plant from a few sides) for the last level.

## Tests

`engine/plants/plants_tests.blood`: same seed gives same bits and another seed another plant; hashes pinned for four plants; arrays have matching lengths, numbers are finite, normals have length one, bend and phase are in 0 to 1 with bend reaching 0 and near 1; triangles have area, are inside the index range, and spans cover the index exactly; wood faces outward; heights fall in each species' real range across twelve seeds; budgets are kept and levels get cheaper; levels share height, spread and colour; scatter keeps to each habitat, is the same however the map is cut, and each condition alone excludes a species; wind and walkers behave.

I planted bugs to check them: a bend that is not clamped, a seed that is ignored, a degenerate or flipped triangle, a too-tight budget, a too-wide crown, scatter that ignores distance to the sea, wind that blows the wrong way. Each one failed a test. Two of them (flipped winding on a tube, and sea distance in scatter) first passed, so I added the outward-facing and single-condition tests.
