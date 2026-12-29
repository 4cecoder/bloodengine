#!/bin/sh
# Downloads Quaternius' Universal Animation Library 1 and 2 (the free Standard versions, CC0), checks them, and
# builds assets/anim/ual.beanim, the clips on GNM's body, for engine/anim. About 33 MB to download.
# Needs curl, unzip and uv (https://docs.astral.sh/uv), or PYTHON=/path/to/python with numpy. Run
# tools/human/build.sh first: the body's skeleton comes from assets/human/gnm_body.npz.
#
# The files are on itch.io, as "name your own price" with the Standard version at nothing: no account, no
# payment. The page gives a download link to anyone that asks for it, and the link lasts a minute.
# https://quaternius.com/packs/universalanimationlibrary.html and .../universalanimationlibrary2.html link there.
set -eu
cd "$(dirname "$0")/../.."
out=assets/anim
cache="${TMPDIR:-/tmp}/bloodengine-anim"
mkdir -p "$out" "$cache"

# slug upload_id file
fetch() {
    [ -f "$3" ] && return
    jar=$(mktemp)
    page="https://quaternius.itch.io/$1"
    token() { sed -n 's/.*name="csrf_token" value="\([^"]*\)".*/\1/p' | head -n 1; }
    json_url() { sed -n 's/.*"url":"\([^"]*\)".*/\1/p' | sed 's/\\//g'; }
    t=$(curl -fsSL -c "$jar" -b "$jar" "$page" | token)
    next=$(curl -fsS -c "$jar" -b "$jar" -X POST --data-urlencode "csrf_token=$t" "$page/download_url" | json_url)
    t=$(curl -fsSL -c "$jar" -b "$jar" "$next" | token)
    link=$(curl -fsS -c "$jar" -b "$jar" -X POST --data-urlencode "csrf_token=$t" "$page/file/$2" | json_url)
    curl -fsSL --retry 3 -o "$3.part" "$link"
    mv "$3.part" "$3"
    rm -f "$jar"
}
check() { echo "$1  $2" | shasum -a 256 -c -; }

fetch universal-animation-library 17958403 "$cache/ual1.zip"
fetch universal-animation-library-2 17958478 "$cache/ual2.zip"
check cc73fc4e495b82958207316596317a3f40b9fa38065bde1027937452da537724 "$cache/ual1.zip"
check 4008ea208a604773a2b2177d965f0f5d3195498b5bf838c3f5785d68e95f2a68 "$cache/ual2.zip"

# The _RM files have the characters' own movement through the world in them.
work=$(mktemp -d)
unzip -q -j -o "$cache/ual1.zip" '*/Unreal-Godot/UAL1_Standard_RM.glb' '*/License.txt' -d "$work"
unzip -q -j -o "$cache/ual2.zip" '*/Unreal-Godot/UAL2_Standard_RM.glb' -d "$work/2"
check be684571ed655a1b892c2c07e6e2aeca053b606c442d34004adaf1d944090d01 "$work/UAL1_Standard_RM.glb"
check 814eee878f82934992d3ea746c539df25e981487109c591f5efbb8dd03286f99 "$work/2/UAL2_Standard_RM.glb"
if ! grep -q 'CC0 1.0 Universal' "$work/License.txt"; then
    echo "the licence isn't CC0 any more: stop and look" >&2
    exit 1
fi
cp "$work/License.txt" "$out/LICENSE-CC0.txt"

python() {
    if [ -n "${PYTHON:-}" ]; then "$PYTHON" "$@"; else uv run -q --no-project --with numpy python "$@"; fi
}
python tools/anim/convert.py --check assets/human/gnm_body.npz "$out/ual.beanim" "$work/UAL1_Standard_RM.glb" "$work/2/UAL2_Standard_RM.glb"
rm -rf "$work"

# Real walks and runs from Carnegie Mellon's motion capture library, in Bruce Hahne's BVH conversion: "free for use in
# research and commercial projects worldwide" (mocap.cs.cmu.edu). About 5 MB.
from=https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master
mkdir -p "$cache/cmu"
[ -f "$cache/cmu/READMEFIRST.txt" ] || curl -fsSL -o "$cache/cmu/READMEFIRST.txt" "$from/READMEFIRST.txt"
if ! grep -q 'CMU places no restrictions on the use of the original dataset' "$cache/cmu/READMEFIRST.txt"; then
    echo "the terms aren't what they were: stop and look" >&2
    exit 1
fi
for take in $(sed -n 's/^LOOPS = {//;/_Walk_\|_Run_/s/"[ABC]_[A-Za-z]*_[0-9]": "\([0-9_]*\)",*/\1/gp' tools/anim/mocap.py); do
    [ -f "$cache/cmu/$take.bvh" ] || curl -fsSL --retry 3 -o "$cache/cmu/$take.bvh" "$from/data/0${take%_*}/$take.bvh"
done
python tools/anim/mocap.py assets/human/gnm_body.npz "$out/ual.beanim" "$cache/cmu"
