#!/usr/bin/env bash
# Everything a pull request must pass besides building and testing, in one command: tools/ci/static.sh [BASE]
# The same as GitHub runs. BASE is the commit the change is compared with for leaks; without it, where the branch left main.
set -uo pipefail
cd "$(dirname "$0")/../.."
out=$(mktemp -d); trap 'rm -rf "$out"' EXIT
names=()
# The steps run in a few lines side by side, each line's one after another. What each says is kept and shown in the order below,
# as soon as it and all before it are done, so it reads as if they had run in turn.
step() {
    names+=("$1")
    local n=${#names[@]}; shift
    printf '%s\n' "$*" > "$out/$n.command"
    queue+=("$n")
}
line() { # runs the steps queued so far, in turn, behind the others
    local steps=("${queue[@]}"); queue=()
    ( for n in "${steps[@]}"; do
        eval "$(cat "$out/$n.command")" > "$out/$n.log" 2>&1; echo $? > "$out/$n.code"
      done ) &
}
queue=()
base=${1:-}
# Quick ones.
step "check scripts' own tests" python3 tools/ci/test_checks.py
step "FFI check's own tests" python3 tools/test_check_ffi.py
step "speed gate's own rules" python3 tools/perf/gate.py --test
step "extern declarations against C" python3 tools/check_ffi.py
step "tests that need the human models" python3 tools/ci/models.py
step "layers, sizes and packages" python3 tools/ci/structure.py '"$base"'
step "commands in HARNESS.md" python3 tools/ci/commands.py
step "leaks" python3 tools/ci/leaks.py '"$base"'
step "docs" python3 tools/docs/check.py
line
# Blood keeps one store for the folder, so what reads it goes in turn. `check` compiles the tests with the rest, so a program that
# uses what only a test file defines passes it and does not build.
step "types" blood check --all-errors
step "the game builds" blood build --release town.main -o '"$out/town"'
step "lint and dead code" python3 tools/ci/lint.py
line
# Works in a folder of its own.
step "tools/new makes what passes" python3 tools/test_new.py
line
step "native code" tools/ci/native.sh
line
failed=()
for n in $(seq 1 ${#names[@]}); do
    until [ -f "$out/$n.code" ]; do sleep 0.2; done
    echo "== ${names[$((n - 1))]}"
    cat "$out/$n.log"
    [ "$(cat "$out/$n.code")" = 0 ] || failed+=("${names[$((n - 1))]}")
done
wait
if [ "${#failed[@]}" != 0 ]; then printf 'FAILED: %s\n' "${failed[@]}"; exit 1; fi
echo "static: all passed"
