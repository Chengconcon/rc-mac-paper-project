#!/usr/bin/env python3
"""Generate IEEE TMC-style SVG drafts from closed-loop full results.

These figures are still controlled-residual drafts unless the input directory
contains real WOA/Bellhop/NS-3 outputs. The style intentionally avoids chart
titles, large color blocks, and decorative layout.
"""

from __future__ import annotations

import argparse
import csv
import html
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean


FONT = "Times New Roman, Times, serif"
BLACK = "#111111"
GRAY = "#666666"
LIGHT = "#d9d9d9"
GRID = "#eeeeee"
BLUE = "#1f4e79"
RED = "#9e2f2f"
GREEN = "#3d6b35"
PURPLE = "#5a4b8b"
ORANGE = "#a65f1a"


SCHEME_LABELS = {
    "nominal": "Nom.",
    "fixed_guard": "Fixed",
    "link_level": "Link",
    "tail_only": "Tail",
    "covariance_only": "Cov.",
    "full_rc_mac_max_tail": "Full-M",
    "full_rc_mac_percentile_tail": "Full-P",
    "full_rc_mac_hybrid_tail": "Full-H",
    "equal_slot_constrained": "Equal",
    "one_opportunity_constrained": "One-op.",
}

MODEL_LABELS = {
    "zero": "Zero",
    "independent_gaussian": "Ind.",
    "positively_correlated": "Pos.",
    "negatively_correlated": "Neg.",
    "bursty_positive": "Burst",
    "single_outlier": "Out.",
    "heavy_tailed": "Heavy",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def f(row: dict[str, str], key: str, default: float = 0.0) -> float:
    try:
        value = row.get(key, "")
        if value == "" or value == "nan":
            return default
        return float(value)
    except ValueError:
        return default


def scale(v: float, lo: float, hi: float, a: float, b: float) -> float:
    if hi <= lo:
        return (a + b) / 2.0
    return a + (v - lo) * (b - a) / (hi - lo)


def text(x: float, y: float, value: str, size: int = 8, anchor: str = "middle", weight: str = "normal") -> str:
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" '
        f'font-family="{FONT}" font-size="{size}" font-weight="{weight}" fill="{BLACK}">{esc(value)}</text>'
    )


def line(x1: float, y1: float, x2: float, y2: float, color: str = BLACK, width: float = 0.8, dash: str = "") -> str:
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{width}"{dash_attr}/>'


def polyline(points: list[tuple[float, float]], color: str, width: float = 1.1, dash: str = "") -> str:
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}"{dash_attr}/>'


def marker(x: float, y: float, color: str, shape: str = "circle") -> str:
    if shape == "square":
        return f'<rect x="{x-2.4:.1f}" y="{y-2.4:.1f}" width="4.8" height="4.8" fill="#ffffff" stroke="{color}" stroke-width="1"/>'
    if shape == "triangle":
        return f'<path d="M {x:.1f} {y-3:.1f} L {x-3:.1f} {y+2.5:.1f} L {x+3:.1f} {y+2.5:.1f} Z" fill="#ffffff" stroke="{color}" stroke-width="1"/>'
    if shape == "diamond":
        return f'<path d="M {x:.1f} {y-3.2:.1f} L {x+3.2:.1f} {y:.1f} L {x:.1f} {y+3.2:.1f} L {x-3.2:.1f} {y:.1f} Z" fill="#ffffff" stroke="{color}" stroke-width="1"/>'
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="#ffffff" stroke="{color}" stroke-width="1"/>'


def panel_axes(parts: list[str], x: float, y: float, w: float, h: float, y_label: str, panel_label: str, y_ticks: list[float], y_max: float) -> None:
    parts.append(line(x, y + h, x + w, y + h))
    parts.append(line(x, y, x, y + h))
    for tick in y_ticks:
        yy = scale(tick, 0.0, y_max, y + h, y)
        parts.append(line(x - 3, yy, x, yy))
        parts.append(line(x, yy, x + w, yy, GRID, 0.5))
        parts.append(text(x - 5, yy + 3, f"{tick:g}", 7, "end"))
    parts.append(f'<text x="{x-34:.1f}" y="{y+h/2:.1f}" transform="rotate(-90 {x-34:.1f} {y+h/2:.1f})" text-anchor="middle" font-family="{FONT}" font-size="8" fill="{BLACK}">{esc(y_label)}</text>')
    parts.append(text(x, y - 7, panel_label, 8, "start", "bold"))


def write_svg(path: Path, width: int, height: int, parts: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        *parts,
        "</svg>",
    ]
    path.write_text("\n".join(payload), encoding="utf-8")


