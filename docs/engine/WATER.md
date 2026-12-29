# Water

One water at every scale. This file says what exists and what doesn't; it grows as the parts land.

## Which water is it?

Each kind is told from the map, not marked by hand, and has its own look, movement and edges. References: photographs of the Lagoa de
Marapendi, the Rio Maracanã and the Rio Joana on Wikimedia Commons.

| Kind | How it is known | Water | Edges |
| --- | --- | --- | --- |
| Hill stream | a river's level over 5 to 35 m | clear, stained by leaves, white over stones | earth and stones, 1 in 1.4 |
| Walled city river | `Channels.walled`: under 45 m with streets close by | grey, thick, no stones, 2 m under the street | concrete sides and coping (`Terrain.walls`) |
| River of the plain | the rest | olive, slow, thick with silt | earth and mud |
| Lagoon and river mouth | the swell never reaches it (`lagoon_at`) | olive brown, still, its bed gone in half a metre, no whitecaps | mud; mangrove is still to come |
| Sea and beach | the swell does | green over sand, blue beyond, brown with lifted sand where it breaks | sand, wet and dry |
| Puddle | `street-puddles.csv` and the rain (`Runoff`) | a film on the road | the road |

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

Rivers that reach the sea thin out over their last nine metres and the sea sheet (below) carries on in the same colours.

Doesn't work yet: the coarse
far ground can still hide stretches of the smallest streams; no falls or rapids geometry (turbulence only); reeds are not placed.

## Shores, sea and lagoons (`engine/render/sea.blood`)

One sheet at sea level replaces the old opaque disc. The town samples `Terrain.height` (rivers cut in) on a 4 m grid over the whole
survey into a depth map (R32f), and the sheet is drawn in ten rings of 96 x 96 squares that double in size away from the eye
(geometry clipmaps), shaded per pixel from the map. Where the depth is nothing the pixel is discarded, so a shore is the
smooth contour of a bilinear map, not the ground's own triangles: no pale flecks where the seabed pokes through, no steps along a
channel or lagoon. The bed shows through the shallows (alpha from Beer-Lambert), colour goes green to blue with depth, a line of
froth marks the thinnest water, Fresnel and the sky map (`water_mirror`, the one place a shared mirror function goes) and a sun
glitter. Waves are ten directions of slope-limited ripples so far.

## Ocean waves and surf (`be.water`, `engine/render/sea.blood`, `apps/town/ocean.blood`)

- Wind sea: `be.water.bank` draws 20 big and 26 small waves from a JONSWAP spectrum (peak from wind and fetch by Hasselmann's fit,
  Donelan-Banner spreading, capillary-gravity dispersion). Each wave has its own wave vector, so the sum is evaluated directly on the
  card and on the CPU with the same formula (`Bank.lift`, `Bank.height`): no tile repeats, no FFT. The big waves move the mesh (with
  Gerstner carry for choppy crests); the Jacobian of the carry, read at four earlier times, gives foam that lingers. The small waves
  only tilt the normal, each faded out where a pixel is wider than it.
- Swell and shore: one swell per day (`swell_of`). The arrival time of its crests over the sea's depth map is found once with the
  eikonal equation (fast sweeping) and Hunt's dispersion; the card reads it, so crests bend and slow to the beach by themselves.
  Height follows Green's law, a crest breaks at 0.4 of the depth (sawtooth front, bore foam trail), and the run-up climbs the sand and
  drains back. Sand above the waterline stays dark and glossy for a while. `Swell.at` and `swell_at` in the shader are the same sums.
- From Bloodshot (MIT, `reference/bloodshot`): the Donelan-Banner beta and the Kitaigorodskii finite-depth factor
  (`src/sim/waves/ocean_fft.blood`) are adapted in `engine/water/waves.blood`. The FFT, lagrangian foam and iWave ripples are not used
  yet: an FFT of that size each frame costs more on the CPU than the card time this is allowed.
- The vertex stage now reads textures too (one line in `engine/gfx/native/shim.m`).
