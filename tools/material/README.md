# Material baker

Offline, Python with numpy and Pillow. `python3 tools/material/test_nodes.py` tests every node against values worked out by hand;
`python3 tools/material/bake.py SCANS OUT` bakes the two wall atlases (`assets/scans/walls_atlas.pic`, `walls_atlas_n.pic`).

## Nodes (`nodes.py`)
Tiling value noise and fractal sum, Worley cells, warp (bilinear, wrapping), slope blur, smear down (rain runs), height to normal,
curvature and cavity occlusion from height, edge wear, levels, histogram scan, height-aware blend, make-it-tile for photographs (half-shift,
smooth mask, low-pass of lighting drift) and a seam measure. Every one wraps round, so everything baked tiles.

## What was looked at, and what was copied
- Written from the usual published definitions. **No code was copied** from any project.
- MaterialCraft (storytold/materialcraft, MIT OR Apache-2.0) and Material Maker (RodZill4, MIT): their node lists and parameter names were read
  to choose what is worth having. MaterialCraft's `assets/sbs` library lists nodes under the names of a commercial product's library (and says it is
  original work); its graph bodies were not used, to be safe. If a port of a particular node is wanted later, the licence text and a NOTICE
  line go in this folder first.
- TextureLab (GPL-3.0): only the public list of its node kinds was seen. Nothing of its code.

## The set (all Poly Haven, CC0, 1k diffuse, normal, roughness, displacement)
| Tile | Scan | Made |
|---|---|---|
| 0 render new | Painted Plaster Wall (Amal Kumar) | colour pulled to grey at mean 0.82, contrast 0.55: paint multiplies it |
| 1 render old | same | contrast 1.5, run-down dirt baked in (`smear_down` of cavity occlusion and noise) |
| 2 render patched | Damaged Plaster (Amal Kumar) | muted, paler; brick shows through |
| 3 brick | Brick Wall 001 (Rob Tuytel, Dimitrios Savva) | slightly desaturated |
| 4 block | Concrete Block Wall 03 (Charlotte Baglioni) | pulled from brown to cement grey |
| 5 pastilha | made: 40 x 40 cells of blue and white, glaze mottling from Floor Tiles 08 (Rob Tuytel) | grout and bevel height |
| 6 concrete | Concrete Wall 007 (Dario Barresi, Charlotte Baglioni, Rico Cilliers) | grey, form marks kept, dirt baked |
| 7 roof | Clay Roof Tiles 02 (Amal Kumar) | desaturated, set to a measured mean (0.38, 0.28, 0.24), lichen in grey-green by noise on the raised faces |

Roof colour was measured from Casa na Rua Almirante Joao Candido Brasil (Commons, CC BY-SA 3.0, Eduardo P.), eave pantiles, sRGB 0.30 to 0.34,
0.27 to 0.31, 0.26 to 0.30, +-0.05; sunlit roofs are paler than that shaded eave, so the target sits a little above it.

## Size
Colour atlas 1536 x 1536 (nine tiles of 512 in 3 x 3, height in alpha): 9 MiB on disk, about 12 MiB on the card with its smaller sizes. Normal, roughness and cavity atlas 768 x 768 (tiles of 256): 2.3 MiB, about 3 MiB. 15 MiB of card memory in all, two texture slots (33, 34).

## Use
`engine/render/facade.blood`: a tile is repeated by hand (`atl_at`, `atl_c`) with the size taken from the unwrapped coordinates and held to
size 5 so tiles never bleed. Houses pick a render set by age per building, paint peels to the render's own grey near the foot and in damp patches,
broken render shows the patched set (height decides which stands), a few are bare brick or block; the baked dirt mask drives streaks and the
drips under the sills. Roofs use tile 7 with whole-roof age variation.
Not yet wired: pastilha, concrete beyond sheds, a Portuguese-stone paving set (the ground is the roads agent's).