def average_by(rows: list[dict[str, str]], group_key: str, value_key: str, filters: dict[str, str] | None = None) -> dict[str, float]:
    groups: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        if filters and any(row.get(k) != v for k, v in filters.items()):
            continue
        groups[row[group_key]].append(f(row, value_key))
    return {k: mean(v) for k, v in groups.items() if v}


def fig_residual_characteristics(residual_rows: list[dict[str, str]], out: Path) -> None:
    model_order = ["zero", "independent_gaussian", "positively_correlated", "negatively_correlated", "bursty_positive", "single_outlier", "heavy_tailed"]
    corr = average_by(residual_rows, "residual_model", "pairwise_residual_correlation_mean")
    diff = average_by(residual_rows, "residual_model", "differential_residual_p95_s")
    std = average_by(residual_rows, "residual_model", "residual_std_s")
    width, height = 516, 250
    parts: list[str] = []
    x0, y0, w, h = 52, 28, 184, 165
    x1 = 302
    panel_axes(parts, x0, y0, w, h, "corr.", "(a) Pairwise residual correlation", [-0.2, 0.0, 0.4, 0.8], 0.9)
    xs = [x0 + 14 + i * (w - 28) / (len(model_order) - 1) for i in range(len(model_order))]
    pts = [(xs[i], scale(corr.get(m, 0.0), -0.2, 0.9, y0 + h, y0)) for i, m in enumerate(model_order)]
    parts.append(polyline(pts, BLUE, 1.1))
    for x, y in pts:
        parts.append(marker(x, y, BLUE))
    for i, m in enumerate(model_order):
        parts.append(text(xs[i], y0 + h + 13, MODEL_LABELS[m], 7))
    panel_axes(parts, x1, y0, w, h, "seconds", "(b) Differential tail and spread", [0.0, 0.006, 0.012, 0.018], 0.018)
    pts_diff = [(xs[i] - x0 + x1, scale(diff.get(m, 0.0), 0.0, 0.018, y0 + h, y0)) for i, m in enumerate(model_order)]
    pts_std = [(xs[i] - x0 + x1, scale(std.get(m, 0.0), 0.0, 0.018, y0 + h, y0)) for i, m in enumerate(model_order)]
    parts.append(polyline(pts_diff, RED, 1.1))
    parts.append(polyline(pts_std, GRAY, 1.0, "4 2"))
    for x, y in pts_diff:
        parts.append(marker(x, y, RED, "square"))
    for x, y in pts_std:
        parts.append(marker(x, y, GRAY, "triangle"))
    for i, m in enumerate(model_order):
        parts.append(text(xs[i] - x0 + x1, y0 + h + 13, MODEL_LABELS[m], 7))
    parts.append(line(x1 + 22, 218, x1 + 42, 218, RED, 1.1))
    parts.append(marker(x1 + 32, 218, RED, "square"))
    parts.append(text(x1 + 74, 221, "Diff. p95", 7))
    parts.append(line(x1 + 108, 218, x1 + 128, 218, GRAY, 1.0, "4 2"))
    parts.append(marker(x1 + 118, 218, GRAY, "triangle"))
    parts.append(text(x1 + 160, 221, "Std.", 7))
    write_svg(out, width, height, parts)


def fig_collision_delay(summary_rows: list[dict[str, str]], out: Path) -> None:
    schemes = ["nominal", "fixed_guard", "link_level", "tail_only", "covariance_only", "full_rc_mac_max_tail", "full_rc_mac_percentile_tail", "full_rc_mac_hybrid_tail"]
    colors = [BLACK, GRAY, BLUE, GREEN, PURPLE, RED, ORANGE, "#444444"]
    shapes = ["circle", "square", "triangle", "diamond", "circle", "square", "triangle", "diamond"]
    filtered = [r for r in summary_rows if r["comparison"] == "full_scheduler"]
    points = []
    for scheme in schemes:
        vals = [r for r in filtered if r["scheme"] == scheme]
        if not vals:
            continue
        points.append((scheme, mean(f(r, "mean_packet_delay_s_mean") for r in vals), mean(f(r, "timing_collision_rate_mean") for r in vals), mean(f(r, "frame_length_s_mean") for r in vals)))
    width, height = 380, 250
    parts: list[str] = []
    x0, y0, w, h = 58, 24, 260, 165
    xvals = [p[1] for p in points]
    yvals = [p[2] for p in points]
    xmin, xmax = min(xvals) * 0.96, max(xvals) * 1.04
    ymax = max(0.25, max(yvals) * 1.2)
    panel_axes(parts, x0, y0, w, h, "timing-collision rate", "", [0.0, 0.05, 0.10, 0.20], ymax)
    parts.append(text(x0 + w / 2, y0 + h + 34, "mean packet delay (s)", 8))
    for tick in [math.floor(xmin), (xmin + xmax) / 2, math.ceil(xmax)]:
        xx = scale(tick, xmin, xmax, x0, x0 + w)
        parts.append(line(xx, y0 + h, xx, y0 + h + 3))
        parts.append(text(xx, y0 + h + 13, f"{tick:.1f}", 7))
    for idx, (scheme, delay, coll, _frame) in enumerate(points):
        x = scale(delay, xmin, xmax, x0, x0 + w)
        y = scale(coll, 0.0, ymax, y0 + h, y0)
        parts.append(marker(x, y, colors[idx], shapes[idx]))
    lx, ly = x0 + w + 12, y0 + 8
    for idx, (scheme, *_rest) in enumerate(points):
        yy = ly + idx * 15
        parts.append(marker(lx, yy, colors[idx], shapes[idx]))
        parts.append(text(lx + 9, yy + 3, SCHEME_LABELS[scheme], 7, "start"))
    write_svg(out, width, height, parts)


