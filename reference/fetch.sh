#!/bin/sh
# Fetches the projects we port from, each at the commit the port is based on. Only the folders we
# use are downloaded. One already here is left alone: delete its folder to fetch it again.
set -eu
cd "$(dirname "$0")"

fetch() { # name url commit folders...
    name=$1 url=$2 commit=$3
    shift 3
    if [ -d "$name" ]; then
        echo "$name: already here"
        return
    fi
    tmp=".fetch-$name"
    rm -rf "$tmp"
    git init -q "$tmp"
    git -C "$tmp" remote add origin "$url"
    git -C "$tmp" sparse-checkout set "$@"
    git -C "$tmp" fetch -q --depth 1 --filter=blob:none origin "$commit"
    git -C "$tmp" checkout -q FETCH_HEAD
    mv "$tmp" "$name"
    echo "$name: $commit"
}

fetch cheetah https://github.com/PurrNet/Cheetah aeacde23a3949ccbce95eab1a0c21ed18b20fbee \
    engine relay platform/include platform/src docs tests/conformance examples/network \
    packages/box3d packages/navigation packages/vehicles packages/animator cmake &
cheetah=$!
fetch gnm https://github.com/google/GNM 69a73d4e70c0daacdb2af9e71cc8e52260868781 gnm/shape &
gnm=$!
fetch jolt https://github.com/jrouwe/JoltPhysics cf16769bb0ede9c45d57d06068ff0689e9702f5c Jolt Docs &
jolt=$!
fetch treegen https://github.com/SamG-Coder/ProcThreeTree c7b5fd57b5a43af0daf56aab553f4e7918e08a28 src test docs/guides &
treegen=$!
wait "$cheetah"
wait "$gnm"
wait "$jolt"
wait "$treegen"
