# Windsor Tower

The second showpiece building: a tall hotel by the beach in Barra da Tijuca, Rio de Janeiro, where it really stands. It is not the
hospital (see the table in [AGENTS.md](../../AGENTS.md)); nothing is shared between them. In the game its name is invented, "Torre Alvorada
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

## From someone who has been there

These win over every guess and every listing:

- It stands in the **second row**, behind the hotel on the avenue and among other tall buildings. From the beach you walk round the building
  in front, to the **side entrance**.
- Its levels are numbered **-3 to 18, with a 0**. -3, -2 and -1 are for maintenance.
- **18 is the top**: the rooftop, with a bar, a gym and a pool. Part of it is indoors; the rest is a deck all the way round, with the pool on
  one side and views on the other three. The lift's button for it says 18.
- **Two lift systems** stand in the centre columns. Only the one at the back goes down to -1, -2 and -3.

A listing's "18th-floor pool" was right, and the "16 floors" of the others are the floors with rooms.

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

## Where it stands

- The map's origin, 23.0116 S 43.3219 W, is OpenStreetMap's node "Windsor Barra", the five-star hotel on the avenue (2630 Avenida Lucio
  Costa). That is the building in front.
- Windsor Tower's own address is Rua Martinho de Mesquita 150. OpenStreetMap has no building there, but the open outlines of Overture Maps
  do: one of 38.5 x 35.6 m, turned 11.1 degrees, 118 m north of the origin, with the street along its west side. We take that to be it.
  This is an inference.
- The buildings round it, Windsor Barra included, are Overture's outlines too (`tools/world/neighbours.json`, ODbL): `city.py` puts them in
  `city.bin`. Their heights are guesses.
- The height survey had mounds of up to 13 m where the towers stand, because it saw roofs. `tools/world/level.py` takes them out of the
  ground: the bar of sand between the lagoon and the beach is flat, about four metres up.

## The sea front

`game/beachfront/front.blood` lays Barra's front along the map's own cycle path (way 29915543, 7.9 km, `tools/world/front.py` into
`assets/world/front.csv`), bends and all. From the water inland: sand, dunes with creepers and duckboards, a low wall, the walk, the cycle
path, Avenida Lucio Costa 8 m further in, and only then buildings; the ground climbs from the water to the road. The walk's pictures in black,
white and red stone are original, a whole one every 40 m (`calcada` in `engine/render/surface.blood`). Widths, furniture and spacing are
guesses. The floodlight columns stand where the map has masts.

## Coordinates

The file's (x, y) are its own metres. x runs from the street at the side; y runs towards the sea. The map's are

    east  = 12.16 + x cos T - y sin T
    north = 140.75 - x sin T - y cos T        T = 11.1 degrees

The world's x is east and its z is minus north (right-handed, +Y up), so the world's (x, z) is (east, -north).

## What was built

22 levels, 1,199 rooms (with baths), about 29,000 m2, 3,600 things. The building is 38.6 x 35.6 m on every level.

| Level | Floor, height | Contents |
|---|---|---|
| -3 | -10.2, 3.4 m | Water tanks, pumps and heating, chillers, generator, fuel, transformers, fire pumps |
| -2 | -6.8, 3.4 | Cold store, dry goods, wine, carpentry, electrical and plumbing shops, furniture and event stores |
| -1 | -3.4, 3.4 | Laundry, linen, uniforms, housekeeping, engineering, IT, waste, staff changing and canteen, receiving |
| 0 | 0, 5.4 | Side entrance from the street, lobby with reception, bar, lounge, restaurant, kitchen, offices |
| 1 | 5.4, 4.6 | Breakfast room, ballroom with stage, six meeting rooms, business centre, executive lounge |
| 2 to 17 | 10 to 55, 3 | 24 rooms each in a ring round the centre; from 12 up, the south-east corner is a two-room suite |
| 18 | 58, 4.2 | Bar, gym, sauna, steam room, changing; pool deck to the east, open decks on the other sides; top at 62.2 m |

378 units: 10 levels of 24 and 6 of 23. The centre is the same everywhere: three guest lifts that open towards the sea (0 to 18), three back
lifts behind them that open on to the back hall (-3 to 18), and a stair on either side. On 18 the guest lifts look straight through the
bar's glass to the sea.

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

`python3 tools/world/grade.py` levels the plot, 48 x 48 m, and writes `windsor_graded.txt` and `windsor.grade`. The streets round it are the
town's own and stop at its edge. When the plot or its place changes, make again, in this order: `level.py`, `windsor.py`, `grade.py`,
`city.py`, `front.py`, `streets.py`, `corners.py`, `clearance.py`, `yards.py` (all in `tools/world`), and the alleys
([ALLEYS.md](ALLEYS.md)).

## Guessed

Everything inside is ours: which rooms are on which side, their sizes, the storey heights, what the maintenance levels hold, how many lifts
each bank has, and where the bar and gym lie on 18. The photographs show the Gavea rock beyond the pool, so the pool is on the east.

## Looks wrong or missing

- The lobby floor is one granite, not the black and cream squares: a room has one floor material. Columns are walnut everywhere; the
  restaurant's brick-slip columns are not made (a new kind needs a line in the minds' catalogue, which this work didn't touch).
- The entrance has no canopy, lettering, flags, slats, ramp or rail; the podium's top has no white band; the posts of the glass wall
  stop at each slab (a thin dark line shows each storey).
- Glass is a dark box: the pool's balustrade and the roof rail are plain 1.1 m walls; the gym's glass wall is windows with frames.
- Each kind of room has its look in one table, `LOOKS` in `windsor.py`. `engine/place/hotel_rooms_tests.blood` fails on a thing
  hanging in the air, in a doorway, a wall or another thing, a room without what its kind needs, or a bed head against nothing.
- Mirrors reflect nothing, lamps make no pools of their own, and every bath and guest room is laid out alike.
- There is no garage, though listings speak of paid parking.
- Door leaves are solid. Hotel's pool water is a single box.
- No spa, no second restaurant: none was found. The convention centre and the other two hotels are not made.
- Minds sleep in things of kind `bed`; the hotel's are `double_bed` and `twin_beds`.
