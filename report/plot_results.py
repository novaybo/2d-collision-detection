#!/usr/bin/env python3
"""Render the C++ benchmark results as SVG/PNG figures and an HTML dashboard.

Only the Python standard library is used. PNG conversion is optional and
requires `rsvg-convert`; the overview montage requires ImageMagick.

Usage:
    python3 report/plot_results.py
"""

from __future__ import annotations

import csv
import html
import math
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MEAS = ROOT / "measurements"
FIG = ROOT / "report" / "figures"

W, H = 1000, 620
FONT = "'DejaVu Sans', 'Segoe UI', sans-serif"
INK = "#1f2933"
MUTED = "#667085"
GRID = "#e4e7ec"
GRID_MINOR = "#f4f6f8"
PANEL = "#fcfcfd"
BORDER = "#cfd4dc"

C_BRUTE = "#d64545"
C_HASH = "#2b6cb0"
C_MEM = "#2f855a"
C_EXTRA = "#b7791f"
C_GRAY = "#98a2b3"

SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


# --------------------------------------------------------------------------
# formatting
# --------------------------------------------------------------------------

def tr_int(value: float) -> str:
    return f"{int(round(value)):,}".replace(",", ".")


def tr_dec(value: float, digits: int = 3) -> str:
    text = f"{value:.{digits}f}"
    if digits > 0:
        text = text.rstrip("0").rstrip(".")
    if text in ("", "-0"):
        text = "0"
    return text.replace(".", ",")


def seconds_tick(value: float) -> str:
    if value >= 1000:
        return tr_int(value)
    return tr_dec(value, 4)


def duration_label(seconds: float) -> str:
    if seconds >= 120:
        return f"{tr_dec(seconds / 60, 1)} dk"
    if seconds >= 1:
        return f"{tr_dec(seconds, 2)} s"
    if seconds >= 0.001:
        return f"{tr_dec(seconds * 1000, 1)} ms"
    return f"{tr_dec(seconds * 1_000_000, 0)} µs"


def mb_label(kb: int) -> str:
    return f"{tr_dec(kb / 1024.0, 1)} MB"


def speedup_label(value: float) -> str:
    if value >= 1000:
        return f"{tr_int(value)}×"
    if value >= 10:
        return f"{tr_dec(value, 1)}×"
    return f"{tr_dec(value, 1)}×"


def power10_label(value: float) -> str:
    exponent = int(round(math.log10(value)))
    return "10" + str(exponent).translate(SUP)


# --------------------------------------------------------------------------
# scales and ticks
# --------------------------------------------------------------------------

class LogScale:
    def __init__(self, lo: float, hi: float, p0: float, p1: float) -> None:
        self.lo = math.log10(lo)
        self.hi = math.log10(hi)
        self.p0 = p0
        self.p1 = p1

    def map(self, value: float) -> float:
        ratio = (math.log10(value) - self.lo) / (self.hi - self.lo)
        return self.p0 + ratio * (self.p1 - self.p0)


class LinearScale:
    def __init__(self, lo: float, hi: float, p0: float, p1: float) -> None:
        self.lo = lo
        self.hi = hi
        self.p0 = p0
        self.p1 = p1

    def map(self, value: float) -> float:
        ratio = (value - self.lo) / (self.hi - self.lo)
        return self.p0 + ratio * (self.p1 - self.p0)


def log_ticks(lo: float, hi: float, include_minor: bool = True):
    ticks = []
    for exponent in range(math.floor(math.log10(lo)) - 1,
                          math.ceil(math.log10(hi)) + 1):
        for mantissa in (1, 2, 5):
            value = mantissa * (10 ** exponent)
            if lo * 0.999 <= value <= hi * 1.001:
                major = mantissa == 1
                if major or include_minor:
                    ticks.append((value, major))
    seen = set()
    result = []
    for value, major in ticks:
        key = round(value, 12)
        if key in seen:
            continue
        seen.add(key)
        result.append((value, major))
    return result


