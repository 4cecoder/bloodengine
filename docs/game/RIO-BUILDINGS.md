# Rio buildings: what the city code is read from

Written from photographs, not from the building code: the code texts reachable from the build machine (Decreto 45.917/2019 on normasbrasil, Wikipedia pt) gave no heights or widths, and the Decreto 3.800 PDF did not load. Everything below is "measured from photo X, scaled by Y, about +-10 %" (more for the oblique ones). Nothing here is a code figure. Photographs are reference only and are not in the repository; each is on Wikimedia Commons under the licence named.

## Photographs used

| File on Commons | Author | Licence | Place |
|---|---|---|---|
| Casa na Rua Moreira Sampaio, Méier - Rio de Janeiro.jpg (and "(2)") | Eduardo Pazos | CC BY-SA 4.0 | Méier |
| Rua Dias da Cruz.JPG | Junius | CC0 | Méier |
| Casa em Bonsucesso.jpg, Casa em Vila Isabel.jpg, Casa na Rua Assunção.jpg, Casa na Rua Marques.jpg, Casa na Rua Almirante João Cândido Brasil.JPG, Casa na Rua General Canabarros.JPG, Casa na Rua Umari.jpg | Eduardo P. | CC BY-SA 3.0 | Bonsucesso, Vila Isabel, Tijuca and neighbours |
| Prédios da Barra da Tijuca.jpg | Eduardo P. | CC BY-SA 3.0 | Barra |

## Subúrbio house, one storey (Bonsucesso, Vila Isabel; scale: Fiat Siena or Logan, 4.2 to 4.3 m long, 1.45 m high)
- Built on the street line or behind a wall; rows of party-walled fronts 5 to 7 m wide.
- Tall shuttered window-doors, about 1.0 m wide and 2.3 to 2.4 m high, with moulded architraves, a plinth band, and a tile dado to about 1.2 m on some.
- Low hipped or pitched clay-tile roof, small eave or a parapet hiding the gutter. Windows are barred with diamond-lattice grilles; meter box, satellite dish and razor wire on the wall.

## Two-storey geminada with garage under a slab (Méier, Moreira Sampaio; scale: gate leaf taken as 2.1 m high)
- Front wall about 2.4 to 2.7 m with a plastered upper band over a pebble-dash dado 1.5 to 1.6 m, barred openings in the wall, a white sheet-steel letterbox, a bar gate 2.1 m high, vehicle gate about 2.2 to 2.5 m wide.
- Upstairs: exposed red brick, aluminium sliding windows about 3 m wide in a row, barred; small tile eave; terrace slab with a clothes line.

## Barra, 1970s to 80s slab (Prédios da Barra; no scale object, floor height assumed about 2.9 m from storey count against a 10 to 12 storey block)
- Pale plaster, grouped narrow balconies with metal rails in columns, window air-conditioners, rooftop plant rooms and water tanks of different heights.

## What the city code does with these
- `game/facades/frontwall.blood`: front wall, railing and gate for houses, between the footprint and the road map's first road cell. Three kinds (solid plastered 1.9 m; dado 1.0 m plus railing to 1.9 m; pebble-dash dado 1.2 m plus railing to 2.0 m), piers 2.15 m, a pedestrian gate 1.05 m centred on the door's place, a vehicle gate 2.7 m on some. `front_runs` is tested to keep the gate clear of the ends and each other.
- House eaves: pale soffit, white fascia, a downpipe; the canopy over the door is a slab with a soffit, on posts for some and absent on others.

## House front detail (`apps/town/colonial.blood`), measured from the photographs above, +-10%
- Matched photographs: Casa em Vila Isabel (s2; scaled by the Logan, 4.25 m): window leaves 1.0 m wide, 2.0 to 2.4 m high from about 0.5 m above the pavement, architrave boards 11 cm, sill on two brackets, two-leaf louvred shutters, cornice about 15 cm deep, two string courses, dark dado to about 1.0 m. Casa na Rua Marques (s6): scalloped pantile eave, aluminium-framed upper windows in a row, lattice grilles, a wire along the front. Méier (r0, r2): plinth band, damp dark footing, pebble-dash dado.
- Share: one house in six gets the colonial front here (Barra/Jacarepagua, built 1970-2010); older districts would reach one in two, but the data has no district age yet, so the share is the same everywhere. A third of the plain houses get aluminium sliding windows. Every house gets a 40 cm plinth standing 3 cm proud.
- Not done: windows are recessed 16 cm as real geometry in near tiles only; beyond that the shader's parallax stands in. Neighbours are not checked for matching type and colour (a lot does not know its neighbours). Pantile scallops are one quad per arch, at most 14 per eave edge, not a true curve.

## Not done, and not known
- No figures for roof pitch, eave depth, floor heights or setbacks from a code or a survey; the numbers in the code remain eyeballed from the photographs above.
- Not read at all: Copacabana Art Deco, sobrado with a shop, 1960s tile slab blocks, brick unfinished houses, favela buildings, Lúcio Costa's Barra plan rules, IPHAN inventories.
- The front wall's height and the gate leaf's are scaled from one photograph each.
