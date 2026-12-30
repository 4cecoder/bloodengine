# Barra da Tijuca

Run from the repository root. The game reads the checked-in bytes. No network, Python or map seed enters play.

```sh
blood run --release land_demo.main -- --draw /tmp/barra
blood run --release land_demo.main -- --shot /tmp/shore.png  # Mac
blood run --release land_demo.main                          # Mac, drag and scroll
```

The software view writes a north-up map and three views (Barra, Gávea and Tijuca). It projects the height field
column by column. Metal uses the triangle mesh. Neither view includes buildings. The Mac path still needs visual testing.

## Coordinates and grading

Metres east +x, south +z, up +y. Sea level is zero. The origin (0,0) is 23.0116° S, 43.3219° W,
the hotel in front of Windsor Tower. Projection uses 110770 m per degree latitude and
111320 cos(23.0116°) per degree longitude. Samples span ±5998.5 m on each axis.

The base map keeps the old 80 m shelf for compatibility. Attach both one-metre patches before sampling
the finished world. The hospital's north tower centre (57,39) maps to (2681,76.487,−2329).
Rotate plan offsets −75° in x,z. Windsor Tower's floor stays at 5 m. Its plan origin is (12.16,−140.75)
with an 11.1° turn. The two sites use separate grounds files.

## Engineered sites

From the root with the bake dependencies below plus Clarabel 0.11.1, run

```sh
python tools/world/grounds.py ~/mission/mission.json ~/mission/mission_roofs.npz
python tools/world/grade_test.py
blood run --release land_demo.main -- --section /tmp/trees.csv
python tools/world/grade_draw.py /tmp/views /tmp/trees.csv
```

The Python solve keeps sparse optimization and geometry operations out of play. The campus target blends
15% local lidar relief into Rio where available. The quadratic objective penalizes squared earthwork,
curvature and deviations from 1.8% crossfall. Level footprints and junctions share elevation knots.
Eight-metre knots, averaged over four one-metre offsets, give short vertical transitions. Slopes are
bounded in both axes. Limits are 5% on footpaths, 8% for ambulance and garage access, 12% on streets
and 25% on the hill approach. Its cubic tie-in peaks at 22.65% sampled. The old route through buildings
ends at the first campus street. Garage 1082335197 moved (−1,−6) m. Core cut and fill estimates
are 2.686 and 2.692 million m³, excluding perimeter banks. No street moved sideways.

