#!/usr/bin/env python3
"""Derleme / hazırlık süresi ölçümü → measurements/build_times.csv

C++ (derlenen dil):
  * temiz derleme (-O0, -O2, -O3 -march=native), tek iş parçacığı (-j1)
  * artımlı derleme: tek bir .cpp dosyası değiştiğinde
  * çıktı binary boyutu
Python (yorumlanan dil):
  * bytecode derleme (compileall, .pyc üretimi)
  * soğuk import (.pyc yokken) ve sıcak import (.pyc varken)
  * çıplak yorumlayıcı başlangıcı (referans)

Her ölçüm REPEAT (varsayılan 3) kez yapılır; duvar süresi ve alt süreçlerin
CPU süresi (user+sys) kaydedilir.

    python3 tools/measure_build_times.py
"""

from __future__ import annotations

import os
import platform
import resource
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CPP = ROOT / "cpp"
PY = ROOT / "python"
OUT = ROOT / "measurements" / "build_times.csv"
REPEAT = int(os.environ.get("REPEAT", "3"))
TARGETS = ["collision_bench", "collision_tests"]

OPT_LEVELS = {
    "O0": "-O0 -std=c++17 -Wall -Wextra -Wpedantic",
    "O2": "-O2 -std=c++17 -Wall -Wextra -Wpedantic",
    "O3-native": "-O3 -march=native -std=c++17 -Wall -Wextra -Wpedantic",
}


def timed(cmd: list[str], cwd: Path, env: dict | None = None) -> tuple[float, float]:
    """(duvar süresi, alt süreç CPU süresi) döndürür."""
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    start = time.perf_counter()
    subprocess.run(cmd, cwd=cwd, env=env, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    wall = time.perf_counter() - start
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = (after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime)
    return wall, cpu


def row(lang, step, config, samples, size=""):
    walls = [w for w, _ in samples]
    cpus = [c for _, c in samples]
    mean = statistics.mean(walls)
    print(f"{lang:6} {step:18} {config:10} mean={mean:8.4f}s "
          f"min={min(walls):.4f} max={max(walls):.4f} cpu={statistics.mean(cpus):.4f}s {size}")
    return (f"{lang},{step},{config},{len(walls)},{mean:.6f},{min(walls):.6f},"
            f"{max(walls):.6f},{statistics.mean(cpus):.6f},{size}")


def cpp_rows() -> list[str]:
    rows = []
    for name, flags in OPT_LEVELS.items():
        with tempfile.TemporaryDirectory(prefix=f"build-{name}-") as tmp:
            build = Path(tmp)
            make = ["make", "-j1", f"BUILD_DIR={build}", f"CXXFLAGS={flags}"]
            targets = [str(build / t) for t in TARGETS]

            clean = []
            for _ in range(REPEAT):
                shutil.rmtree(build, ignore_errors=True)
                clean.append(timed(make + targets, CPP))
            size = (build / "collision_bench").stat().st_size
            rows.append(row("cpp", "clean_build", name, clean, size))

            incr = []
            for _ in range(REPEAT):
                (CPP / "src" / "circle.cpp").touch()
                incr.append(timed(make + targets, CPP))
            rows.append(row("cpp", "incremental_build", name, incr, size))
    return rows


def py_rows() -> list[str]:
    rows = []
    py = sys.executable
    env = dict(os.environ, PYTHONPATH=str(PY), PYTHONDONTWRITEBYTECODE="")
    sources = sorted(PY.glob("collision/*.py")) + [PY / "benchmark.py"]
    src_bytes = sum(p.stat().st_size for p in sources)

    def wipe():
        for cache in PY.rglob("__pycache__"):
            shutil.rmtree(cache, ignore_errors=True)

    compile_samples = []
    for _ in range(REPEAT):
        wipe()
        compile_samples.append(timed(
            [py, "-m", "compileall", "-q", "-f", str(PY / "collision"), str(PY / "benchmark.py")],
            ROOT, env))
    pyc_bytes = sum(p.stat().st_size for p in PY.rglob("*.pyc"))
    rows.append(row("python", "bytecode_compile", "compileall", compile_samples, pyc_bytes))

    bare = [timed([py, "-c", "pass"], ROOT, env) for _ in range(REPEAT)]
    rows.append(row("python", "interpreter_start", "bare", bare))

    cold = []
    for _ in range(REPEAT):
        wipe()
        cold.append(timed([py, "-c", "import collision"], ROOT, env))
    rows.append(row("python", "import", "cold_no_pyc", cold, src_bytes))

    warm = [timed([py, "-c", "import collision"], ROOT, env) for _ in range(REPEAT)]
    rows.append(row("python", "import", "warm_pyc", warm, pyc_bytes))
    return rows


def main() -> None:
    print(f"{platform.processor() or platform.machine()} · {sys.version.split()[0]} · REPEAT={REPEAT}")
    gxx = subprocess.run(["g++", "--version"], capture_output=True, text=True).stdout.splitlines()[0]
    print(gxx)
    rows = ["lang,step,config,repeats,mean_sec,min_sec,max_sec,cpu_sec,size_bytes"]
    rows += cpp_rows()
    rows += py_rows()
    OUT.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"→ {OUT}")


if __name__ == "__main__":
    main()
