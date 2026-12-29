# Streets and trails

[Relief and raw network](pictures/rio-network.png) · [11 windows](pictures/survey.png) · [Paired ways](pictures/network.png) ·
[Height changes](pictures/profiles.png) · [Survey beside paving](pictures/paving.png) · [Driver views](pictures/drivers.png) ·
[Section catalogue](pictures/sections.png) · [Kilometres by type](street-lengths.md)

## Mac cut

Build `town.main` with the matching `engine/roads`, `engine/streets` and town sources.
Ship `streets.bin`, `streets.grade`, `traffic.bin` and `clearance.bin` together in
`assets/world`. Normal town startup enables them. No Python, debug flag or bake runs
during play. Leave the checked-in files in place for the first Mac run.

The three CSVs are offline handoffs. There is no bridge replacement, water simulation
or trail furniture switch. They need consumers. The authored junction kit is opt-in.
Create a `be.streets.Hub`, call `arms` with decreasing angles or `regular` with a count,
and pass the populated plan to `be.roads.build`. A positive hub radius builds ring
segments, zero a central junction. The kit tests exercise levels 0, 1 and 2.
The city surface bake continues to use the mapped outlines. For CPU diagnostics only,
run the scripts below or add `streetdrive` after an `atworld` line.

## Bake and inspect

Run in the repository root with Python, osmium, NumPy, SciPy, Shapely 2.1+ and Pillow.
Use the [Rio extract and land inputs](LAND.md). The survey cache in out is disposable.
Refresh it after changing the extract. The grade and CSVs go beside the target binary.

```sh
python3 tools/world/network.py
python3 tools/world/network_test.py
python3 tools/world/alignment.py
python3 tools/world/blocks_test.py
python3 tools/world/blocks.py
python3 tools/world/surfaces_test.py
python3 tools/world/trails_test.py
python3 tools/world/streets.py --cached assets/world/streets.bin
python3 tools/world/streets_test.py
python3 tools/world/clearance.py
python3 tools/world/controls.py
python3 tools/world/controls_test.py
python3 tools/world/street_views.py
blood build --release town.main -o out/street-town
python3 tools/world/drivers.py --prepare
out/street-town --script out/drivers.txt
python3 tools/world/drape_test.py
python3 tools/world/drivers.py
```

## What the survey shows

North is up. Gold marks trunk, primary and motorway ways, red bridges, purple tunnels
and burgundy paths. The PBF yielded 9,801 ways with a highway tag and at least one
node inside the square. Exclusions were 70 proposals, 30 areas, seven indoor corridors
and a raceway. Full border ways remain in the solve. Surface tiles stop at ±5,990 m.
A way spanning the entire survey without an interior node would be skipped.

- The interchange and Américas/Senna need different levels, BRT carriageways, slip
  roads and long parallel medians. A single wide sweep would close the gaps. The
  pairing sheet marks 552 candidate ways in yellow. Names changing along the way,
  ramps and multiple parallel choices make pairing incomplete.
- The condominium has loops, the grid has close crossings and both hillside windows
  mix steps, paths and streets. The lagoon has bridge approaches over a coarse water
  mask. Water cuts still leave blunt ends, especially on the hillside and at bridges.
- Coast and Windsor Tower show a long divided road and very short side links.
  Windsor Tower and BarraShopping have reserved plots. The hospital approach
  crosses old drainage and belongs to the engineered site. The raw Rio graph there
  predates the campus. The tile test checks the full added approach.
- There are 3,445 oneway tags, 1,489 lane counts, one turn:lanes, 287 layers, 214
  bridge tags, 51 tunnel tags, 1,695 surfaces, 2,895 names and 1,068 maxspeeds.
  Shared nodes include 995 crossings, 326 traffic signals and eight mini-roundabouts.
  Tags can be partial or contradictory. See [class defaults](../../tools/world/streets.csv).

## Solve

Source IDs join ways without merging projected crossings. Tests compare every retained
node sequence and way length, including the fitted line within 1%. There are 53,954
nodes and 58,589 segments before adding three informal trails. Short interior moves
are limited to 1.49 m and 0.49% of the shorter incident segment. The map fit does
not guarantee design radii. Scene authors can use the campus clothoid fitter through
`be.streets.line`, plus typed strips, tapers and matching ports.

A sparse least-squares pass penalises earthwork and changes of grade, fixing the
arteries before collectors, then locals, then minor ways. A subsequent graph distance
envelope enforces grade bounds across classes and can move the initial anchors.
At 289 separated crossings the lower of the upper chord endpoints clears the higher
of the lower endpoints by at least 5.5 m in the solve. Three unmarked crossings need
review in `out/unmarked.csv`. Red in the profile sheet means over 5 m of elevation
range along a way. The worst earthwork estimate is 98 m. The solve includes tunnels
and coastal cliffs and is unsuitable for unrestricted excavation.

Refinement uses 768 m districts with fixed arteries, shared border endpoints and
crossing chords. Four Python workers cache local solutions including their halo.
The largest district is also solved alone and checked for exact agreement.
The global pass still runs after edits. Alignment took about 2–3 s here. Extraction
and polygon clipping take much longer. There is no Blood task scheduler in the bake.

