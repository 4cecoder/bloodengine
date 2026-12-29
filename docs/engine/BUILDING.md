# Doors, windows and lifts in a place file

See [Mission Hospital rooms](../game/HOSPITAL.md) for fittings and lamp data, and [rooftops](ROOFS.md) for the decks and plant rooms.

A plan names rooms, walls, doors and windows ([the format](../../engine/mind/place.blood)). `be.place` picks what each is by the
rooms beside it and by whether it fits. Add a word to the line to choose another.

**Doors**: `door NAME rooms=A,B hinge=X,Y width=W heading=H how=...`

| `how` | What it is | Picked for |
|---|---|---|
| `single` | One leaf that turns one way, into the room, or out of a bathroom or towards the way out | up to 1.2 m |
| `uneven` | A leaf for people and a narrow one that stays bolted until a bed comes | 1.2 to 1.55 m |
| `pair` | Two leaves that give both ways | wider |
| `egress` | Two that open opposite ways, each side pushing its right-hand one | between two corridors |
| `parting` | Two that run along the wall's face under a motor's header, by themselves | the street, operating rooms |
| `hung` | Two on a rail, past each other to one side | glass fronts of intensive care |
| `pocket` | One that goes into the wall | only when asked for |
| `lift` | Two into the wall, taken along by the car's own | lifts |

Leaves that run along a wall need it clear for half the door's width: no wall coming out there, no other door, nothing standing
against it. If neither side has that, the door gets leaves that turn. A `stall` has a door of its own that stands open.

**Windows**: `window X,Y width=W heading=H sill=S h=H how=... dress=...`

`how`: `fixed`, `sliding`, `casement`, `awning`, `hung`, `louvre`, `shutter`, `curtain_wall`. `dress`: `none`, `roller`,
`venetian`, `vertical`, `roman`, `curtains`, `drawn`, `sheers`. How far each is open or let down follows from where it is, so a
front isn't all alike, and it's the same every time.

**Lifts** are rooms of kind `lift` over each other. A lift stops where it has a door, and its panel has a button for each stop with
that storey's name. It picks people up on its way, like a real one: [lifts.blood](../../engine/place/lifts.blood).

**Glass** is the material pattern `Clear`: mirrors at a slant, a little waviness, the sky outside and the room inside. `Frosted` and
`Sheer` spread the light of the brighter side. All three are drawn last, over the rest, and let the sun through.

## Forms

A `Block` is a box unless `as` says otherwise: soft, drum, taper, rod, ball, dome, bowl, ring, shade or bent (`engine/place/forms.blood`). Walking and doors still take it for its box.
Furniture gives its edges a small rounding in `finished`.