def linear_ticks(lo: float, hi: float, target: int = 6):
    span = hi - lo
    raw = span / target
    magnitude = 10 ** math.floor(math.log10(raw))
    step = magnitude
    for candidate in (1, 2, 2.5, 5, 10):
        if raw <= candidate * magnitude:
            step = candidate * magnitude
            break
    value = math.ceil(lo / step) * step
    ticks = []
    while value <= hi + 1e-9:
        ticks.append((value, True))
        value += step
    return ticks


# --------------------------------------------------------------------------
# minimal SVG canvas
# --------------------------------------------------------------------------

class Svg:
    def __init__(self, width: int, height: int) -> None:
        self.width = width
        self.height = height
        self.parts: list[str] = []

    def raw(self, markup: str) -> None:
        self.parts.append(markup)

    def rect(self, x, y, w, h, fill="none", stroke="none", rx=0,
             opacity=1.0, width=1.0) -> None:
        self.raw(
            f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
            f'rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" '
            f'opacity="{opacity}"/>'
        )

    def line(self, x1, y1, x2, y2, stroke=INK, width=1.0, dash=None,
             opacity=1.0) -> None:
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        self.raw(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="{stroke}" stroke-width="{width}" opacity="{opacity}"'
            f'{extra}/>'
        )

    def polyline(self, points, stroke, width=2.6, dash=None, opacity=1.0) -> None:
        coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        self.raw(
            f'<polyline points="{coords}" fill="none" stroke="{stroke}" '
            f'stroke-width="{width}" stroke-linecap="round" '
            f'stroke-linejoin="round" opacity="{opacity}"{extra}/>'
        )

    def circle(self, cx, cy, radius, fill, stroke="none", width=1.0,
               opacity=1.0) -> None:
        self.raw(
            f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{radius}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{width}" opacity="{opacity}"/>'
        )

    def text(self, x, y, value, size=14, fill=INK, anchor="start",
             weight="normal", rotate=None, opacity=1.0) -> None:
        transform = f' transform="rotate({rotate} {x:.2f} {y:.2f})"' if rotate else ""
        self.raw(
            f'<text x="{x:.2f}" y="{y:.2f}" font-family="{FONT}" '
            f'font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}" opacity="{opacity}"{transform}>'
            f'{html.escape(str(value))}</text>'
        )

    def render(self) -> str:
        body = "\n".join(self.parts)
        return (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" '
            f'height="{self.height}" viewBox="0 0 {self.width} {self.height}">\n'
            f'<rect width="100%" height="100%" fill="#ffffff"/>\n'
            f'{body}\n</svg>\n'
        )

    def save(self, path: Path) -> None:
        path.write_text(self.render(), encoding="utf-8")


# --------------------------------------------------------------------------
# chart building blocks
# --------------------------------------------------------------------------

def draw_frame(svg: Svg, box, xs, ys, xticks, yticks, xlabel, ylabel,
               title, subtitle=None, xfmt=tr_int, yfmt=tr_dec,
               minor_x=True, minor_y=True) -> None:
    left, top, width, height = box
    right = left + width
    bottom = top + height

    svg.rect(left, top, width, height, fill=PANEL, stroke=BORDER)

    for value, major in xticks:
        if not major and not minor_x:
            continue
        x = xs.map(value)
        svg.line(x, top, x, bottom, GRID if major else GRID_MINOR, 1.0)
        if major:
            svg.text(x, bottom + 22, xfmt(value), 13, MUTED, "middle")

    for value, major in yticks:
        if not major and not minor_y:
            continue
        y = ys.map(value)
        svg.line(left, y, right, y, GRID if major else GRID_MINOR, 1.0)
        if major:
            svg.text(left - 12, y + 4, yfmt(value), 13, MUTED, "end")

    svg.text(left + width / 2, bottom + 56, xlabel, 15, INK, "middle")
    svg.text(left - 70, top + height / 2, ylabel, 15, INK, "middle",
             rotate=-90)
    svg.text(left, 36, title, 21, INK, "start", "bold")
    if subtitle:
        svg.text(left, 58, subtitle, 13, MUTED, "start")


