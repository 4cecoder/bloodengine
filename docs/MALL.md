# The mall: "Shopping Cajueiro"

The third showpiece building: the big mall on Avenida das Américas in Barra da Tijuca, Rio de Janeiro, where BarraShopping really
stands. It is not Village Mall (opened 2012, a separate building to the east) and not New York City Center (the Statue of Liberty
building south-west, with the cinema). In the game its name is invented, "Shopping Cajueiro", and so are all its shops. The place is
made by `tools/world/mall.py` into `assets/world/mall.txt`; the fittings are in `engine/place/mall.blood`.

It stays where it really is. The file's (x, y) are the map's: world x = -4040 + x, world z = -1700 + y (east is +x, south is +z).
The map's origin is 23.0116 S, 43.3219 W. The middle of the mall is about 3.7 km west and 1.5 km north of it.

## What is real

| Fact | Source |
|---|---|
| The outline: eight outer rings and fifteen courtyards, about 534 m by 220 m, about 54,900 m2 on our 6 m grid | OpenStreetMap, relation 15800919, fetched with the Overpass API. (c) OpenStreetMap contributors, ODbL 1.0. The rings are in `tools/world/mall_outline.json`, rounded to 0.1 m |
| Opened 26 October 1981; plaque names Multishopping, Bozano Simonsen, Esta, Soptos, Plamig; designed by Embraplan, built by Pronil | The plaque, Wikimedia Commons "PlacaBarraShopping.JPG"; OSM `start_date` |
| Address Av. das Américas 4666; owner and manager Multiplan | OSM tags; the Portuguese Wikipedia page |
| Merged with New York City Center (1999) and the office complex (2003) as one complex; the seventh expansion finished June 2014: more shops, 628 more parking spaces, a bigger medical centre | Portuguese Wikipedia; the mall's own pages |
| Two shopping levels, "Nível Lagoa" and "Nível Américas", and two medical levels ("Centro Médico I and II"); entrances ("portarias") with letters, K, L and P among them | The mall's site, as found by search; Portuguese Wikipedia |
| A covered car park under the mall; 5,097 spaces | The same sources |
| Looks: granite floors with dark inlay bands, brass and glass balustrades, white plants in pots, a sloping glass roof over the food court, tile and granite fronts with a stepped red-brown portal, a lit totem sign | Twenty-three photos from Wikimedia Commons, "Category:Barra Shopping". They were looked at, not kept or copied |

## What is guessed

Nearly everything inside. No public page gave the position of an atrium, escalator, skylight, supermarket or food court, nor the order
of the levels.

- **Levels.** B1 (car park, -4.2 m), 1 "Lagoa" (0 m, 5 m high), 2 "Américas" (5 m, 5 m high), 3 and 4 the medical centre (10 m and
  13.8 m, 3.8 m high, over the south-west tail only). Which of the two shopping levels is the lower one is a guess from the order the
  pages list them in; a photo of a food court seen from above fits the food court being on level 1.
- **The plan.** Long straight galleries 10 m wide through the outline, ring galleries round two courtyards, four atria (open through
  level 1 and 2, with a glass roof), a food court in the east, four anchor stores, a supermarket, an indoor play park, ten entrances,
  ten stairs-and-lift cores, six toilet blocks (a men's and a women's room each), a loading yard with three docks, and shops down both sides of every gallery.
- **The cinema** (six screens, level 2, east): the real one is in New York City Center, outside this outline. This one is ours.
- **The supermarket**: the real Carrefour is a separate building. This one is ours.
- **Shop names**: all invented, some for a laugh. No real brand is used.
- **Escalators** are written as `kind=stairs` links, because the place format has no other. Four of them, each with an up lane and a
  down lane that can both be walked as steps; they do not move.

## Counts

Taken from the file as it is now:

- 5 storeys, 895 rooms, 3,070 wall pieces, 587 doors, 963 windows, 467 links, 4,253 things of 64 kinds.
- 152 shops with their own fittings, of 33 kinds (clothes for women, men and children, lingerie, shoes, bags, sports, jewellery,
  watches, optician, phones, electronics, books, toys, stationery, perfume, pharmacy, nails, hair, bank, bakery, cafe, juice bar,
  ice cream, chocolate, tattoo, pets, furniture, homeware, travel and exchange, keys and shoe repair, photo, gifts), each in a recipe
  of its own in `mall.py`. 42 more are empty units, 10 are food-court stalls, 20 are clinic rooms, and the anchors are four big rooms.
- 51 car-park bays of cars and pillars, ten entrances, nine skylight rooms over the atria and the food court.

## Left out

- The monorail (1996 to 2000), the bowling alley and the IMAX, which belong to the neighbouring building.
- The roof, the real fronts of the outside, the outside car parks and the bus station. The outside walls are plain tiles with a
  stone portal at each entrance.
- Shops east of plan x = 355 (the far east block) are bare units, with no fittings.
- Service corridors are one long room each, not a maze. Back-of-house rooms (the "store" rooms) hold racks and nothing else.

## What is poor

- Each shop has fittings but no goods in them; the shelves hold plain coloured boxes.
- Toilet stalls are dropped by `settle` because they overlap the toilet they surround, so those rooms have toilets in the open.
- Cinema seating: 48 of the rows are dropped for overlapping each other at the door; the screens look half empty.
- The mirrored columns, the brass-and-glass balustrades of the photos and the sloping glass roofs are only roughly there: the
  balustrade is a plain glass panel and the roof is flat.
- The outside is bare. Nothing looks like the real portal except at the entrances.
- The escalator glass draws as a solid grey, and the moving steps do not move.
- Fountains, planters and benches are chunky boxes.

## Checks

`engine/place/over_doors_tests.blood` and `planes_tests.blood` read the file, and so does `engine/place/mall_tests.blood`:

- wall or glass over every door, up to the ceiling; nothing within a step of any door; no two surfaces in one plane;
- every kind of thing is drawn and has a line in the catalogue; at least 150 shops of at least 25 kinds;
- the escalator's steps rise by at most a step, to exactly the next floor, in both directions; its hole is fenced.

`tools/world/mall.py` also checks, as it writes, that every room can be reached from a street room through doors, links, stairs, lifts
and escalators, and that things stay clear of doorways (`settle`). Bugs planted to see the tests catch them: a missing catalogue
line, escalator steps that were too tall, a missing fence, a counter in a doorway, and two coplanar boxes in an arcade machine.

## Looking at it

```
blood build --release town.main -o town
./town --place assets/world/mall.txt --script assets/scripts/mall_tour.txt --size 1440x900
```

Frame times for the card at 1440 x 900 were 7.9 ms in the food court, 11.0 ms in the long gallery on level 1 (the busiest of the views
tried) and 7.9 ms looking up through an atrium: all well under 25 ms.
