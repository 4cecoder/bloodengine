#!/usr/bin/env bash
# Everything a pull request must pass besides building and testing, in one command: tools/ci/static.sh [BASE]
# The same as GitHub runs. BASE is the commit the change is compared with for leaks; without it, where the branch left main.
set -uo pipefail
cd "$(dirname "$0")/../.."
failed=()
step() { echo "== $1"; shift; "$@" || failed+=("$*"); }
step "check scripts' own tests" python3 tools/ci/test_checks.py
step "FFI check's own tests" python3 tools/test_check_ffi.py
step "tools/new makes what passes" python3 tools/test_new.py
step "extern declarations against C" python3 tools/check_ffi.py
step "tests that need the human models" python3 tools/ci/models.py
step "layers, sizes and packages" python3 tools/ci/structure.py "${1:-}"
step "leaks" python3 tools/ci/leaks.py "${1:-}"
step "docs" python3 tools/docs/check.py
step "types" blood check --all-errors
# `check` compiles the tests with the rest, so a program that uses what only a test file defines passes it and does not build.
built=$(mktemp)
step "the game builds" blood build --release town.main -o "$built"
rm -f "$built"
step "lint and dead code" python3 tools/ci/lint.py
step "native code" tools/ci/native.sh
if [ "${#failed[@]}" != 0 ]; then printf 'FAILED: %s\n' "${failed[@]}"; exit 1; fi
echo "static: all passed"
