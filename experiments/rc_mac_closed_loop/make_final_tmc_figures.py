#!/usr/bin/env python3
"""Generate final TMC-style figures for the RC-MAC manuscript.

The script uses existing controlled-residual and NS3Factory timing-replay CSVs.
It does not synthesize packet outcomes or fabricate a complete WOA robustness
matrix.
"""

from __future__ import annotations

import argparse
import csv
import html
import math
import os
import shutil
import subprocess
import tempfile
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from statistics import mean
from xml.etree import ElementTree as ET


FONT = "Times New Roman, Times, serif"
BLACK = "#111111"
GRAY = "#6b6b6b"
LIGHT = "#d8d8d8"
BLUE = "#1f5a8a"
RED = "#a43a32"
GREEN = "#3f6b3a"
PURPLE = "#6a4a8a"
ORANGE = "#a35d1b"

SCHEME_LABEL = {
    "nominal": "Nominal",
    "fixed_guard": "Fixed",
    "link_level": "Link-level",
    "tail_only": "Tail-only",
    "covariance_only": "Cov-only",
    "full_rc_mac_max_tail": "Full RC-MAC",
    "equal_slot_constrained": "Equal-slot",
    "one_opportunity_constrained": "One-opportunity",
}

SHORT_SCHEME_LABEL = {
    "nominal": "Nom.",
    "fixed_guard": "Fixed",
    "link_level": "Link",
    "tail_only": "Tail",
    "covariance_only": "Cov",
    "full_rc_mac_max_tail": "Full",
    "equal_slot_constrained": "Equal",
    "one_opportunity_constrained": "One",
}

MODEL_LABEL = {
    "independent_gaussian": "Ind.",
    "positively_correlated": "Pos.",
    "bursty_positive": "Burst",
    "heavy_tailed": "Heavy",
    "negatively_correlated": "Neg.",
    "single_outlier": "Out.",
    "zero": "Zero",
}

TOPOLOGY_LABEL = {
    "chain": "Chain",
    "mesh": "Mesh",
    "local_cluster": "Cluster",
}

COLORS = [BLACK, BLUE, RED, GREEN, PURPLE, ORANGE, GRAY]
MARKERS = ["circle", "square", "triangle", "diamond", "down", "cross", "circle"]
HATCHES = ["", "4 2", "", "2 2", "1 2", "6 3", ""]


@dataclass
class FigureRecord:
    order: int
    svg: str
    pdf: str
    png: str
    source_csv: str
    caption: str
    data_dirs: str
    script: str
    controlled_residual: str
    ns3_timing_replay: str
    true_woa_mismatch: str
    packet_outcome: str
    manuscript_use: str
    section_vi_position: str


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    keys: list[str] = []
    for row in rows:
        for key in row:
            if key not in keys:
                keys.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def f(row: dict[str, str], key: str, default: float = math.nan) -> float:
    try:
        raw = row.get(key, "")
        if raw in {"", "nan", "NaN", None}:
            return default
        return float(raw)
    except (TypeError, ValueError):
        return default


def finite(values: list[float]) -> list[float]:
    return [v for v in values if math.isfinite(v)]


def avg(values: list[float]) -> float:
    values = finite(values)
    return mean(values) if values else math.nan


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def text(x: float, y: float, value: str, size: float = 8.5, anchor: str = "middle", weight: str = "normal") -> str:
    return (
        f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" '
        f'font-family="{FONT}" font-size="{size:g}" font-weight="{weight}" fill="{BLACK}">{esc(value)}</text>'
    )


def line(x1: float, y1: float, x2: float, y2: float, color: str = BLACK, width: float = 0.8, dash: str = "") -> str:
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{color}" stroke-width="{width:g}"{dash_attr}/>'


def rect(x: float, y: float, w: float, h: float, fill: str = "#ffffff", stroke: str = BLACK, width: float = 0.8) -> str:
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{width:g}"/>'


def circle(x: float, y: float, r: float = 4.0, fill: str = "#ffffff", stroke: str = BLACK, width: float = 1.0) -> str:
    return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{width:g}"/>'


