#!/bin/sh
# Regenerates the golden tests from a Cheetah checkout:
#   git clone https://github.com/PurrNet/Cheetah && tools/golden/run.sh path/to/Cheetah
set -eu
[ $# -eq 1 ] || { echo "usage: run.sh CHEETAH_DIR" >&2; exit 2; }
cheetah=$(cd "$1" && pwd)
root=$(cd "$(dirname "$0")/../.." && pwd)
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
# Link only what these functions reach: the rest of the engine isn't needed.
case $(uname) in Darwin) gc=-Wl,-dead_strip ;; *) gc=-Wl,--gc-sections ;; esac
# Cheetah's own flags for math (cmake/PurrFlags.cmake): no fast-math, and never fuse a*b + c.
clang -std=gnu2x -O1 -fno-fast-math -ffp-contract=off -ffunction-sections "$gc" -I "$cheetah/engine/include" \
    "$root/tools/golden/golden.c" "$cheetah/engine/src/net.c" "$cheetah/engine/src/sha256.c" "$cheetah/engine/src/math.c" \
    "$cheetah"/engine/src/math64/*.c \
    -lm -o "$out/golden"
"$out/golden" core > "$out/core"
"$out/golden" net > "$out/net"
mv "$out/core" "$root/engine/core/golden_tests.blood"
mv "$out/net" "$root/engine/net/golden_tests.blood"
