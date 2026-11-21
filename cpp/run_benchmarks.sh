#!/usr/bin/env bash
#
# Runs the C++ benchmark sweep and appends rows to a CSV file.
# Each (N, mode) pair runs in its own process so VmHWM reflects that run.
#
# Environment overrides:
#   COUNTS="1000 10000 ..."   object counts
#   REPEAT=3                  runs per mode
#   BRUTE_MAX=10000           skip O(N^2) above this N
#   BIN=...                   benchmark binary
#   CSV=...                   output file
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"

BIN="${BIN:-$ROOT_DIR/cpp/build/collision_bench}"
CSV="${CSV:-$ROOT_DIR/measurements/cpp_results.csv}"
REPEAT="${REPEAT:-3}"
BRUTE_MAX="${BRUTE_MAX:-10000}"
COUNTS="${COUNTS:-1000 10000 100000 500000 1000000}"

if [[ ! -x "$BIN" ]]; then
    echo "benchmark binary not found: $BIN" >&2
    echo "build it first: make -C \"$ROOT_DIR/cpp\"" >&2
    exit 1
fi

mkdir -p "$(dirname "$CSV")"
rm -f "$CSV"

for n in $COUNTS; do
    echo "== hash n=$n =="
    "$BIN" --n "$n" --mode hash --repeat "$REPEAT" --csv "$CSV"

    if (( n <= BRUTE_MAX )); then
        echo "== brute n=$n =="
        "$BIN" --n "$n" --mode brute --repeat "$REPEAT" --csv "$CSV"
    else
        echo "-- brute n=$n skipped (BRUTE_MAX=$BRUTE_MAX) --"
    fi
done

echo "CSV written to $CSV"
