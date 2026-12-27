#!/bin/sh
# Regenerates engine/physics/golden_tests.blood from Cheetah's copy of Box3D (the C code says what is right):
#   tools/golden/physics.sh reference/cheetah
# Box3D is built scalar (BOX3D_DISABLE_SIMD), one worker, with Cheetah's float flags.
set -eu
[ $# -eq 1 ] || { echo "usage: physics.sh CHEETAH_DIR" >&2; exit 2; }
cheetah=$(cd "$1" && pwd)
root=$(cd "$(dirname "$0")/../.." && pwd)
src="$cheetah/packages/box3d/box3d/src"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
flags="-std=gnu17 -O1 -DBOX3D_DISABLE_SIMD -fno-fast-math -ffp-contract=off -I$src -I$src/box3d"
for f in "$src"/*.c; do
    clang $flags -c "$f" -o "$out/$(basename "$f" .c).o" &
done
wait
clang $flags -I"$root/tools/golden" "$root/tools/golden/physics.c" "$out"/*.o -lm -lpthread -o "$out/physics"
cp "$out/physics" "${PHYSICS_BIN:-/dev/null}" 2>/dev/null || true
"$out/physics" > "$out/golden_tests.blood"
mv "$out/golden_tests.blood" "$root/engine/physics/golden_tests.blood"
