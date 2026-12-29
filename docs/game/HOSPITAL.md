# Mission Hospital rooms

[Visitor route at eye height](pictures/hospital/visitor.jpg) · [Search every interior](pictures/hospital/index.html)

Open the gallery locally beside `rooms.png`. It covers 1,219 interiors including lifts and stairs. The CPU camera is 1.6 m above the floor. The survey found positions for 1,219 views at 1 m, 903 at 3 m and 223 at 10 m. Distance is horizontal to the chosen target. A dash means no candidate fitted the room and furniture clearances. Objects can obscure one another. The survey uses block bounds, so judge curves from the detailed route instead. The clocks and directory lettering are decorative.

The welcome desk sits between the entrance routes. The main halls have rails, scuffed guards, supply carts and notices. The stair landings show the floor. The enclosed roof lift hall extends 7 m west along the existing walk so every bed lift opens in line with its shaft. The roof perimeter and helipad stay in place.

[Inventory by room and kind](hospital-rooms.csv) compares the original plan with the fitted one. The audit calls an occupied room thin if it lacks variety or averages fewer than one object per 18 m², with a minimum of two objects. A cafe needs chairs too. Stairs, shafts, lifts, the void and outdoor spaces are excluded.

Run `python tools/world/hospital.py` to rebuild with seed 17, then `python tools/world/hospital_test.py`. The seed changes settings inside the fixed campus. The fitter reserves a 1.526 m turning circle and checks a path to each entrance on a 20 cm grid. The path test models a walking person. It does not certify a wheelchair route.

Door approaches draw on [ADA 404.2.4](https://www.access-board.gov/files/ada/ADA-Standards.pdf#page=119) with 1.525 m pull depth and 455 mm latch space where available. Compact bathrooms use 1.22 m depth and reduced margins. Bed spacing draws on the 3.6 × 3.7 m bed space in [NHS HBN 04-01](https://www.england.nhs.uk/wp-content/uploads/2021/05/HBN_04-01_Final.pdf#page=16). The fitter protects 1.3 m along each side where space permits. These are game approximations.

## Drawing light

Read `be.place.build_storey(levels, i).lamps`. Each `Lamp.at` is in building-local metres with floor elevation included. Apply the same world transform as the blocks. `room` indexes that storey's place. Use `kelvin` for colour and `lumens` for total luminous flux. Use `group` as a building-local switch key shared by one fixture class per room. Keep Exit on. Geometry is in ceilings and blocks. The renderer owns illumination and runtime switching.

| Kind | Suggested distribution |
|---|---|
| Panel | Broad downward, including mirror strips |
| Downlight | Warm downward cone |
| BedHead | Local reading pool |
| Theatre | Narrow downward beam per reflector |
| Desk | Short downward cone |
| Exit | Diffuse sign above the door |

## Geometry checks

The seat loft adapts [Bloodshot](https://github.com/anomalyco/bloodshot) `src/geometry/mesh/mesh3d_ops.blood` under [MIT](../../licenses/Bloodshot-MIT.txt). Three octagonal sections and two cap fans give 48 triangles, matching the upstream fixture. Desk lamps reuse the Bloodshot sweep in `be.place`. Cafe flasks use a turned profile. Distant scanners keep their bore with 12 radial segments.

These CPU views use the built storey meshes, material colours and approximate shading. They omit clear glass and Metal lighting. Some views also omit door leaves and adjacent rooms. Open boundaries can show the background.

| | |
|---|---|
| [Cafe](pictures/hospital/1.cafe.jpg) | [CT](pictures/hospital/1.ct1.jpg) |
| [Lab](pictures/hospital/1.lab.jpg) | [Pharmacy](pictures/hospital/1.pharmacy.jpg) |
| [Toilets](pictures/hospital/1.toilet_a.jpg) | [Waiting](pictures/hospital/1.waiting.jpg) |
| [Office](pictures/hospital/2.office1.jpg) | [Theatre](pictures/hospital/3.theatre_a1.jpg) |
| [Kitchen](pictures/hospital/5.kitchen.jpg) | [Ward](pictures/hospital/7.room01.jpg) |
