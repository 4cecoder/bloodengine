#!/usr/bin/env bash
# Other people's tools as a second opinion, each at one commit: tools/ci/opinions.sh scanner|bindgen|coverage
# Weekly on GitHub and never failing a change: what they say is advice, to be checked against the code. Each is fetched into out/tools
# and built from its source there; nothing is installed. Read a new commit's source before moving a pin.
set -euo pipefail
cd "$(dirname "$0")/../.."
# On GitHub outside the checkout: the scanner reads the whole folder, and would count itself against us.
tools=${TOOLS:-${RUNNER_TEMP:-$PWD/out}/tools}
mkdir -p "$tools"
get() { # folder repository commit
    [ -d "$tools/$1" ] && return
    git init -q "$tools/$1"
    git -C "$tools/$1" fetch -q --depth 1 "https://github.com/$2.git" "$3"
    git -C "$tools/$1" -c advice.detachedHead=false checkout -q FETCH_HEAD
}
case ${1:-} in
scanner) # hashgraph-online/blood-scanner, Apache-2.0: secrets, workflows, native code.
    get blood-scanner hashgraph-online/blood-scanner 8d88548c8d17bdd02855e939833bd81e50a76ce6
    (cd "$tools/blood-scanner" && blood build --release -o "$tools/bin-scanner" blood_scanner_cli.main)
    "$tools/bin-scanner" scan . ;;
bindgen) # DiegoCraft26/blood-bindgen, MIT: extern declarations against C as clang reads it. Metal and AudioToolbox need a Mac.
    get blood-bindgen DiegoCraft26/blood-bindgen 975364ad13737a968ad59ed95fbde62d03cb2ba0
    major=$("${CC:-clang}" -dumpversion | cut -d. -f1)
    # It asks the first clang on the PATH for its headers, which must be the library's own.
    PATH=$(dirname "$(readlink -f "$(command -v "${CC:-clang}")")"):$PATH
    case $major in # libclang's Python side, from LLVM's own source, must be the library's version.
        18) get llvm-18 llvm/llvm-project 3b5b5c1ec4a3095ab096dd780e84d7ab81f3d7ff ;;
        22) get llvm-22 llvm/llvm-project ca7933e47d3a3451d81e72ac174dcb5aa28b59d1 ;;
        *) echo "bindgen: no pin for clang $major's bindings"; exit 1 ;;
    esac
    lib=
    for f in "/usr/lib/llvm-$major/lib"/libclang{,-"$major"}.so{,.1} "/usr/lib/llvm/$major/lib64/libclang.so"; do
        if [ -e "$f" ]; then lib=$f; break; fi
    done
    [ -n "$lib" ] || lib=$(ldconfig -p | awk -v v="libclang-$major.so" '!f && index($1, v) == 1 { f = $NF } END { print f }')
    [ -n "$lib" ] || { echo "bindgen: no libclang $major here"; exit 1; }
    run() {
        echo "== $1 against $2"
        python3 -I -c 'import importlib.metadata, sys
source, bindings, lib = sys.argv[1:4]
sys.argv[1:4] = []
sys.path[:0] = [source, bindings]
importlib.metadata.version = lambda name: "0.7.0"  # run from source, so there is no installed record of it
from clang import cindex
cindex.Config.set_library_file(lib)
from blood_bindgen.cli import main
sys.exit(main())' "$tools/blood-bindgen/src" "$tools/llvm-$major/clang/bindings/python" "$lib" check "$1" "$2" --format text || failed=1
    }
    # GitHub's machine has no Vulkan or SDL3 headers, and code that stands aside for want of them is counted "unchecked".
    if [ -n "${RUNNER_TEMP:-}" ]; then
        CPATH=$(tools/ci/headers.sh "$tools/headers")
        export CPATH
    fi
    failed=0
    run engine/gfx/native/vulkan.c engine/gfx/gfx.blood
    run engine/gfx/native/none.c engine/gfx/gfx.blood
    run engine/sound/native/sdl.c engine/sound/speaker.blood
    run apps/town/native/live.c apps/town/live.blood
    run engine/props_timing/test_mode.c engine/props_timing/mode_tests.blood
    exit "$failed" ;;
coverage) # gothammm/bloodwork, MIT: which lines of the readers no test reaches.
    get bloodwork gothammm/bloodwork 64d0f8ae65b8fe1141298f7d316a8340973706ba
    (cd "$tools/bloodwork" && blood build --release -o "$tools/bin-bloodwork" .)
    for p in net state traffic; do "$tools/bin-bloodwork" --test "engine/$p" "engine/$p"; done ;;
*) echo "which? scanner, bindgen or coverage"; exit 2 ;;
esac
