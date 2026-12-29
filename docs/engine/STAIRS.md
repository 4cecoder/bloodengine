# Stairs

Every flight the world builds is measured by `apps/town/stairs.blood` and held by `apps/town/stairs_tests.blood`. Run the table with
the script word `stairs`, or `blood test -k "every flight"` (it prints the table).

## Limits

Riser 0.15 to 0.19 m; tread 0.25 to 0.32 m; risers of a flight equal within 5 mm; the landing as deep as the flight is wide; 2.0 m
headroom; a handrail on at least one side; the bottom step and the top level with the floors they join within 1 cm; and a walker
climbs both flights and comes back down without a fall (the engine's own `Ground.walk_on`, on the blocks as built).

## How a stair is cut

- `plan_steps(rise)`: the number of equal risers nearest 0.17 m; used by the steps at doors (`entrance`), porches (`frontage`) and
  ways in (`access`). Rises between two whole numbers of risers (0.19 to 0.30 m and a few narrower gaps) cannot be cut inside 0.15 to
  0.19; there are 18 of the 285 rises from 0.15 to 3 m.
- `flights` / `flights_on`: two flights that turn on a landing, each at most 1.5 m wide, against the two long walls, with a rail on the
  side of the well. Risers come from the storey height, treads are 0.30 m or what the room's depth leaves, and the landing at each end
  takes what the treads leave (`landing_of`), never under 1.6 m. A floor's slab is 3 cm thick: the first step is a riser above its
  top, the last step is level with the top of the slab above.

## What remains

- Mall stair rooms of 6 x 4 m (`core1`, two storeys): too shallow for two flights of 12 to 15 risers on 0.25 m treads (they need about
  6.5 m); four flights fail tread and rail and two the walk. The map needs the rooms deeper.
- Trail steps (175 ways of `trails.csv`): no treads are cut; the ground is the slope it is, and there is no handrail.
- Footbridges: the rules allow stairs but the solver keeps every approach under a grade of 0.083, so none are built.

## How a flight is built

`flights` in `engine/place/storeys.blood`, after photographs of stairwells in high-rises and technical note NT 2-08 of Rio's fire brigade:

* One cast slab, 18 cm thick measured straight down, runs under both flights and into the landings, so the underside is smooth (`Form.Step`).
  A beam 34 cm deep under each landing's edge carries it. The landing's corners at the well are rounded (`Form.Cove`).
* Treads are 3 cm of stone with a rounded nosing 2.2 cm over the riser, and two dark strips against slipping.
* The well is 42 cm wide at most. In a wider room, shafts stand between the flights and the walls.
* A round rail 4.5 cm thick follows the well at 0.92 m over the nosings and bends round each landing at 1.09 m without a break; its uprights are
  less than 11 cm apart. A second one is on the wall, held from below, and runs 30 cm on past both ends.
* Where the stair ends, a rail closes the side that has no flight.
* From a stairwell every storey is drawn, since one looks up and down through them.
