# Windsor Tower

The second showpiece building: a tall hotel by the beach in Barra da Tijuca, Rio de Janeiro, where it really stands. It is not the
hospital (see the table in [AGENTS.md](../AGENTS.md)); nothing is shared between them. In the game its name is invented, "Torre Alvorada
Hotel". The plan is made by `tools/world/windsor.py` into `assets/world/windsor.txt`. Details are guessed unless this page says where
they're from; that is most of the plan.

## What is public

| Fact | Source |
|---|---|
| 378 apartments in four categories (standard, superior, superior plus, superior executive), on 16 floors | Time Out Rio's page for the hotel; a trade report found by search (mercadoeeventos.com.br; the site refused an automated fetch, so only its search summary was used) |
| Standard has a city view, superior a city or mountain view, superior plus a mountain view, superior executive a sea view; each takes up to three guests, with a double bed or two singles | The hotel's booking page (Omnibees) |
| Address: Rua Martinho de Mesquita 150, Barra da Tijuca | The same booking page; hotel listings |
| Opened as a soft opening for companies at the end of 2021, to the public in 2022 | Panrotas (28 Oct 2021), Guia GPHR |
| Part of the Windsor Convention & Hotels Center: with the Windsor Barra and Windsor Oceanico hotels, about 1,169 rooms, 23,000 m2 and 90 event rooms, the largest holding 2,500 | Panrotas, HotéisRIO (Sindhoteis) |
| An outdoor pool on the roof or an open terrace, with a pool bar, a sauna and a gym; room service all day | Time Out Rio, Omnibees, Zarpo |
| One Italian restaurant; breakfast 6:30 to 10:30 | Omnibees, Time Out Rio |
| Paid parking, with valet | Omnibees |
| A lift from the lobby to the event rooms | A search summary of a trade article; not checked |
| The street, the neighbour and the shore: see below | OpenStreetMap (Overpass), ODbL |

Conflicts: some listings say the beach is 200 yards away, one 600 m; the shore in OpenStreetMap is about 150 m from the origin. One
listing speaks of an "18th-floor" pool; every other source says 16 floors, so the pool is on the roof of the 16th. Star ratings
disagree (three, four).

## Seen in photographs

The plan was checked against over 120 public photographs (about 40 distinct views): the hotel group's own Tower page, the Tower's booking-site
property (Omnibees, hotel 13410), Zarpo's Tower page and four travel-listing pages that repeat the same set. Pictures were only
looked at, in a scratch folder; nothing was copied and none is kept in the repository. Why they are the Tower and not its neighbours
(Windsor Barra, Oceanico, Marapendi): the entrance panel reads "WINDSOR TOWER HOTEL" in four of them; the others sit on the Tower's
own page or property, and the lobby, rooms, restaurant, gym and pool share finishes (walnut veneer, cane chairs, the same views of the
Gavea rock) with the lettered ones. Two pool pictures with a blue pool, striped loungers and a beach view came from a listing that mixes
properties and were left out as probably another hotel. Two aerial renderings of the convention centre were used for the neighbours only.

| What | Seen |
|---|---|
| Facade | A dark blue glass curtain wall, white posts running up it in a few lines, a pale horizontal band where the tower leaves the podium, no balconies at all. The podium is pale grey granite with a row of seven flags and the name in relief over a glazed entrance, walnut slats beside it, a ramp and a rail, pinkish paving in front |
| Terrace | A paved corner terrace with sliding glass doors, a glass rail and a view of the beach; not guest balconies |
| Lobby | Cream and black granite floor in large squares, a long reception desk faced with veined white granite and a black band, a polished granite top, walnut wall and ceiling bulkhead with downlights behind it, square walnut columns on granite feet with a black band, wall lights, slim potted palms, white ceiling tiles |
| Lounge | Grey fabric sofas and armchairs, a walnut and black glass coffee table, French-style chairs with cane and grey seats, table lamps, framed pale pictures, a walnut band on the wall |
| Restaurant | A long room with columns clad in salmon brick slip, wall lights, dark wood floor, black tables with white mats, bentwood chairs with cane backs and grey seats, full-height white curtains along the glass wall |
| Rooms | Light brown wood floor, cream walls, a walnut veneer headboard band and TV panel, white linen with a beige skirt, a long walnut desk with a minibar under it and a cane chair, a wide window with sheer curtains and no balcony, recessed round downlights, an entry passage with a wardrobe and the bath door, a full-length mirror. Bed heads on a side wall, feet towards the desk; twin rooms have two or three beds in a row |
| Bath | Pale tile walls, a dark granite vanity top with a wooden frame and a big mirror, a glass shower screen, granite floor |
| Pool | Along a glass balustrade at the edge of the roof, a narrow pool with a dark coping and a steel ladder, a beige granite deck with drain slots, slatted wood and steel loungers with blue towels, black parasols, palms in black pots; the Gavea rock and the low city beyond |
| Gym | Wood floor, glass wall with the same view, mirrors on the other wall, treadmills, a bench, a bike, a cable machine, recessed downlights |
| Street | A small park beside it with trees, pink concrete tables and a patterned pavement |