def draw_series(svg: Svg, xs, ys, xscale, yscale, color, width=2.6,
                dash=None, markers=True, opacity=1.0):
    points = [(xscale.map(x), yscale.map(y)) for x, y in zip(xs, ys)]
    if len(points) > 1:
        svg.polyline(points, color, width, dash, opacity)
    if markers:
        for px, py in points:
            svg.circle(px, py, 4.2, color, "#ffffff", 1.4, opacity)
    return points


def draw_legend(svg: Svg, entries, x, y) -> None:
    row = 25
    box_w = max(len(label) for label, _, _ in entries) * 7.1 + 66
    box_h = len(entries) * row + 16
    svg.rect(x, y, box_w, box_h, fill="#ffffff", stroke=BORDER, rx=8,
             opacity=0.96)
    for index, (label, color, dash) in enumerate(entries):
        cy = y + 16 + index * row
        svg.line(x + 14, cy, x + 48, cy, color, 2.6, dash)
        svg.circle(x + 31, cy, 3.6, color, "#ffffff", 1.2)
        svg.text(x + 56, cy + 4, label, 12.5, INK, "start")


def callout(svg: Svg, x, y, text, color, anchor="start") -> None:
    width = len(text) * 7.0 + 16
    if anchor == "end":
        x0 = x - width
    elif anchor == "middle":
        x0 = x - width / 2
    else:
        x0 = x
    svg.rect(x0, y - 14, width, 21, fill="#ffffff", stroke=color, rx=5,
             opacity=0.96)
    svg.text(x0 + 8, y, text, 12.5, color, "start", "bold")


def draw_bar_chart(svg: Svg, box, categories, values, colors, value_labels,
                   title, subtitle, ylabel) -> None:
    left, top, width, height = box
    right = left + width
    bottom = top + height

    ymax = 10 ** math.ceil(math.log10(max(values) * 1.25))
    ymin = 1.0
    ys = LogScale(ymin, ymax, bottom, top)
    yticks = log_ticks(ymin, ymax, include_minor=True)

    svg.rect(left, top, width, height, fill=PANEL, stroke=BORDER)
    for value, major in yticks:
        y = ys.map(value)
        svg.line(left, y, right, y, GRID if major else GRID_MINOR, 1.0)
        if major:
            svg.text(left - 12, y + 4, tr_int(value), 13, MUTED, "end")

    slot = width / len(categories)
    bar_w = slot * 0.52
    base = ys.map(ymin)
    for index, (category, value, color, value_label) in enumerate(
            zip(categories, values, colors, value_labels)):
        cx = left + slot * (index + 0.5)
        bar_top = ys.map(value)
        svg.rect(cx - bar_w / 2, bar_top, bar_w, base - bar_top, fill=color,
                 rx=5, opacity=0.9)
        svg.text(cx, bar_top - 9, value_label, 13.5, color, "middle", "bold")
        for line_index, line in enumerate(category.split("\n")):
            svg.text(cx, bottom + 23 + line_index * 17, line, 12.5, MUTED,
                     "middle")

    svg.text(left + width / 2, bottom + 66, "Kaynak / N", 15, INK, "middle")
    svg.text(left - 70, top + height / 2, ylabel, 15, INK, "middle",
             rotate=-90)
    svg.text(left, 36, title, 21, INK, "start", "bold")
    svg.text(left, 58, subtitle, 13, MUTED, "start")


# --------------------------------------------------------------------------
# data
# --------------------------------------------------------------------------

def load_main():
    rows = list(csv.DictReader((MEAS / "cpp_results.csv").open(encoding="utf-8")))
    data = {"brute": {}, "hash": {}}
    for row in rows:
        n = int(row["n"])
        mode = row["mode"]
        data[mode][n] = {
            "time": float(row["mean_sec"]),
            "min": float(row["min_sec"]),
            "max": float(row["max_sec"]),
            "collisions": int(row["collisions"]),
            "candidates": int(row["candidate_tests"]),
            "rss_kb": int(row["peak_rss_kb"]),
            "cell": float(row["cell_size"]),
        }
    return data


