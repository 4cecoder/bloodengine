# Condominium plots

Towers of more than three storeys stand in a fenced plot, as in Barra da Tijuca: a wall or railing on the street, a wall between neighbours,
a pedestrian gate on the line of the lobby door, a vehicle gate with a drive to the garage, a guardhouse, marked bays, planting, bins by a
service door, and on big plots a small pool or a playground. The offline generator makes the plots; the engine draws them near, and makes
them solid.

## Making them

`python tools/world/condos.py [--near X,Z,R] [--keys 1,2] [--out FILE]` writes `assets/world/condos.bin`. `--near` takes the world's own
metres (the hotel is at 12,-141); the shipped file holds every tower within 250 m of it. Tests: `python tools/world/condos_test.py`.

A plot is the block's land (minus road, pavement and their margins, water and sand, the sea-front strip, reserved sites such as the hotel and
the hospital, and the alley fixtures), reached 30 m from the tower, and cut from each neighbour by one straight line parallel to the wall that
faces it, midway across the gap (the same line for both neighbours, so plots never overlap). Where a road lies between two buildings the road is
the boundary. The fence stands 0.8 m back from the pavement's edge; the set-back is made again after the outline is simplified. A tower with no
street edge of 2.4 m or more gets no plot (eight of the 66 round the hotel: they stand inside a campus's ring road or behind other towers).

## The file

Header `CND1`, u16 version (1), u16 0, u32 plots. Each plot: u32 key, i32 ox, i32 oz (cm, world), u8 style (0 steel railing, 1 aluminium,
2 glass, 3 hedge behind railing, 4 plain wall), u8 flags (1 pilotis, 2 pool, 4 playground), u8 front (the lobby's wall, an index into the
tower's ring), u8 garage (the garage's wall), u16 lobby (cm along the front wall), u16 mouth (cm along the garage wall; 65535 none), then u16
counts of ring points, gates, items and ground rects; ring points (i16 pairs, cm from ox, oz), one u8 edge kind each (0 street, 1 neighbour,
2 garden), gates (kind 0 pedestrian, 1 vehicle, 2 service; x, z, angle, width), items (guardhouse, bin, palm, shrub, car, pool, playground,
bench, lamp, shelter) and rects (path, drive, bay, line, bed, deck, water, sand). Angles are in 1e-4 rad.

## What the engine does

`game/condos` reads it (`rio.condos.plan`, called from `apps/town/outside.blood`), hands each tower its plot (`Parcel.condo`), and draws the fence, gates and furnishings
with the trims (near only). The fence is built within a budget of 8,000 vertices a plot: railings (18 mm bars, 11 cm apart) near the gates
only, everything else a plastered wall over a tiled dado, with long panels between piers. Walls, shut gates, the guardhouse and the shelter
are solid (`Landscape.condo_blocks`, in `Stems.nearby`); a pedestrian gate stands open. Paths, drives, bays, beds, decks, water and sand are
`PlotSet` pieces; palms and shrubs come from `Landscape.plants`, and forest trees keep off fences and pieces (`condo_holds`); cars stand in
the bays (`condo_cars`). A tower in a plot has no yard paving (`Parcel.court`), and no ordinary window on its ground storey: the lobby with its
canopy and glass door is on the wall that faces the gate, the garage mouth, the service door and the louvres are on the garage wall, and the other
walls are blank render on a stone foot. A footprint with an inner corner (which `Parcel.inset` cannot take) gets the same storey as a skin.
With the pilotis flag, and a convex footprint with walls of 11 m or more, the ground storey stands 3.2 m back behind square columns.

## Not done

The whole map is not generated (parks from the OSM file, which `--parks` takes but nothing yet loads). Plots beside the sea front and
the hospital are untested. Alleys are kept off as points, not as lanes. Pilotis are rare, because few footprints take them. The hedge is a flat
green. The old invented-tower front walls remain for towers that have no plot.
