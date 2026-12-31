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
| wild_spray.pic, wild_spray_n.pic, wild_spray_r.pic | Composed by tools/scan/sprays.py from the leaf pictures of Poly Haven, "Island Tree 02", "Pachira Aquatica 01" and "Shrub 02" (as above; the last two cut by the outlines of their scans' leaf meshes): four twigs, for the forest's trees | CC0 |
| wild_bark.pic, wild_bark_n.pic, wild_bark_r.pic | Poly Haven, "Bark Brown 02" (diff, nor_gl and rough, 1k), made with tools/scan/sprays.py, which blotches the colour with lichen | CC0 |
| things/*.plant, things/things.pic, things_n.pic, things_r.pic | Poly Haven models at 1k: Fire Hydrant, Utility Box 01 and 02, Water Manhole Cover, Exterior Aircon Unit, Plastic Monobloc Chair 01, Plastic Crate 02, Cardboard Box 01, Metal Trash Can, Trashbag, Painted Wooden Bench, Potted Plant 02 and 04, Planter Pot Clay, Football, Small LPG Tank, Security Camera 01, Outdoor Table Chair Set 01, Rollershutter Door, Covered Car, Concrete Road Barrier 02, Cement Bag, Old Tyre, Wooden Ladder; made with tools/scan/things.py (three levels each, one shared sheet of pictures) | CC0 |

No palm: Poly Haven has no CC0 palm model (only a palm bark texture), so palms stay the engine's own.

## Palm bark

`palm_bark.pic`, `palm_bark_n.pic`, `palm_bark_r.pic`: Poly Haven "Palm Tree Bark" (CC0), colour, normal and roughness, made with
`tools/scan/picture.py`. Used for the trunks of the engine's own palms. No CC0 palm model exists; fronds are the engine's geometry.

`tools/scan/plant.py FILE --check` tests a shipped `.plant`: no wood hangs from nothing and every leaf stalk is on wood.

## Wall material atlases

`walls_atlas.pic` (1536 x 1536: nine tiles of 512 in 3 x 3, colour, height in alpha) and `walls_atlas_n.pic` (768 x 768: nine tiles of 256, normal x and y, roughness, cavity), baked by `tools/material/bake.py` (our own nodes, see tools/material/README.md). About 11 MiB on disk, 15 MiB on the card. One row per scan, all Poly Haven, CC0 (Diffuse, nor_gl, rough, displacement, 1k):

| Scan | Authors | Used for |
|---|---|---|
| Poly Haven, "Grey Plaster 03" | Rob Tuytel | stucco, tile 0 (slow blotches taken out, grain kept) |
| Poly Haven, "Painted Plaster Wall" | Amal Kumar | painted plaster, tile 1 |
| Poly Haven, "Long White Tiles" | Jenelle van Heerden, Sergej Majboroda | small ceramic tile, tile 2 (glossy, roughness about 0.22) |
| Poly Haven, "Brick Wall 001" | Rob Tuytel, Dimitrios Savva | exposed brick, tile 3 |
| Poly Haven, "Concrete Wall 007" | Dario Barresi, Charlotte Baglioni, Rico Cilliers | concrete, tile 4 |
| Poly Haven, "Granite Tile 04" | Amal Kumar | stone plinth, tile 5 |
| Poly Haven, "Clay Roof Tiles 02" | Amal Kumar | clay roof, tile 6, graded to the measured colour |
| Poly Haven, "Painted Metal Shutter" | Dario Barresi, Rico Cilliers, Charlotte Baglioni | metal shutters, frames, tile 7 |
| Poly Haven, "Brown Planks 03" | Rob Tuytel | wood doors, tile 8 |

## Worn metal

`metal_rust.pic`, `metal_rust_nr.pic`: Poly Haven "Rust Coarse 01" (CC0), 1k colour, normal (OpenGL) and roughness, made with
`tools/scan/picture.py` at 512 wide; the second picture packs the normal's x and y in red and green and roughness in blue. Used by
`wear_to_metal` and `steel_look` in `engine/render/shaders.blood` for rust and bare steel on cars, and meant for gates, poles and shutters.
