# Scans

Real surfaces and plants, made into engine files by `tools/scan`. Only sources whose licence allows it: add a row for every one.

| File | Source | Licence |
|---|---|---|
| coast_sand_01.pic, coast_sand_01_n.pic | Poly Haven, "Coast Sand 01" (Diffuse and nor_gl, 1k), made with tools/scan/picture.py at 512 | CC0 |
| damp_beach_sand_02.pic, damp_beach_sand_02_n.pic | Poly Haven, "Damp Beach Sand 02" (Diffuse and nor_gl, 1k), 512 | CC0 |
| aerial_beach_01.pic | Poly Haven, "Aerial Beach 01" (Diffuse, 1k), 256 | CC0 |
| island_tree_02.plant, island_tree_02_{leaf,leaf_n,leaf_r,trunk,trunk_n,trunk_r,twig,twig_n,twig_r}.pic | Poly Haven, "Island Tree 02" (glTF and the diffuse, nor_gl and arm pictures, 1k), made with tools/scan/plant.py (four levels, from about 65 thousand to 1 thousand triangles; leaf cut-outs from the leaf photograph's dark background) and picture.py (1024 for colour, 512 for normals and roughness) | CC0 |
| ground_grass_a.pic, ground_grass_b.pic, ground_soil.pic, ground_path.pic, ground_litter.pic, ground_grass_far.pic | Poly Haven, "Grass Ground", "Sparse Grass", "Park Dirt", "Grass Path 2", "Forest Leaves 02", "Aerial Grass Rock" (Diffuse, 1k), made with tools/scan/picture.py at 512 (far one 256) | CC0 |
| ground_asphalt.pic, ground_asphalt_n.pic, ground_paving.pic, ground_paving_n.pic | Poly Haven, "Asphalt 02" (Diffuse 1024, nor_gl 512) and "Pavement 03" (Diffuse and nor_gl, 512) | CC0 |
| hair.bpic | Drawn by `tools/scan/hair_atlas.py` (our own script, no outside pictures): eight tiles of strands, alpha, strand number, height in the lock and direction | Ours, MIT like the rest of the engine |
| facade_plaster.pic, facade_plaster_n.pic | Poly Haven, "Plastered Wall 02" (Diffuse and nor_gl, 1k), made with tools/scan/picture.py at 512; sampled at 3.4 m and tinted by the shader's paints | CC0 |
| facade_concrete.pic | Poly Haven, "White Stucco 02" (Diffuse, 1k), 512; concrete walls, plinths, steps | CC0 |
| facade_tile.pic, facade_tile_n.pic | Poly Haven, "Rectangular Facade Tiles" (Diffuse and nor_gl, 1k), 512; small ceramic tiles of tower walls, 2 m | CC0 |
| facade_roof.pic, facade_roof_n.pic | Poly Haven, "Clay Roof Tiles 03" (Diffuse and nor_gl, 1k), 512; clay roofs, 2.6 m | CC0 |
| island_tree_01.plant, island_tree_01_{trunk,trunk_n,trunk_r}.pic; island_tree_03.plant, island_tree_03_{trunk,trunk_n,trunk_r}.pic | Poly Haven, "Island Tree 01" and "Island Tree 03" (glTF and trunk pictures, 1k; their leaf and branch pictures are the same files as Island Tree 02's, which are used instead), plant.py, trunk pictures at 512 | CC0 |
| pachira_aquatica_01_{c,d}.plant, pachira_aquatica_01_{leaf,leaf_n,leaf_r,trunk,trunk_n,trunk_r}.pic | Poly Haven, "Pachira Aquatica 01" (two of its four plants, 1k pictures at 512), plant.py `--bark/--leaves` | CC0 |
| shrub_02_{a,d}.plant, shrub_02_{leaf,leaf_n,leaf_r}.pic | Poly Haven, "Shrub 02" (two of its four plants, 1k pictures at 512), plant.py `--leaves` | CC0 |

No palm: Poly Haven has no CC0 palm model (only a palm bark texture), so palms stay the engine's own.

## Palm bark

`palm_bark.pic`, `palm_bark_n.pic`, `palm_bark_r.pic`: Poly Haven "Palm Tree Bark" (CC0), colour, normal and roughness, made with
`tools/scan/picture.py`. Used for the trunks of the engine's own palms. No CC0 palm model exists; fronds are the engine's geometry.

`tools/scan/plant.py FILE --check` tests a shipped `.plant`: no wood hangs from nothing and every leaf stalk is on wood.

## Wall material atlases

`walls_atlas.pic` (4096 x 2048: eight tiles of 1024, colour, height in alpha) and `walls_atlas_n.pic` (2048 x 1024: eight tiles of 512, normal x and y, roughness, dirt mask), baked by `tools/material/bake.py` from Poly Haven scans, all CC0:
Painted Plaster Wall (Amal Kumar), Damaged Plaster (Amal Kumar), Brick Wall 001 (Rob Tuytel, Dimitrios Savva), Concrete Block Wall 03 (Charlotte Baglioni),
Floor Tiles 08 (Rob Tuytel, glaze mottling only), Concrete Wall 007 (Dario Barresi, Charlotte Baglioni, Rico Cilliers), Clay Roof Tiles 02 (Amal Kumar). See tools/material/README.md.
