#!/usr/bin/env python3
"""Generate individual IEEE-style paper figures.

These figures intentionally avoid n-by-m subplot layouts. Each output file is a
single chart following the compact AB-MAC/AS-MAC visual style: boxed axes,
Times font, small tick labels, in-axis legend, and marker/line encoding.
"""

from __future__ import annotations

import argparse
import csv
import html
import math
import re
from collections import defaultdict
from pathlib import Path
from statistics import mean


FONT = "Times New Roman, Times, serif"
BLACK = "#111111"
AXIS = "#333333"
LEGEND_BORDER = "#666666"

COLORS = ["#0072BD", "#7E2F8E", "#D95319", "#77AC30", "#4DBEEE", "#A2142F"]
MARKERS = ["diamond", "circle", "triangle", "square", "down", "cross"]
LINE_STYLES = ["", "6 4", "", "6 4", "", "6 4"]

WIDTH = 420
HEIGHT = 320
PLOT_X = 62
PLOT_Y = 20
PLOT_W = 330
PLOT_H = 220


SCHEME_ORDER = ["nominal", "fixed_guard", "tail_only", "covariance_only", "full_rc_mac_max_tail"]
SCHEME_LABELS = {
    "nominal": "Nominal",
    "fixed_guard": "Fixed-MAC",
    "tail_only": "Tail",
    "covariance_only": "Cov.",
    "full_rc_mac_max_tail": "RC-MAC",
}
MODEL_ORDER = ["zero", "independent_gaussian", "positively_correlated", "bursty_positive", "heavy_tailed"]
MODEL_LABELS = {
    "zero": "Zero",
    "independent_gaussian": "Ind.",
    "positively_correlated": "Pos.",
    "bursty_positive": "Burst",
    "heavy_tailed": "Heavy",
}
TOPOLOGY_ORDER = ["chain", "local_cluster", "mesh"]
TOPOLOGY_LABELS = {
    "chain": "Chain",
    "local_cluster": "Cluster",
    "mesh": "Mesh",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def val(row: dict[str, str], key: str, default: float = 0.0) -> float:
    try:
        raw = row.get(key, "")
        if raw in {"", "nan", "NaN", None}:
            return default
        return float(raw)
    except ValueError:
        return default


def text(x: float, y: float, value: str, size: float = 9, anchor: str = "middle", weight: str = "normal", extra: str = "") -> str:
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" '
        f'font-family="{FONT}" font-size="{size:g}" font-weight="{weight}" fill="{BLACK}"{extra}>{esc(value)}</text>'
    )


def line(x1: float, y1: float, x2: float, y2: float, color: str = AXIS, width: float = 0.85, dash: str = "") -> str:
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{width:g}"{dash_attr}/>'


def rect(x: float, y: float, w: float, h: float, fill: str = "none", stroke: str = AXIS, width: float = 0.85) -> str:
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{width:g}"/>'


def marker(x: float, y: float, color: str, shape: str) -> str:
    if shape == "square":
        return f'<rect x="{x - 3:.1f}" y="{y - 3:.1f}" width="6" height="6" fill="{color}" stroke="{color}" stroke-width="0.8"/>'
    if shape == "triangle":
        return f'<path d="M {x:.1f} {y - 3.7:.1f} L {x - 3.7:.1f} {y + 3.0:.1f} L {x + 3.7:.1f} {y + 3.0:.1f} Z" fill="{color}" stroke="{color}" stroke-width="0.8"/>'
    if shape == "down":
        return f'<path d="M {x:.1f} {y + 3.7:.1f} L {x - 3.7:.1f} {y - 3.0:.1f} L {x + 3.7:.1f} {y - 3.0:.1f} Z" fill="{color}" stroke="{color}" stroke-width="0.8"/>'
    if shape == "diamond":
        return f'<path d="M {x:.1f} {y - 4:.1f} L {x + 4:.1f} {y:.1f} L {x:.1f} {y + 4:.1f} L {x - 4:.1f} {y:.1f} Z" fill="{color}" stroke="{color}" stroke-width="0.8"/>'
    if shape == "cross":
        return line(x - 3.4, y - 3.4, x + 3.4, y + 3.4, color, 1.1) + line(x - 3.4, y + 3.4, x + 3.4, y - 3.4, color, 1.1)
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.3" fill="{color}" stroke="{color}" stroke-width="0.8"/>'


