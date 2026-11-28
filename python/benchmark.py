#!/usr/bin/env python3
"""Python çarpışma motoru benchmark'ı (C++: cpp/app/benchmark.cpp).

C++'ın ``--export`` ile yazdığı CDW1 sahnesini okur; böylece iki dil birebir
aynı girdiyi işler. CSV şeması C++ ile aynı sütunlarla başlar, sonuna
Python'a özgü ısınma/bellek sütunları eklenir.

    python3 python/benchmark.py --world data/world_10000.bin --mode both --repeat 3
"""

from __future__ import annotations

import time

_T_IMPORT0 = time.perf_counter()
import argparse  # noqa: E402
import os  # noqa: E402
import platform  # noqa: E402
import resource  # noqa: E402
import sys  # noqa: E402
import tracemalloc  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from collision import CollisionEngine, auto_world_size, load_world  # noqa: E402

IMPORT_SEC = time.perf_counter() - _T_IMPORT0

CSV_HEADER = (
    "n,mode,repeats,mean_sec,min_sec,max_sec,collisions,candidate_tests,"
    "peak_rss_kb,rss_kb,cell_size,world_size,seed,compiler,"
    "first_sec,load_sec,import_sec,heap_shapes_kb,heap_peak_kb,"
    "cpu_user_sec,cpu_sys_sec,cpu_pct"
)


def read_memory_kb() -> tuple[int, int]:
    """/proc/self/status → (VmHWM, VmRSS). C++ ile aynı kaynak."""
    peak = rss = 0
    try:
        with open("/proc/self/status", encoding="ascii") as fh:
            for line in fh:
                if line.startswith("VmHWM:"):
                    peak = int(line.split()[1])
                elif line.startswith("VmRSS:"):
                    rss = int(line.split()[1])
    except OSError:
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak, rss


def interpreter_name() -> str:
    impl = platform.python_implementation()
    return f"{impl.lower()} {platform.python_version()}"


def run_mode(engine: CollisionEngine, mode: str, repeat: int):
    times: list[float] = []
    collisions = 0
    ru0 = resource.getrusage(resource.RUSAGE_SELF)
    for _ in range(repeat):
        start = time.perf_counter()
        if mode == "hash":
            collisions = engine.for_each_broad_phase()
        else:
            collisions = engine.for_each_brute_force()
        times.append(time.perf_counter() - start)
    ru1 = resource.getrusage(resource.RUSAGE_SELF)
    cpu = (ru1.ru_utime - ru0.ru_utime, ru1.ru_stime - ru0.ru_stime)
    if mode == "hash":
        candidates = engine.last_candidate_tests
    else:
        n = len(engine)
        candidates = n * (n - 1) // 2
    return times, collisions, candidates, cpu


def measure_heap(world: Path, cell: float, mode: str) -> tuple[int, int]:
    """tracemalloc ile Python yığını: (şekiller yüklendikten sonra, tur tepe)."""
    tracemalloc.start()
    shapes = load_world(world)
    engine = CollisionEngine(cell)
    engine.add_shapes(shapes)
    del shapes
    after_load, _ = tracemalloc.get_traced_memory()
    tracemalloc.reset_peak()
    if mode == "hash":
        engine.for_each_broad_phase()
    else:
        engine.for_each_brute_force()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return after_load // 1024, peak // 1024


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--world", required=True, type=Path, help="CDW1 sahne dosyası")
    p.add_argument("--mode", choices=("brute", "hash", "both"), default="both")
    p.add_argument("--repeat", type=int, default=3)
    p.add_argument("--cell", type=float, default=16.0)
    p.add_argument("--seed", type=int, default=12345, help="yalnızca CSV etiketi")
    p.add_argument("--csv", type=Path)
    p.add_argument("--verify", action="store_true", help="brute ve hash çift kümelerini karşılaştır")
    p.add_argument("--expect", type=int, help="beklenen çarpışma sayısı (C++ ile parite)")
    p.add_argument("--heap", action="store_true",
                   help="ayrı bir turda tracemalloc ile Python yığınını ölç (zamanlamayı etkilemez)")
    p.add_argument("--quiet", action="store_true")
    args = p.parse_args()

    if args.repeat < 1:
        p.error("--repeat must be >= 1")

    t0 = time.perf_counter()
    shapes = load_world(args.world)
    engine = CollisionEngine(args.cell)
    engine.add_shapes(shapes)
    del shapes
    load_sec = time.perf_counter() - t0
    n = len(engine)

    if not args.quiet:
        print(f"[load] n={n} import={IMPORT_SEC * 1e3:.1f}ms load={load_sec:.3f}s "
              f"({interpreter_name()})")

    if args.verify:
        brute = sorted(engine.detect_brute_force())
        hashed = sorted(engine.detect_broad_phase())
        ok = brute == hashed
        print(f"[verify] n={n} brute_pairs={len(brute)} hash_pairs={len(hashed)} "
              f"{'OK' if ok else 'MISMATCH'}")
        if not ok:
            return 2

    modes = ["brute", "hash"] if args.mode == "both" else [args.mode]
    status = 0
    for mode in modes:
        times, collisions, candidates, (cpu_user, cpu_sys) = run_mode(engine, mode, args.repeat)
        cpu_pct = 100.0 * (cpu_user + cpu_sys) / sum(times) if sum(times) > 0 else 0.0
        peak_kb, rss_kb = read_memory_kb()
        mean = sum(times) / len(times)
        heap_shapes = heap_peak = ""
        if args.heap:
            hs, hp = measure_heap(args.world, args.cell, mode)
            heap_shapes, heap_peak = str(hs), str(hp)

        if not args.quiet:
            extra = f" heap_shapes={int(heap_shapes) / 1024:.1f}MB heap_peak={int(heap_peak) / 1024:.1f}MB" if args.heap else ""
            print(f"[{mode}] n={n} repeats={args.repeat} mean={mean:.6f}s min={min(times):.6f}s "
                  f"max={max(times):.6f}s first={times[0]:.6f}s collisions={collisions} "
                  f"candidates={candidates} peak={peak_kb / 1024:.1f}MB rss={rss_kb / 1024:.1f}MB "
                  f"cpu={cpu_pct:.1f}%{extra}")

        if args.expect is not None and collisions != args.expect:
            print(f"[parity] {mode}: expected {args.expect} collisions, got {collisions}", file=sys.stderr)
            status = 3

        if args.csv:
            need_header = not args.csv.exists() or args.csv.stat().st_size == 0
            with args.csv.open("a", encoding="utf-8") as fh:
                if need_header:
                    fh.write(CSV_HEADER + "\n")
                fh.write(
                    f"{n},{mode},{args.repeat},{mean:.6f},{min(times):.6f},{max(times):.6f},"
                    f"{collisions},{candidates},{peak_kb},{rss_kb},{args.cell:.3f},"
                    f"{auto_world_size(n):.3f},{args.seed},{interpreter_name()},"
                    f"{times[0]:.6f},{load_sec:.6f},{IMPORT_SEC:.6f},{heap_shapes},{heap_peak},"
                    f"{cpu_user:.6f},{cpu_sys:.6f},{cpu_pct:.1f}\n"
                )
    return status


if __name__ == "__main__":
    sys.exit(main())
