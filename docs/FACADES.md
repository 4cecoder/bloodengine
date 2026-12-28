# City walls

Walls of the Rio buildings are drawn by `facade` in `engine/render/facade.blood`; the city's meshes only say what kind of wall each face is.

- A wall face carries its bay grid in the length of its normal (`wall_code`, apps/town/walls.blood): family and variant, a tint, the floor phase and where the grid starts. The shader reads it back, so bays fit the wall and line up with the floors, near and far alike. Near, a wall is plain at both ends and whole bays between (3 quads); far off it is one quad and a bay may be cut at a corner.
- Paint, tile and concrete come from the photographs in assets/scans (`be.render.Walls`), sampled in world metres, two copies blended so the repeat is not seen. Windows are set back (parallax), with a frame, a sill, a room behind the glass (interior mapping) with curtains or blinds, and lights at night. Towers are one of eight types: plaster, ceramic tile or concrete, with punched windows, loggias or ribbons.
- The ground storey of a house, shop and tower front is geometry (apps/town/entrance.blood): wall pieces round real openings, reveals, frames, sills, grilles, doors with panels, hardware, number and bell, steps; a tower has a glazed lobby with canopy, and its service side a garage mouth, a door and louvres. Fittings use palette numbers from 6 (`trim_look`).

- Towers are pale (white, cream, grey, sand, a few deeper tones) and washed rather than grimy; their glass shows the sky by day. A tower's kind is a whole-number function of its variant and tint (`tower_kind`, `tk` in the shader), so towers of punched windows get balconies as geometry (`balconies` in entrance.blood): slab, glass rail, handrail, in every other bay column. They are in the near mesh only; far off the shader's windows stand alone.
- The soft shade reads places relative to the camera (`place_at`): in world coordinates, 2000 m out, positions are good to a quarter of a millimetre, which gave walls close up a stair-stepped normal and a quilt of shade.

Not done: porter's desk and the room seen through the lobby glass; fences, low walls and gates; balconies on loggia and ribbon towers (drawn in the shader); near towers were not checked from eye height, as none of the model street's is within the detail range; sheds still have blank ground walls.
