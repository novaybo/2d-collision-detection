#!/usr/bin/env python3
"""report/RAPOR.md ve README.md içindeki <!-- TABLO:AD --> ... <!-- /TABLO:AD --> bloklarını
measurements/*.csv dosyalarından yeniden üretir.

    python3 tools/report_tables.py          # RAPOR.md'yi yerinde günceller
    python3 tools/report_tables.py --print  # yalnızca tabloları yazdırır
"""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MEAS = ROOT / "measurements"
REPORT = ROOT / "report" / "RAPOR.md"
README = ROOT / "README.md"
NS = [1_000, 10_000, 100_000, 500_000, 1_000_000]


# ---------------------------------------------------------------- formatting
def tr_num(value: float, digits: int) -> str:
    text = f"{value:,.{digits}f}"
    return text.replace(",", "_").replace(".", ",").replace("_", ".")


def tr_int(value: float) -> str:
    return tr_num(round(value), 0)


def dur(sec: float, approx: bool = False) -> str:
    pre = "≈" if approx else ""
    if sec >= 7200:
        return f"{pre}{tr_num(sec / 3600, 1)} sa"
    if sec >= 120:
        return f"{pre}{tr_num(sec / 60, 1)} dk"
    if sec >= 1:
        return f"{pre}{tr_num(sec, 2)} s"
    if sec >= 0.01:
        return f"{pre}{tr_num(sec * 1e3, 1)} ms"
    return f"{pre}{tr_num(sec * 1e3, 2)} ms"


def ratio(x: float) -> str:
    if x >= 1000:
        return f"{tr_int(x)}×"
    if x >= 100:
        return f"{tr_num(x, 0)}×"
    return f"{tr_num(x, 1)}×"


def mb(kb: float) -> str:
    return f"{tr_num(kb / 1024, 1)} MB"


# ---------------------------------------------------------------- data
def load(name: str) -> dict:
    data = {"brute": {}, "hash": {}}
    with (MEAS / name).open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            data[row["mode"]][int(row["n"])] = row
    return data


def t(row) -> float:
    return float(row["mean_sec"])


def brute_time(series: dict, n: int) -> tuple[float, bool]:
    if n in series:
        return t(series[n]), False
    anchor = max(series)
    return t(series[anchor]) * (n / anchor) ** 2, True


# ---------------------------------------------------------------- tables
def table_sure(cpp, py) -> str:
    out = ["| N | C++ brute | C++ hash | Python brute | Python hash |",
           "|---:|---:|---:|---:|---:|"]
    for n in NS:
        cb, cbx = brute_time(cpp["brute"], n)
        pb, pbx = brute_time(py["brute"], n)
        out.append(f"| {tr_int(n)} | {dur(cb, cbx)} | {dur(t(cpp['hash'][n]))} | "
                   f"{dur(pb, pbx)} | {dur(t(py['hash'][n]))} |")
    reps = {m: sorted({int(r['repeats']) for d in (cpp, py) for r in d[m].values()}) for m in ("brute", "hash")}
    out.append("")
    out.append(f"Tekrar sayısı: hash {'/'.join(map(str, reps['hash']))}, brute force "
               f"{'/'.join(map(str, reps['brute']))}; `≈` = 100k ölçümünden O(N²) ekstrapolasyon.")
    return "\n".join(out)


def table_cpp(cpp) -> str:
    out = ["| N | C++ brute | C++ hash | Hash hızlanması | Aday testi (brute → hash) | Hash tepe RSS |",
           "|---:|---:|---:|---:|---:|---:|"]
    for n in NS:
        b, bx = brute_time(cpp["brute"], n)
        h = cpp["hash"][n]
        pairs = n * (n - 1) // 2
        cand = int(h["candidate_tests"])
        out.append(f"| {tr_int(n)} | {dur(b, bx)} | {dur(t(h))} | {'≈' if bx else ''}{ratio(b / t(h))} | "
                   f"{tr_int(pairs)} → {tr_int(cand)} ({ratio(pairs / cand)}) | {mb(int(h['peak_rss_kb']))} |")
    return "\n".join(out)


