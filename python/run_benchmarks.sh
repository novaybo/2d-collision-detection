#!/usr/bin/env bash
#
# Python benchmark taraması → measurements/python_results.csv
# cpp/run_benchmarks.sh ile aynı düzen: her (N, mod) ayrı süreçte çalışır,
# böylece VmHWM o koşuya aittir. Sahneler C++'tan CDW1 olarak dışa aktarılır
# ve çarpışma sayısı C++ ile karşılaştırılır (--expect).
#
# Ortam değişkenleri:
#   COUNTS="1000 10000 ..."   nesne sayıları
#   REPEAT=5                  hash modu tekrar sayısı
#   BRUTE_REPEAT=3            brute modu tekrar sayısı
#   BRUTE_MAX=10000           bu N'nin üstünde O(N^2) çalıştırılmaz
#   PYTHON=python3            yorumlayıcı (ör. pypy3)
#   CSV=...                   çıktı dosyası
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"

PYTHON="${PYTHON:-python3}"
BIN="$ROOT_DIR/cpp/build/collision_bench"
CSV="${CSV:-$ROOT_DIR/measurements/python_results.csv}"
REPEAT="${REPEAT:-5}"
BRUTE_REPEAT="${BRUTE_REPEAT:-3}"
BRUTE_MAX="${BRUTE_MAX:-10000}"
COUNTS="${COUNTS:-1000 10000 100000 500000 1000000}"

if [[ ! -x "$BIN" ]]; then
    echo "C++ benchmark binary not found (needed for scene export): $BIN" >&2
    echo "build it first: make -C \"$ROOT_DIR/cpp\"" >&2
    exit 1
fi

mkdir -p "$(dirname "$CSV")" "$ROOT_DIR/data"
rm -f "$CSV"

for n in $COUNTS; do
    world="$ROOT_DIR/data/world_$n.bin"
    if [[ ! -f "$world" ]]; then
        echo "-- exporting $world --"
        "$BIN" --n "$n" --mode hash --repeat 1 --quiet --export "$world"
    fi
    # C++ ile parite: aynı sahnede C++'ın bulduğu çarpışma sayısı.
    expect="$("$BIN" --n "$n" --mode hash --repeat 1 | sed -n 's/.*collisions=\([0-9]*\).*/\1/p')"

    echo "== hash n=$n (expect $expect) =="
    "$PYTHON" "$SCRIPT_DIR/benchmark.py" --world "$world" --mode hash \
        --repeat "$REPEAT" --heap --expect "$expect" --csv "$CSV"

    if (( n <= BRUTE_MAX )); then
        echo "== brute n=$n =="
        "$PYTHON" "$SCRIPT_DIR/benchmark.py" --world "$world" --mode brute \
            --repeat "$BRUTE_REPEAT" --expect "$expect" --csv "$CSV"
    else
        echo "-- brute n=$n skipped (BRUTE_MAX=$BRUTE_MAX) --"
    fi
done

echo "CSV written to $CSV"
