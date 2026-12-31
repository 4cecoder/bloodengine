#!/usr/bin/env bash
# The C that isn't Objective-C, compiled with strict warnings as errors and read by clang's analyzer: tools/ci/native.sh
# Without the system's Vulkan or SDL3 headers, vulkan.c and the sound and window code stand aside for their stand-ins, and would pass
# unread: with NEED_HEADERS=1, as on GitHub, that is a failure. SDL_INCLUDE names a folder that has SDL3/ in it.
set -euo pipefail
cd "$(dirname "$0")/../.."
cc=${CC:-clang}
flags=(--no-default-config -std=gnu11 -Wall -Wextra -Wshadow -Wformat=2 -Wundef -Wvla -Wstrict-prototypes -Werror)
[ -z "${SDL_INCLUDE:-}" ] || flags+=(-isystem "$SDL_INCLUDE")
if [ "$(uname)" = Darwin ]; then
    files=(engine/sound/native/shim.c engine/sound/native/probe_mac.c engine/gfx/native/probe_mac.c)
    headers=()
else
    files=(engine/gfx/native/vulkan.c engine/gfx/native/msl.c engine/gfx/native/none.c engine/sound/native/sdl.c engine/sound/native/none.c)
    headers=(vulkan/vulkan_core.h shaderc/shaderc.h SDL3/SDL.h)
fi
files+=(apps/town/native/live.c engine/props_timing/test_mode.c)
for h in "${headers[@]+"${headers[@]}"}"; do
    if ! echo "#include <$h>" | "$cc" "${flags[@]}" -E -x c - > /dev/null 2>&1; then
        echo "native: $h is not here, so the code that needs it is not read"
        [ "${NEED_HEADERS:-0}" = 0 ] || exit 1
    fi
done
for f in "${files[@]}"; do
    "$cc" "${flags[@]}" -c "$f" -o /dev/null
    # unix.Errno warns of any call made before errno is looked at, in code that never looks at it.
    report=$("$cc" --no-default-config -std=gnu11 ${SDL_INCLUDE:+-isystem "$SDL_INCLUDE"} --analyze -Xanalyzer -analyzer-werror \
        -Xanalyzer -analyzer-disable-checker=unix.Errno -Xanalyzer -analyzer-output=text "$f" -o /dev/null 2>&1) || { echo "$report"; exit 1; }
done
echo "native: ${#files[@]} files, no warnings"