def load_cell_sweep():
    rows = list(csv.DictReader((MEAS / "cell_sweep.csv").open(encoding="utf-8")))
    data: dict[int, dict[float, dict]] = {}
    for row in rows:
        n = int(row["n"])
        cell = float(row["cell_size"])
        data.setdefault(n, {})[cell] = {
            "time": float(row["mean_sec"]),
            "candidates": int(row["candidate_tests"]),
            "rss_kb": int(row["peak_rss_kb"]),
        }
    return data


# --------------------------------------------------------------------------
# figures
# --------------------------------------------------------------------------

def fig_time_vs_n(data, out: Path) -> None:
    brute = sorted(data["brute"].items())
    hashed = sorted(data["hash"].items())

    anchor_n, anchor = brute[-1]
    extrapolated = [
        (anchor_n, anchor["time"]),
        (500_000, anchor["time"] * (500_000 / anchor_n) ** 2),
        (1_000_000, anchor["time"] * (1_000_000 / anchor_n) ** 2),
    ]

    svg = Svg(W, H)
    box = (105, 95, 760, 430)
    xs = LogScale(800, 1.4e6, box[0], box[0] + box[2])
    ys = LogScale(1e-4, 1e4, box[1] + box[3], box[1])
    draw_frame(
        svg, box, xs, ys,
        log_ticks(800, 1.4e6, include_minor=False),
        log_ticks(1e-4, 1e4, include_minor=True),
        "Nesne sayısı (N)", "Süre (saniye, log ölçek)",
        "Çalışma süresi – nesne sayısı",
        "C++ · i5-12450H · 5 tekrar ortalaması · cellSize=16 · dünya=10√N",
        yfmt=seconds_tick,
    )

    draw_series(svg, [n for n, _ in extrapolated], [t for _, t in extrapolated],
                xs, ys, C_BRUTE, 2.2, "7 6", opacity=0.75)
    draw_series(svg, [n for n, _ in brute], [d["time"] for _, d in brute],
                xs, ys, C_BRUTE, 3.0)
    draw_series(svg, [n for n, _ in hashed], [d["time"] for _, d in hashed],
                xs, ys, C_HASH, 3.0)

    hash_last = hashed[-1][1]
    callout(svg, xs.map(1_000_000) - 12, ys.map(hash_last["time"]) - 18,
            "0,50 s", C_HASH, "end")
    callout(svg, xs.map(1_000_000) - 12, ys.map(extrapolated[-1][1]) + 24,
            "≈63 dk (ekstrapole)", C_BRUTE, "end")

    draw_legend(svg, [
        ("Spatial hash (ölçülen)", C_HASH, None),
        ("Brute force (ölçülen)", C_BRUTE, None),
        ("Brute force (O(N²) ekstrapolasyon)", C_BRUTE, "7 6"),
    ], box[0] + 18, box[1] + 18)

    svg.save(out)


def fig_memory_vs_n(data, out: Path) -> None:
    brute = sorted(data["brute"].items())
    hashed = sorted(data["hash"].items())

    svg = Svg(W, H)
    box = (105, 95, 760, 430)
    xs = LogScale(800, 1.4e6, box[0], box[0] + box[2])
    ys = LinearScale(0, 130, box[1] + box[3], box[1])
    draw_frame(
        svg, box, xs, ys,
        log_ticks(800, 1.4e6, include_minor=False),
        linear_ticks(0, 130, 6),
        "Nesne sayısı (N)", "Tepe bellek (MB)",
        "Tepe bellek kullanımı – nesne sayısı",
        "VmHWM / peak RSS · süreç başına ayrı ölçüm · brute 500k+ ölçülmedi",
        yfmt=lambda value: tr_dec(value, 0),
    )

    draw_series(svg, [n for n, _ in hashed], [d["rss_kb"] / 1024 for _, d in hashed],
                xs, ys, C_MEM, 3.0)
    draw_series(svg, [n for n, _ in brute], [d["rss_kb"] / 1024 for _, d in brute],
                xs, ys, C_BRUTE, 3.0)

    hash_last = hashed[-1][1]
    callout(svg, xs.map(1_000_000) - 12, ys.map(hash_last["rss_kb"] / 1024) - 18,
            mb_label(hash_last["rss_kb"]), C_MEM, "end")

    draw_legend(svg, [
        ("Spatial hash (tüm N)", C_MEM, None),
        ("Brute force (1k–100k)", C_BRUTE, None),
    ], box[0] + 18, box[1] + 18)

    svg.save(out)