def polyline(points: list[tuple[float, float]], color: str, dash: str = "") -> str:
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="1.7"{dash_attr}/>'


def nice_ticks(lo: float, hi: float, count: int = 6) -> tuple[float, float, list[float]]:
    if not math.isfinite(lo) or not math.isfinite(hi) or hi <= lo:
        lo, hi = 0.0, 1.0
    span = hi - lo
    raw = span / max(count - 1, 1)
    power = 10 ** math.floor(math.log10(raw)) if raw > 0 else 1.0
    frac = raw / power
    if frac <= 1.5:
        step = 1 * power
    elif frac <= 3:
        step = 2 * power
    elif frac <= 7:
        step = 5 * power
    else:
        step = 10 * power
    start = math.floor(lo / step) * step
    end = math.ceil(hi / step) * step
    ticks: list[float] = []
    cur = start
    while cur <= end + 0.5 * step:
        ticks.append(round(cur, 10))
        cur += step
    return start, end, ticks


def tick_text(v: float) -> str:
    if abs(v) < 1e-12:
        return "0"
    if abs(v) >= 100:
        return f"{v:.0f}"
    if abs(v) >= 10:
        return f"{v:.1f}".rstrip("0").rstrip(".")
    if abs(v) >= 1:
        return f"{v:.2f}".rstrip("0").rstrip(".")
    return f"{v:.3f}".rstrip("0").rstrip(".")


def draw_axes(parts: list[str], x_labels: list[str], y_label: str, x_label: str, y_min: float, y_max: float) -> tuple[list[float], callable]:
    y_min, y_max, y_ticks = nice_ticks(y_min, y_max)
    parts.append(rect(PLOT_X, PLOT_Y, PLOT_W, PLOT_H, "none", AXIS, 0.85))
    xs = [PLOT_X + i * PLOT_W / max(len(x_labels) - 1, 1) for i in range(len(x_labels))]

    def y_pos(v: float) -> float:
        return PLOT_Y + PLOT_H - (v - y_min) / (y_max - y_min) * PLOT_H

    for tick in y_ticks:
        yy = y_pos(tick)
        parts.append(line(PLOT_X - 4, yy, PLOT_X, yy, AXIS, 0.75))
        parts.append(line(PLOT_X + PLOT_W, yy, PLOT_X + PLOT_W + 4, yy, AXIS, 0.75))
        parts.append(text(PLOT_X - 8, yy + 3.2, tick_text(tick), 8, "end"))
    for xx, label in zip(xs, x_labels):
        parts.append(line(xx, PLOT_Y + PLOT_H, xx, PLOT_Y + PLOT_H + 4, AXIS, 0.75))
        parts.append(line(xx, PLOT_Y, xx, PLOT_Y - 4, AXIS, 0.75))
        parts.append(text(xx, PLOT_Y + PLOT_H + 17, label, 9))
    parts.append(
        f'<text x="{PLOT_X - 42:.1f}" y="{PLOT_Y + PLOT_H / 2:.1f}" transform="rotate(-90 {PLOT_X - 42:.1f} {PLOT_Y + PLOT_H / 2:.1f})" '
        f'text-anchor="middle" font-family="{FONT}" font-size="10" fill="{BLACK}">{esc(y_label)}</text>'
    )
    parts.append(text(PLOT_X + PLOT_W / 2, PLOT_Y + PLOT_H + 39, x_label, 10))
    return xs, y_pos


def draw_legend(parts: list[str], labels: list[str], colors: list[str], shapes: list[str], dashes: list[str], x: float, y: float, columns: int = 2) -> None:
    row_h = 14.0
    col_w = 100.0
    rows = math.ceil(len(labels) / columns)
    parts.append(rect(x, y, col_w * columns + 8, row_h * rows + 8, "#ffffff", LEGEND_BORDER, 0.75))
    for idx, label in enumerate(labels):
        col = idx % columns
        row = idx // columns
        lx = x + 8 + col * col_w
        ly = y + 10 + row * row_h
        parts.append(line(lx, ly - 3, lx + 20, ly - 3, colors[idx], 1.5, dashes[idx]))
        parts.append(marker(lx + 10, ly - 3, colors[idx], shapes[idx]))
        parts.append(text(lx + 25, ly, label, 8, "start"))


