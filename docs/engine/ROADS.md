# Roads

`engine/roads` (`be.roads`) turns centre lines into roads you can walk and drive on, with no graphics card and the same result every run.

## Use

    let plan = be.roads.Plan.parse(grounds_text)      // road, footprint, crossing, drive, hump, bay, end, garage, house, cottage lines
    let ground = be.roads.Ground.sampled(x0, z0, x1, z1, step, { x, z => grade.height(x, z) })
    let built = be.roads.build(plan, ground, 1)         // lod 0 near, 1 default, 2 far

`built.tiles` are 64 m tiles of triangles with normals, uv in metres and wear per vertex (wear, damage, stain, wet), one list of triangles per material. `built.steps` are slabs to walk on (the pavement, so that the kerb is a 15 cm step up). `built.net` has the roads, junctions and every road end with its kind. `apps/town/roads.blood` is the one place that turns this into town's objects and walking blocks.

## What it does

- Fits each survey line with lines, clothoid spirals and arcs inside a tolerance and a smallest radius per class; a vertical profile with parabolic curves; 2% crown; superelevation on fast bends.
- One swept section per road: carriageway with worn tracks, gutter, kerb with a battered face and rounded nose (15 cm upstand), pavement falling to the kerb, verge, a buried foot so no daylight shows on a slope. Kerb, gutter and pavement share vertices. Three levels of detail whose chunks meet without a crack.
- Paint is cut into the surface (never coplanar), one continuous strip along the smoothed centre line, and stops clear of junctions, crossings and road ends.
- Junctions: roads that cross or touch are split into one node; each corner gets a kerb return of 4 to 9 m (by class) tangent to both kerb lines. A road that stops gets a turning head. A road that would end in a wall is cut back 3 m.
- Corners are Flowing (arcs, no turn over 6 degrees), Hard (survey corners kept exactly) or Rough: see `corner.blood`.

## Sources

Ideas and formulas from published work, no code copied: OpenDRIVE (reference lines of lines, spirals and arcs), Galin and others on procedural roads, kerb radii after NACTO, Brazilian DNIT and CONTRAN rules for grades, humps (lombadas) and paint.

## Sizes

Campus and Windsor together: about 225 roads and 134 junctions, 330 thousand triangles at lod 1 (2.7 million at lod 0). Solving takes about two seconds in a release build.

## What is not there

- Roundabouts, hammerheads, bus bays and lay-bys in the data: the code has no roundabout, the data has no such lines.
- A building outline from shapes (the hospital's front) is not given to the solver, only rooms, footprints, garages and houses: one road still ends at a wall.
- Junction corners are not welded to the arms' vertices (they coincide but are separate vertices), and some tight corners with pavement leave slivers.
- Wear is data only; town's renderer does not use it yet.
- Lane centre lines and speeds for `engine/traffic` are not written yet.