def marker(x: float, y: float, color: str, shape: str = "circle") -> str:
    if shape == "square":
        return rect(x - 3.2, y - 3.2, 6.4, 6.4, "#ffffff", color, 1.15)
    if shape == "triangle":
        return f'<path d="M {x:.2f} {y-4:.2f} L {x-4:.2f} {y+3.2:.2f} L {x+4:.2f} {y+3.2:.2f} Z" fill="#ffffff" stroke="{color}" stroke-width="1.15"/>'
    if shape == "down":
        return f'<path d="M {x:.2f} {y+4:.2f} L {x-4:.2f} {y-3.2:.2f} L {x+4:.2f} {y-3.2:.2f} Z" fill="#ffffff" stroke="{color}" stroke-width="1.15"/>'
    if shape == "diamond":
        return f'<path d="M {x:.2f} {y-4.3:.2f} L {x+4.3:.2f} {y:.2f} L {x:.2f} {y+4.3:.2f} L {x-4.3:.2f} {y:.2f} Z" fill="#ffffff" stroke="{color}" stroke-width="1.15"/>'
    if shape == "cross":
        return line(x - 3.8, y - 3.8, x + 3.8, y + 3.8, color, 1.2) + line(x - 3.8, y + 3.8, x + 3.8, y - 3.8, color, 1.2)
    return circle(x, y, 3.3, "#ffffff", color, 1.15)


def polyline(points: list[tuple[float, float]], color: str, width: float = 1.35, dash: str = "") -> str:
    pts = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width:g}"{dash_attr}/>'


def scale(v: float, lo: float, hi: float, a: float, b: float) -> float:
    if not math.isfinite(v):
        return (a + b) / 2.0
    if hi <= lo:
        return (a + b) / 2.0
    return a + (v - lo) * (b - a) / (hi - lo)


def nice_ticks(lo: float, hi: float, count: int = 5) -> tuple[float, float, list[float]]:
    if not math.isfinite(lo) or not math.isfinite(hi) or hi <= lo:
        lo, hi = 0.0, 1.0
    span = hi - lo
    raw = span / max(count - 1, 1)
    power = 10 ** math.floor(math.log10(raw)) if raw > 0 else 1.0
    frac = raw / power
    if frac <= 1.5:
        step = power
    elif frac <= 3:
        step = 2 * power
    elif frac <= 7:
        step = 5 * power
    else:
        step = 10 * power
    start = math.floor(lo / step) * step
    end = math.ceil(hi / step) * step
    ticks = []
    cur = start
    while cur <= end + 0.5 * step:
        ticks.append(round(cur, 10))
        cur += step
    return start, end, ticks


def tick_label(v: float) -> str:
    if abs(v) < 1e-12:
        return "0"
    if abs(v) >= 100:
        return f"{v:.0f}"
    if abs(v) >= 10:
        return f"{v:.1f}".rstrip("0").rstrip(".")
    if abs(v) >= 1:
        return f"{v:.2f}".rstrip("0").rstrip(".")
    return f"{v:.3f}".rstrip("0").rstrip(".")


def axes(parts: list[str], x: float, y: float, w: float, h: float, y_label: str, x_label: str, y_min: float, y_max: float) -> tuple[callable, callable, float, float]:
    y_min, y_max, y_ticks = nice_ticks(y_min, y_max)
    parts.append(rect(x, y, w, h, "none", BLACK, 0.8))
    for tick in y_ticks:
        yy = scale(tick, y_min, y_max, y + h, y)
        parts.append(line(x - 3.5, yy, x, yy, BLACK, 0.65))
        parts.append(line(x, yy, x + w, yy, "#eeeeee", 0.45))
        parts.append(text(x - 6, yy + 2.8, tick_label(tick), 7.3, "end"))
    if y_label:
        parts.append(
            f'<text x="{x-39:.2f}" y="{y+h/2:.2f}" transform="rotate(-90 {x-39:.2f} {y+h/2:.2f})" '
            f'text-anchor="middle" font-family="{FONT}" font-size="8.6" fill="{BLACK}">{esc(y_label)}</text>'
        )
    if x_label:
        parts.append(text(x + w / 2, y + h + 27, x_label, 8.6))
    return (
        lambda v, lo=0.0, hi=1.0: scale(v, lo, hi, x, x + w),
        lambda v: scale(v, y_min, y_max, y + h, y),
        y_min,
        y_max,
    )


def write_svg(path: Path, width: int, height: int, parts: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        *parts,
        "</svg>",
        "",
    ]
    path.write_text("\n".join(payload), encoding="utf-8")


