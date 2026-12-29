# Scanned trees and palms

What stands in the street now and what does not.

## Scanned trees (model street only)

`apps/town/canopy.blood` draws tile trees from scans within `SCAN_REACH` (300 m) of the model street; everywhere else the old
procedural trees stay. Removing the limit switches the whole city; its cost has not been measured yet.

* Island Tree 01, 02 and 03 (CC0, Poly Haven) for broadleaf species, Pachira for saplings under 2.5 m, Shrub 02 for clusia.
  Sources and licences: `assets/scans/README.md`.
* `tools/scan/plant.py` makes the plant files. `plant.py FILE --check` tests a file: no piece of wood hangs from nothing, and every
  leaf's stalk is on wood. Run it on the island trees after every change to the maker.
* Four levels (about 70k, 25k, 8k and 2k triangles at the finest settings), chosen by distance in `Canopy.follow`; coverage across
  the level changes was measured at 15, 40 and 100 m and moves by less than 8 per cent.
* Leaves are lit through from behind, shade each other only partly, and cast shadows.

## Palms (everywhere)

Trunks use the palm bark photograph (Poly Haven, CC0) through the scan pipeline; fronds are still the engine's own geometry with flat
vertex colours. Coconut, royal and jeriva palms got more, broader and darker fronds and more dead ones under the crown.

## What is left

* One tree family: three crooked island trees. No scan of a street tree with a straight trunk, and no CC0 palm model exists.
* Some scan twigs hang off limbs the scan itself does not connect closely; the check passes at 5 cm, which can still show a gap
  from a metre away.
* Flowering (ipe yellow, quaresmeira magenta) is a recoloured leaf photograph; it reads as red leaves at close range.
* Palm fronds have no leaf picture and stand a little stiff; the crown is still small for a 12 m trunk.
* City-wide: not switched on. Card time and memory with `SCAN_REACH` removed are unmeasured.
