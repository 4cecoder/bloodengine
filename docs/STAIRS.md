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
- Sea-front board steps: boards lie along the bank, 0.42 m apart; where the bank is steeper than 1 in 4 they are not steps and not a
  ramp. They want real steps cut into the bank.
- Trail steps (175 ways of `trails.csv`): no treads are cut; the ground is the slope it is, and there is no handrail.
- Footbridges: the rules allow stairs but the solver keeps every approach under a grade of 0.083, so none are built.
- Windsor Tower: its stairs are measured as the plan has them (and pass); the tower is being rebuilt on main.