def fig_structure_ablation(rows: list[dict[str, str]], out: Path) -> None:
    scheme_order = ["nominal", "fixed_guard", "full_rc_mac_max_tail", "equal_slot_constrained", "one_opportunity_constrained"]
    frame = average_by(rows, "scheme", "frame_length_s_mean")
    collision = average_by(rows, "scheme", "timing_collision_rate_mean")
    width, height = 516, 238
    parts: list[str] = []
    panels = [(52, 25, "frame length (s)", "(a) Frame length", frame, 16.0, BLUE), (305, 25, "timing-collision rate", "(b) Timing collisions", collision, 0.22, RED)]
    for x0, y0, ylabel, plabel, values, ymax, color in panels:
        w, h = 170, 152
        ticks = [0, ymax / 2, ymax]
        panel_axes(parts, x0, y0, w, h, ylabel, plabel, ticks, ymax)
        step = w / len(scheme_order)
        for i, scheme in enumerate(scheme_order):
            val = values.get(scheme, 0.0)
            bar_w = step * 0.54
            x = x0 + i * step + (step - bar_w) / 2
            y = scale(val, 0.0, ymax, y0 + h, y0)
            parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{y0+h-y:.1f}" fill="#ffffff" stroke="{color}" stroke-width="0.9"/>')
            parts.append(text(x + bar_w / 2, y0 + h + 12, SCHEME_LABELS[scheme], 7))
    write_svg(out, width, height, parts)


def fig_scalability(rows: list[dict[str, str]], out: Path) -> None:
    groups: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for row in rows:
        groups[row["topology"]][row["node_count"]].append(f(row, "computation_time_ms_total"))
    node_order = sorted({int(float(r["node_count"])) for r in rows})
    width, height = 380, 235
    parts: list[str] = []
    x0, y0, w, h = 54, 24, 245, 155
    ymax = max(mean(v) for topo in groups.values() for v in topo.values()) * 1.2
    panel_axes(parts, x0, y0, w, h, "runtime (ms)", "", [0, round(ymax / 2, 1), round(ymax, 1)], ymax)
    parts.append(text(x0 + w / 2, y0 + h + 34, "number of UUVs", 8))
    colors = {"chain": BLACK, "mesh": BLUE, "local_cluster": RED}
    dashes = {"chain": "", "mesh": "4 2", "local_cluster": "2 2"}
    shapes = {"chain": "circle", "mesh": "square", "local_cluster": "triangle"}
    for tick in node_order:
        xx = scale(tick, min(node_order), max(node_order), x0, x0 + w)
        parts.append(line(xx, y0 + h, xx, y0 + h + 3))
        parts.append(text(xx, y0 + h + 13, str(tick), 7))
    for topo, vals in groups.items():
        pts = []
        for n in node_order:
            series = vals.get(str(n), [])
            if series:
                pts.append((scale(n, min(node_order), max(node_order), x0, x0 + w), scale(mean(series), 0.0, ymax, y0 + h, y0)))
        parts.append(polyline(pts, colors.get(topo, GRAY), 1.1, dashes.get(topo, "")))
        for x, y in pts:
            parts.append(marker(x, y, colors.get(topo, GRAY), shapes.get(topo, "circle")))
    lx, ly = x0 + w + 18, y0 + 16
    for i, topo in enumerate(["chain", "mesh", "local_cluster"]):
        yy = ly + i * 16
        parts.append(line(lx, yy, lx + 18, yy, colors[topo], 1.1, dashes[topo]))
        parts.append(marker(lx + 9, yy, colors[topo], shapes[topo]))
        parts.append(text(lx + 27, yy + 3, topo.replace("_", " "), 7, "start"))
    write_svg(out, width, height, parts)


