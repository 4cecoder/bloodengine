# Roofs at eye height

[Mission Hospital and Windsor Tower](pictures/roofs/sites.jpg) · [Ordinary Rio roofs](pictures/roofs/rio.jpg) · [Daylight](pictures/roofs/day.jpg) · [Dusk](pictures/roofs/dusk.jpg)

The hospital has four service rooms west of the lift bank. Their doors use the ordinary latch and swing controls. Pads and pipe supports leave the helipad route open. Windsor Tower's level 18 has a pergola on the north deck, and the lift machines and coolers on top of the bar.

The Rio near mesh uses the lot seed and available clearance. Tile courses follow the heights in `city.bin`. Narrow or irregular lots can omit fittings. The distant city mesh and the active tile and triangle budgets are unchanged. The two landmark roofs use the building's existing distance meshes.

## Checks

Run the town with `--script assets/scripts/hospital_roof.txt`. For Windsor Tower use `--place assets/world/windsor.txt --grounds assets/world/windsor_graded.txt --script assets/scripts/windsor_roof.txt`. The hospital walk enters a service room and checks the separate lift-to-helipad route. The hotel walk goes from the lift into the bar.

The pictures use CPU rasterisation and approximate materials. The close sheets show 1, 3 and 10 m horizontal views from 1.6 m above the roof. The Rio examples use small test lots. Street views isolate the building and omit surrounding terrain. Metal lighting and frame times need a Mac.

Ladders, gauges, drains, laundry and weather marks are visual. The rooms have working doors but no new staff assignments. Ordinary city roofs use the existing distant-building collision model.
