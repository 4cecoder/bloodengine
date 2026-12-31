#!/usr/bin/env bash
# Runs one part of the release tests: tools/ci/tests.sh PART OF. Whole packages are dealt out by weight, so that every test is in exactly
# one part whatever is added later. Fails if a test it was dealt neither passed nor skipped for want of the human models.
set -euo pipefail
cd "$(dirname "$0")/../.."
part=$1 of=$2
list=$(mktemp); log=$(mktemp); trap 'rm -f "$list" "$log"' EXIT
blood test --list > "$list" 2>&1 || { tail -20 "$list"; exit 1; }
# A line a package: its weight (tests, times how slow they are), its number of tests, its name. The apps are one package each.
mine=$(grep -a ' (depth ' "$list" | sed -E 's/^ *//' | grep -oE '^((be|rio)\.)?[a-z_0-9]+\.' | sort | uniq -c \
    | awk '{ w = $1; if ($2 == "town." || $2 == "be.crowd.") w *= 8; else if ($2 == "be.core.") w /= 4; print w, $1, $2 }' | sort -k1,1rn -k3,3 \
    | awk -v part="$part" -v of="$of" '{ best = 1; for (i = 2; i <= of; i++) if (load[i] + 0 < load[best] + 0) best = i; load[best] += $1; if (best == part) print $2, $3 }')
[ -n "$mine" ] || { echo "nothing in part $part of $of"; exit 0; }
want=$(awk '{ n += $1 } END { print n }' <<< "$mine")
args=(); while read -r _ name; do args+=(-k "$name"); done <<< "$mine"
echo "part $part of $of: $want tests in ${mine//$'\n'/, }"
code=0; blood test --release "${args[@]}" 2>&1 | tee "$log" || code=$?
passed=$(grep -ao 'passed=[0-9]*' "$log" | tail -1 | cut -d= -f2) || passed=0
skipped=$(grep -ao 'skipped=[0-9]*' "$log" | tail -1 | cut -d= -f2) || skipped=0
# The human models are too big for the repository. Tests that need them may skip where they aren't, saying so; nothing else may skip.
excused=0; [ -e assets/human ] || excused=$(grep -ac 'skip cases=1: needs assets/human' "$log") || excused=0
if [ "$code" != 0 ] || [ "$skipped" -gt "$excused" ] || [ $((passed + skipped)) -lt "$want" ]; then
    echo "part $part FAILED: $passed passed, $skipped skipped ($excused for want of the human models), dealt $want"; exit 1
fi
echo "part $part passed $passed of $want; $skipped skipped, as the human models aren't in the repository"