def table_oran(cpp, py) -> str:
    out = ["| N | Python / C++ (brute) | Python / C++ (hash) |", "|---:|---:|---:|"]
    for n in NS:
        b = ratio(t(py["brute"][n]) / t(cpp["brute"][n])) if n in py["brute"] and n in cpp["brute"] else "—"
        h = ratio(t(py["hash"][n]) / t(cpp["hash"][n]))
        out.append(f"| {tr_int(n)} | {b} | {h} |")
    return "\n".join(out)


def table_bellek(cpp, py) -> str:
    out = ["| N | C++ hash | Python hash | Python / C++ | Python yığını: şekiller | Python yığını: tur tepe |",
           "|---:|---:|---:|---:|---:|---:|"]
    for n in NS:
        c, p = cpp["hash"][n], py["hash"][n]
        ck, pk = int(c["peak_rss_kb"]), int(p["peak_rss_kb"])
        hs = mb(int(p["heap_shapes_kb"])) if p.get("heap_shapes_kb") else "—"
        hp = mb(int(p["heap_peak_kb"])) if p.get("heap_peak_kb") else "—"
        out.append(f"| {tr_int(n)} | {mb(ck)} | {mb(pk)} | {ratio(pk / ck)} | {hs} | {hp} |")
    brute = [n for n in NS if n in cpp["brute"] and n in py["brute"]]
    out.append("")
    out.append("Brute force modunda tepe bellek: " + "; ".join(
        f"{tr_int(n)}: C++ {mb(int(cpp['brute'][n]['peak_rss_kb']))}, "
        f"Python {mb(int(py['brute'][n]['peak_rss_kb']))}" for n in brute) + ".")
    return "\n".join(out)


def table_olcek(cpp, py) -> str:
    out = ["| N | Hash hızlanması (C++) | Hash hızlanması (Python) |", "|---:|---:|---:|"]
    for n in [1_000, 10_000, 100_000, 1_000_000]:
        cb, cbx = brute_time(cpp["brute"], n)
        pb, pbx = brute_time(py["brute"], n)
        c = ("≈" if cbx else "") + ratio(cb / t(cpp["hash"][n]))
        p = ("≈" if pbx else "") + ratio(pb / t(py["hash"][n]))
        out.append(f"| {tr_int(n)} | {c} | {p} |")
    return "\n".join(out)


def table_cpu(cpp, py) -> str:
    out = ["| N | Mod | C++ kullanıcı / sistem CPU | C++ CPU % | Python kullanıcı / sistem CPU | Python CPU % |",
           "|---:|---|---:|---:|---:|---:|"]
    for mode in ("hash", "brute"):
        for n in NS:
            if n not in cpp[mode] or n not in py[mode]:
                continue
            c, p = cpp[mode][n], py[mode][n]
            if not c.get("cpu_pct") or not p.get("cpu_pct"):
                continue
            out.append(
                f"| {tr_int(n)} | {mode} | {dur(float(c['cpu_user_sec']))} / {dur(float(c['cpu_sys_sec']))} | "
                f"%{tr_num(float(c['cpu_pct']), 1)} | {dur(float(p['cpu_user_sec']))} / "
                f"{dur(float(p['cpu_sys_sec']))} | %{tr_num(float(p['cpu_pct']), 1)} |")
    out.append("")
    out.append("CPU süreleri tüm tekrarların toplamıdır; CPU % = (kullanıcı + sistem) / duvar süresi. "
               "%100 = bir çekirdeğin tamamı (makinede 12 iş parçacığı vardır).")
    return "\n".join(out)


def table_isinma(py) -> str:
    out = ["| N | `import collision` | Sahne yükleme (dosya → nesneler) | İlk tur / ortalama (hash) |",
           "|---:|---:|---:|---:|"]
    for n in NS:
        r = py["hash"][n]
        out.append(f"| {tr_int(n)} | {dur(float(r['import_sec']))} | {dur(float(r['load_sec']))} | "
                   f"{dur(float(r['first_sec']))} / {dur(t(r))} |")
    return "\n".join(out)