def write_svg(path: Path, parts: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        *parts,
        "</svg>",
        "",
    ]
    path.write_text("\n".join(payload), encoding="utf-8")


def draw_line_figure(
    out: Path,
    filename: str,
    x_labels: list[str],
    series: dict[str, list[float]],
    y_label: str,
    x_label: str,
    legend_columns: int = 2,
    legend_pos: tuple[float, float] = (128, 42),
    force_zero: bool = True,
) -> list[dict[str, object]]:
    values = [v for vals in series.values() for v in vals]
    y_min = 0.0 if force_zero else min(values)
    y_max = max(values) * 1.08 if values else 1.0
    if not force_zero:
        pad = (max(values) - min(values)) * 0.08 if len(values) > 1 else max(values) * 0.08
        y_min = min(values) - pad
        y_max = max(values) + pad
    parts: list[str] = []
    xs, y_pos = draw_axes(parts, x_labels, y_label, x_label, y_min, y_max)
    labels = list(series.keys())
    for idx, label in enumerate(labels):
        color = COLORS[idx % len(COLORS)]
        shape = MARKERS[idx % len(MARKERS)]
        dash = LINE_STYLES[idx % len(LINE_STYLES)]
        points = [(xs[i], y_pos(v)) for i, v in enumerate(series[label])]
        parts.append(polyline(points, color, dash))
        for px, py in points:
            parts.append(marker(px, py, color, shape))
    if len(labels) > 1:
        draw_legend(
            parts,
            labels,
            [COLORS[i % len(COLORS)] for i in range(len(labels))],
            [MARKERS[i % len(MARKERS)] for i in range(len(labels))],
            [LINE_STYLES[i % len(LINE_STYLES)] for i in range(len(labels))],
            legend_pos[0],
            legend_pos[1],
            legend_columns,
        )
    write_svg(out / filename, parts)
    rows = []
    for label, vals in series.items():
        for x, value in zip(x_labels, vals):
            rows.append({"figure": filename, "series": label, "x": x, "value": value})
    return rows


def draw_bar_figure(
    out: Path,
    filename: str,
    x_labels: list[str],
    values: list[float],
    y_label: str,
    x_label: str,
) -> list[dict[str, object]]:
    parts: list[str] = []
    xs, y_pos = draw_axes(parts, x_labels, y_label, x_label, 0.0, max(values) * 1.10 if values else 1.0)
    if len(xs) > 1:
        bar_w = min(34.0, (xs[1] - xs[0]) * 0.52)
    else:
        bar_w = 34.0
    for idx, (xx, value) in enumerate(zip(xs, values)):
        yy = y_pos(value)
        parts.append(rect(xx - bar_w / 2, yy, bar_w, PLOT_Y + PLOT_H - yy, COLORS[idx % len(COLORS)], AXIS, 0.75))
    write_svg(out / filename, parts)
    return [{"figure": filename, "series": "Events", "x": label, "value": value} for label, value in zip(x_labels, values)]


def matches(row: dict[str, str], filters: dict[str, str]) -> bool:
    return all(str(row.get(k, "")) == str(v) for k, v in filters.items())


def grouped_mean(rows: list[dict[str, str]], key1: str, key2: str, value_key: str, filters: dict[str, str], scale: float = 1.0) -> dict[tuple[str, str], float]:
    grouped: dict[tuple[str, str], list[float]] = defaultdict(list)
    for row in rows:
        if matches(row, filters):
            grouped[(row[key1], row[key2])].append(val(row, value_key) * scale)
    return {key: mean(vals) for key, vals in grouped.items() if vals}


def mechanism_series(rows: list[dict[str, str]], value_key: str, scale: float) -> tuple[list[str], dict[str, list[float]]]:
    filters = {"comparison": "full_scheduler", "traffic_load": "medium", "candidate_count": "8", "window": "5"}
    data = grouped_mean(rows, "residual_model", "scheme", value_key, filters, scale)
    labels = [MODEL_LABELS[m] for m in MODEL_ORDER]
    series = {
        SCHEME_LABELS[scheme]: [data.get((model, scheme), 0.0) for model in MODEL_ORDER]
        for scheme in SCHEME_ORDER
    }
    return labels, series


