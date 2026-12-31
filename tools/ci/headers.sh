#!/usr/bin/env bash
# Fetches the headers the Linux C is read against, each at one commit, into a folder: tools/ci/headers.sh DIR
# Prints the folders to give native.sh as EXTRA_INCLUDE. Headers only: nothing is built or installed.
set -euo pipefail
dir=$1
get() { # name repository commit
    git init -q "$dir/$1"
    git -C "$dir/$1" fetch -q --depth 1 "https://github.com/$2.git" "$3"
    git -C "$dir/$1" -c advice.detachedHead=false checkout -q FETCH_HEAD
}
get sdl libsdl-org/SDL 829a65d769d935c4852f8159e964312c0957260a                       # release-3.4.18, Zlib
get vulkan KhronosGroup/Vulkan-Headers 2fa203425eb4af9dfc6b03f97ef72b0b5bcb8350        # v1.4.335, Apache-2.0 or MIT
get shaderc google/shaderc 73743588fe9c39f2f1c780a087d94afac691a189                    # v2025.4, Apache-2.0
echo "$dir/sdl/include:$dir/vulkan/include:$dir/shaderc/libshaderc/include"
