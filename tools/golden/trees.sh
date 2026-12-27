#!/bin/sh
# Regenerates engine/trees/golden_tests.blood from the C++ TreeGen (MIT), so that its code says what is right:
#   tools/golden/trees.sh reference/treegen-native
# TreeGen is built here with trees.h, which swaps the platform's sin, cos, pow and friends for the portable ones that
# be.core has (Cheetah's math64), with -ffp-contract=off. TREES_BUILD=DIR keeps the objects between runs.
set -eu
[ $# -eq 1 ] || { echo "usage: trees.sh TREEGEN_DIR" >&2; exit 2; }
tg=$(cd "$1" && pwd)
root=$(cd "$(dirname "$0")/../.." && pwd)
math="$root/reference/cheetah/engine/src/math64"
out=${TREES_BUILD:-$(mktemp -d)}
mkdir -p "$out"
cxx="clang++ -std=c++23 -O1 -ffp-contract=off -w -include $root/tools/golden/trees.h -I$tg/include -I$tg/src"
cc="clang -std=gnu17 -O1 -ffp-contract=off -w -I$root/reference/cheetah/engine/include -I$math"
n=0
for f in $(find "$tg/src" -name '*.cpp'); do
    o="$out/$(echo "${f#$tg/}" | tr / _).o"
    if [ ! -f "$o" ] || [ "$f" -nt "$o" ]; then
        $cxx -c "$f" -o "$o" &
        n=$((n + 1))
        [ $((n % 8)) -eq 0 ] && wait
    fi
done
for f in "$math"/*.c; do
    o="$out/math_$(basename "$f" .c).o"
    [ -f "$o" ] && [ ! "$f" -nt "$o" ] || $cc -c "$f" -o "$o" &
done
wait
$cxx "$root/tools/golden/trees.cpp" "$out"/*.o -o "$out/golden"
if [ -n "${TREES_ONLY:-}" ]; then exit 0; fi
"$out/golden" basics > "$out/golden_tests.blood"
mv "$out/golden_tests.blood" "$root/engine/trees/golden_tests.blood"
"$out/golden" grow > "$out/golden_grow_tests.blood"
mv "$out/golden_grow_tests.blood" "$root/engine/trees/golden_grow_tests.blood"