def write_summary_tables(summary_rows: list[dict[str, str]], structure_rows: list[dict[str, str]], runtime_rows: list[dict[str, str]], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    by_scheme: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in summary_rows:
        if row["comparison"] == "full_scheduler":
            by_scheme[row["scheme"]].append(row)
    scheme_rows = []
    for scheme, rows in sorted(by_scheme.items()):
        scheme_rows.append(
            {
                "scheme": scheme,
                "timing_collision_rate_mean": mean(f(r, "timing_collision_rate_mean") for r in rows),
                "frame_length_s_mean": mean(f(r, "frame_length_s_mean") for r in rows),
                "mean_packet_delay_s_mean": mean(f(r, "mean_packet_delay_s_mean") for r in rows),
                "case_count": len(rows),
            }
        )
    with (out_dir / "tmc_controlled_scheme_summary.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(scheme_rows[0].keys()))
        writer.writeheader()
        writer.writerows(scheme_rows)
    by_n: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in runtime_rows:
        by_n[row["node_count"]].append(row)
    runtime_summary = []
    for n, rows in sorted(by_n.items(), key=lambda item: int(float(item[0]))):
        runtime_summary.append(
            {
                "node_count": n,
                "runtime_ms_mean": mean(f(r, "computation_time_ms_total") for r in rows),
                "runtime_ms_max": max(f(r, "computation_time_ms_total") for r in rows),
                "candidate_generation_ms_mean": mean(f(r, "candidate_generation_time_ms_mean") for r in rows),
                "guard_construction_ms_mean": mean(f(r, "guard_construction_time_ms_mean") for r in rows),
                "rc_ftm_solve_ms_mean": mean(f(r, "rc_ftm_solve_time_ms_mean") for r in rows),
                "rc_pdm_evaluation_ms_mean": mean(f(r, "rc_pdm_evaluation_time_ms_mean") for r in rows),
                "infeasible_frame_rate_mean": mean(f(r, "infeasible_frame_rate") for r in rows),
                "case_count": len(rows),
            }
        )
    with (out_dir / "tmc_runtime_summary.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(runtime_summary[0].keys()))
        writer.writeheader()
        writer.writerows(runtime_summary)
    md = ["# TMC-Style Controlled Result Tables", "", "These tables summarize controlled-residual scaffold results only; they are not WOA/Bellhop/NS-3 replay evidence.", ""]
    md.append("## Controlled Scheme Summary")
    md.append("")
    md.append("| Scheme | Timing-collision rate | Frame length (s) | Mean packet delay (s) | Cases |")
    md.append("|---|---:|---:|---:|---:|")
    for row in scheme_rows:
        md.append(f"| {SCHEME_LABELS.get(row['scheme'], row['scheme'])} | {row['timing_collision_rate_mean']:.4f} | {row['frame_length_s_mean']:.3f} | {row['mean_packet_delay_s_mean']:.3f} | {row['case_count']} |")
    md.append("")
    md.append("## Runtime Summary")
    md.append("")
    md.append("| N | Mean runtime (ms) | Candidate (ms) | Guard (ms) | RC-FTM (ms) | RC-PDM (ms) | Infeasible-frame rate | Cases |")
    md.append("|---:|---:|---:|---:|---:|---:|---:|---:|")
    for row in runtime_summary:
        md.append(
            f"| {row['node_count']} | {row['runtime_ms_mean']:.2f} | "
            f"{row['candidate_generation_ms_mean']:.4f} | {row['guard_construction_ms_mean']:.4f} | "
            f"{row['rc_ftm_solve_ms_mean']:.4f} | {row['rc_pdm_evaluation_ms_mean']:.4f} | "
            f"{row['infeasible_frame_rate_mean']:.4f} | {row['case_count']} |"
        )
    (out_dir / "tmc_controlled_tables.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results-dir", type=Path, default=Path(__file__).parent / "results")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent / "results" / "paper_figures_tmc")
    args = parser.parse_args()
    mechanism = args.results_dir / "mechanism_validation_full"
    structure = args.results_dir / "structure_ablation_full"
    runtime = args.results_dir / "scalability_runtime_full"
    summary_rows = read_csv(mechanism / "summary.csv")
    residual_rows = read_csv(mechanism / "residual_characteristics.csv")
    structure_rows = read_csv(structure / "summary.csv")
    runtime_rows = read_csv(runtime / "runtime_summary.csv")
    fig_residual_characteristics(residual_rows, args.output_dir / "fig_tmc_residual_characteristics.svg")
    fig_collision_delay(summary_rows, args.output_dir / "fig_tmc_collision_delay_tradeoff.svg")
    fig_structure_ablation(structure_rows, args.output_dir / "fig_tmc_structure_ablation.svg")
    fig_scalability(runtime_rows, args.output_dir / "fig_tmc_scalability_runtime.svg")
    write_summary_tables(summary_rows, structure_rows, runtime_rows, args.output_dir)
    print(f"wrote TMC-style drafts under {args.output_dir}")


if __name__ == "__main__":
    main()