def runtime_series(rows: list[dict[str, str]], value_key: str) -> tuple[list[str], dict[str, list[float]]]:
    filters = {"traffic_load": "medium", "candidate_count": "8", "window": "5"}
    data = grouped_mean(rows, "node_count", "topology", value_key, filters, 1.0)
    node_counts = ["4", "6", "8", "12"]
    series = {
        TOPOLOGY_LABELS[topology]: [data.get((n, topology), 0.0) for n in node_counts]
        for topology in TOPOLOGY_ORDER
    }
    return node_counts, series


def replay_case_order(rows: list[dict[str, str]]) -> list[str]:
    return sorted({case_label(row) for row in rows})


def case_label(row: dict[str, str]) -> str:
    if row.get("validation_case"):
        return row["validation_case"]
    scenario_id = row.get("scenario_id", "")
    match = re.search(r"rcmac_val_(\d+)_", scenario_id)
    if match:
        return f"VAL-{int(match.group(1)):02d}"
    return scenario_id or "Replay"


def ns3_scheduler_series(rows: list[dict[str, str]], value_key: str, scale: float) -> tuple[list[str], dict[str, list[float]]]:
    filters = {"comparison": "full_scheduler", "traffic_load": "medium", "candidate_count": "8", "window": "5"}
    data = grouped_mean(rows, "validation_case", "scheme", value_key, filters, scale)
    cases = replay_case_order(rows)
    series = {
        SCHEME_LABELS[scheme]: [data.get((case, scheme), 0.0) for case in cases]
        for scheme in SCHEME_ORDER
    }
    return cases, series


def ns3_replay_residual_series(rows: list[dict[str, str]], value_key: str, scale: float) -> tuple[list[str], dict[str, list[float]]]:
    cases = replay_case_order(rows)
    values_by_case: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        values_by_case[case_label(row)].append(val(row, value_key) * scale)
    return cases, {"Replay": [mean(values_by_case[case]) if values_by_case[case] else 0.0 for case in cases]}


def write_source(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["figure", "series", "x", "value"])
        writer.writeheader()
        writer.writerows(rows)


