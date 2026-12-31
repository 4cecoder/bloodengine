#!/usr/bin/env bash
# Runs the release tests and fails if one of them neither passed nor skipped for want of the human models:
#   tools/ci/tests.sh quick      all but those tagged "slow" (what a pull request runs)
#   tools/ci/tests.sh all        every one (before anything is published, and on the maintainers' Mac)
#   tools/ci/tests.sh PART OF    one part of all, whole packages dealt out by weight, so that every test is in exactly one part
# A test that takes over 5 seconds carries @tag("slow").
set -euo pipefail
cd "$(dirname "$0")/../.."
what=${1:-all}
list=$(mktemp); log=$(mktemp); trap 'rm -f "$list" "$log"' EXIT
args=(--release) some=()
[ "$what" != quick ] || some=(--skip-tag slow)
args+=("${some[@]+"${some[@]}"}")
blood test --list "${some[@]+"${some[@]}"}" > "$list" 2>&1 || { tail -20 "$list"; exit 1; }
if [ "$what" = quick ] || [ "$what" = all ]; then
    name=$what
    want=$(grep -ac ' (depth ' "$list") || { tail -20 "$list"; echo "no tests listed"; exit 1; }
    echo "$name: $want tests"
else
    of=$2 name="part $1 of $2"
    # A line a package: its weight (tests, times how slow they are), its number of tests, its name. The apps are one package each.
    mine=$(grep -a ' (depth ' "$list" | sed -E 's/^ *//' | grep -oE '^((be|rio)\.)?[a-z_0-9]+\.' | sort | uniq -c \
        | awk '{ w = $1; if ($2 == "town." || $2 == "be.crowd.") w *= 8; else if ($2 == "be.core.") w /= 4; print w, $1, $2 }' | sort -k1,1rn -k3,3 \
        | awk -v part="$what" -v of="$of" '{ best = 1; for (i = 2; i <= of; i++) if (load[i] + 0 < load[best] + 0) best = i; load[best] += $1; if (best == part) print $2, $3 }')
    [ -n "$mine" ] || { echo "nothing in $name"; exit 0; }
    want=$(awk '{ n += $1 } END { print n }' <<< "$mine")
    while read -r _ package; do args+=(-k "$package"); done <<< "$mine"
    echo "$name: $want tests in ${mine//$'\n'/, }"
fi
code=0; blood test "${args[@]}" 2>&1 | tee "$log" || code=$?
passed=$(grep -ao 'passed=[0-9]*' "$log" | tail -1 | cut -d= -f2) || passed=0
skipped=$(grep -ao 'skipped=[0-9]*' "$log" | tail -1 | cut -d= -f2) || skipped=0
# The human models are too big for the repository. Tests that need them may skip where they aren't, saying so; nothing else may skip.
excused=0; [ -e assets/human ] || excused=$(grep -ac 'skip cases=1: needs assets/human' "$log") || excused=0
if [ "$code" != 0 ] || [ "$skipped" -gt "$excused" ] || [ $((passed + skipped)) -lt "$want" ]; then
    echo "$name FAILED: $passed passed, $skipped skipped ($excused for want of the human models), of $want"; exit 1
fi
echo "$name passed $passed of $want; $skipped skipped, as the human models aren't in the repository"
