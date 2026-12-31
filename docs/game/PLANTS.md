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

## Round two: full crowns

What changed. Broad-leaved trees (ids 4 to 9 and the new 21 mango, 22 fig, 23 jequitibá-rosa) now grow their wood by space colonisation. Points are scattered in an envelope of the species' shape and shoots grow towards them from the trunk. engine/trees has no space colonisation to reuse, so it is written fresh in `trees.blood`. Leaves sit on the outer shoots in sprays: one folded card each, with a scalloped leaf-shaped outline, turned towards the light. Corner normals lean to the crown's outside so a crown shades as one mass. Palms have ring-scarred grey trunks and a skirt of old brown leaves. Aroids have more and bigger leaves. Bamboo has dense plumes on arching culms. `probe.blood` measures sky seen through a crown and how well a level's outline matches level 0. `plants_demo ... --scene` draws 40 by 40 m of forest edge from scatter, at eye height.

Photo references, looked at (Wikimedia Commons and iNaturalist, as references only, nothing copied). Whole trees were rare in iNaturalist, so I leaned on Commons.
- Sea almond: wide, flat-layered crown, wider than tall, almost closed, leaf rosettes at the tips.
- Quaresmeira: slender trunk, small upright crown, dark narrow leaves, purple flowers on the shoot tips.
- Mango: huge, dense, dark dome on a short thick trunk, almost no sky.
- Fig (Ficus microcarpa): very dense low dome, smooth pale trunk, arching limbs.
- Cecropia: leaves of 7 to 9 lobes in clusters at the ends of thin pale stems.
- Jequitibá: very thick grey flaky trunk, a high spreading crown with sky in it.
- Yellow ipê: open crown, bare twigs with yellow clusters at the tips.
- Pau-brasil: twisting orange and grey trunk, open crown of dark small leaves.
No photo of Clusia fluminensis was found.

Measured numbers, seed 7 (sky through the crown at azimuth 0; outline agreement with level 0 at 40, 100 and 300 m, 1 is identical):

| Tree | L0 / L1 / L2 / L3 triangles | Sky | L1@40 | L2@100 | L3@300 |
|---|---|---|---|---|---|
| embaúba | 4052 / 1572 / 362 / 100 | 0.21 | 0.53 | 0.57 | 0.55 |
| quaresmeira | 24949 / 5276 / 842 / 108 | 0.07 | 0.76 | 0.77 | 0.61 |
| pau-brasil | 24012 / 7642 / 792 / 108 | 0.24 | 0.60 | 0.62 | 0.51 |
| yellow ipê | 14823 / 3980 / 752 / 108 | 0.12 | 0.72 | 0.70 | 0.59 |
| sea almond | 19296 / 3702 / 782 / 108 | 0.22 | 0.67 | 0.67 | 0.54 |
| clusia | 21036 / 2108 / 702 / 108 | 0.12 | 0.72 | 0.75 | 0.64 |
| mango | 23636 / 8996 / 842 / 108 | 0.16 | 0.71 | 0.67 | 0.59 |
| fig | 13602 / 4848 / 722 / 108 | 0.41 | 0.53 | 0.48 | 0.44 |
| jequitibá-rosa | 13388 / 6480 / 632 / 108 | 0.22 | 0.67 | 0.62 | 0.49 |

Palms now: jerivá 18910 / 3656 / 250 / 106, juçara 11914, royal palm 17806, coconut 23248, tree fern 11922 near. Bamboo 17480 / 4340 / 1020 / 225.

Tests added: sky through each crown between 3% and 50%; outline agreement of L1, L2, L3 at 40, 100, 300 m at least 0.5, 0.4, 0.35; leaf normals lean outwards. The outline measure is the share of cells that both levels cover, on a side view, with cells the size of a screen pixel at that distance.

Sources for the three new trees: only the photographs above. Their sizes (mango 10 to 22 m, fig 12 to 24 m, jequitibá-rosa 25 to 40 m) are estimates and not read from a botanical source.

### Still wrong after round two