Methods draw on [convex vertical alignment](https://doi.org/10.1111/mice.12879),
[directional costs](https://perso.liris.cnrs.fr/egalin/Articles/2010-roads.pdf),
[road hierarchy](https://perso.liris.cnrs.fr/eric.guerin/download/pg2011.pdf) and
[slope-aware settlement](https://perso.liris.cnrs.fr/egalin/Articles/2012-villages.pdf).
The campus access links are modeled; the hotel's plot meets the town's own streets. The current solver levels long footprints,
including the garages. Older wings share pads where they touch. Only exposed facades get entrances.

Town reads `grounds.txt` or `windsor_graded.txt`. A grade header gives x,z, spacing, columns, rows
and datum. Rows are relative millimetres. Face records share plan vertices at material boundaries.
Walking uses the same interpolant below and above zero. The outer transition is in the land patch only.
`Terrain.attach` takes either `hospital.grade` or `windsor.grade`. GRD1 has little-endian u16 dimensions,
i16 local minima and six i32 values for world origin and anchor in cm and cosine/sine in millionths.
Planes in row order store u16 elevation (cm + 6000), u8 setback (low six bits in metres, then margin
and retaining flags) and u16 drains (depth in cm shifted by three, direction 1–4 for −x,+x,−z,+z,
zero at perimeter). The soil model assumes 1:2 fill and 1:1.5 cut, with retained lifts below 4 m.
Every interior cell has a falling invert. This assumes an inlet and unlimited capacity. Culverts replace
surface reaches inside patches. Perimeter discharge into individual downstream channels is unresolved.

## Forest tiles

`Terrain.forest(tx,tz,reserves)` owns a half-open 32 m square. Pass nearby segments including a 24 m halo
for extra buildings, road classes, paths, power lines, channels, views, clearings and gardens.
The map and patches supply raster exclusions. No city-wide utility or building inventory is assumed.
Trunks stay 36 cm inside their own two-metre cells. The result gives group, position, turn, height,
diameter and seed. Climbers and epiphytes use the host stem. No plant geometry is included.

[Serra do Mar plot means, table 3](https://www.esalq.usp.br/lcb/lerf/divulgacao/recomendados/artigos/alves2010.pdf)
give 1230/610, 1727/818 and 1723/831 stems per hectare ≥4.8/10 cm DBH for lowland, submontane and
montane forest. [Aspect-dependent LAI](https://www.ipef.br/publicacoes/scientia/v50_2022/2318-1222-scifor-50-e3855.pdf)
anchors the 4.2–4.7 interior range. Heights, wind, light, the 18 m edge response and understory mix
are approximations. `--forest-bench` measures placement only, without drawing or loading models.

## Sources

- © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). The derived map database
  (land.*, *.grade and grounds files) is offered under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
  Preserve the notices and share adapted databases under those terms. Shore and road ways come from
  `rio_shore.json` and `rio_roads.json`. The supplied relations lacked members. `land.lakes.json` stores
  their OSM API geometry by relation ID, outer then inner lists of ways, each a list of longitude/latitude pairs.
- [Copernicus GLO-30](https://copernicus-dem-30m.s3.amazonaws.com/readme.html), tiles S23 W044 and S24 W044.
  [Licence, including redistribution conditions in article 6](../../licenses/Copernicus-GLO-30.pdf).
  Pass the following notices and licence obligations to subsequent users.

> produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.

> The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.

These are surface heights at roughly 30 m spacing. No finer municipal lidar with verified reuse terms was found.
The 4.5 m lattice interpolates them, suppresses lowland roofs and takes its shore from OSM. The model restores
the Gávea cap toward the [park's 842 m figure](https://parquenacionaldatijuca.rio/wp-content/uploads/2025/07/Informa%C3%A7%C3%B5es-Gerais-do-PNT_V02.07.25.pdf).
[Pedra Bonita](https://tourb.com.br/img/lugares/rio-de-janeiro/pedra-bonita.jpg) and
[Gávea from Barra](https://i0.wp.com/evanquarnstrom.com/wp-content/uploads/2021/12/pedra-da-gavea-river-barra.jpg)
guided the rock and forest boundaries. The cliffs are still rounded. A height field cannot show overhangs.

Lagoon beds deepen to 2.4 m using a [2 m mean](https://prolugar.fau.ufrj.br/wp-content/uploads/2018/07/mestrado.-final-1.pdf#page=21)
as a guide. The sea drops 8 m/km plus a shallow breaker profile, based on the
[city's 40 m depth at the 5 km Barra outfall](https://fundacaorioaguas.prefeitura.rio/wp-content/uploads/sites/48/2024/03/E3-Diagnostico-Sistemas-Existentes-Agua-e-Esgoto_APs-4-e-5-PMSB-AE.pdf#page=224).
These are distance profiles with no soundings.

## Bake and format

```sh
python tools/world/land.py "$HOME/blood-map" /tmp/barra-cache
python tools/world/land_test.py
```

Tested with Python 3.12, NumPy 2.5.5, SciPy 1.18.1, Pillow 13.0.0, Shapely 2.2.0, rasterio 1.5.2 and
Numba 0.68.1. The baker verifies tile hashes and fetches relations only if the snapshot is absent.
A new relation snapshot can change the world. Compare bytes before replacing it.

One stream-power pass (Whipple & Tucker 1999, exponents 0.5 and 1) erodes up to 2.4 m and deposits up to 1 m
at slope breaks. Map-wide RMS change is 0.149 m. Against `rio_h.npy` at 850,316 shared positive samples,
final RMS difference is 8.00 m, median absolute 3.77 m, 95th percentile 16.18 m. This includes changes of source
and alignment, grading and shore repair. The supplied grid is used only for comparison.

`land.bin` is 21,819,543 bytes. All integers are little endian. After ASCII BAR2 and two u32 counts (reaches,
spans), 2667² u16 heights in 2 cm units biased by 3000 run west to east, north to south. One byte per sample
follows, bits 0–6 for road, sand, channel, convergence, inland water, campus exclusion and hill reservoir.
Each reach has four u32 values (source index, downstream index, catchment cells, outlet index). Each span has
four u32 values (two end indices, biased deck height, tunnel flag). Indices start at zero.

## Consumers

- `be.land.load` takes ownership of the bytes. Height clamps at the boundary. Normal uses central differences.
  `ground` and `stand` classify the nearest cell and return at most one hashed plant or boulder per cell.
  `tiles(x,z,budget)` uses concentric grids with split edges (Losasso & Hoppe, *Geometry Clipmaps*, 2004).
  Budgets below 8192 return empty. 16384 and 65536 expand the fine area. The rings can pop when recentered.
  Streams, retaining walls and crossings have separate meshes and budgets.
- Barnes et al. Priority-Flood and steepest admissible D8 routing run again after erosion. Mapped rivers and
  upland catchments over 2400 cells seed 29,387 reaches. Channels are conditioned to drop at least 2 cm per
  step to 141 ocean-connected outlet cells. Isolated ponds spill. Width in metres is 0.55 + 0.003 √area(m²),
  capped at 22. Drops above 1.6 m get plunge pools. The ribbons are static and can intersect coarse terrain.
- `reach(i).flow(mm_hour)` returns m³/s by the [FHWA HEC-22 rational method](https://www.fhwa.dot.gov/engineering/hydraulics/pubs/hif24006.pdf),
  Q = 0.46 i A / 3600000 for A in m². This assumes sustained uniform rain. `Ground.intake()` in mm/h and
  `flood(x,z,mm_hour)` in metres after one hour are separate gameplay estimates. Street ponding assumes
  30 mm/h drainage, three contributing areas and limited storage. No tides, travel times or hydraulic solver.
- `network()` gives directed pipes, bores in mm and nodes. A fictional intake at Açude da Solidão supplies
  works, coastal and hill boosters and two taps. Storm drains discharge to the lagoon. Sewage goes through
  treatment to an offshore outlet. `Node.pressure(y)` gives static kPa from station head minus fixture elevation.
  Routes, heads and capacities are invented. There are no friction losses or building risers.
- 656 bridge chords include mapped bridges and inferred crossings. The deck sits 4 m above the highest
  sampled ground or sea along the corridor, with 0.8 m slab thickness. The 11 tunnel records give paired portals.
  Long curves, road layers, abutment ramps, traffic collision and excavated tunnels remain approximate or absent.

## Town

```sh
blood build --release town.main -o /tmp/town
/tmp/town --script assets/scripts/hospital_doors.txt
/tmp/town --place assets/world/windsor.txt --grounds assets/world/windsor_graded.txt --script assets/scripts/windsor_doors.txt
```

`Town.connect` loads both patches, active site first. Use `t.land[0]` when present.
`altitude()` gives local zero in metres above sea level. `turned(world)` rotates
a world direction into the same local frame as the buildings. Sky and air belong to the renderer.

`show` adds the sea, channels and crossings. `Shown.follow` calls
`s.outside.follow(t.land[0],at,mut s.scene)` before drawing. The first call builds the
whole 12 km survey, clipped in world coordinates. Both cameras see to 16 km.
A 60 km diameter sea curves down beyond the survey. Land stays loaded. Subsequent
calls split triangles near the viewer, morph heights from the parent chord and
replace adjoining blocks together. The grade perimeter stays at one-metre spacing.
The 2 ms goal is a soft CPU budget. Timers only schedule drawing.

Lighting uses height differences on graded ground, banks, beaches and road
shoulders. Outside the patches, slope and signed curvature distinguish rock
faces, scree and gullies. These are inferred surface types. The map has no
lithology survey. A sharp bend adds an interior vertex at the measured height
without moving shared edges. The largest normal jump at repeated grade corners
was 0° on both sites. On 2,889 shared rock edges at Pedra da Gávea, geometric
and shaded RMS turns both measured 11.42°.

## Renderer inputs on Shown.outside

- Each `grove` entry owns a 32 m world tile. Read `batch.plant`, `level`, `position`,
  `turn`, `size` in parallel. Instance consecutive equal (plant, level) pairs using
  `be.plants.grow(plant,7,level)`. Positions are already local, yaw is radians
  from +X toward +Z and size is a uniform multiplier. Stems collide independently.
- `lawns` tiles start at local x,z. Bind `heights` as 33 × 33 row-major floats
  on one-metre corners. Interpolate at each blade root, splitting along the
  low-x low-z to high-x high-z diagonal. Replace the constant Lawn.y before
  bending and use the tile height range for culling. Keep the separate `bare` bit mask.
- `streets[0].wet` is R8, nx × nz, one metre per texel from grade.x,z in +x,+z
  order. Zero is dry, 255 is at least 2 mm. `film` is mm. Twelve exchanges per
  hour send water down the steepest road edge. Grates and local sags remove
  up to 30 mm/h. `Landscape.rain` takes a weather seed and elapsed hour.
  Town uses seed 19 and scene seconds pending the shared weather clock.

Only terrain and water are drawn here. Plant instancing, blade height sampling
and wet shading await renderer support. Sight lines use road arms inferred
from the surveyed pavement. Small channels and bridge details are omitted
far from the active site. Bridge collision, tides and drain backflow are absent.
The excavation assumes one rectangular basement. Access scripts cover all seven
ground-level outside doors. Roof terraces use the interior stairs and lifts.

On Linux with buffer writes stubbed, a release build prepared the hospital
scene in 1.47 s. Exterior triangles including water and bridges numbered
157,026 at the hospital and 134,814 at Windsor Tower. Over 600 moving frames
at each site, exterior CPU time peaked at 1.50 and 1.01 ms respectively.
These samples exclude Metal. M1 startup, visibility and transitions need a Mac check.

## Walking through Rio

Town checks the 15,416 candidates in `city.bin` against the carved river network and
the final slope. 14,716 remain on the hospital map. Walls stream with the walker,
independently of rendering. The hospital, Windsor Tower and BarraShopping retain
their own sites. Generated buildings have solid exteriors and no playable interiors.

The adapted database is © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)
under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
Save the [BBBike Rio extract](https://download.bbbike.org/osm/bbbike/RiodeJaneiro/RiodeJaneiro.osm.pbf)
as `out/rio.pbf`. The 2026-12-26 input had SHA-256
`663cb043c53279b32035f28295c857c8a7ebde828bc9ae39e62da6dd2f4b9c12`.
Use Python with osmium, NumPy and Shapely 2.1 or newer.

```
python3 tools/world/city.py out/rio.pbf assets/world/city.bin
python3 tools/world/front.py out/rio.pbf    # the sea front, and nothing built on the beach
python3 tools/world/city_test.py out/rio.pbf
```

The second command checks whole footprints against streets, commuter routes, terrain
masks and the hospital, Windsor Tower and mall reserves. Without the extract it skips
the separate OSM street check.

Eight families use three profiles each. The seed chooses a house, slab, tower,
hillside stack, shop, school, warehouse or church treatment within the mapped use.
Schools and the 1950s slab treatment are inferred. Concave footprints can retain the
simple silhouette. Bloodshot's MIT bevel and extrusion routines supply corner offsets
and profile strips. Near glazing uses the sash layouts in `be.place`.

Build `yards.bin` with `python3 tools/world/yards.py out/rio.pbf` after clearance.
Yards, walls, roadside trees, lamps, cars, shelters, plazas and small football
pitches are visual instances. Their locations are inferred from open ground.
For ten pedestrian views and three aerial views, run the town script
`assets/scripts/city_views.txt` with an `out` directory. CPU views use flat
material colours and tree proxies. They omit shader windows and forest scatter.

Far building tiles share 112 sets of GPU buffers in groups of up to nine. Index ranges skip
a tile while its replacement is live.

## Street surfaces

`python3 tools/world/streets.py out/rio.pbf assets/world/streets.bin` uses the same
extract and licence as the buildings. Run `python3 tools/world/streets_test.py` to
check winding, tile bounds and continuous pavement from the graded hill to the
hospital entrance. The approach uses the alignment in `grade.py`. Other streets
stop at the reserved patches and the water mask. The bake unions carriageways
before cutting the footways back at junctions.

The release fallback colours nearby terrain faces directly. Separate paving is
disabled because it can intersect the terrain. Campus paving is unchanged.

## City cost

The skyline uses 67 shared buffers of 64 m cells and 176,530 triangles. At most
24 cells add detail, six lots per update, with a ten-frame dither. Retirements
keep their budget until the last frame. Dense blocks can keep simple roofs or
wait for a nearer slot. Outdoor budgets total 248,530 triangles and 145 draws
including 50,000 detail triangles and 22,000 for instanced yards and vegetation.
These limits exclude terrain, other systems and the authored sites.

Three 1,800-frame CPU replays along the coast at 70 m/s peaked at 0.21–0.31 ms
for city streaming and yard placement. Peak submissions before view culling were
205,184 triangles and 110 draws. The probe used no-op buffer writes, no forest
generation and no Metal. Skyline and roadside mesh preparation took 20–30 ms.
A headless town launch took 1.67–1.86 s and peaked around 192 MiB RSS for the
whole process. Mac uploads, transition quality and GPU time remain unmeasured.
See [Streets](STREETS.md) for the bake and the CPU checks. Town applies
`streets.grade` to a private copy of the survey before loading terrain.
The terrain and street meshes now rebuild and swap together. Street triangles
are clipped against the drawn terrain so that they follow its changing detail.
The old 330 m streaming and combined triangle estimates no longer apply.

## Near vegetation

Rebuild `assets/world/clearance.bin` after the two geometry bakes with
`python3 tools/world/clearance.py` (also needs Pillow). It marks two-metre cells
over the building and street polygons and one extra cell around them. Town checks
it for both visible plants and pedestrian trunk collision.

Town grows one missing `be.plants` prototype per frame and submits indexed instances
by species and level within 150 m. The closest placements get priority within
the outdoor instance budget. The campus retains its own triangle allowance. Dense stands can lose distant plants. Wind uses
the gust harmonics and trunk response in Bloodshot's MIT `tree_wind.blood` at
4 m/s. The CPU pictures show placement only. Check swaying and leaf lighting on
Metal. A still capture waits for nearby building, paving and plant batches.

## Checks over the whole map

`landcheck` in a town script prints them; `apps/town/land_checks_tests.blood` holds the ones that must be clean.

| Check | Tried | Found |
|---|---|---|
| Trunk feet off the drawn ground by over 0.15 m (every 9th 32 m square) | 39930 | 0 (was 1811, up to 3.6 m) |
| Lamp posts off the drawn ground | 5 | 0 |
| Campus edge stepping from the mountain (every 2 m) | the loaded site | 0 |
| Running water rising along its flow | 380018 edges | 0 |
| Grass, forest floor steeper than it lies | 450964 points | 0 |
| Sand over 35 degrees | 8226 | 39 |
| Soil over 45 degrees | 20565 | 5314, all but a little over |
| Road over 15 degrees | 28286 | 3478, some nearly upright, at the survey's edges |
| Wet ground over 20 degrees | 10125 | 3443 |

The last four are in the land's data and are not mended. Not checked: cracks between levels of the ground, kerbs, and houses
(`skirt_tests.blood` covers lot walls).

## The other campus from the hotel

The hospital's walls, windows and roofs stand on its patch when the hotel is loaded (`apps/town/shell.blood`, from
`python3 tools/world/shell.py`). There are no rooms, doors or garages, its walls stop a walker, aircraft pass through them, and
none of its grounds (roads, car parks, walls, lamps) comes with it. One program still loads one place: entering needs the
places' rooms, lifts, people and grounds to be kept by site rather than one to a `Town`, and streamed by distance.