def fig_speedup_vs_n(data, out: Path) -> None:
    brute = dict(data["brute"])
    hashed = sorted(data["hash"].items())
    anchor_n = max(brute)
    anchor_time = brute[anchor_n]["time"]

    measured = [(n, brute[n]["time"] / d["time"]) for n, d in hashed if n in brute]
    extrapolated = [
        (anchor_n, anchor_time / dict(hashed)[anchor_n]["time"]),
        (500_000, anchor_time * (500_000 / anchor_n) ** 2 / dict(hashed)[500_000]["time"]),
        (1_000_000, anchor_time * (1_000_000 / anchor_n) ** 2 / dict(hashed)[1_000_000]["time"]),
    ]

    svg = Svg(W, H)
    box = (105, 95, 760, 430)
    xs = LogScale(800, 1.4e6, box[0], box[0] + box[2])
    ys = LogScale(1, 10_000, box[1] + box[3], box[1])
    draw_frame(
        svg, box, xs, ys,
        log_ticks(800, 1.4e6, include_minor=False),
        log_ticks(1, 10_000, include_minor=True),
        "Nesne sayısı (N)", "Hızlanma (×, log ölçek)",
        "Hash'in brute force'a göre hızlanması",
        "Ölçülen: 1k–100k · O(N²) ekstrapolasyon: 500k–1M",
        yfmt=tr_int,
    )

    draw_series(svg, [n for n, _ in extrapolated], [v for _, v in extrapolated],
                xs, ys, C_EXTRA, 2.2, "7 6", opacity=0.8)
    draw_series(svg, [n for n, _ in measured], [v for _, v in measured],
                xs, ys, C_EXTRA, 3.0)

    callout(svg, xs.map(100_000) + 12, ys.map(measured[-1][1]) + 30,
            "1.714× (ölçüldü)", C_EXTRA, "start")
    callout(svg, xs.map(1_000_000) - 12, ys.map(extrapolated[-1][1]) - 18,
            "≈7.551×", C_EXTRA, "end")

    draw_legend(svg, [
        ("Ölçülen hızlanma", C_EXTRA, None),
        ("O(N²) ekstrapolasyon", C_EXTRA, "7 6"),
    ], box[0] + 18, box[1] + 18)

    svg.save(out)


