#!/usr/bin/env bash
# The C that isn't Objective-C, compiled with strict warnings as errors and read by clang's analyzer: tools/ci/native.sh
# Without the system's Vulkan or SDL3 headers, vulkan.c and the sound and window code stand aside for their stand-ins, and would pass
# unread: with NEED_HEADERS=1, as on GitHub, that is a failure. EXTRA_INCLUDE names more folders of headers, with : between.
set -euo pipefail
cd "$(dirname "$0")/../.."
cc=${CC:-clang}
# Which compiler, for when GitHub's finds what yours does not: the analyzer differs from one version to the next.
"$cc" --version | head -1
flags=(-std=gnu11 -Wall -Wextra -Wshadow -Wformat=2 -Wundef -Wvla -Wstrict-prototypes -Werror)
extra=()
IFS=: read -ra more <<< "${EXTRA_INCLUDE:-}"
for d in "${more[@]+"${more[@]}"}"; do extra+=(-isystem "$d"); done
flags+=("${extra[@]+"${extra[@]}"}")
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
    report=$("$cc" -std=gnu11 "${extra[@]+"${extra[@]}"}" --analyze -Xanalyzer -analyzer-werror \
        -Xanalyzer -analyzer-disable-checker=unix.Errno -Xanalyzer -analyzer-output=text "$f" -o /dev/null 2>&1) || { echo "$report"; exit 1; }
done
# What a card can't be made to do on demand is tried with stand-ins for its calls. Without the headers there is nothing to try.
if [ "$(uname)" != Darwin ] && echo '#include <vulkan/vulkan_core.h>
#include <shaderc/shaderc.h>' | "$cc" "${flags[@]}" -E -x c - > /dev/null 2>&1; then
    bin=$(mktemp)
    trap 'rm -f "$bin"' EXIT
    "$cc" -std=gnu11 "${extra[@]+"${extra[@]}"}" engine/gfx/native/map_test.c engine/gfx/native/msl.c -o "$bin" -lm -ldl -lpthread
    "$bin"
fi
echo "native: ${#files[@]} files, no warnings"
