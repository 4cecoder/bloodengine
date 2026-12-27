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
| The street, the neighbour and the shore: see below | OpenStreetMap (Overpass), ODbL, credited in the README |

Conflicts: some listings say the beach is 200 yards away, one 600 m; the shore in OpenStreetMap is about 150 m from the origin. One
listing speaks of an "18th-floor" pool; every other source says 16 floors, so the pool is on the roof of the 16th. Star ratings
disagree (three, four).

Photos were not used.

## From OpenStreetMap

- The map's origin, 23.0116 S 43.3219 W, is where OpenStreetMap puts the node "Windsor Barra" (the five-star hotel next door, address
  2630 Avenida Lucio Costa). Windsor Tower itself is not mapped as a building there, so its footprint is a guess.
- The big building 35 to 73 m east of the origin (way 732563379), about 105 m long and turned 13 degrees clockwise from north, is
  the next-door hotel. Rua Martinho de Mesquita (way 268900921) runs the same way, 25 to 40 m west. Avenida Lucio Costa is 45 m
  south of the origin and the shore 150 m. So the plot is a strip between that street and that building, and the sea is to the south.
- The plan is turned 12.7 degrees to stand square to both.

## Coordinates

The file's (x, y) are its own metres. x runs along the front from the west wall; y runs towards the sea. The map's are

    east  = 2.75 + x cos T - y sin T
    north = 48.58 - x sin T - y cos T        T = 12.7 degrees

The world's x is east and its z is minus north (right-handed, +Y up), so the world's (x, z) is (east, -north). The origin (0, 0) is
then in the lobby bar (file point 8, 48). The tower's corners, in map metres: north-west (2.8, 48.6), north-east (18.9, 44.9),
south-west (-11.5, -14.6); the podium's far corner (27.5, -23.4).

## What was built

18 storeys, 1,171 rooms (with baths and balconies), about 24,000 m2, 84,000 boxes.

| Storey | Floor, height | Contents |
|---|---|---|
| B1 | -3.6, 3.6 m | Parking for 39 cars (a sample of the bays), laundry, linen, staff changing and canteen, stores, kitchen cold store, plant, generator, electrical and IT rooms |
| 1 | 0, 5.4 | Lobby with reception, lobby bar, restaurant, breakfast room with buffet, cafe, kitchen with pastry and dry store, events foyer, shop, toilets, offices, security, luggage |
| 2 | 5.4, 4.6 | Ballroom (590 m2) with stage, pre-function foyer, five meeting rooms and two larger ones, business centre, executive lounge, cloakrooms |
| 3 | 10, 3 | 27 rooms, and the podium's roof as a garden with a lounge |
| 4 to 16 | 13 to 49, 3 | 27 units each: 26 rooms and a two-room suite at the sea end |
| roof | 52, 3.2 | Pool (11 x 4.5 m), jacuzzi, sunbeds, pool bar, gym, sauna, steam room, changing, a lounge, sun decks; top at 55.2 m |

378 units: 14 storeys of 27. The 14 suites' sitting rooms are extra rooms and not counted. Four lifts for guests, a service lift
and two stairs in the slab, and stairs from the foyer to the garage and the roof garden.

The slab is 16.6 x 64.8 m, a corridor between two rows of 3.6 m rooms, each 7.2 m deep with its bath at the corridor. The podium
is 40 x 64.8 m. Superior rooms have balconies. The facade is stone on the ground storey and pale panels above.

## Guessed

Everything about the plan, which is ours: the footprint and its position; the length of the slab (it follows from 27 rooms a
floor); that the podium has two storeys and the garage one; the storey heights; room sizes (about 26 m2 with bath), the position of the
bath, bed and desk in each; which rooms have balconies; the places of the restaurant, kitchen, bar, ballroom, meeting rooms, gym and
pool; the facade's colours and materials; the suites; the shop, the cafe and the cloakrooms; and that the tower has its own
events floor (the event rooms may all be in the convention centre).

## Missing

- The convention centre and the two other hotels next door, the neighbours' buildings, the street, trees and the beach front: only the
  hotel itself is made.
- A vehicle ramp to the garage: levels can't slope, so the garage is reached on foot only.
- Door leaves are solid, so a balcony door isn't glass. Balcony rails are 1.1 m solid walls.
- Hotel floors are all tile (see below), and there are no mirrors, curtains, signs or pictures.
- Minds sleep in things of kind `bed`; the hotel's are `double_bed` and `twin_beds`.
- `apps/town/main.blood` gives the renderer one box of lit rooms, the hospital's. Shots of Windsor Tower use `--open` where that matters.
- No spa, no second restaurant, no rooftop bar building: none was found.

## Wanted from the engine

What `engine/place/storeys.blood` should do with these kinds, and which surfaces things should have, when the new `Stuff`s exist:

| Kind or thing | Floor now | Wanted |
|---|---|---|
| guest_room, suite, meeting, ballroom, office | Tile | Carpet |
| bath, kitchen, toilet, changing | Tile | Ceramic |
| bar, restaurant, cafe, sauna | Tile | Planks |
| lobby, foyer, lift_lobby | Wood | Ceramic or stone |
| garage, plant, store, laundry | Tile | Concrete |
| terrace (pool deck, balconies) | Paving | Ceramic |

Things: wardrobe, desk, minibar, reception desk and bar fronts, bed frames: Laminate. Basin mirror, bar back mirror: Mirror. Bath
and shower walls, basins, toilets: Ceramic. Columns, garage walls, the stage: Concrete. Bar and restaurant floors, sauna benches: Planks.
