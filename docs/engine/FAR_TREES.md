# Trees seen from far off

`engine/render/impostor.blood`, `apps/town/farwood.blood`, and `Canopy.far` in `apps/town/canopy.blood`. A picture is taken from a
plant's own level 0, with nothing to author; a new scanned tree gets one by itself, a new grown species by its line in `card_from`, and a test fails for a new tree kind
that has neither a picture nor a reason in `without_picture`.

## What there is, near to far

| Distance | What is drawn | Cost a tree |
|---|---|---|
| 0 to 15 m (forest 0 to 10) | level 0: scanned broad trees 70 to 85 thousand triangles, palms and forest trees from the growers | |
| to 40 m (forest 22, then level 2 to 45) | level 1 (20 to 24 thousand for a scanned tree), then level 2 | |
| beyond, to 55 m in the forest, 176 m in streets | a **far picture**, placed each frame | 2 triangles |
| 55 to 450 m | the **far wood**: the forest's canopy as far pictures, written once | 2 triangles, 32 bytes |

Levels cross over by dither, as before; the far picture is one more level.

## The picture

Eight sides round the tree at two heights (6° and 40°), each 96×128 pixels: one atlas of colour (before any light, as a square root,
times coverage) and one of normals (with each pixel's share of leaf). 2.1 MB a tree with its smaller sizes, taken on the card when
first wanted (one pair a species, shared by street and wood), from the eight-sample pass of one draw: nothing to bake at build time, nothing on disk, nothing added to loading.
It is lit where it's drawn, with the same sun, sky, fog and see-through leaves as the full tree. The two nearest sides are mixed
over a quarter of the turn between them (longer shows a second, faint trunk).

## Why pictures and not merged leaf masses

Both were wanted to keep outline, density and colour. Pictures keep them by construction for any model, and cost two triangles.
Merged masses need a simplifier per kind of geometry (scanned leaf meshes, bent spray cards, fronds), still cost hundreds of
triangles a tree, and were what levels 2 and 3 already tried: fewer, larger leaves, which read as leaves a metre long and as black
cones. So the middle distance is level 1 to 40 m and the picture beyond; there is no merged mass.

A hemi-octahedral layout (Cigolle et al. 2014) spends half its cells on views from above. Trees are seen from near the ground, so
the views are laid on a ring.

## The far wood

About the starting place it is gathered whole as the game loads (about 600 tiles of 32 m; 0.1 to 0.2 s of processor, and the
pictures). After 48 m of going it is gathered again about the new place, two new tiles a picture, nearest first, and the old wood
stands until the new is whole. A count and not a time, so that the same way does the same work on every run. Each tile keeps its
placements ready for the card. A script's `shot` and `time all` take it whole first, as nobody jumps about in play; the speed gate's
`drive` scene goes at 15 m/s with the gathering in it (`time all NAME FRAMES speed M_PER_S`). Nothing is done for it each frame,
which is why it starts as near as 55 m. None of it is collided with.

A wood seen from outside is closed, so by the eye's distance (in the shader, so that nothing jumps) its trees are sunk by up to
45%, grown by up to a fifth and widened by up to 45%, and each has a second, lower crown beside it. Where the ground is painted as
wood but the habitat plants nothing (steep faces), a tree to 8 m is planted, at hand as far off.

Which trees there are never turns on where the eye is: players share one world, so nothing is thinned or taken out of the way of a
view. The hospital keeps its view as a cleared hill does, by ground fixed on the map: the wedge of the slope between the shoreline
and its front, and the verge of its drive (`be.land.campus_view`, matched in `surface.blood`). There grow guinea grass in tufts,
bushes in the wet folds and along the wood's edge, embaúbas and single trees left over, with a path worn up it and a red slide
(`slope_path`, `slope_slide`). Its tufts and bushes have far pictures too, from 45 m; what stands alone there has no second crown and
is neither sunk nor widened.

A tree of the far wood is wholly there or not: one of its sides and heights, cut at a coverage that falls with distance. Drawn as a
share of each pixel, with the picture picked per pixel, a sparse crown's small mips stood against the sky as dust.

The painted ground under and beyond it (`wild` in `surface.blood`) is a canopy's light and dark with no round crowns outlined.

## Memory

About 2.1 MB a species' pictures, of which a walk through the town's views made ten (21 MB), and some 10 MB of placements. The
graphics layer's `held` counts buffers only; the pictures are added to `held_mb` in the script's `MEASURE` line.

## What doesn't work

- Nothing stands beyond 450 m, where the hills are paint; 900 m looked the same from the shore and cost 0.45 ms more card. Where
  the habitat plants thinly the paint shows between the trees.
- Not tried on Metal. It uses only what `shim.m` already does (a multisampled render target, resolve, `bg_mipmaps`, instancing,
  `[[sample_mask]]`), but none of it has run there.
- A far picture is softer than the model at the switch, and a forest tree's thinnest branches are lost.
- Far pictures don't sway leaf by leaf, only as a whole.
- The far wood casts no shadows and takes none but the clouds'; its sides change at once, without a blend, as one walks round.
- From elsewhere than the shore and the drive, trees may hide the hospital, as they would.
- Far wood hides some of what stands low behind it, and it rises a little over the old skyline.
- Pachira, the scanned shrubs, clusia, tree ferns, climbers and bamboo have no far picture (`without_picture` says why).
- Above some 40° (from a helicopter) a crown is seen as from 40°.
