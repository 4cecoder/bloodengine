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

Metres east +x, south +z, up +y. Sea level is zero. Windsor Tower remains at 23.0116° S, 43.3219° W,
(x,z) = (0,0), on a 70 m square pad at y = 5. Projection uses 110770 m per degree latitude and
111320 cos(23.0116°) per degree longitude. Samples span ±5998.5 m on each axis.

The hospital pad centre is (2681,80,−2329). Its axes are 15° clockwise on the map. For campus metres
(u,v) **relative to the pad centre**, add (0.965926u − 0.258819v, 0.258819u + 0.965926v) to (2681,−2329).
The inner pad is 144 × 132 m. Six-metre benches follow the Rio slope across 350 × 550 m.
The grading pass alone cuts up to 10.52 m and fills up to 23.44 m against the pregraded surface.
The approach climbs from (2323,−2764) to (2620,−2280) at 8.81% nominal, under 11% on the sampled centreline.
The site is an engineered approximation. It does not reproduce the Asheville DEM or register individual garages.

## Sources

- © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). The derived map database
  `assets/world/land.*` is offered under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
  Preserve the notices and share adapted databases under those terms. Shore and road ways come from
  `rio_shore.json` and `rio_roads.json`. The supplied relations lacked members. `land.lakes.json` stores
  their OSM API geometry by relation ID, outer then inner lists of ways, each a list of longitude/latitude pairs.
- [Copernicus GLO-30](https://copernicus-dem-30m.s3.amazonaws.com/readme.html), tiles S23 W044 and S24 W044.
  [Licence, including redistribution conditions in article 6](../licenses/Copernicus-GLO-30.pdf).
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

## Needs

Place needs to supply the local building anchor and fit the campus roads and garages to the benches.
Weather can pass rainfall directly in mm/h. Physics needs to register deck and wall colliders separately.
Render needs streaming, vegetation instances and water animation. The current horizon ends at the map boundary.