Not found: the tower by night, the other sides of the building, the drive from the street, corridors, lifts, meeting rooms, the sauna,
and any street-level imagery that can be used (Mapillary and the like were not reachable without a login). Booking.com, Expedia,
Tripadvisor and two others refused or challenged automated reading and were left alone.

## From OpenStreetMap

- The map's origin, 23.0116 S 43.3219 W, is where OpenStreetMap puts the node "Windsor Barra" (the five-star hotel next door, address
  2630 Avenida Lucio Costa). Windsor Tower itself is not mapped as a building there, so its footprint is a guess.
- The big building 35 to 73 m east of the origin (way 732563379), about 105 m long and turned 13 degrees clockwise from north, is
  the next-door hotel. Rua Martinho de Mesquita (way 268900921) runs the same way, 25 to 40 m west. Avenida Lucio Costa is 45 m
  south of the origin and the shore 150 m. So the plot is a strip between that street and that building, and the sea is to the south.
- The plan is turned 12.7 degrees to stand square to both.

## The sea front

`apps/town/front.blood` lays Barra's front along the map's own cycle path (way 29915543, 7.9 km, `tools/world/front.py` into
`assets/world/front.csv`), bends and all. From the water inland: sand, dunes with creepers and duckboards, a low wall, the walk, the cycle
path, Avenida Lucio Costa 8 m further in, and only then buildings; the ground climbs from the water to the road. The walk's pictures in black,
white and red stone are original, a whole one every 40 m (`calcada` in `engine/render/surface.blood`). Widths, furniture and spacing are
guesses. The floodlight columns stand where the map has masts.

## Coordinates

The file's (x, y) are its own metres. x runs along the front from the west wall; y runs towards the sea. The map's are

    east  = 2.75 + x cos T - y sin T
    north = 48.58 - x sin T - y cos T        T = 12.7 degrees

The world's x is east and its z is minus north (right-handed, +Y up), so the world's (x, z) is (east, -north). The origin (0, 0) is
then in the lobby bar (file point 8, 48). The tower's corners, in map metres: north-west (2.8, 48.6), north-east (18.9, 44.9),
south-west (-11.5, -14.6); the podium's far corner (27.5, -23.4).

## What was built

18 storeys, 1,020 rooms (with baths), about 24,000 m2, 3,400 things.

| Storey | Floor, height | Contents |
|---|---|---|
| B1 | -3.6, 3.6 m | Parking for a sample of cars, laundry, linen, staff changing and canteen, stores, kitchen cold store, plant, generator, electrical and IT rooms |
| 1 | 0, 5.4 | Lobby with reception and columns, lobby bar, restaurant, breakfast room with buffet, cafe, kitchen with pastry and dry store, events foyer, shop, toilets, offices, security, luggage |
| 2 | 5.4, 4.6 | Ballroom (590 m2) with stage, pre-function foyer, meeting rooms, business centre, executive lounge, cloakrooms |
| 3 | 10, 3 | 27 rooms, and the podium's roof as a garden with a lounge |
| 4 to 16 | 13 to 49, 3 | 27 units each: 26 rooms and a two-room suite at the sea end |
| roof | 52, 3.2 | Pool, jacuzzi, loungers, pool bar, gym, sauna, steam room, changing, a lounge, sun decks; top at 55.2 m |

