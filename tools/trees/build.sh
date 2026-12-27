#!/bin/sh
# Makes the species data of engine/trees from the tables of the C++ TreeGen (MIT):
#   tools/trees/build.sh reference/treegen-native
# Writes assets/trees/species.betrees (what the Blood grower makes) and assets/trees/refused.betrees (what it refuses, and why).
# Needs the objects that tools/golden/trees.sh builds; TREES_BUILD=DIR is where they are kept.
set -eu
[ $# -eq 1 ] || { echo "usage: build.sh TREEGEN_DIR" >&2; exit 2; }
tg=$(cd "$1" && pwd)
root=$(cd "$(dirname "$0")/../.." && pwd)
out=${TREES_BUILD:-$(mktemp -d)}
TREES_BUILD="$out" TREES_ONLY=1 "$root/tools/golden/trees.sh" "$tg"
clang++ -std=c++23 -O1 -ffp-contract=off -w -include "$root/tools/golden/trees.h" -I"$tg/include" -I"$tg/src" \
    "$root/tools/trees/dump.cpp" "$out"/*.o -o "$out/dump"
mkdir -p "$root/assets/trees"
"$out/dump" "$root/assets/trees/species.betrees" "$root/assets/trees/refused.betrees"
