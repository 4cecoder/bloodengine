# Building with be.shape

Run from the workspace root. No window or GPU is needed.

```sh
blood build shape_demo.main -o /tmp/shapes
/tmp/shapes out/rio
/tmp/shapes out/hall assets/shapes/hall.txt
/tmp/shapes out/neighbours --grounds
```

The first command after the build makes one OBJ and 720 px PNG for each row in
[the catalogue](../../assets/shapes/rio.txt). Keep rio.mtl with the OBJs. A named file
combines all its rows into one scene. Output columns are name, detail, triangles and
build time in microseconds. The last command shows the hospital neighbours alone.

## Recipes

```text
building wave 22 12 22 0 12
```

A building faces +Z at the origin. Supply style, width, depth, unsigned 32-bit seed,
grade and optionally storeys. Ground height is −grade × z, in metres. The seed draws
from independent numbered streams within a style. For a fixed map use permanent
lot seeds. Keep the game's population seed separate. Special structures such as
the gallery and petrol canopy have fixed storey counts.

```text
wall arc 0,0 8 10 160 4 0.26 arch 6
roof barrel 0,4 16 9 4 3
stair spiral 10,0 2 0 300 1.2 3.2 19
```

* Wall arguments are centre, radius, start angle, sweep, height, thickness, opening
  and count. Choose plain, arch, round, strip, empty (open arch) or door.
* Roof arguments are kind, centre, width, depth, eaves elevation and rise.
  Choose hip, tiled, gable, flat, saddle, barrel, groin, catenary or fold.
* Stair arguments are spiral or ramp, centre, radius, start angle, sweep, width,
  rise and tread count. For ramps the count sets a minimum sampling density.

Angles in files are degrees from +X towards +Z. Plan pairs are x,z. Comments begin
with a separate #. Model.read reports a one-based line and reason. Discard the
partially built model on error.

## Making parts

```blood
let m = be.shape.Model.new(0)
let path = be.shape.bend(be.shape.up(0.0),0.0,18.0,1.3,m.steps())
m.flight(path,1.5,1.2,0)
```

The API uses radians. Line, arc, cubic and bend return sampled paths. Offset uses
mitres with a bevel limit. For overlay give two sets of rings and Union, Difference,
Intersection or Xor. Fill alternates at each crossing. Extrude takes an outer ring
counterclockwise in x,z with clockwise holes. Omit repeated end vertices. Loft
connects matching rings without caps. Sweep uses a convex lateral/height profile,
revolve a radius/height profile. Use rounded for highlight edges.

Model.wall takes openings by distance from the path start. Keep intervals disjoint.
Model.flight takes a straight or curved path and a tread count, zero for a ramp.
Dogleg takes steps per flight. Curtain, shade, screen, rail and balcony follow the
same metre convention. Simple boxes keep their topology at every detail.

## Hospital neighbours in town

The graded survey has 65 houses and five cottages. Town.read separates their
records before Grounds.parse, leaving blank lines to preserve seed and error
positions. [Homes.site](../../game/homes/homes.blood) builds one tile per site.
The survey supplies the roof flats. Sample the grade at the survey anchor, just
as for those flats. The eastern face of the brick infill is the only exposed one.
Forty-two attached footprints marked `door=none` get no leaf.

`show.blood` calls show_homes before recording the first door index.
Shown.follow calls Neighbourhood.follow with the viewer position. Each tile has a
persistent shell with Pane glass and a separate collision list. At 118 m the
frames and dressing start to appear. At 42 m the sills and furniture do too.
Each layer opens its faces continuously over 28% of its range. Distance is to
the closest point on the tile. Collision ignores the viewer and both thresholds.
A lot and hour select lit circuits. The lamps are emissive surfaces without
bounced light. Town starts at 15:00 and scripts can change the hour.

The brick, colonial, Barra and shop ground floors have generated local places.
Flat.room transforms the player back into plan coordinates. A script can save
the same layout with simple perimeter walls for independent use by be.mind.
The remaining windows have shallow sets or blinds. No residents are spawned.
The external stair tower has no new doorway through the hospital wall.

[Hospital parts](../../assets/shapes/hospital.txt) reload with the default hospital.
Comment out individual rows to disable them. Removing the barrel canopy restores
the original slatted one. The plan, room names, doors and lift stops stay intact.

```sh
blood build --release town.main -o /tmp/town
/tmp/town --script assets/scripts/neighbours.txt
/tmp/town --script assets/scripts/home_plans.txt
/tmp/town --script assets/scripts/streets.txt
```

The last script writes 800 × 450 PPM views. It checks geometry, with approximate
glass, lighting and distance thresholds. It omits cars and drops triangles crossing
the near plane. Judge transitions, shadows and transparency on Metal.
The separate shape_demo --grounds preview uses a flat reference plane.

## Measurements

One release run on a Ryzen Threadripper 1950X under load, including recipe parsing,
excluding file reads, export and rasterisation. Each cell gives triangles / µs.
The first build includes cold allocations. These are samples, not timing targets.

