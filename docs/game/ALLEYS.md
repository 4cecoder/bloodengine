# Walking outdoors

From the root, run the normal town build with `--script assets/scripts/walk.txt` on Metal. The hospital plan is the
starting point. The final eight pictures use Windsor Tower. The CPU walks are `lanes.txt`, `outfall.txt`,
`wayfinding.txt` and, with `--place assets/world/windsor.txt --grounds assets/world/windsor_graded.txt`, `shore.txt`.

The [service yard](pictures/alley-service.jpg), [shops](pictures/alley-shops.jpg), [beco](pictures/alley-beco.jpg), [beach lane](pictures/alley-beach.jpg)
and [garden](pictures/alley-garden.jpg) sheets show the kit at 1.6 m by day and dusk, from 1, 3 and 10 m. They use simple
envelopes, level ground and diagnostic lights. No Metal or finished town lighting has been checked here.

## Data

* The offline grammar fits three-level meshes in the remaining space on a wall after reserving door intervals and
  half the shared passage on each side. Seeds are fixed at bake time. Most props are scenery. The beco steps,
  long returns and tunnel have collision. The steps and portals on the small façades do not lead to interiors.
  Some survey windows may meet a fitting, and on steep ground rigid pieces can clip or lift.
* The town reads `assets/world/alleys.bin` and `mains.bin` when it loads the terrain. Positions are east and south in
  centimetres. The former stores a 15-colour palette, names, three triangle lists per model in millimetres, then
  36-byte fixtures grouped into 64 m cells at load. Instance lists share the plant draw path with wind weights zero.
  Their limits are 79 batches and 119999 triangles for scenery, 40 and 60000 for electricity. New prototypes upload
  two per frame. Tiny deposits disappear at 14 m. Still shots complete streaming before drawing.
* `Landscape.alleys.points` exposes activities, sounds and lamps. `Point.active` takes sun height and the grid.
  These are inputs for future behaviour, playback and lighting. `Grid.customers` maps parcel keys to service nodes.
  Follow `parent` towards zero or set `failed` and use `live`. Feeders and underground links are inferred.
  Cable drawings and perched birds are disabled for the Mac cut. To test, run
  `git apply tools/alleys/wires.patch`, set `OVERHEAD` in `apps/town/alleys.blood` to `true` and rebuild town.
  Only enable the two together. The Metal catenary, crossings, support alignment and tree clearances need inspection.
* Mains rows are 20 bytes each, with x, z, downstream index, invert in mm and customer key. Pressurised and
  gravity services share trenches with independent closures. `be.alley.runoff` returns excess per inlet.
  The model uses inferred connections to mapped water, with no treatment plant, pumps or live water coupling yet.
  The tunnel uses the town excavation and block system. Echo is a point, and the ladder is scenery.
* Signs are baked horizontal runs from the installed Noto Sans Bold (SIL Open Font License 1.1).
  No font file is shipped. Hospital arrows cover the three public destinations in `wayfinding.txt`.
  Street plates and shop lettering are invented. Road signing is incomplete.

## Rebuild

Use Python with NumPy, Shapely 2.2, osmium 4.4, Pillow with FreeType and the Noto Sans Bold system font.
The city geometry and street data are derived from © OpenStreetMap contributors, ODbL 1.0
([copyright and database licence](https://www.openstreetmap.org/copyright)). See [Land](LAND.md).
The geometry, placement and diagnostic raster code are original.

```sh
mkdir -p out
python tools/alleys/survey.py PATH_TO_RIO_PBF out/survey.json
python tools/alleys/bake.py out/survey.json
python -m unittest discover -s tools/alleys -p 'test_*.py'
cc -O2 -shared -fPIC tools/alleys/raster.c -o raster.so -lm
python tools/alleys/views.py
```

The walk audit projects nearby placements, furniture and openings along each straight leg, excluding transfers
between legs. It reports uncovered intervals in plan, not line-of-sight occlusion. The CPU timing command measures
selection only. Neither number certifies what the Mac will show.
