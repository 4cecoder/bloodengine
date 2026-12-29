# Flying in Barra

Run from the root, without a window.

```sh
blood run --release fly_demo.main
blood run --release town.main -- --script apps/fly_demo/roof.txt
blood run --release town.main -- --script apps/fly_demo/strip.txt
```

E boards or leaves a stopped aircraft. On the hospital roof walk up beside
Socorro at (75,53.63,47). Give the governor four seconds. W/S and A/D move
the hover target, Space or Shift climbs, crouch descends, left/right turns.
Release the controls to hold. For the single, W/S changes power, S also brakes,
A/D rolls, climb and descend command elevator, arrows steer. Up toggles gear
where retractable and Down toggles flaps. The view follows behind. No HUD.

Scripts can replace the local fleet with `aircraft 0` through `aircraft 5` at
the current feet. Use `use`, then `air seconds ahead side vertical turn`.
Turn is an initial impulse. `aircheck occupied minY maxY` checks the seat
and optional altitude interval. The two supplied scripts use the placed aircraft.

## Map

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).
The projected coordinates and way IDs in [rio.blood](../../engine/fly/rio.blood)
are a derived database under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
Keep attribution and share adapted databases under that licence. Overpass,
28 December 2026, aeroway runway and helipad ways within the [land](LAND.md)
extent. Pad centres use bounding boxes. The 23 mapped pads use terrain height,
so rooftop elevations need surveying. The transplanted hospital adds pad 24.

[Jacarepaguá 03/21](https://www.openstreetmap.org/way/15092303) fits inside
the map. Its projected endpoints are 895 m apart, 30 m wide, [field elevation
about 3 m](https://aisweb.decea.mil.br/index.cfm?codigo=SBJR&i=aerodromos).
Town projects the strip into its local frame and uses its current grade there.
It has no city terrain outside the campus. Only the single belongs on this strip.
The two distant arrival streams toward Galeão and Santos Dumont are fictional.

## Simulation

Use `spawn`, `enter`, `keys` or raw Input, `step` at 60 Hz, then `leave`.
World positions are the uncompressed gear datum. +Z is forward, +Y up.
Supply the support height and `wind(seed,seconds,at)`. The latter samples
weather in UTC days, in world metres. Town rotates that wind back into the
campus frame. `solid` supplies walking blocks. For rollback copy Craft and
call `adopt`. Save the tick remainder, Pilot and seat binding too. There is
no wire codec. `panel` gives instrument readings. Sound bits 1/2/4/8/16 mean
motor, shaft wrap, warning, contact and brake. Sample `wash(point)` in m/s.

`dispatch(terrain,scene)` climbs above a 12 m terrain survey, crosses and
lands at ROOF. `circuit(RW03,RW21)` flies a repeating left circuit. Feed
`Pilot.guide` the obstacle floor and `separate` result from a stable, prior
tick fleet. It returns ordinary inputs. Hold fixes stay active. Separation
is an eight-second prediction and a 65 m climb for the later id. It cannot
resolve all simultaneous conflicts. The ambulance job covers the flight leg.
Town has manual flight. Neither system checks obstacle volumes in flight.

## Measurements and limits

Release on a Threadripper 1950X, 60,000 updates per kind, about 0.69–0.73 µs
per assisted rotorcraft, 0.28–0.31 µs per aeroplane, excluding weather, drawing
and terrain. Three mesh levels span 1,828–3,540, 788–1,044 and 312–552 triangles.
The six CPU sheets show front, rear, detail and flight. Glass is tinted opaque,
the cabin shell stays closed behind swinging doors and the opaque Metal pass
uses spaced streaks for the disc. The close crop cuts some blade tips.
Metal appearance and mesh upload cost still need a Mac.

| Aircraft | Measured at gross mass in still sea-level air | Check |
|---|---|---|
| Pingo, Socorro, Baleia | Out-of-ground-effect hover 148, 751, 2,490 kW | Below installed 182, 1,096, 3,120 kW. Main rotor figures of merit 0.63, 0.72, 0.74 |
| Andorinha | Full-flap stall 24.66 m/s, ground run 277 m, best climb 3.27 m/s, maximum level 61.2 m/s | [Skyhawk](https://cessna.txtav.com/en/piston/cessna-skyhawk) 24.69, 293, 3.72, 63.8 respectively. Margins 5%, 15%, 15%, 10% |
| Andorinha | Best glide 9.53 | [General aviation rule](https://aopa.org/training-and-safety/online-learning/safety-spotlights/emergency-procedures/off-airport-landings) 1.5 NM per 1,000 ft gives 9.11, within 10% |
| Tucano Azul | Stall 52.4 m/s, run 1,538 m, best climb 8.84 m/s, glide 17.0 | At 95% mass and FL240, 139.6 m/s against [270 kt](https://www.atr-aircraft.com/wp-content/uploads/2022/06/ATR_Fiche72-600-3.pdf#page=2), within 12% |
| Aurora | Stall 67.1 m/s, run 1,994 m, best climb 29.9 m/s, glide 16.3 | At 95% mass and FL350, maximum level 254 m/s, within 12% of a chosen Mach 0.78 cruise target. [Speed envelope](https://safetyfirst.airbus.com/app/themes/mh_newsdesk/pdf/safety_first_21.pdf#page=7) |

Hover uses six strips at four azimuths, a lagged Glauert wake and a momentum
tail rotor. [NASA Fig. 4.11](https://ntrs.nasa.gov/api/citations/19830010377/downloads/19830010377.pdf#page=135)
shows 0.55–0.75 for the heavy class. The other two efficiencies are extrapolations.
Dimensions and weights follow the [light](https://www.robinsonheli.com/helicopters/r44-raven-ii-clipper-ii),
[medium](https://www.airbus.com/en/products-services/helicopters/civil-helicopters/h145/h145-technical-information)
and [heavy](https://mediaassets.airbus.com/pm_38_379_379546-kkc8jtj990.pdf?fileName=brochure-h225.pdf)
classes. Blade stall, vortex loss and fuel rates are approximations.
The run ends at 0.1 m lift-off with rotation at 1.08 times flap stall speed,
flaps up. Climb and glide come from the trimmed polar and excess power.
The larger aircraft lack independent validation of those figures. The gear
uses one sprung datum. No engine-out asymmetry, structural damage or certification model.

## Contact and replication

Town sweeps the current aircraft against building blocks and parked aircraft after each
flight tick. Boxes cover the cabin, tail or wings and a conservative square around a
spinning rotor. The sweep holds the final attitude fixed. An impact removes incoming
normal speed and damps rotation. It leaves a small skin before contact. Existing overlaps
can escape. Ground and landing gear still use the flight model. No deformation, blade-level
contact, moving vehicle impacts or angular sweep. Box projection and entry skin come from
[Bloodshot](https://github.com/anomalyco/bloodshot) (MIT, rigid collision and CCD).

`Craft.snapshot(id)` returns a versioned 185-byte little-endian datagram for an id assigned
by the host. `read_snapshot` constructs a replica and `Craft.receive` accepts newer ticks
of the same kind and id. Records carry all controls, flags, targeting and aero state.
Tests send all six kinds over `be.net.Loopback` and compare the next twelve ticks.
The transport is caller-supplied. Town has no remote aircraft session or authority service.