- Far levels (L2 and L3) of trees look like pillars and plates up close. They agree on outline only to about 0.5 to 0.7. Colour is the same on average but looks greyer and patchier in a render.
- The fig is too thin: sky 0.41, branches show, no photo-like dome. Its hanging roots are few.
- Ipê is a solid yellow ball. Real ipê in flower shows branches and sky.
- Leaf sprays look like flat paper cut-outs. No texture, no midrib.
- Embaúba has few big leaves and looks bare.
- Bamboo plumes are flat ovals, not feathery. Bamboo level 3 matches poorly (0.31).
- Small plants (heliconia, bromeliads, pes-caprae) were not reworked and their far levels do not match well in outline.
- Forest edge picture: 1.5 million triangles, flowering ipê and quaresmeira together (they do not flower at the same time), little mid-canopy, and bare ground (no grass).
- The jerivá skirt of old leaves is hard to see.

## The coconut, made against photographs

`coconut.blood`, its own grower. Seed 7 stands 13 m; the front grows 9.5 to 14.5 m, and no coconut is scaled by less than 0.75 or more than 1.3.

- Trunk 8 to 10 m, radius 17 cm to 12.5 cm, swollen foot, a mat of 46 roots, leaning at the foot and straightening upwards; each copy leans its own way on the card.
- 30 live fronds of 4.5 to 5.4 m and 4 dead. The older one is, the lower it starts and the further it arches; stalks twist; 96 leaflets a side near (30 further off), 4 to 5 cm wide, hanging more towards the tip, with torn and broken ones.
- Brown fibre, stalk stumps, a flower spray, three bunches of nuts, a fallen frond, husks and dry leaflets.
- Levels: at most 34,000 / 6,800 / 1,100 / 200 triangles. The far two are saws of hanging teeth on the same arches.
- Bark: the palm photograph turned grey, with scars and cracks drawn by the shader.

Looked at (Wikimedia Commons, not copied): crowns and trunks from the Bahamas, Sanibel Island, Maui and Oahu.

Still not right: leaflets have no picture (no midrib or wax streak), no sand is blown against the foot, and every coconut is one model turned, scaled and leaned.

Seen but not yet done for the next round: scanned island trees have leaves as big as plates, too few and too light (`LEVELS` in `plant.py`: more leaves, less growth);
the potted lobby palm is blocks. Sea almond, fig, flamboyant and ipê are untouched.

## The forest's trees and floor (`wild.blood`, ids 24 to 30)

What `Terrain.forest` scatters is drawn as these, not as the garden species. A tree is a buttressed, forked bole with roots, limbs
that thin to twigs, on some a liana or climber, and a few score of sprays: bent cards that wear a twig of photographed leaves
(`assets/scans/wild_spray`), cut to the twig's width, and wood that wears photographed bark (`wild_bark`), both drawn by the scan
pipeline, with moss low on the side away from the sun. The kinds differ in leaf: the dark tree wears Island Tree 02's, the pale one
pachira rosettes, the small one under them a shrub's long leaves, and a sapling under a gap both of the last two. The two trees in
flower are the dark tree again, tinted. An embauba wears the palms' ringed bark, and its roots and foot go on under the ground, so
that neither ends in the air on a slope. Under gaps in the crowns (nearly half the wood, in 7 m patches) saplings and clumps of
fern come up together. Under a tall tree the ground wears photographed leaf litter on any slope, only the leaves and twigs of the
picture kept so that it doesn't repeat in rows, and the grass thins. The wood's levels end at 10, 22 and 45 m, nearer than the streets', in batches of their own, so that up to
700,000 triangles of it reach 62 m; under the standing trees the ground is shaded as wood however gently it lies. The wood's edge by
a path or a road has more saplings. Leaves let the light through, yellow-green, and take a green share of the sky.

Still wrong: the understorey is still thinner than the Atlantic forest's wall of green; ferns and palm fronds have no picture;
beyond 62 m a gently sloping wood is still drawn as open ground; the first frame after a jump has no litter.
