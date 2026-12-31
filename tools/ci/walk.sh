#!/usr/bin/env bash
# Builds and runs two things as a player would: two machines that must agree to the bit on every system, and the game, walked through
# the hospital by a script.
set -euo pipefail
cd "$(dirname "$0")/../.."
out=$(mktemp -d); trap 'rm -rf "$out"' EXIT
blood run --release loopback_demo.main | tee "$out/agree.txt"
[ "$(grep -c 12142581969140745543 "$out/agree.txt")" = 2 ] || { echo "the two machines don't agree"; exit 1; }
blood build --release town.main -o "$out/town"
"$out/town" --script assets/scripts/first_visit.txt