def table_derleme() -> str:
    rows = {}
    with (MEAS / "build_times.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rows[(r["lang"], r["step"], r["config"])] = r
    cfgs = ["O0", "O2", "O3-native"]

    def cpp(step):
        return [dur(float(rows[("cpp", step, c)]["mean_sec"])) for c in cfgs]

    size = [f"{tr_num(int(rows[('cpp', 'clean_build', c)]['size_bytes']) / 1024, 0)} KB" for c in cfgs]
    py = lambda step, cfg: rows[("python", step, cfg)]  # noqa: E731
    out = ["| Adım | C++ (-O0) | C++ (-O2) | C++ (-O3 -march=native) | Python |",
           "|---|---:|---:|---:|---:|",
           f"| Temiz derleme (bench + test) | {' | '.join(cpp('clean_build'))} | "
           f"{dur(float(py('bytecode_compile', 'compileall')['mean_sec']))} (`compileall`) |",
           f"| Artımlı derleme (1 dosya değişti) | {' | '.join(cpp('incremental_build'))} | — (otomatik) |",
           f"| Çıktı boyutu (`collision_bench` / `.pyc`) | {' | '.join(size)} | "
           f"{tr_num(int(py('bytecode_compile', 'compileall')['size_bytes']) / 1024, 0)} KB |",
           f"| Yorumlayıcı başlangıcı | — | — | — | {dur(float(py('interpreter_start', 'bare')['mean_sec']))} |",
           f"| Süreç başlat + `import collision` (soğuk / sıcak) | — | — | — | "
           f"{dur(float(py('import', 'cold_no_pyc')['mean_sec']))} / {dur(float(py('import', 'warm_pyc')['mean_sec']))} |",
           "",
           "3 tekrar ortalaması; C++ tek iş parçacığıyla (`make -j1`) derlenmiştir."]
    return "\n".join(out)


def table_opt(py) -> str:
    rows = {}
    with (MEAS / "opt_levels.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rows[(r["opt"], r["mode"], int(r["n"]))] = float(r["mean_sec"])
    cases = [("Brute force, 10k", "brute", 10_000), ("Hash, 10k", "hash", 10_000),
             ("Hash, 1M", "hash", 1_000_000)]
    out = ["| Ölçüm | -O0 | -O2 | -O3 -march=native | Python |", "|---|---:|---:|---:|---:|"]
    for label, mode, n in cases:
        vals = [dur(rows[(o, mode, n)]) for o in ("O0", "O2", "O3")]
        out.append(f"| {label} | {' | '.join(vals)} | {dur(t(py[mode][n]))} |")
    return "\n".join(out)


def build() -> dict[str, str]:
    cpp = load("cpp_results.csv")
    py = load("python_results.csv")
    return {
        "CPP": table_cpp(cpp),
        "SURE": table_sure(cpp, py),
        "ORAN": table_oran(cpp, py),
        "BELLEK": table_bellek(cpp, py),
        "OLCEK": table_olcek(cpp, py),
        "CPU": table_cpu(cpp, py),
        "ISINMA": table_isinma(py),
        "DERLEME": table_derleme(),
        "OPT": table_opt(py),
    }


def main() -> None:
    tables = build()
    if "--print" in sys.argv:
        for name, body in tables.items():
            print(f"## {name}\n{body}\n")
        return
    for path in (REPORT, README):
        text = path.read_text(encoding="utf-8")
        done = 0
        for name, body in tables.items():
            pattern = re.compile(rf"(<!-- TABLO:{name} -->\n).*?(<!-- /TABLO:{name} -->)", re.S)
            text, count = pattern.subn(lambda m: m.group(1) + body + "\n" + m.group(2), text)
            if count > 1:
                raise SystemExit(f"{path.name}: TABLO:{name} birden fazla")
            done += count
        path.write_text(text, encoding="utf-8")
        print(f"{path.name}: {done} tablo güncellendi")


if __name__ == "__main__":
    main()
