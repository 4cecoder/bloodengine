#!/bin/sh
# Regenerates engine/state/golden_tests.blood from a Cheetah checkout:
#   git clone https://github.com/PurrNet/Cheetah && tools/golden/state.sh path/to/Cheetah
set -eu
[ $# -eq 1 ] || { echo "usage: state.sh CHEETAH_DIR" >&2; exit 2; }
cheetah=$(cd "$1" && pwd)
root=$(cd "$(dirname "$0")/../.." && pwd)
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
# Link only what these functions reach: the rest of the engine isn't needed.
case $(uname) in Darwin) gc=-Wl,-dead_strip ;; *) gc=-Wl,--gc-sections ;; esac
clang -std=gnu2x -O1 -ffunction-sections "$gc" -I "$cheetah/engine/include" -I "$cheetah/engine/src" \
    "$root/tools/golden/state.c" "$cheetah/engine/src/net.c" "$cheetah/engine/src/sha256.c" "$cheetah/engine/src/math.c" \
    "$cheetah/engine/src/memory.c" "$cheetah/engine/src/page.c" "$cheetah/engine/src/delta.c" \
    -lm -o "$out/state"
"$out/state" > "$out/golden_tests.blood"
mv "$out/golden_tests.blood" "$root/engine/state/golden_tests.blood"