def fig_candidates_vs_n(data, out: Path) -> None:
    hashed = sorted(data["hash"].items())

    svg = Svg(W, H)
    box = (115, 95, 750, 430)
    xs = LogScale(800, 1.4e6, box[0], box[0] + box[2])
    ys = LogScale(1e3, 1e12, box[1] + box[3], box[1])
    draw_frame(
        svg, box, xs, ys,
        log_ticks(800, 1.4e6, include_minor=False),
        log_ticks(1e3, 1e12, include_minor=False),
        "Nesne sayısı (N)", "Aday çift sayısı (log ölçek)",
        "Narrow-phase'e giden aday çift sayısı",
        "Brute force tüm çiftleri dener; spatial hash yalnızca komşu hücreleri",
        yfmt=power10_label,
    )

    brute_n = [n for n, _ in hashed]
    brute_candidates = [n * (n - 1) // 2 for n in brute_n]
    hash_candidates = [d["candidates"] for _, d in hashed]

    draw_series(svg, brute_n, brute_candidates, xs, ys, C_BRUTE, 3.0)
    draw_series(svg, brute_n, hash_candidates, xs, ys, C_HASH, 3.0)

    callout(svg, xs.map(1_000_000) - 12, ys.map(brute_candidates[-1]) + 26,
            "≈500 milyar çift", C_BRUTE, "end")
    callout(svg, xs.map(1_000_000) - 12, ys.map(hash_candidates[-1]) - 20,
            "2,06 milyon (243.119× az)", C_HASH, "end")

    draw_legend(svg, [
        ("Brute force adayları", C_BRUTE, None),
        ("Spatial hash adayları", C_HASH, None),
    ], box[0] + 18, box[1] + 18)

    svg.save(out)


def _cell_ticks():
    return [(value, True) for value in (1, 2, 4, 8, 16, 32, 64)]


def fig_cell_time(cell_data, out: Path) -> None:
    svg = Svg(W, H)
    box = (105, 95, 760, 430)
    xs = LogScale(0.9, 70, box[0], box[0] + box[2])
    ys = LogScale(0.015, 1.5, box[1] + box[3], box[1])
    draw_frame(
        svg, box, xs, ys, _cell_ticks(),
        [(v, True) for v in (0.02, 0.05, 0.1, 0.2, 0.5, 1.0)],
        "Hücre boyutu (cellSize)", "Süre (saniye, log ölçek)",
        "Hücre boyutunun süreye etkisi",
        "Aynı sahne, yalnızca cellSize değişiyor · log-log",
        xfmt=lambda value: tr_int(value),
        yfmt=lambda value: tr_dec(value, 3),
    )

    for n, color in ((100_000, C_HASH), (1_000_000, C_EXTRA)):
        series = sorted(cell_data[n].items())
        draw_series(svg, [cell for cell, _ in series],
                    [d["time"] for _, d in series], xs, ys, color, 3.0)

    callout(svg, xs.map(16), ys.map(cell_data[100_000][16.0]["time"]) - 20,
            "optimum", C_HASH, "middle")

    draw_legend(svg, [
        ("N = 100.000", C_HASH, None),
        ("N = 1.000.000", C_EXTRA, None),
    ], box[0] + 18, box[1] + 18)

    svg.save(out)


def fig_cell_memory(cell_data, out: Path) -> None:
    svg = Svg(W, H)
    box = (105, 95, 760, 430)
    xs = LogScale(0.9, 70, box[0], box[0] + box[2])
    ys = LinearScale(0, 270, box[1] + box[3], box[1])
    draw_frame(
        svg, box, xs, ys, _cell_ticks(), linear_ticks(0, 270, 6),
        "Hücre boyutu (cellSize)", "Tepe bellek (MB)",
        "Hücre boyutunun belleğe etkisi",
        "Küçük hücre = daha çok boş hücre = daha çok bellek",
        xfmt=lambda value: tr_int(value),
        yfmt=lambda value: tr_dec(value, 0),
    )

    for n, color in ((100_000, C_HASH), (1_000_000, C_EXTRA)):
        series = sorted(cell_data[n].items())
        draw_series(svg, [cell for cell, _ in series],
                    [d["rss_kb"] / 1024 for _, d in series], xs, ys, color, 3.0)

    draw_legend(svg, [
        ("N = 100.000", C_HASH, None),
        ("N = 1.000.000", C_EXTRA, None),
    ], box[0] + 18, box[1] + 18)

    svg.save(out)


def fig_literature(out: Path) -> None:
    categories = [
        "Bu proje\n1.000",
        "Shendriks\n1.000",
        "Bu proje\n10.000",
        "Raduacg\n10.000",
        "CST Solution\n10.000",
    ]
    values = [7.47, 4.76, 213.6, 130.4, 58.7]
    labels = ["7,5×", "4,8×", "213,6×", "≈130×", "58,7×"]
    colors = [C_HASH, C_GRAY, C_HASH, C_GRAY, C_GRAY]

    svg = Svg(W, H)
    box = (105, 95, 760, 430)
    draw_bar_chart(
        svg, box, categories, values, colors, labels,
        "Literatürle hızlanma oranı karşılaştırması",
        "Farklı dil, donanım ve yoğunluk · yalnızca oran kıyaslanabilir",
        "Hızlanma (×, log ölçek)",
    )
    svg.save(out)


# --------------------------------------------------------------------------
# dashboard
# --------------------------------------------------------------------------

def build_dashboard(figures: list[tuple[str, str, str]], data, out: Path) -> None:
    hashed = sorted(data["hash"].items())
    brute = dict(data["brute"])
    last_n, last = hashed[-1]
    speedup = brute[max(brute)]["time"] * (last_n / max(brute)) ** 2 / last["time"]

    cards = [
        ("1M nesne · hash", f"{duration_label(last['time'])}"),
        ("1M · tahmini hızlanma", speedup_label(speedup)),
        ("1M · aday azaltma", "243.119×"),
        ("1M · tepe bellek", mb_label(last["rss_kb"])),
    ]
    card_html = "\n".join(
        f'<div class="card"><div class="label">{html.escape(label)}</div>'
        f'<div class="big">{html.escape(value)}</div></div>'
        for label, value in cards
    )

    figure_html = []
    for filename, title, caption in figures:
        svg_markup = (FIG / filename).read_text(encoding="utf-8")
        svg_markup = svg_markup.split("?>", 1)[-1]
        figure_html.append(
            f'<figure><h2>{html.escape(title)}</h2>{svg_markup}'
            f'<figcaption>{html.escape(caption)}</figcaption></figure>'
        )

    document = f"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>2B Çarpışma Tespiti Motoru — Deney Görselleri</title>
<style>
  :root {{ color-scheme: light; }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 40px 24px; background: #f2f5f9; color: #1f2933;
    font-family: 'DejaVu Sans', 'Segoe UI', system-ui, sans-serif;
  }}
  .wrap {{ max-width: 1180px; margin: 0 auto; }}
  h1 {{ font-size: 32px; margin: 0 0 8px; letter-spacing: -0.02em; }}
  .lead {{ color: #667085; max-width: 900px; line-height: 1.6; margin: 0 0 28px; }}
  .cards {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 16px; margin-bottom: 28px;
  }}
  .card {{
    background: #fff; border: 1px solid #d0d5dd; border-radius: 14px;
    padding: 18px 20px; box-shadow: 0 1px 2px rgba(16, 24, 40, 0.04);
  }}
  .card .label {{ color: #667085; font-size: 13px; margin-bottom: 6px; }}
  .card .big {{ color: #2b6cb0; font-size: 27px; font-weight: 700; }}
  figure {{
    background: #fff; border: 1px solid #d0d5dd; border-radius: 16px;
    padding: 18px; margin: 0 0 26px;
    box-shadow: 0 1px 2px rgba(16, 24, 40, 0.04);
  }}
  figure h2 {{ font-size: 18px; margin: 0 0 10px; }}
  figure svg {{ width: 100%; height: auto; display: block; }}
  figcaption {{ color: #667085; font-size: 14px; line-height: 1.55; margin-top: 10px; }}
  .note {{
    background: #fff; border-left: 4px solid #b7791f; border-radius: 10px;
    padding: 16px 20px; color: #475467; line-height: 1.6; font-size: 14px;
  }}
  code {{ background: #eef2f6; padding: 1px 6px; border-radius: 5px; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>2B Çarpışma Tespiti Motoru — Deney Görselleri</h1>
  <p class="lead">
    C++ implementasyonunun ölçümleri. Tüm grafikler
    <code>measurements/cpp_results.csv</code> ve
    <code>measurements/cell_sweep.csv</code> dosyalarından üretilir.
    Ortam: Intel i5-12450H, 7,5 GiB RAM, Omarchy / Linux 7.2.14,
    g++ 16.2.1 (<code>-O3 -march=native</code>), 5 tekrar ortalaması.
  </p>
  <div class="cards">{card_html}</div>
  {"".join(figure_html)}
  <div class="note">
    <strong>Yorumlarken dikkat:</strong> Mutlak süreler dil, donanım, sahne
    yoğunluğu ve nesne boyutlarından etkilenir. Grafiklerdeki asıl bulgu
    <em>oranlar ve ölçekleme eğilimi</em>: brute force O(N²) büyürken spatial
    hash yaklaşık doğrusal kalıyor. 500k–1M brute force değerleri O(N²)
    ekstrapolasyonudur; 100k'ya kadar ölçülmüştür.
  </div>
</div>
</body>
</html>
"""
    out.write_text(document, encoding="utf-8")


# --------------------------------------------------------------------------
# export helpers
# --------------------------------------------------------------------------

def to_png(svg_path: Path) -> Path | None:
    if not shutil.which("rsvg-convert"):
        return None
    png_path = svg_path.with_suffix(".png")
    subprocess.run(
        ["rsvg-convert", "-w", "1600", "-o", str(png_path), str(svg_path)],
        check=False,
    )
    return png_path if png_path.exists() else None


def montage(paths: list[Path], out: Path) -> None:
    tool = shutil.which("magick") or shutil.which("montage")
    if not tool:
        return
    command = [tool]
    if tool.endswith("magick"):
        command.append("montage")
    command += [str(path) for path in paths]
    command += ["-tile", "2x2", "-geometry", "+24+24", "-background", "#f2f5f9",
                str(out)]
    subprocess.run(command, check=False)


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------

def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    data = load_main()
    cell_data = load_cell_sweep()

    figures = [
        ("fig1_time_vs_n.svg", "Çalışma süresi – nesne sayısı",
         "Brute force O(N²) büyürken spatial hash yaklaşık doğrusal kalıyor. "
         "1M nesnede 0,50 s; brute force'un aynı boyutta ~63 dakika sürmesi bekleniyor."),
        ("fig2_memory_vs_n.svg", "Tepe bellek kullanımı – nesne sayısı",
         "Hash tablosu N ile doğrusal büyüyor; 1M nesnede ~116 MB. "
         "Brute force yalnızca şekilleri tuttuğu için çok daha hafif."),
        ("fig3_speedup_vs_n.svg", "Hash'in brute force'a göre hızlanması",
         "Hızlanma N ile büyüyor: 1k'da 7,5×, 100k'da 1.714×, "
         "1M'de ekstrapolasyonla ~7.551×."),
        ("fig4_candidates_vs_n.svg", "Narrow-phase aday çift sayısı",
         "1M nesnede brute force 500 milyar çift denerken spatial hash "
         "~2,06 milyon aday üretiyor (243.119× az)."),
        ("fig5_cell_time.svg", "Hücre boyutunun süreye etkisi",
         "Küçük hücre adayları azaltıyor ama hash tablosu yükünü artırıyor. "
         "Bu seyrek sahnede 16 en iyi denge."),
        ("fig6_cell_memory.svg", "Hücre boyutunun belleğe etkisi",
         "Hücre küçüldükçe boş hücre ve vector sayısı arttığı için bellek "
         "kullanımı belirgin biçimde yükseliyor."),
        ("fig7_literature.svg", "Literatürle hızlanma oranı karşılaştırması",
         "Farklı dil, donanım ve yoğunluklar; mutlak süreler değil oranlar "
         "kıyaslanabilir. Ayrıntılı tablo README'de."),
    ]

    generated = []
    for filename, _, _ in figures:
        path = FIG / filename
        generated.append(path)

    fig_time_vs_n(data, FIG / "fig1_time_vs_n.svg")
    fig_memory_vs_n(data, FIG / "fig2_memory_vs_n.svg")
    fig_speedup_vs_n(data, FIG / "fig3_speedup_vs_n.svg")
    fig_candidates_vs_n(data, FIG / "fig4_candidates_vs_n.svg")
    fig_cell_time(cell_data, FIG / "fig5_cell_time.svg")
    fig_cell_memory(cell_data, FIG / "fig6_cell_memory.svg")
    fig_literature(FIG / "fig7_literature.svg")

    build_dashboard(figures, data, FIG / "dashboard.html")

    pngs = []
    for path in generated:
        png = to_png(path)
        if png:
            pngs.append(png)
    montage(pngs[:4], FIG / "overview.png")

    print(f"{len(generated)} SVG üretildi: {FIG}")
    if pngs:
        print(f"{len(pngs)} PNG üretildi")
    if (FIG / "overview.png").exists():
        print(f"Özet görsel: {FIG / 'overview.png'}")
    print(f"Dashboard: {FIG / 'dashboard.html'}")


if __name__ == "__main__":
    main()
