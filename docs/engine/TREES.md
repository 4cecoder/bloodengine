# Trees: TreeGen's growth, in Blood

Procedural trees, in `engine/trees` (`be.trees`). The code is a port of **TreeGen native**, `reference/treegen-native`
(C++23, MIT, `assets/trees/LICENSE-TreeGen-MIT.txt`), and the species recipes are made from its tables (also MIT). The field
measurements under `reference/treegen/src/studies` are CC BY 4.0 and are not used. No other licence notice was found in
the native tree.

## Rules

- **Bit for bit with TreeGen.** `tools/golden/trees.sh reference/treegen-native` builds TreeGen from source with its libm
  swapped for Cheetah's portable `math64` (the one `be.core` has), `-ffp-contract=off`, runs `tools/golden/trees.cpp` and
  writes `engine/trees/golden_tests.blood` and `golden_grow_tests.blood`. Never edit those by hand. A tree test hashes
  positions, normals, colours, UVs and indices of both meshes, and compares the corner and index counts.
- **Same recipe, same tree, on every machine.** Only `+ - * /`, `sqrt` and `be.core`'s `sin cos pow exp atan2 asin` are used.
  TreeGen's own V8-style `exact::sin/cos` are ported separately (`exact.blood`).
- **The order of random draws is the tree.** Every `r()` of the C++ is in the same place in the Blood code.
- **Not ported means refused.** A species that needs code that is not here is left out of the data and refused with the
  reason; a setting that would run other code is refused too. Nothing is approximated or stubbed.
- **Name the source.** Each ported file says which TreeGen file it came from.

## What is done (milestone 1)

| # | Piece | TreeGen files | Lines | State |
|---|---|---|---|---|
| 1 | Random stream (mulberry32), noise, vector maths, colours, Catmull-Rom curves, mesh batches | `maths.hpp/.cpp`, `mesh.hpp/.cpp` | 549 | Done, golden |
| 2 | Wood: trunk, branches, forks, twigs, root flare, surface roots, junction collars, facets, closed tips, peeling bark | `wood.cpp`, `junction.cpp`, `roots.cpp`, `loose_bark.cpp` (`peel`) | 982 | Done, golden |
| 2 | Bark relief on the trunk: furrowed, plate, reticulate, diamond, block, cork, shaggy (`splitBark`), spruce scales, scaly, healed sockets | `bark.cpp` (`BarkField`), `bark_patterns.cpp` | 1,093 (of which a third) | Done for those patterns; the others are refused |
| 2 | Leaves: cards with a crease, sprays, twig sprays, conifer shoot banks, pine brushes | `foliage.cpp` (`blade`, `spray`, `bank`, `place`, `burst`) | 526 (of which two thirds) | Done; flowers, fruit, plumes, fans, gum leaves, autumn are refused |
| 2 | Branches, forks, shoots, crown shells, storeys, spire tips; height response; habits natural, sapling, old, winter, pruned, windswept | `branches.cpp`, `trees.cpp`, `condition.cpp`, `kind.cpp` | 1,591 (of which two thirds) | Done for one trunk and the 11 kinds in `kind.blood` |
| 2 | Shading of the crown from a leaf-density grid | `trees.cpp` (`shade`) | | Done |
| 3 | Species data from a generator, with refusals | `src/data/*.cpp`, `table.cpp`, `recipe.cpp` | | **406 species** grow; 1,731 are refused with a reason (800 are not trees, 379 are drawn from models) |
| 4 | Bark and leaf pictures (colour, normal, roughness) | `pictures.cpp`, `bark.cpp` (pictures), `leaf_pictures.cpp`, ... | about 9,000 | **Left.** The meshes carry the UVs and tile layout the pictures need; the maps are not painted |
| 5 | Two or three LODs | `lod.js` of the JavaScript TreeGen, `reference/meshoptimizer` | | **Left** |

Of the 2,137 species of the table, 406 grow and 1,731 are refused (800 of those are not trees at all). The refusals by reason are in
`assets/trees/refused.betrees`; the most common: flowers or fruit with a shape of their own (178), crowns of scaffolds, shrubs
or fronds (99), shoots of cords or scales (39), crown forms with bottle trunks or parasols (29), special code for one species
(28), buttresses (23), palms (11).

All 406 species grow the same mesh as TreeGen with the default recipe (`blood run --release trees_demo.main -- check LIST`
with the list that `golden list` writes). The four first: English Oak, Silver Birch, Norway Spruce, Scots Pine.

## Settings

A setting is a number or a word, with the names of the JavaScript version (`height`, `seed`, `leafSize`, `density`,
`habit`, `heightMode`...). All numbers of `Recipe` work. `heightMode: natural` makes a taller tree with more shoots, as in
TreeGen. Words: `habit` (natural, sapling, old, winter, pruned, windswept), `heightMode`, colours (`leaf`, `tips`, `bark`,
`youngBark`) and `organ` (native, none). Refused: `autumn` above 0, `detail` other than balanced, `tipRadius` above 0.1,
the habits that cut wood (dead, charred, lightning, storm, pollarded, uprooted) and snow and moss, and any setting that
chooses other code (`shape`, `barkType`, `arrangement`, `leafSource`).

## Use

```
tools/golden/trees.sh reference/treegen-native      # golden tests
tools/trees/build.sh reference/treegen-native       # assets/trees/species.betrees and refused.betrees
blood test engine/trees
blood run --release trees_demo.main                 # the four species, OBJ in out/, time per tree
blood run --release trees_demo.main -- "Scots Pine" Ginkgo
```

```
let c = be.trees.Catalogue.load(species_text, refused_text)         // the files of assets/trees
match c.grow("English Oak", [setting("height", 20.0), setting_word("habit", "old")]) {
    .Ok(plant) => plant.parts          // [wood, leaves]: Mesh with positions, normals, colours, uvs (f32) and index (u32)
    .Err(why) => ...                   // refused, or an unknown name
}
```

## Differences from the C++

- **Libm.** TreeGen calls the platform libm; Blood and the golden build use `be.core`'s (musl/fdlibm, Cheetah's math64).
  Against the stock build (Apple libm) all 406 species have the same corner and index counts; 371 have identical bits, 35 differ
  in the last bit of some floats (below the 6 digits of an OBJ file). Nothing in the growth branches on a value that close, so
  the structure of a tree cannot change.
- Parts without triangles are left out, as `grow` does in TreeGen.
- Colours in the mesh are linear and are not clamped, as in TreeGen.

## Speed

One thread, release build, with the machine busy (load 58): English oak 36 to 140 ms, silver birch 44 to 170 ms, Norway
spruce 36 to 140 ms, Scots pine 58 to 120 ms, against about 250, 170, 150 and 130 ms for the C++ (-O1, including start-up).
The OBJ writer of the demo costs more than growing.

## Left, in order

1. Bark and leaf pictures (milestone 1 piece 4).
2. LODs (piece 5).
3. Autumn colours (`AutumnColours`, small), then flowers and fruit cards, plumes, gum leaves (`gum_spray.cpp`, `scaffold.cpp`).
4. The kinds that add growth code: birches with extra stems, alders, larches, redwoods, willows, thickets and canes.
5. Habits that cut wood (`cut_wood.cpp`), snow and moss (`deposit`).
6. Modelled leaves for `detail: closeup`.

Scanned trees and palms (the street scene): see SCANNED_TREES.md.