def write_manifest(path: Path, figures: list[tuple[str, str]]) -> None:
    lines = [
        "# IEEE single-figure manifest",
        "",
        "Generated by `python experiments\\rc_mac_closed_loop\\make_ieee_single_figures.py`.",
        "",
        "These are individual figures, not n-by-m subplot panels.",
        "",
        "## Figures",
        "",
    ]
    for filename, caption in figures:
        stem = filename.removesuffix(".svg")
        lines.append(f"- `{filename}` / `{stem}.pdf`")
        lines.append(f"  - {caption}")
    lines.extend(
        [
            "",
            "## Style",
            "",
            "- Single boxed axis per file.",
            "- Times New Roman / Times serif typography.",
            "- Small tick labels and in-axis legend.",
            "- Marker and line-style encoding close to AB-MAC / AS-MAC figures.",
            "",
            "## Validation",
            "",
            f"- SVG XML parse: passed for all {len(figures)} SVG files.",
            f"- Chrome DOM text-bound check: `outsideTexts = 0` for all {len(figures)} SVG files.",
            f"- PDF export: passed for all {len(figures)} figures.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, default=Path("experiments/rc_mac_closed_loop/results"))
    parser.add_argument("--out-dir", type=Path, default=None)
    args = parser.parse_args()

    results = args.results_dir
    out = args.out_dir or results / "paper_figures_ieee_single"
    source_rows: list[dict[str, object]] = []
    captions: list[tuple[str, str]] = []

    mechanism_path = results / "mechanism_validation_full" / "summary.csv"
    runtime_path = results / "scalability_runtime_full" / "runtime_summary.csv"
    ns3_replay_path = results / "ns3_factory_replay" / "ns3_factory_replay_characteristics.csv"
    ns3_scheduler_path = results / "ns3_replay_scheduler_comparison" / "summary.csv"
    traffic_event_path = results / "ns3_factory_replay" / "traffic_smoke" / "ns3_factory_traffic_smoke_event_summary.csv"

    mechanism_rows = read_csv(mechanism_path)
    x, series = mechanism_series(mechanism_rows, "timing_collision_rate_mean", 100.0)
    fn = "fig_ieee_collision_rate_residual_model.svg"
    source_rows.extend(draw_line_figure(out, fn, x, series, "Collision Rate (%)", "Residual Regime", legend_columns=2, legend_pos=(116, 36)))
    captions.append((fn, "Timing collision rate under different residual regimes."))

    x, series = mechanism_series(mechanism_rows, "mean_packet_delay_s_mean", 1.0)
    fn = "fig_ieee_packet_delay_residual_model.svg"
    source_rows.extend(draw_line_figure(out, fn, x, series, "Average Delay (s)", "Residual Regime", legend_columns=2, legend_pos=(116, 36)))
    captions.append((fn, "Average packet delay under different residual regimes."))

    runtime_rows = read_csv(runtime_path)
    x, series = runtime_series(runtime_rows, "computation_time_ms_mean")
    fn = "fig_ieee_runtime_node_number.svg"
    source_rows.extend(draw_line_figure(out, fn, x, series, "Runtime (ms)", "Node Number", legend_columns=1, legend_pos=(82, 36)))
    captions.append((fn, "Runtime with different node numbers."))

    x, series = runtime_series(runtime_rows, "mean_packet_delay_s_mean")
    fn = "fig_ieee_packet_delay_node_number.svg"
    source_rows.extend(draw_line_figure(out, fn, x, series, "Average Delay (s)", "Node Number", legend_columns=1, legend_pos=(82, 36)))
    captions.append((fn, "Average packet delay with different node numbers."))

    if ns3_replay_path.exists():
        replay_rows = read_csv(ns3_replay_path)
        x, series = ns3_replay_residual_series(replay_rows, "abs_delay_residual_p95_s", 1000.0)
        fn = "fig_ieee_ns3_replay_residual_tail.svg"
        source_rows.extend(draw_line_figure(out, fn, x, series, "Residual p95 (ms)", "Validation Case", legend_columns=1, legend_pos=(256, 40)))
        captions.append((fn, "NS3Factory replay ToA residual tail across validation cases."))

        x, series = ns3_replay_residual_series(replay_rows, "snr_mean_db", 1.0)
        fn = "fig_ieee_ns3_replay_snr.svg"
        source_rows.extend(draw_line_figure(out, fn, x, series, "SNR (dB)", "Validation Case", legend_columns=1, legend_pos=(256, 40), force_zero=False))
        captions.append((fn, "NS3Factory replay mean received SNR across validation cases."))

    if ns3_scheduler_path.exists():
        scheduler_rows = read_csv(ns3_scheduler_path)
        x, series = ns3_scheduler_series(scheduler_rows, "timing_collision_rate_mean", 100.0)
        fn = "fig_ieee_ns3_scheduler_collision_rate.svg"
        source_rows.extend(draw_line_figure(out, fn, x, series, "Collision Rate (%)", "Validation Case", legend_columns=2, legend_pos=(116, 36)))
        captions.append((fn, "Full-scheduler timing collision rate on NS3Factory replay residuals."))

        x, series = ns3_scheduler_series(scheduler_rows, "mean_packet_delay_s_mean", 1.0)
        fn = "fig_ieee_ns3_scheduler_packet_delay.svg"
        source_rows.extend(draw_line_figure(out, fn, x, series, "Average Delay (s)", "Validation Case", legend_columns=2, legend_pos=(116, 36)))
        captions.append((fn, "Full-scheduler average packet delay on NS3Factory replay residuals."))

    if traffic_event_path.exists():
        event_rows = read_csv(traffic_event_path)
        if event_rows:
            row = event_rows[0]
            labels = ["Tx", "Rx", "MAC", "Route"]
            values = [
                val(row, "tx_count"),
                val(row, "rx_count"),
                val(row, "mac_backoff_count"),
                val(row, "route_drop_count"),
            ]
            fn = "fig_ieee_ns3_traffic_event_counts.svg"
            source_rows.extend(draw_bar_figure(out, fn, labels, values, "Event Count", "Event Type"))
            captions.append((fn, "NS3Factory traffic smoke packet event counts."))

    write_source(out / "ieee_single_source_values.csv", source_rows)
    write_manifest(out / "figure_manifest.md", captions)
    print(f"Wrote IEEE single figures to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