378 units: 14 storeys of 27. Four lifts for guests, a service lift and two stairs in the slab, and stairs from the foyer to the garage
and the roof garden. The slab is 16.6 x 64.8 m, a corridor between two rows of 3.6 m rooms, each 7.2 m deep with its bath at the
corridor. The podium is 40 x 64.8 m.

What changed from the photographs: the guest rooms lost their balconies; the walls above the podium are `look=glass` (dark curtain
glass) with white posts every three rooms, and the podium is `look=granite`; guest windows are small, wide windows over a sill; rooms
and the gym have wood floors, the lobby and lifts granite; the rooms are furnished in walnut veneer with cane chairs, a long desk and
a minibar, white beds with a beige skirt and a walnut headboard band; the reception is granite with a walnut wall, bulkhead and
columns; restaurant tables are black with cane chairs; loungers are slatted with a blue towel and parasols black. The materials are
Granite, Walnut, Curtain, Cane and Felt (`assets/materials.txt`), and `storeys.blood` takes `look=glass|granite`.

Rooms' furniture was found standing outside its walls in the first version (a sign slip in `guest_room`). Everything is now placed
after the doors are known (`settle` in `windsor.py`), nothing stands in a doorway, and the test "nothing stands in the way of a door"
covers the hotel.

## The ground

`tools/world/windsor_grounds.py` makes `assets/world/windsor_grounds.txt` from OpenStreetMap (ODbL, credited in its header). Use it
with `--place assets/world/windsor.txt --grounds assets/world/windsor_grounds.txt`. From the map: Rua Martinho de Mesquita, Avenida
Lucio Costa (both carriageways), the side streets and service roads, the cycle path along the shore (the promenade's line), the shore
line, car parks, ball courts, and the next-door block (way 732563379). Ours: the pavements' widths, the Portuguese pavement beside
the cycle path (a black and white pattern, as along that beach; the width and the pattern are a guess), sand between it and the shore,
the front drive and its paving, the palms (along the avenue, the promenade and the hotel's front), four cars on the street, the
next-door block's height (46 m, fourteen storeys) and four more blocks west and north that the map doesn't have (heights and looks
guessed; the photographs show blocks of that kind beyond the park). The sea is not drawn: past the shore is grass.

## Guessed

Everything about the plan, which is ours: the footprint and its position; the length of the slab (it follows from 27 rooms a
floor); that the podium has two storeys and the garage one; the storey heights (the lobby is much lower in the photographs); room
sizes (about 26 m2 with bath), the position of the bath, bed and desk in each, which side is which; the places of the restaurant,
kitchen, bar, ballroom, meeting rooms, gym and pool; the sizes of the lift lobby and corridor; the suites; the shop, the cafe and the
cloakrooms; and that the tower has its own events floor. How the photographed bits sit in the plan is a guess: for instance the pool
is along the roof's edge, as photographed, but which edge is ours.

## Looks wrong or missing

- The lobby floor is one granite, not the black and cream squares: a room has one floor material. Columns are walnut everywhere; the
  restaurant's brick-slip columns are not made (a new kind needs a line in the minds' catalogue, which this work didn't touch).
- The entrance has no canopy, lettering, flags, slats, ramp or rail; the podium's top has no white band; the posts of the glass wall
  stop at each slab (a thin dark line shows each storey).
- Glass is a dark box: the pool's balustrade and the roof rail are plain 1.1 m walls; the gym's glass wall is windows with frames.
- Rooms have the ceiling tiles of the engine, not plain white; no curtains, mirrors, pictures or sconces; beds have no skirt of their
  own colour; bathrooms are plain (a vanity top, a mirror box would be the next step).
- The garage has no columns now (the lobby's column kind would be wrong in it) and no ramp: levels can't slope.
- Door leaves are solid. Hotel's pool water is a single box.
- No spa, no second restaurant: none was found. The convention centre and the other two hotels are not made.
- The sea past the shore is grass; the ground has no trees apart from palms.
- Minds sleep in things of kind `bed`; the hotel's are `double_bed` and `twin_beds`.