| Style | Near 0 | Middle 1 | Far 2 |
|---|---:|---:|---:|
| hillside | 18540 / 1648 | 7060 / 273 | 2700 / 68 |
| colonial | 18764 / 439 | 11140 / 285 | 2392 / 64 |
| brick | 2876 / 96 | 2108 / 82 | 1132 / 35 |
| barra | 6128 / 161 | 3508 / 120 | 1636 / 41 |
| walkup | 10024 / 268 | 8148 / 222 | 4372 / 110 |
| wave | 47928 / 1271 | 25740 / 763 | 10596 / 266 |
| office | 6420 / 148 | 6120 / 173 | 1860 / 41 |
| shop | 2124 / 55 | 1896 / 62 | 1248 / 30 |
| kiosk | 2566 / 191 | 1078 / 119 | 306 / 10 |
| church | 22552 / 574 | 11352 / 765 | 3516 / 275 |
| school | 9708 / 602 | 6468 / 229 | 3324 / 102 |
| petrol | 764 / 61 | 508 / 51 | 300 / 8 |
| gallery | 7280 / 226 | 3120 / 121 | 1696 / 56 |
| portal | 6864 / 408 | 5076 / 269 | 1860 / 45 |
| spire | 18588 / 686 | 9324 / 310 | 2560 / 104 |

The earlier ungraded survey took 51.4 ms at detail 2 for 67 sites, 307,804 triangles and 26,902
bounds before adding the existing roof flats. The demo expands every triangle into three vertices.

## What still looks wrong

The first gallery ramp stopped in space. It now ends at a landing against the
glass band. The first Barra waves almost disappeared in elevation, so the slab
projects farther and its outer edge undulates more. The tower still lacks curved
returns. The church belfry and palms look sparse. Glass is opaque in the preview.
The sample hall is an open study. Only four town sites have full room plans.
Accessible routes are not guaranteed.

Offset can self-intersect. The floating-point slab overlay handles crossings but
has no exact predicates for near-coincident edges. Hip ridges use the rectangular
wavefront only. A shell has internal cell faces. Collision approximates tapered
and curved parts with boxes and short slopes. Sloping lots assume one plane.
Terrain outside the footprint, including garden walls, may need grading.

## Design notes and reading

* [CGA](https://www.peterwonka.net/Publications/pdfs/2006.SG.Mueller.ProceduralModelingOfBuildings.final.pdf)
  and [CGA++](https://michael-schwarz.com/research/publ/files/cgapp-sig15.pdf)
  informed the storey, bay and opening hierarchy. Compare
  [survey reconstruction, 2023](https://www.mdpi.com/2078-2489/14/7/394),
  [FaçAID, 2024](https://digitalcommons.njit.edu/fac_pubs/16/),
  [BuildingBlock, 2025](https://arxiv.org/abs/2505.04051) and
  [executable reconstruction, 2026](https://arxiv.org/abs/2611.03143).
  Here a measured perimeter constrains explicit rules. No inference runs in play.
* [Straight skeletons](https://doc.cgal.org/6.1.4/Straight_skeleton_2/index.html),
  [Clipper2 robustness](https://www.angusj.com/clipper2/Docs/Overview.htm)
  and [bevel profiles](https://docs.blender.org/manual/en/latest/modeling/meshes/editing/edge/bevel.html)
  were references only. All geometry and PNG code here is original.
* [Mullion dimensions](https://www.schueco.com/na/fabricators/products/facades/mullion-transom-facades/fws-50),
  [parapet sections](https://www.buildingscience.com/documents/insights/bsi-050-parapets-where-roofs-meet-walls),
  [column grids](https://steelconstruction.info/topics/design/concept-design/) and
  [stair and rail proportions, §§504–505](https://www.access-board.gov/files/ada/ADA-Standards.pdf)
  guided the 50 mm faces, projecting coping, pilotis and 940 mm handrails.
  No building-code compliance is implied.
* Photo studies included [Niterói's narrow stem](https://apuntesdearquitecturadigital.blogspot.com/2011/06/arquivideo-1-oscar-niemeyer-y-niteroi.html),
  [Reidy's portal frames](https://divisare.com/projects/291360-affonso-eduardo-reidy-filippo-poli-museu-de-arte-moderna-do-rio-de-janeiro),
  [the ministry's deep grid](https://conversadehistoriadoras.com/wp-content/uploads/2021/08/foto-2.jpeg),
  [Barra balcony bands](https://photos.wikimapia.org/p/00/02/82/38/83_full.jpg),
  [Museu do Amanhã ribs](https://p2.trrsf.com/image/fget/cf/1200/1200/middle/images.terra.com/2015/12/18/museudoamanhaagenciabrasil.jpg),
  [Kuala Lumpur](https://commons.wikimedia.org/wiki/File:2016_Kuala_Lumpur,_Petronas_Towers_%2810%29.jpg)
  and [Shenzhen](https://www.dmaa.at/work/shenzhen-bay-tower).
  Burle Marx's paving, hillside brickwork and Paraty's painted trim suggested
  alternating bands, exposed masonry and blue surrounds.
