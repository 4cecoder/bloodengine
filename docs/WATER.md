# Water

One water at every scale. This file says what exists and what doesn't; it grows as the parts land.

## Rivers, streams and channels (`engine/land/river.blood`, `engine/render/river.blood`)

- **One network.** Every drainage cell of `land.bin` with at least 90,000 m2 upstream is a node joined to the node downstream
  (the survey's D8 reaches, which on their own are 5 m staircases). Positions are smoothed over the tree, so a confluence is
  one shared point and no stream ends beside another.
- **Level never rises downstream**, in a topological pass from sources to mouths (fall of 1.5 mm/m at least). Width is
  `1.6 + 0.0055 sqrt(catchment)` metres, never shrinking downstream; depth `0.22 + 0.07 width`, 0.3 to 2.4 m.
- **The bed is in the height function.** `Terrain.height` returns `raw` (the survey) cut by the nearest stretch of channel:
  a parabolic bed under the water, banks at 1 in 1.4 that blend into the land over 7 m with a smooth minimum. Walking, driving
  and the drawn mesh all call it. Ground within 2 m of the water's edge is classed mud (`Wet`). A 32 m bucket index
  makes a query one list lookup (200,000 heights in 3 ms). Graded sites keep their own heights and have no river cut.
- **Drawn** as one strip per stretch between joins (`Terrain.ribbons`), 13 vertices across, at the water level, flat across and
  falling along. Alpha comes from the true depth (level minus the carved height), so the shore is the real line where water
  meets bank. Ripples are advected along the flow in two cross-faded layers (Vlachos, Portal 2, SIGGRAPH 2010), speed from
  Manning's equation, white water from the fall of the level and as a wake behind procedural stones, brown tea in the hills and
  green below, Fresnel sky mirror and a sun glitter. Far off the strip is drawn nearer along the line of sight (a depth
  bias, same screen place), since the coarse far ground cannot show a three-metre bed.

Doesn't work yet: the river doesn't flow into the sea or a lagoon smoothly (the old flat sea is still opaque); the coarse
far ground can still hide stretches of the smallest streams; no falls or rapids geometry (turbulence only); reeds are not placed.
