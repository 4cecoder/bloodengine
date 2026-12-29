# How boxy things are

Made by `tools/art/boxy.py BINARY` (see its header for the score: 0 is a joiner's work, 100 a cardboard box). Priority is score times the square root
of how many there are, each counted less the farther it stands from a door. The top 40:

| # | kind | score | count | visible blocks | fill | flat | build | round | stuff | plain | colour | remedy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | shower | 59 | 378 | 7 | 0.99 | 27 | 8 | 10 | 0 | 0 | 0 | split the box into panels with 2-4 mm gaps, add a plinth or feet and an overhanging top, round form where it is round, relief and wear |
| 2 | fascia | 60 | 491 | 3 | 1.00 | 23 | 14 | 3 | 5 | 0 | 0 | split the box into panels with 2-4 mm gaps, add a plinth or feet and an overhanging top, round form where it is round, relief and wear |
| 3 | board | 41 | 679 | 19 | 1.00 | 26 | 0 | 0 | 0 | 0 | 0 | split the box into panels with 2-4 mm gaps, add a plinth or feet and an overhanging top, round form where it is round, relief and wear |
| 4 | basin | 42 | 378 | 6 | 0.70 | 23 | 8 | 7 | 0 | 0 | 0 | split the box into panels with 2-4 mm gaps, add a plinth or feet and an overhanging top, round form where it is round, relief and wear |
| 5 | cabinet | 47 | 546 | 23 | 1.00 | 29 | 0 | 3 | 0 | 0 | 0 | doors 16-22 mm in a 20 mm frame with 2-3 mm gaps, handles, plinth |
| 6 | toilet | 31 | 727 | 7 | 0.75 | 10 | 8 | 2 | 5 | 0 | 0 | split the box into panels with 2-4 mm gaps, add a plinth or feet and an overhanging top, round form where it is round, relief and wear |
| 7 | wardrobe | 40 | 409 | 15 | 1.00 | 23 | 0 | 2 | 0 | 0 | 0 | two doors in a frame, a plinth, a cornice, handles, a gap |
| 8 | shelf | 37 | 365 | 23 | 0.75 | 26 | 0 | 4 | 0 | 0 | 0 | boards on uprights, books and boxes of different height, lean and colour |
| 9 | floor_lamp | 44 | 384 | 3 | 0.31 | 20 | 14 | 5 | 5 | 0 | 0 | lathe-turned base, shade, cord |
| 10 | desk | 27 | 939 | 31 | 0.65 | 20 | 0 | 4 | 0 | 0 | 0 | top 25 mm on an apron with a drawer, panel legs |
| 11 | trolley | 66 | 101 | 5 | 1.00 | 28 | 8 | 10 | 5 | 0 | 0 | tube frame, shelves, wheels |
| 12 | wall_unit | 46 | 359 | 65 | 1.00 | 24 | 0 | 7 | 0 | 0 | 0 | panels with 3 mm gaps, recessed doors, handles, plinth |
| 13 | tv_desk | 31 | 378 | 23 | 0.70 | 21 | 0 | 4 | 0 | 0 | 0 | top 25 mm on an apron with a drawer, panel legs |
| 14 | double_bed | 35 | 282 | 17 | 0.79 | 23 | 0 | 4 | 0 | 0 | 0 | frame with headboard and footboard posts, mattress edge with piping, pillows that sag, a folded duvet, legs |
| 15 | chair | 17 | 1391 | 9 | 0.47 | 12 | 3 | 2 | 0 | 0 | 0 | legs, a shaped seat and back, rails |
| 16 | couch | 56 | 93 | 4 | 0.84 | 24 | 14 | 8 | 0 | 0 | 0 | cushions with seams that sag and bulge, arms rolled, feet |
| 17 | ward_directory | 46 | 111 | 49 | 0.99 | 28 | 0 | 4 | 0 | 0 | 0 | split the box into panels with 2-4 mm gaps, add a plinth or feet and an overhanging top, round form where it is round, relief and wear |
| 18 | bed | 23 | 421 | 18 | 0.52 | 21 | 0 | 2 | 0 | 0 | 0 | frame with headboard and footboard posts, mattress edge with piping, pillows that sag, a folded duvet, legs |
| 19 | shop_shelf | 47 | 180 | 32 | 1.00 | 25 | 0 | 7 | 0 | 0 | 0 | boards on uprights, books and boxes of different height, lean and colour |
| 20 | compact_sink | 24 | 216 | 5 | 0.45 | 14 | 8 | 2 | 0 | 0 | 0 | split the box into panels with 2-4 mm gaps, add a plinth or feet and an overhanging top, round form where it is round, relief and wear |
| 21 | shop_counter | 39 | 202 | 27 | 0.83 | 28 | 0 | 2 | 0 | 0 | 0 | plinth set back 50 mm, doors recessed with gaps, overhanging worktop 20-40 mm |
| 22 | sink | 36 | 105 | 11 | 0.80 | 21 | 3 | 4 | 0 | 0 | 0 | split the box into panels with 2-4 mm gaps, add a plinth or feet and an overhanging top, round form where it is round, relief and wear |
| 23 | waste_bin | 25 | 200 | 5 | 1.00 | 0 | 8 | 2 | 0 | 0 | 0 | round form with a lid and rim |
| 24 | clothes_rack | 22 | 642 | 14 | 0.44 | 16 | 0 | 7 | 0 | 0 | 0 | split the box into panels with 2-4 mm gaps, add a plinth or feet and an overhanging top, round form where it is round, relief and wear |
| 25 | armchair | 20 | 384 | 10 | 0.46 | 17 | 3 | 0 | 0 | 0 | 0 | cushion with seams, arms, turned feet |
| 26 | twin_beds | 34 | 96 | 26 | 0.79 | 23 | 0 | 3 | 0 | 0 | 0 | frame with headboard and footboard posts, mattress edge with piping, pillows that sag, a folded duvet, legs |
| 27 | bookcase | 44 | 105 | 186 | 1.00 | 23 | 0 | 6 | 0 | 0 | 0 | uprights and boards, books differing in height, lean and colour |
| 28 | fitting_room | 61 | 53 | 6 | 1.00 | 28 | 8 | 10 | 0 | 0 | 0 | split the box into panels with 2-4 mm gaps, add a plinth or feet and an overhanging top, round form where it is round, relief and wear |
| 29 | monitor | 43 | 62 | 4 | 0.26 | 21 | 14 | 7 | 0 | 0 | 0 | split the box into panels with 2-4 mm gaps, add a plinth or feet and an overhanging top, round form where it is round, relief and wear |
| 30 | cafe_table | 49 | 44 | 4 | 0.21 | 25 | 14 | 10 | 0 | 0 | 0 | top 22-35 mm overhanging an apron 70-90 mm on legs |
| 31 | air_handler | 30 | 122 | 22 | 0.90 | 18 | 0 | 1 | 0 | 0 | 0 | split the box into panels with 2-4 mm gaps, add a plinth or feet and an overhanging top, round form where it is round, relief and wear |
| 32 | ward_locker | 44 | 32 | 15 | 1.00 | 29 | 0 | 0 | 0 | 0 | 0 | louvres, door frames, handles, feet |
| 33 | toy_bin | 54 | 42 | 7 | 0.88 | 27 | 8 | 8 | 0 | 0 | 0 | round form with a lid and rim |
| 34 | phone_table | 55 | 37 | 10 | 1.00 | 29 | 3 | 8 | 0 | 0 | 0 | top 22-35 mm overhanging an apron 70-90 mm on legs |
| 35 | display_case | 48 | 38 | 11 | 1.00 | 24 | 3 | 6 | 0 | 0 | 0 | split the box into panels with 2-4 mm gaps, add a plinth or feet and an overhanging top, round form where it is round, relief and wear |
| 36 | wayfinder | 42 | 37 | 13 | 1.00 | 22 | 0 | 0 | 5 | 0 | 0 | split the box into panels with 2-4 mm gaps, add a plinth or feet and an overhanging top, round form where it is round, relief and wear |
| 37 | service_cart | 55 | 20 | 7 | 0.89 | 26 | 8 | 10 | 0 | 0 | 0 | rails, trays, wheels |
| 38 | pillar | 74 | 131 | 2 | 1.00 | 27 | 20 | 7 | 5 | 0 | 0 | split the box into panels with 2-4 mm gaps, add a plinth or feet and an overhanging top, round form where it is round, relief and wear |
| 39 | fridge | 73 | 21 | 4 | 1.00 | 29 | 14 | 10 | 5 | 0 | 0 | split the box into panels with 2-4 mm gaps, add a plinth or feet and an overhanging top, round form where it is round, relief and wear |
| 40 | supply_cart | 17 | 176 | 24 | 0.64 | 14 | 0 | 0 | 0 | 0 | 0 | rails, trays, wheels |
