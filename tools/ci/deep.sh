#!/usr/bin/env bash
# What takes too long for GitHub, for a machine of one's own before a release: long fuzzing, and which lines no test reaches.
set -euo pipefail
cd "$(dirname "$0")/../.."
blood test --fuzz "${1:-120s}" -k 'fuzz:'
tools/ci/opinions.sh coverage