def export_pdf_png(svg_path: Path, width: int, height: int) -> tuple[bool, bool]:
    chrome = find_chrome()
    if not chrome:
        return False, False
    html_path = svg_path.with_suffix(".html")
    pdf_path = svg_path.with_suffix(".pdf")
    png_path = svg_path.with_suffix(".png")
    svg_uri = svg_path.resolve().as_uri()
    html_doc = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<style>@page{{size:{width}px {height}px;margin:0}}html,body{{margin:0;width:{width}px;height:{height}px;background:white}}"
        f"img{{display:block;width:{width}px;height:{height}px}}</style></head>"
        f"<body><img src='{svg_uri}'></body></html>"
    )
    html_path.write_text(html_doc, encoding="utf-8")
    ok_pdf = False
    ok_png = False
    with tempfile.TemporaryDirectory(prefix="rcmac_chrome_") as profile:
        common = [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={profile}",
        ]
        pdf_cmd = common + [f"--print-to-pdf={str(pdf_path.resolve())}", str(html_path.resolve())]
        try:
            subprocess.run(pdf_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
            ok_pdf = pdf_path.exists() and pdf_path.stat().st_size > 0
        except Exception:
            ok_pdf = False
        shot_cmd = common + [
            f"--window-size={width},{height}",
            f"--screenshot={str(png_path.resolve())}",
            str(html_path.resolve()),
        ]
        try:
            subprocess.run(shot_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
            ok_png = png_path.exists() and png_path.stat().st_size > 0
        except Exception:
            ok_png = False
    try:
        html_path.unlink()
    except OSError:
        pass
    return ok_pdf, ok_png


def find_chrome() -> str | None:
    candidates = [
        os.environ.get("CHROME"),
        shutil.which("chrome.exe"),
        shutil.which("chrome"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    return None


def group_avg(rows: list[dict[str, str]], keys: tuple[str, ...], value_key: str, scale_value: float = 1.0, filters: dict[str, str] | None = None) -> dict[tuple[str, ...], float]:
    groups: dict[tuple[str, ...], list[float]] = defaultdict(list)
    for row in rows:
        if filters and any(row.get(k) != v for k, v in filters.items()):
            continue
        groups[tuple(row[k] for k in keys)].append(f(row, value_key) * scale_value)
    return {key: avg(values) for key, values in groups.items()}


def draw_legend(parts: list[str], items: list[tuple[str, str, str, str]], x: float, y: float, row_h: float = 14.0) -> None:
    for idx, (label, color, shape, dash) in enumerate(items):
        yy = y + idx * row_h
        parts.append(line(x, yy, x + 18, yy, color, 1.15, dash))
        parts.append(marker(x + 9, yy, color, shape))
        parts.append(text(x + 24, yy + 3, label, 7.4, "start"))


def fig1_scenario(out: Path) -> tuple[list[dict[str, object]], int, int]:
    width, height = 430, 235
    parts: list[str] = []
    source: list[dict[str, object]] = []
    panels = [
        ("Chain", 28, 30, [(0, 0.10, 0.50), (1, 0.32, 0.50), (2, 0.54, 0.50), (3, 0.76, 0.50), (4, 0.92, 0.50)], [(0, 1), (1, 2), (2, 3), (3, 4)], [(0, 2), (2, 4)]),
        ("Mesh", 28, 112, [(0, 0.18, 0.20), (1, 0.48, 0.16), (2, 0.78, 0.24), (3, 0.25, 0.70), (4, 0.55, 0.64), (5, 0.84, 0.76)], [(0, 1), (1, 2), (0, 3), (1, 3), (1, 4), (2, 4), (3, 4), (4, 5), (2, 5)], [(0, 4), (1, 5)]),
        ("Cluster", 238, 70, [(0, 0.50, 0.18), (1, 0.25, 0.44), (2, 0.50, 0.48), (3, 0.74, 0.43), (4, 0.34, 0.75), (5, 0.66, 0.75)], [(0, 1), (0, 2), (0, 3), (1, 2), (2, 3), (1, 4), (3, 5), (4, 5)], [(1, 3), (4, 5)]),
    ]
    panel_w, panel_h = 165, 70
    for pidx, (name, px, py, nodes, links, reuse) in enumerate(panels):
        parts.append(text(px, py - 10, f"({chr(97+pidx)}) {name}", 8.5, "start", "bold"))
        for u, v in links:
            x1 = px + nodes[u][1] * panel_w
            y1 = py + nodes[u][2] * panel_h
            x2 = px + nodes[v][1] * panel_w
            y2 = py + nodes[v][2] * panel_h
            parts.append(line(x1, y1, x2, y2, "#666666", 0.75))
            source.append({"item": "link", "topology": name, "u": u, "v": v, "reuse_pair": 0})
        for u, v in reuse:
            x1 = px + nodes[u][1] * panel_w
            y1 = py + nodes[u][2] * panel_h
            x2 = px + nodes[v][1] * panel_w
            y2 = py + nodes[v][2] * panel_h
            parts.append(line(x1, y1, x2, y2, RED, 1.0, "4 2"))
            source.append({"item": "reuse_pair", "topology": name, "u": u, "v": v, "reuse_pair": 1})
        for nid, nx, ny in nodes:
            x = px + nx * panel_w
            y = py + ny * panel_h
            parts.append(circle(x, y, 6.1, "#ffffff", BLUE, 1.05))
            parts.append(text(x, y + 3, str(nid + 1), 7.2))
            source.append({"item": "node", "topology": name, "node": nid + 1, "x_norm": nx, "y_norm": ny})
    parts.append(line(248, 205, 268, 205, RED, 1.0, "4 2"))
    parts.append(text(274, 208, "same-slot reuse candidate", 7.4, "start"))
    write_svg(out, width, height, parts)
    return source, width, height


def fig2_residual(out: Path, chars: list[dict[str, str]], ctrl_chars: list[dict[str, str]]) -> tuple[list[dict[str, object]], int, int]:
    width, height = 460, 245
    parts: list[str] = []
    source: list[dict[str, object]] = []
    mismatch_order = ["aligned", "seasonal", "spatial", "compound"]
    residual_p95 = group_avg(chars, ("mismatch_label",), "abs_delay_residual_p95_s", 1000.0)
    nlos = group_avg(chars, ("mismatch_label",), "nlos_fraction", 100.0)
    ray = group_avg(chars, ("mismatch_label",), "ray_delay_spread_p95_s", 1.0)
    x0, y0, w, h = 58, 24, 150, 150
    _, y_pos, _, _ = axes(parts, x0, y0, w, h, "residual p95 (ms)", "", 0.0, 3.0)
    step = w / len(mismatch_order)
    for i, label in enumerate(mismatch_order):
        value = residual_p95.get((label,), 0.0)
        bx = x0 + i * step + step * 0.24
        bw = step * 0.52
        by = y_pos(value)
        parts.append(rect(bx, by, bw, y0 + h - by, "#ffffff", COLORS[i + 1], 1.0))
        parts.append(text(bx + bw / 2, y0 + h + 11, label[:4].title(), 7.1))
        source.append({"panel": "replay_residual", "mismatch_label": label, "abs_residual_p95_ms": value, "nlos_percent": nlos.get((label,), math.nan), "ray_spread_p95_s": ray.get((label,), math.nan)})
    parts.append(text(x0, y0 - 8, "(a) Replay residual tail", 8.4, "start", "bold"))

    model_order = ["independent_gaussian", "positively_correlated", "bursty_positive", "heavy_tailed"]
    corr = group_avg(ctrl_chars, ("residual_model",), "pairwise_residual_correlation_mean", 1.0)
    diff = group_avg(ctrl_chars, ("residual_model",), "differential_residual_p95_s", 1000.0)
    x1, y1, w1, h1 = 286, 24, 120, 150
    _, y2_pos, _, _ = axes(parts, x1, y1, w1, h1, "diff. p95 (ms)", "", 0.0, max(18.0, max(diff.values()) * 1.1))
    xs = [x1 + i * w1 / (len(model_order) - 1) for i in range(len(model_order))]
    pts = []
    for i, model in enumerate(model_order):
        value = diff.get((model,), 0.0)
        yy = y2_pos(value)
        pts.append((xs[i], yy))
        parts.append(marker(xs[i], yy, RED, MARKERS[i]))
        parts.append(text(xs[i], y1 + h1 + 11, MODEL_LABEL[model], 7.1))
        source.append({"panel": "controlled_differential_tail", "residual_model": model, "differential_residual_p95_ms": value, "pairwise_correlation": corr.get((model,), math.nan)})
    parts.append(polyline(pts, RED, 1.25))
    parts.append(text(x1, y1 - 8, "(b) Differential residual tail", 8.4, "start", "bold"))

    lx, ly = 56, 210
    parts.append(marker(lx, ly, RED, "circle"))
    parts.append(text(lx + 11, ly + 3, "controlled differential p95", 7.2, "start"))
    parts.append(rect(lx + 168, ly - 6, 10, 10, "#ffffff", BLUE, 1.0))
    parts.append(text(lx + 184, ly + 3, "NS3Factory timing replay p95", 7.2, "start"))
    write_svg(out, width, height, parts)
    return source, width, height


def fig3_tradeoff(out: Path, summary: list[dict[str, str]]) -> tuple[list[dict[str, object]], int, int]:
    width, height = 430, 255
    parts: list[str] = []
    source: list[dict[str, object]] = []
    models = {"independent_gaussian", "positively_correlated", "bursty_positive", "heavy_tailed"}
    schemes = ["nominal", "fixed_guard", "link_level", "tail_only", "covariance_only", "full_rc_mac_max_tail"]
    rows = [r for r in summary if r["comparison"] == "full_scheduler" and r["residual_model"] in models]
    points = []
    for scheme in schemes:
        sr = [r for r in rows if r["scheme"] == scheme]
        points.append((scheme, avg([f(r, "mean_packet_delay_s_mean") for r in sr]), avg([f(r, "timing_collision_rate_mean") * 100 for r in sr]), avg([f(r, "frame_length_s_mean") for r in sr])))
    x_vals = [p[1] for p in points]
    y_vals = [p[2] for p in points]
    x0, y0, w, h = 64, 24, 238, 182
    x_min = min(x_vals) - 0.10
    x_max = max(x_vals) + 0.18
    y_max = max(y_vals) * 1.15
    _, y_pos, _, _ = axes(parts, x0, y0, w, h, "collision rate (%)", "mean packet delay (s)", 0.0, y_max)
    for tick in [2.8, 3.0, 3.2, 3.4, 3.6]:
        xx = scale(tick, x_min, x_max, x0, x0 + w)
        if x0 <= xx <= x0 + w:
            parts.append(line(xx, y0 + h, xx, y0 + h + 3, BLACK, 0.65))
            parts.append(text(xx, y0 + h + 10, tick_label(tick), 7.3))
    for i, (scheme, delay, collision, frame) in enumerate(points):
        x = scale(delay, x_min, x_max, x0, x0 + w)
        y = y_pos(collision)
        parts.append(marker(x, y, COLORS[i], MARKERS[i]))
        source.append({"scheme": scheme, "delay_s": delay, "timing_collision_percent": collision, "frame_length_s": frame, "selected_models": "independent_gaussian;positively_correlated;bursty_positive;heavy_tailed"})
    legend = [(SCHEME_LABEL[s], COLORS[i], MARKERS[i], "") for i, s in enumerate(schemes)]
    draw_legend(parts, legend, 318, 42, 15)
    write_svg(out, width, height, parts)
    return source, width, height


def fig4_ns3_scheduler(out: Path, scheduler: list[dict[str, str]]) -> tuple[list[dict[str, object]], int, int]:
    width, height = 470, 255
    parts: list[str] = []
    source: list[dict[str, object]] = []
    schemes = ["nominal", "fixed_guard", "tail_only", "covariance_only", "full_rc_mac_max_tail"]
    comps = ["same_frame", "full_scheduler"]
    metrics = [("timing_collision_rate_mean", 100.0, "collision rate (%)", 3.2, "(a) Timing collisions"), ("mean_packet_delay_s_mean", 1.0, "mean delay (s)", 8.8, "(b) Packet delay")]
    panel_defs = [(58, 24, 142, 154), (286, 24, 142, 154)]
    for (value_key, mult, ylabel, ymax, panel_label), (x0, y0, w, h) in zip(metrics, panel_defs):
        _, y_pos, _, _ = axes(parts, x0, y0, w, h, ylabel, "", 0.0, ymax)
        step = w / len(schemes)
        bar_w = step * 0.28
        for i, scheme in enumerate(schemes):
            for j, comp in enumerate(comps):
                sr = [r for r in scheduler if r["scheme"] == scheme and r["comparison"] == comp]
                value = avg([f(r, value_key) * mult for r in sr])
                x = x0 + i * step + step * 0.18 + j * bar_w
                y = y_pos(value)
                color = BLUE if comp == "same_frame" else RED
                dash = "" if comp == "same_frame" else "3 2"
                parts.append(rect(x, y, bar_w, y0 + h - y, "#ffffff", color, 0.95))
                if dash:
                    parts.append(line(x, y, x + bar_w, y0 + h, color, 0.65, dash))
                source.append({"panel": panel_label, "scheme": scheme, "comparison": comp, value_key: value})
            parts.append(text(x0 + i * step + step * 0.46, y0 + h + 11, SHORT_SCHEME_LABEL[scheme], 7.0))
        parts.append(text(x0, y0 - 8, panel_label, 8.4, "start", "bold"))
    parts.append(rect(154, 214, 10, 10, "#ffffff", BLUE, 0.95))
    parts.append(text(170, 223, "same-frame", 7.4, "start"))
    parts.append(rect(250, 214, 10, 10, "#ffffff", RED, 0.95))
    parts.append(text(266, 223, "full-scheduler", 7.4, "start"))
    write_svg(out, width, height, parts)
    return source, width, height


def fig5_ablation(out: Path, structure: list[dict[str, str]]) -> tuple[list[dict[str, object]], int, int]:
    width, height = 470, 255
    parts: list[str] = []
    source: list[dict[str, object]] = []
    schemes = ["nominal", "fixed_guard", "full_rc_mac_max_tail", "equal_slot_constrained", "one_opportunity_constrained"]
    frame = group_avg(structure, ("scheme",), "frame_length_s_mean", 1.0)
    delay = group_avg(structure, ("scheme",), "mean_packet_delay_s_mean", 1.0)
    coll = group_avg(structure, ("scheme",), "timing_collision_rate_mean", 100.0)
    x0, y0, w, h = 58, 24, 148, 154
    _, y_pos, _, _ = axes(parts, x0, y0, w, h, "time (s)", "", 0.0, 16.0)
    step = w / len(schemes)
    bar_w = step * 0.28
    for i, scheme in enumerate(schemes):
        for j, (label, values, color) in enumerate([("frame", frame, BLUE), ("delay", delay, RED)]):
            value = values.get((scheme,), 0.0)
            x = x0 + i * step + step * 0.18 + j * bar_w
            y = y_pos(value)
            parts.append(rect(x, y, bar_w, y0 + h - y, "#ffffff", color, 0.95))
            source.append({"panel": "frame_delay", "scheme": scheme, "metric": label, "value": value})
        parts.append(text(x0 + i * step + step * 0.46, y0 + h + 11, SHORT_SCHEME_LABEL[scheme], 7.0))
    parts.append(text(x0, y0 - 8, "(a) Frame and delay", 8.4, "start", "bold"))
    x1, y1, w1, h1 = 286, 24, 126, 154
    _, y2_pos, _, _ = axes(parts, x1, y1, w1, h1, "collision rate (%)", "", 0.0, 22.0)
    step2 = w1 / len(schemes)
    for i, scheme in enumerate(schemes):
        value = coll.get((scheme,), 0.0)
        x = x1 + i * step2 + step2 * 0.26
        bw = step2 * 0.48
        y = y2_pos(value)
        parts.append(rect(x, y, bw, y1 + h1 - y, "#ffffff", GREEN, 0.95))
        parts.append(text(x + bw / 2, y1 + h1 + 11, SHORT_SCHEME_LABEL[scheme], 7.0))
        source.append({"panel": "collision", "scheme": scheme, "metric": "timing_collision_percent", "value": value})
    parts.append(text(x1, y1 - 8, "(b) Timing collisions", 8.4, "start", "bold"))
    parts.append(rect(128, 214, 10, 10, "#ffffff", BLUE, 0.95))
    parts.append(text(144, 223, "frame", 7.4, "start"))
    parts.append(rect(204, 214, 10, 10, "#ffffff", RED, 0.95))
    parts.append(text(220, 223, "delay", 7.4, "start"))
    parts.append(rect(278, 214, 10, 10, "#ffffff", GREEN, 0.95))
    parts.append(text(294, 223, "collision", 7.4, "start"))
    write_svg(out, width, height, parts)
    return source, width, height


def fig6_runtime(out: Path, runtime: list[dict[str, str]]) -> tuple[list[dict[str, object]], int, int]:
    width, height = 420, 255
    parts: list[str] = []
    source: list[dict[str, object]] = []
    rows = [r for r in runtime if r["traffic_load"] == "medium" and r["candidate_count"] == "8" and r["window"] == "5"]
    node_order = [4, 6, 8, 12]
    topologies = ["chain", "mesh", "local_cluster"]
    grouped = group_avg(rows, ("topology", "node_count"), "computation_time_ms_mean", 1.0)
    x0, y0, w, h = 62, 24, 240, 172
    values = [v for v in grouped.values() if math.isfinite(v)]
    _, y_pos, _, _ = axes(parts, x0, y0, w, h, "runtime (ms)", "number of UUVs", 0.0, max(values) * 1.18)
    for n in node_order:
        xx = scale(n, min(node_order), max(node_order), x0, x0 + w)
        parts.append(line(xx, y0 + h, xx, y0 + h + 3, BLACK, 0.65))
        parts.append(text(xx, y0 + h + 10, str(n), 7.3))
    for i, topology in enumerate(topologies):
        pts = []
        for n in node_order:
            value = grouped.get((topology, str(n)), math.nan)
            x = scale(n, min(node_order), max(node_order), x0, x0 + w)
            y = y_pos(value)
            pts.append((x, y))
            source.append({"topology": topology, "node_count": n, "computation_time_ms_mean": value, "traffic_load": "medium", "candidate_count": 8, "window": 5})
        parts.append(polyline(pts, COLORS[i], 1.3, HATCHES[i]))
        for x, y in pts:
            parts.append(marker(x, y, COLORS[i], MARKERS[i]))
    legend = [(TOPOLOGY_LABEL[t], COLORS[i], MARKERS[i], HATCHES[i]) for i, t in enumerate(topologies)]
    draw_legend(parts, legend, 322, 56, 15)
    write_svg(out, width, height, parts)
    return source, width, height


def write_woa_mismatch_summary(out: Path, chars: list[dict[str, str]], scheduler: list[dict[str, str]]) -> None:
    labels = ["aligned", "seasonal", "spatial", "compound"]
    rows: list[dict[str, object]] = []
    for label in labels:
        char_rows = [r for r in chars if r["mismatch_label"] == label]
        sched_rows = [r for r in scheduler if r["mismatch_label"] == label and r["comparison"] == "full_scheduler"]
        row: dict[str, object] = {
            "mismatch_label": label,
            "scenario_count": len(char_rows),
            "sample_count": sum(int(r["sample_count"]) for r in char_rows),
            "abs_residual_p95_ms": avg([f(r, "abs_delay_residual_p95_s") * 1000.0 for r in char_rows]),
            "snr_mean_db": avg([f(r, "snr_mean_db") for r in char_rows]),
            "nlos_percent": avg([f(r, "nlos_fraction") * 100.0 for r in char_rows]),
            "ray_spread_p95_s": avg([f(r, "ray_delay_spread_p95_s") for r in char_rows]),
        }
        for scheme in ["nominal", "fixed_guard", "tail_only", "covariance_only", "full_rc_mac_max_tail"]:
            sr = [r for r in sched_rows if r["scheme"] == scheme]
            row[f"{scheme}_collision_percent"] = avg([f(r, "timing_collision_rate_mean") * 100.0 for r in sr])
            row[f"{scheme}_delay_s"] = avg([f(r, "mean_packet_delay_s_mean") for r in sr])
            row[f"{scheme}_frame_s"] = avg([f(r, "frame_length_s_mean") for r in sr])
        rows.append(row)
    write_csv(out, rows)


def validate_svg(path: Path) -> bool:
    try:
        ET.parse(path)
        return True
    except ET.ParseError:
        return False


def write_manifest(path: Path, records: list[FigureRecord], pdf_status: dict[str, bool], png_status: dict[str, bool], svg_status: dict[str, bool]) -> None:
    lines = [
        "# Final TMC-Style Figure Manifest",
        "",
        "Generated by `python experiments\\rc_mac_closed_loop\\make_final_tmc_figures.py`.",
        "",
        "The figures are paper-ready SVG/PDF outputs built from existing controlled-residual and NS3Factory timing-replay data. They do not use traffic-smoke packet events as manuscript evidence.",
        "",
        "| Fig. | SVG/PDF | Source CSV | Evidence | Packet outcome | Section VI position | Main text |",
        "|---:|---|---|---|---|---|---|",
    ]
    for rec in records:
        evidence = []
        if rec.controlled_residual == "yes":
            evidence.append("controlled residual")
        if rec.ns3_timing_replay == "yes":
            evidence.append("NS3 timing replay")
        if rec.true_woa_mismatch != "no":
            evidence.append(rec.true_woa_mismatch)
        lines.append(
            f"| {rec.order} | `{rec.svg}` / `{rec.pdf}` | `{rec.source_csv}` | {', '.join(evidence) or 'schematic'} | {rec.packet_outcome} | {rec.section_vi_position} | {rec.manuscript_use} |"
        )
    lines.extend(
        [
            "",
            "## Captions",
            "",
        ]
    )
    for rec in records:
        lines.append(f"- Fig. {rec.order}. {rec.caption}")
    lines.extend(
        [
            "",
            "## Data and Reproducibility",
            "",
        ]
    )
    for rec in records:
        lines.append(f"- `{rec.svg}`")
        lines.append(f"  - source CSV: `{rec.source_csv}`")
        lines.append(f"  - data directories: {rec.data_dirs}")
        lines.append(f"  - script: `{rec.script}`")
        lines.append(f"  - controlled residual: {rec.controlled_residual}")
        lines.append(f"  - NS3 timing replay: {rec.ns3_timing_replay}")
        lines.append(f"  - true WOA mismatch: {rec.true_woa_mismatch}")
        lines.append(f"  - packet outcome: {rec.packet_outcome}")
        lines.append(f"  - SVG XML valid: {svg_status.get(rec.svg, False)}")
        lines.append(f"  - PDF exported: {pdf_status.get(rec.svg, False)}")
        lines.append(f"  - PNG preview exported: {png_status.get(rec.svg, False)}")
    lines.extend(
        [
            "",
            "## Boundary",
            "",
            "- The WOA mismatch labels are derived from existing NS3Factory validation cases: aligned, seasonal, spatial, and compound.",
            "- These labels support timing-replay grouping, but they do not constitute a complete WOA robustness matrix.",
            "- Packet delivery/failure results are not included because imported validation event summaries do not provide packet outcomes.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, default=Path(__file__).parent / "results")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent / "results" / "paper_figures_final_tmc")
    args = parser.parse_args()

    results = args.results_dir
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)

    mechanism = read_csv(results / "mechanism_validation_full" / "summary.csv")
    ctrl_chars = read_csv(results / "mechanism_validation_full" / "residual_characteristics.csv")
    structure = read_csv(results / "structure_ablation_full" / "summary.csv")
    runtime = read_csv(results / "scalability_runtime_full" / "runtime_summary.csv")
    ns3_chars = read_csv(results / "ns3_factory_replay" / "ns3_factory_replay_characteristics.csv")
    scheduler = read_csv(results / "ns3_replay_scheduler_comparison" / "summary.csv")

    figure_defs = [
        ("fig1_scenario_topologies.svg", fig1_scenario),
        ("fig2_residual_characteristics.svg", lambda p: fig2_residual(p, ns3_chars, ctrl_chars)),
        ("fig3_collision_delay_tradeoff.svg", lambda p: fig3_tradeoff(p, mechanism)),
        ("fig4_ns3_scheduler_comparison.svg", lambda p: fig4_ns3_scheduler(p, scheduler)),
        ("fig5_guard_slot_ablation.svg", lambda p: fig5_ablation(p, structure)),
        ("fig6_runtime_scalability.svg", lambda p: fig6_runtime(p, runtime)),
    ]
    captions = [
        "Scenario and topology settings used for chain, mesh, and local-cluster timing experiments; dashed links mark representative reusable same-slot opportunities.",
        "Residual characteristics before MAC performance evaluation. Panel (a) reports NS3Factory timing-replay residual tails by mismatch label; panel (b) reports controlled differential-residual tails for representative residual models.",
        "Collision-delay tradeoff under controlled residuals. Values are averaged over independent Gaussian, positive-correlation, bursty-positive, and heavy-tailed residual regimes.",
        "NS3Factory timing-replay scheduler comparison. Same-frame and full-scheduler modes are separated for timing-collision and packet-delay metrics.",
        "Guard and slot-structure ablation. Reusable variable-slot RC-MAC is compared with nominal, fixed guard, equal-slot, and one-opportunity constraints.",
        "Scheduler runtime versus node number for medium traffic, candidate count 8, and residual window 5. The metric is RC-MAC scheduler computation time, not Bellhop or NS-3 simulation runtime.",
    ]
    records: list[FigureRecord] = []
    pdf_status: dict[str, bool] = {}
    png_status: dict[str, bool] = {}
    svg_status: dict[str, bool] = {}
    script_name = "experiments\\rc_mac_closed_loop\\make_final_tmc_figures.py"

    for idx, ((filename, fn), caption) in enumerate(zip(figure_defs, captions), 1):
        svg_path = out / filename
        rows, width, height = fn(svg_path)
        source_name = f"fig{idx}_source.csv"
        write_csv(out / source_name, rows)
        svg_status[filename] = validate_svg(svg_path)
        pdf_ok, png_ok = export_pdf_png(svg_path, width, height)
        pdf_status[filename] = pdf_ok
        png_status[filename] = png_ok
        if idx == 1:
            data_dirs = "schematic from experiment topology classes"
            controlled = "no"
            replay = "no"
            woa = "no"
            section = "VI-A Experimental Setup"
        elif idx == 2:
            data_dirs = "mechanism_validation_full; ns3_factory_replay"
            controlled = "yes"
            replay = "yes"
            woa = "partial validation labels; not full matrix"
            section = "VI-B Residual Characteristics"
        elif idx == 3:
            data_dirs = "mechanism_validation_full"
            controlled = "yes"
            replay = "no"
            woa = "no"
            section = "VI-C Timing-Collision and Delay Performance"
        elif idx == 4:
            data_dirs = "ns3_replay_scheduler_comparison"
            controlled = "no"
            replay = "yes"
            woa = "partial validation labels; not full matrix"
            section = "VI-C Timing-Collision and Delay Performance"
        elif idx == 5:
            data_dirs = "structure_ablation_full"
            controlled = "yes"
            replay = "no"
            woa = "no"
            section = "VI-D Structure Ablation, Scalability, and Boundary"
        else:
            data_dirs = "scalability_runtime_full"
            controlled = "yes"
            replay = "no"
            woa = "no"
            section = "VI-D Structure Ablation, Scalability, and Boundary"
        records.append(
            FigureRecord(
                order=idx,
                svg=filename,
                pdf=filename.replace(".svg", ".pdf"),
                png=filename.replace(".svg", ".png"),
                source_csv=source_name,
                caption=caption,
                data_dirs=data_dirs,
                script=script_name,
                controlled_residual=controlled,
                ns3_timing_replay=replay,
                true_woa_mismatch=woa,
                packet_outcome="no",
                manuscript_use="yes",
                section_vi_position=section,
            )
        )

    write_woa_mismatch_summary(out / "woa_mismatch_timing_summary.csv", ns3_chars, scheduler)
    write_manifest(out / "final_figure_manifest.md", records, pdf_status, png_status, svg_status)
    print(f"Wrote final TMC-style figures to {out}")
    for rec in records:
        print(f"{rec.svg}: svg={svg_status[rec.svg]} pdf={pdf_status[rec.svg]} png={png_status[rec.svg]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
