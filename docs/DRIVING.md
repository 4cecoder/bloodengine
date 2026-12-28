# Driving in Barra

Run from the root. Each script line names a fixed experiment and writes a north-up PNG.
Unknown commands stop the run. The five plots need no GPU.

```sh
blood run --release drive_demo.main -- --script apps/drive_demo/runs.txt /tmp/drive
python3 tools/world/traffic.py "$HOME/blood-map/rio_roads.json" /tmp/traffic.bin
cmp /tmp/traffic.bin assets/world/traffic.bin
```

## Checks on Linux x86-64

| Experiment | Measured | Reference |
|---|---|---|
| Hatch, standing start and full throttle for 180 s | 100 km/h in 10.05 s, 187.26 km/h | [Polo 95 manual](https://www.volkswagen.ie/idhub/content/dam/onehub_pkw/importers/ie/models/product-guides/my22/Polo_MY22.pdf#page=14) 10.8 s, 187 km/h |
| Hatch, ABS from 100 km/h without reaction time | 38.25 m dry, 49.57 m wet | Auto Bild summer tests, [35 m dry on one sports tyre](https://www.tyrereviews.com/Tyre-Tests/2026-Autobild-Sports-Cars-Summer-Tyre-Test.htm), [39.3–47.9 m wet](https://www.tyrereviews.com/Tyre-Tests/2026-Autobild-Summer-Tyre-Test.htm/) |
| Saloon circle, peak after 2 s | 0.786 g | [Corolla XSE skidpad](https://www.caranddriver.com/reviews/a15097851/2017-toyota-corolla-automatic-test-review/) 0.82 g |
| Track / twice CG height | Hatch 1.41, bus 0.84. At 22 m/s and 0.32 steering input only the bus tips | [NHTSA car range](https://www.nhtsa.gov/sites/nhtsa.gov/files/fmvss/RolloverResistance.pdf#page=69) about 1.3–1.5. This checks geometry only |
| Speedboat, first 50% dynamic support | 9.68 m/s | [Eelex 8000](https://boattest.com/boats/x-shore/eelex-8000-2023) economical planing cruise 22.5 mph (10.06 m/s). Different thresholds |

The hatch launches too quickly and stops long. Tyres, loads and instruments differ across tests.
The skid tracks nearly coincide (teal first 15 s, orange second). Stop dots mark 0.25 s, teal dry and orange wet,
5 m per grid square. The pickup follows the six bends to the hospital, climbing 12.76 to 79.67 m.
Orange marks travel below 10 m/s. The boat crosses 2.19 km in the strongest quarter-hour wind sample
of day zero, seed 19. Its 0.016 rad peak roll is mild. The track ends in the shallows.

At 08:00, 4,000 departures, 600 s later 62 had parked and 368 were on Avenida das Américas.
220 of those were below 1 m/s (orange), mean including stops 16.12 km/h. The white road hides some
overlapping dots. All leave together for just nine job centres, exaggerating queues.

Release user CPU on a Threadripper 1950X, one process per loop, approximate cost per vehicle per update.
A million flat road steps took 0.53 s (0.53 µs), 100,000 boat steps with waves took 0.42 s (4.2 µs),
and 3,000 decisions for 4,000 points including map load took 2.23 s (0.19 µs per point).
Ground probes, weather history, saves and drawing are outside these loops.

## Models and limits

A separate planar body keeps suspension, tyres and occupants in the same snapshot while
[physics snapshots](PHYSICS.md) are pending. Fiala's 1954 brush curve acts on combined slip
with 0.28 m relaxation. Wheel slip uses quasi-static torque balance. Pitch and roll springs,
damping and a roll bar transfer load. The differential splits torque equally across an axle.
Steering recentres with lateral force. ABS modulates pressure and limits slip. A puncture adds
drag on its own corner. Rollover latches on wheel unloading. No airborne suspension, chassis
deformation, moving vehicle impulse solver or rider falls. Bikes balance automatically.
Ground sweeps walking probes around the perimeter. A hit stops the car. Terrain samples the centre.

Eight hull samples supply buoyancy, quadratic lift and moments. The prop is power limited,
the rudder needs flow and Gerstner waves use deep-water dispersion. No wakes, flooding or beaching solver.
The host must check depth. Fuel consumption, planing coefficients, gear sets, CG and drag are estimates.

Fleet anchors include the Polo and Corolla above, [Hilux](https://www.toyotasandyford.ie/content/dam/toyota/nmsc/ireland/guides/Hilux-MHEV-PDF-Guide.pdf#page=10),
[Citaro](https://www.mercedes-benz-bus.com/int/en/models/citaro/facts-citaro.html),
[Sprinter](https://www.mercedes-benz.com.au/passengercars/buy/new-car/product.html/MBF9C0K1RX),
[CG 160](https://saladeimprensa.honda.com.br/releases/honda-cg-160-2025-nova-geracao-da-motocicleta-preferida-dos-brasileiros-traz-importantes),
[FX 2](https://www.trekbikes.com/gb/en_GB/bikes/hybrid-bikes/fitness-bikes/fx/fx-2/a/533497/),
[36 cm board](https://www.skatepro.uk/209-33425.htm), [90 hp angler](https://yamahaoutboards.com/getmedia/26cbbb97-d88b-45e0-b54f-77b0efdfa91c/pb_g3b_angler%20v164f_vf90la_08-27-23_wly_1#page=1),
[Spark](https://www.sea-doo.com/content/dam/global/en/sea-doo/my23/documents/brochures/SEA-MY23-SpecBook-PWC-ANZ.pdf#page=8)
and [lagoon passenger craft](https://keep.eu/api/project-attachment/5175/get_file/#page=160).
The taxi shares the saloon. The ambulance is a loaded van. These are representative classes.

## Traffic

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).
The derived database `assets/world/traffic.bin` is distributed under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
Keep attribution and share adapted databases under that licence. RIO1 stores quarter-metre points,
directed links, shared Dijkstra path tails and 64,053 residential-to-avenue choices in little endian.
Coordinates stand in for absent node IDs. A grade separation can be mistaken for a junction.

[Treiber et al. IDM](https://traffic-simulation.de/info/info_IDM.html) and
[Kesting et al. simplified MOBIL](https://traffic-simulation.de/info/info_MOBIL) use patience and caution in [0,1].
[Brazilian traffic code](https://planalto.gov.br/ccivil_03/leis/l9503compilado.htm) conventions include keeping right,
passing on the left, yielding to sirens and holding for crossings. Signals, walkers and bus stops are inferred.
No turn restrictions, real timetables or return commute. Breakdown is an explicit flag. Parking moves to a curb
at the destination without searching for a free bay. Hail requires a stopped taxi and a route sharing its current
edge. Pay once parked in integer centavos. Fares are fictional.

## Wiring town

1. Add dependencies on be.drive, be.traffic, be.land and be.weather. Load land.bin and traffic.bin once.
   Own a Fleet from `commuters(network,hour,peak)` and `index(network,fleet.trips.len())`.
   Use stable trip IDs and set driver traits from mind. Save `fleet.save()` and call `restore(network,text)`.
   Save boats, seat-to-person bindings and the 60 Hz tick separately.
2. Call `fleet.focus` with a shared simulation centre and radius. Demotion has 30 m hysteresis.
   Call `promote` before boarding. Find the Local by id each time. Check reach, set cabin.open,
   call `seat(kind,speed,index,true)` (driver zero), close the door and set the belt bit.
   Suppress walking while seated. Clear the belt, open, check a free exit with Ground and use false to leave.
3. Each 1/60 s use `car.keys(A-D,W-S)` with pressed keys worth one. Set handbrake for space.
   Manual uses gear −1, 0, 1–5 and clutch 0 disengaged. Call `on_land` with terrain and grip from
   `conditions` (cache weather per cell), or `in_place` with local Ground and moving blocks.
   Transform position and heading into the campus frame first and back afterwards using [LAND](LAND.md).
   Boat.step takes a height closure using waves, tick seconds and weather east/south wind.
4. Every 12 ticks call `fleet.sync(network,mut ix,wet,driverID)` after driving, or
   `fleet.step(network,mut ix,wet,0,[])` while walking. Nearby AI uses flat road dynamics.
   Manual driving off route needs rematching before AI resumes. Focus changes reset wheel transients.
5. Draw the same Local.car for every driver. Forward is (sin yaw,0,cos yaw), town camera yaw is yaw + π,
   place.Car.turn is π/2 − yaw. Render wheel angle and travel, lamps, blink and horn from state.
   Replace corresponding static car blocks in the walking collision list. Town has no wiring yet.

## Town saloon

`be.body.saloon` samples original cubic profiles in metres. No external mesh or code was used.
The waist joins the side panels to the glass and lids. Each grid shares normals inside its boundary.
A separate return behind the arch hides the road. The door hinges stay at x = 0.70 and −0.28 m.

`be.place.Vehicle.mesh` takes doors, bonnet and boot in radians. Town operates the doors.
The lids can be posed by the caller. Dents deform the shell before it swings about its hinges.
The triangle order stays fixed across poses so town can update just the vertices.

The saloon still has the original wheels and cabin, one detail level and simple under-bonnet shapes.
The static `cars` batch still uses the old model.