## Drawing, walking and driving

STR2 has a four-byte magic, then 256 m tiles with byte x,z indices biased by 24
and two little-endian u32 triangle counts for road and foot groups. Each triangle
has three pairs of u16 coordinates at 2 cm spacing. The upper two bits of the first
x and z give material bits 0–1 and 2–3. Materials in order are asphalt, pavement,
dirt, trail, yellow, white, rut and grass. The 16 m clipping grid feeds the same
buckets for drawing, shoe support and tyres. STG1 is a sorted sequence of u32
BAR2 cell and u16 replacement height pairs after its magic. It changes 423,169
samples by at most 80 cm. Cuts avoid wet cells and reserves. Trails have no bulk cut.

Town clips each piece onto the current terrain triangle and swaps both together.
Kerb faces stop at 90 m, paint at 300 m, pavement at 350 m and other surfaces at
430 m. Beyond that the coarse land road flag supplies colour. Foot and tyre support
use the continuous terrain query and strip lift, so coarse drawing can diverge.
The ground bake omits decks and bores. See `street-spans.csv` for ordered world
points by OSM way, including width and layer. Existing land crossings remain separate.

- The shipped 904 tiles have 659,072 triangles. No triangle intersects a shipped
  city footprint. The binary plus sparse grade occupy 10,456,926 bytes.
- The driver sheet uses a 1.35 m eye and flat material colours. It omits buildings,
  water meshes, cars and trees. The CPU depth test shows continuous foreground
  asphalt. Hillside cuts are angular and paint breaks are obvious. The audit sampled
  249,401 upward triangle centroids across near and far faces, with 1.2–12.1 cm
  separation including raised walks. Vertical faces and tiny slivers are excluded.
- `streetdrive` after `atworld -4650 -1250 1.35` and `atworld 2000 -2600 1.35`
  measured 716/705 µs mean and 871/823 µs peak in two 600-frame runs. At most
  43,013 street triangles. A later run had seven frames over 1 ms with a 4.96 ms peak.
  An immediate repeat peaked at 866/836 µs. Detail lag reached 90 m on the hill.
  Treat the 1 ms target as a soft budget. These are scheduled
  CPU subdivision and clipping batches. They exclude final assembly, GPU upload,
  display and Metal validation.

## Handoffs and limits

- `traffic.bin` keeps the 64,053 route choices. A quarter-metre match updates
  25,122 of 25,321 directed links and marks 373 signal approaches. Right turns
  favour the kerb, left turns the median. Speeds and lanes change without rerouting.
  A two-hour test recycles 96 test slots for successive departures in dry and wet
  conditions and checks lane validity and save/restore. Town does not recycle trips.
  Turn bans, through-lane restrictions and surveyed signal timing remain unverified.
- `trails.csv` gives paths, tracks, steps, route names, difficulty and access hints.
  Two hiking relations cover parts of Pedra Bonita and Pedra da Gávea. No named
  Transcarioca relation appeared. IDs −1 through −3 are invented least-effort links.
  Vegetation consumes `clearance.bin`. Trail furniture, stair treads, roots,
  stream crossings, waymarks, bike routing and difficulty-specific gait are missing.
- Dirt has wheel strips, a grassy centre, reduced grip and speed, wet and dry
  footfalls and tyre events. `street-puddles.csv` gives possible sags, without
  water simulation. Dust particles, tyre playback, washboard geometry, eroded
  edges, ditches and individual potholes remain unfinished.
- Recognition counted 313 ramps, 211 bridges, 50 tunnels, 50 roundabout ways and
  514 divided ways after priority rules. These are way classifications. The junction
  fallback unions polygons. The catalogue illustrates possible sections. Full
  interchange templates, bus swept paths, sight checks, retaining walls, physical
  islands, turn arrows, signs, detailed drainage and planting are outstanding.
  The picture set records key stages, without a separate render after every part.

## Sources

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).
Derived databases and CSVs are offered under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
Keep the [Copernicus notices and licence](LAND.md#sources) with the relief and grades.
Sidewalk inference adapts [osm2streets](https://github.com/a-b-street/osm2streets),
osm2lanes/src/algorithm.rs, [Apache 2.0](../../licenses/osm2streets-Apache-2.0.txt).

Design references include [Galin et al., Procedural Generation of Roads](https://perso.liris.cnrs.fr/egalin/Articles/2010-roads.pdf),
[convex vertical alignment](https://doi.org/10.1111/mice.12879),
[DNIT IPR 740](https://www.gov.br/dnit/pt-br/assuntos/planejamento-e-pesquisa/ipr/coletanea-de-manuais/vigentes/740_manual_projetos_geometricos_travessias_urbanas.pdf)
and its AASHTO geometric design reference,
[FHWA roundabout sight distances](https://www.fhwa.dot.gov/publications/research/safety/00067/000676.pdf#page=33) and
[CONTRAN volume IV](https://www.gov.br/transportes/pt-br/assuntos/transito/conteudo-contran/resolucoes/manual_vol_iv_2.pdf/@@download/file)
for opposing yellow and same-direction white markings. Class values and signal phases
are game approximations.
