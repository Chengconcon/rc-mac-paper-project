#!/usr/bin/env python3
"""Generate AS-MAC-like IEEE paper figures from the closed-loop results.

The target style follows the reference AS-MAC/ABMAC delay figures: compact
multi-panel layout, serif typography, boxed axes, logarithmic y axes, small
in-axis legends, and subfigure captions placed below each panel.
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
AXIS = "#333333"
GRID = "#d7d7d7"
LEGEND_BORDER = "#555555"

ASMAC_COLORS = {
    "blue": "#4F81BD",
    "red": "#F8696B",
    "tan": "#F4B183",
    "green": "#9BBB59",
    "pink": "#C27BA0",
    "purple": "#8064A2",
}

TOPOLOGY_ORDER = ["chain", "local_cluster", "mesh"]
TOPOLOGY_LABELS = {
    "chain": "Chain",
    "local_cluster": "Cluster",
    "mesh": "Mesh",
}

SCHEME_ORDER = [
    "nominal",
    "fixed_guard",
    "tail_only",
    "covariance_only",
    "full_rc_mac_max_tail",
]
SCHEME_LABELS = {
    "nominal": "Nominal",
    "fixed_guard": "Fixed-MAC",
    "tail_only": "Tail",
    "covariance_only": "Cov.",
    "full_rc_mac_max_tail": "RC-MAC",
}

MODEL_ORDER = [
    "zero",
    "independent_gaussian",
    "positively_correlated",
    "bursty_positive",
    "heavy_tailed",
]
MODEL_LABELS = {
    "zero": "Zero",
    "independent_gaussian": "Ind.",
    "positively_correlated": "Pos.",
    "bursty_positive": "Burst",
    "heavy_tailed": "Heavy",
}

SERIES_COLORS_3 = [ASMAC_COLORS["blue"], ASMAC_COLORS["red"], ASMAC_COLORS["green"]]
SERIES_COLORS_5 = [
    ASMAC_COLORS["blue"],
    ASMAC_COLORS["red"],
    ASMAC_COLORS["tan"],
    ASMAC_COLORS["green"],
    ASMAC_COLORS["pink"],
]
MARKERS = ["circle", "triangle", "square", "diamond", "cross"]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def as_float(row: dict[str, str], key: str, default: float = 0.0) -> float:
    try:
        value = row.get(key, "")
        if value in {"", "nan", "NaN", None}:
            return default
        return float(value)
    except ValueError:
        return default


def matches(row: dict[str, str], filters: dict[str, str]) -> bool:
    return all(str(row.get(key, "")) == str(value) for key, value in filters.items())


def grouped_mean(
    rows: list[dict[str, str]],
    group_keys: tuple[str, ...],
    value_key: str,
    filters: dict[str, str] | None = None,
    multiplier: float = 1.0,
) -> dict[tuple[str, ...], float]:
    values: dict[tuple[str, ...], list[float]] = defaultdict(list)
    for row in rows:
        if filters and not matches(row, filters):
            continue
        key = tuple(str(row.get(k, "")) for k in group_keys)
        values[key].append(as_float(row, value_key) * multiplier)
    return {key: mean(vals) for key, vals in values.items() if vals}


def text(
    x: float,
    y: float,
    value: str,
    size: float = 8,
    anchor: str = "middle",
    weight: str = "normal",
    extra: str = "",
) -> str:
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" '
        f'font-family="{FONT}" font-size="{size:g}" font-weight="{weight}" '
        f'fill="{BLACK}"{extra}>{esc(value)}</text>'
    )


def line(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: str = AXIS,
    width: float = 0.75,
    dash: str = "",
) -> str:
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
        f'stroke="{color}" stroke-width="{width:g}"{dash_attr}/>'
    )


def rect(
    x: float,
    y: float,
    w: float,
    h: float,
    fill: str = "none",
    stroke: str = AXIS,
    width: float = 0.75,
) -> str:
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="{width:g}"/>'
    )


def polyline(points: list[tuple[float, float]], color: str, width: float = 1.2) -> str:
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width:g}"/>'


def marker(x: float, y: float, color: str, shape: str) -> str:
    if shape == "square":
        return f'<rect x="{x - 2.3:.1f}" y="{y - 2.3:.1f}" width="4.6" height="4.6" fill="#ffffff" stroke="{color}" stroke-width="1"/>'
    if shape == "triangle":
        return f'<path d="M {x:.1f} {y - 3:.1f} L {x - 3:.1f} {y + 2.5:.1f} L {x + 3:.1f} {y + 2.5:.1f} Z" fill="#ffffff" stroke="{color}" stroke-width="1"/>'
    if shape == "diamond":
        return f'<path d="M {x:.1f} {y - 3.1:.1f} L {x + 3.1:.1f} {y:.1f} L {x:.1f} {y + 3.1:.1f} L {x - 3.1:.1f} {y:.1f} Z" fill="#ffffff" stroke="{color}" stroke-width="1"/>'
    if shape == "cross":
        return (
            line(x - 2.7, y - 2.7, x + 2.7, y + 2.7, color, 1.0)
            + line(x - 2.7, y + 2.7, x + 2.7, y - 2.7, color, 1.0)
        )
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="#ffffff" stroke="{color}" stroke-width="1"/>'


def log_bounds(values: list[float], floor: float = 1e-4) -> tuple[float, float, list[float]]:
    positive = [v for v in values if v > 0]
    if not positive:
        positive = [floor]
    lo = 10 ** math.floor(math.log10(max(min(positive) * 0.65, floor)))
    hi = 10 ** math.ceil(math.log10(max(max(positive) * 1.35, lo * 10)))
    lo = max(lo, floor)
    powers = list(range(int(math.floor(math.log10(lo))), int(math.ceil(math.log10(hi))) + 1))
    if len(powers) > 6:
        step = math.ceil(len(powers) / 6)
        powers = powers[::step]
        if powers[-1] != int(math.ceil(math.log10(hi))):
            powers.append(int(math.ceil(math.log10(hi))))
    ticks = [10**p for p in powers]
    return lo, hi, ticks


def y_log(value: float, lo: float, hi: float, y: float, h: float) -> float:
    value = max(value, lo)
    return y + h - (math.log10(value) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)) * h


def tick_label(value: float) -> str:
    power = round(math.log10(value))
    if abs(value - 10**power) / max(value, 1e-12) < 1e-6:
        return f"10^{power}"
    return f"{value:g}"


def draw_log_axes(
    parts: list[str],
    x: float,
    y: float,
    w: float,
    h: float,
    y_label: str,
    x_label: str,
    x_ticks: list[tuple[float, str]],
    lo: float,
    hi: float,
    y_ticks: list[float],
) -> None:
    parts.append(rect(x, y, w, h, "none", AXIS, 0.85))
    for tick in y_ticks:
        yy = y_log(tick, lo, hi, y, h)
        parts.append(line(x, yy, x + w, yy, GRID, 0.5, "2 2"))
        parts.append(line(x - 3.0, yy, x, yy, AXIS, 0.75))
        parts.append(text(x - 6.0, yy + 2.7, tick_label(tick), 7.2, "end"))
    for xx, label in x_ticks:
        parts.append(line(xx, y + h, xx, y + h + 3.2, AXIS, 0.75))
        parts.append(text(xx, y + h + 13.0, label, 7.8))
    parts.append(
        f'<text x="{x - 43:.1f}" y="{y + h / 2:.1f}" transform="rotate(-90 {x - 43:.1f} {y + h / 2:.1f})" '
        f'text-anchor="middle" font-family="{FONT}" font-size="8.5" font-weight="bold" fill="{BLACK}">{esc(y_label)}</text>'
    )
    parts.append(text(x + w / 2, y + h + 29.0, x_label, 8.2, "middle", "bold"))


def draw_legend(
    parts: list[str],
    x: float,
    y: float,
    labels: list[str],
    colors: list[str],
    mode: str,
    columns: int = 2,
) -> None:
    row_h = 12.0
    col_w = 78.0
    rows = math.ceil(len(labels) / columns)
    width = col_w * columns + 7
    height = row_h * rows + 6
    parts.append(rect(x, y, width, height, "#ffffff", LEGEND_BORDER, 0.7))
    for idx, label in enumerate(labels):
        col = idx % columns
        row = idx // columns
        lx = x + 7 + col * col_w
        ly = y + 9 + row * row_h
        color = colors[idx]
        if mode == "line":
            parts.append(line(lx, ly - 2, lx + 16, ly - 2, color, 1.1))
            parts.append(marker(lx + 8, ly - 2, color, MARKERS[idx % len(MARKERS)]))
        else:
            parts.append(rect(lx, ly - 7, 12, 7, color, AXIS, 0.45))
        parts.append(text(lx + 18, ly - 1, label, 7.4, "start", "bold"))


def draw_grouped_bars(
    parts: list[str],
    x: float,
    y: float,
    w: float,
    h: float,
    groups: list[str],
    series_labels: list[str],
    series_colors: list[str],
    values: dict[str, list[float]],
    y_label: str,
    x_label: str,
    caption: str,
    legend_columns: int,
    floor: float = 1e-4,
) -> None:
    all_values = [v for vals in values.values() for v in vals]
    lo, hi, ticks = log_bounds(all_values, floor)
    group_step = w / len(groups)
    centers = [x + group_step * (i + 0.5) for i in range(len(groups))]
    draw_log_axes(
        parts,
        x,
        y,
        w,
        h,
        y_label,
        x_label,
        list(zip(centers, groups)),
        lo,
        hi,
        ticks,
    )
    bar_w = min(12.0, group_step / (len(series_labels) + 1.8))
    for s_idx, label in enumerate(series_labels):
        offset = (s_idx - (len(series_labels) - 1) / 2.0) * bar_w
        color = series_colors[s_idx]
        for g_idx, center in enumerate(centers):
            value = values[label][g_idx]
            yy = y_log(value, lo, hi, y, h)
            bar_h = max(0.8, y + h - yy)
            parts.append(rect(center + offset - bar_w / 2, yy, bar_w * 0.88, bar_h, color, AXIS, 0.45))
    draw_legend(parts, x + 6, y + 5, series_labels, series_colors, "bar", legend_columns)
    parts.append(text(x + w / 2, y + h + 46.0, caption, 8.5))


def draw_lines(
    parts: list[str],
    x: float,
    y: float,
    w: float,
    h: float,
    groups: list[str],
    series_labels: list[str],
    series_colors: list[str],
    values: dict[str, list[float]],
    y_label: str,
    x_label: str,
    caption: str,
    legend_columns: int,
    floor: float = 1e-4,
) -> None:
    all_values = [v for vals in values.values() for v in vals]
    lo, hi, ticks = log_bounds(all_values, floor)
    if len(groups) == 1:
        centers = [x + w / 2]
    else:
        centers = [x + 18 + i * (w - 36) / (len(groups) - 1) for i in range(len(groups))]
    draw_log_axes(
        parts,
        x,
        y,
        w,
        h,
        y_label,
        x_label,
        list(zip(centers, groups)),
        lo,
        hi,
        ticks,
    )
    for s_idx, label in enumerate(series_labels):
        color = series_colors[s_idx]
        pts = [(centers[i], y_log(values[label][i], lo, hi, y, h)) for i in range(len(groups))]
        parts.append(polyline(pts, color, 1.15))
        for px, py in pts:
            parts.append(marker(px, py, color, MARKERS[s_idx % len(MARKERS)]))
    draw_legend(parts, x + 6, y + 5, series_labels, series_colors, "line", legend_columns)
    parts.append(text(x + w / 2, y + h + 46.0, caption, 8.5))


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


def runtime_values(
    runtime_rows: list[dict[str, str]],
    group_key: str,
    groups: list[str],
    metric: str,
    filters: dict[str, str],
    series: list[str],
) -> dict[str, list[float]]:
    data = grouped_mean(runtime_rows, (group_key, "topology"), metric, filters)
    result: dict[str, list[float]] = {}
    for topology in series:
        label = TOPOLOGY_LABELS[topology]
        vals: list[float] = []
        for group in groups:
            vals.append(data.get((group, topology), 0.0))
        result[label] = vals
    return result


def mechanism_values(
    rows: list[dict[str, str]],
    metric: str,
    multiplier: float,
    filters: dict[str, str],
    schemes: list[str],
    models: list[str],
) -> dict[str, list[float]]:
    data = grouped_mean(rows, ("residual_model", "scheme"), metric, filters, multiplier)
    result: dict[str, list[float]] = {}
    for scheme in schemes:
        label = SCHEME_LABELS[scheme]
        result[label] = [data.get((model, scheme), 0.0) for model in models]
    return result


def fig_scalability(runtime_rows: list[dict[str, str]], out: Path) -> list[dict[str, object]]:
    width, height = 960, 650
    panel_w, panel_h = 224, 168
    x_positions = [76, 380, 684]
    y_top, y_bottom = 42, 362
    parts: list[str] = []
    source_rows: list[dict[str, object]] = []

    node_groups = ["4", "6", "8", "12"]
    candidate_groups = ["4", "8", "16"]
    topologies = TOPOLOGY_ORDER
    series_labels = [TOPOLOGY_LABELS[t] for t in topologies]
    colors = SERIES_COLORS_3

    top_filters = {"traffic_load": "medium", "candidate_count": "8", "window": "5"}
    bottom_filters = {"traffic_load": "medium", "node_count": "8", "window": "5"}
    panels = [
        ("computation_time_ms_mean", "Runtime (ms)", "(a) Average runtime by node number", "N"),
        ("frame_length_s_mean", "Frame length (s)", "(b) Average frame length by node number", "N"),
        ("mean_packet_delay_s_mean", "Packet delay (s)", "(c) Average packet delay by node number", "N"),
    ]
    for idx, (metric, y_label, caption, x_label) in enumerate(panels):
        values = runtime_values(runtime_rows, "node_count", node_groups, metric, top_filters, topologies)
        draw_grouped_bars(
            parts,
            x_positions[idx],
            y_top,
            panel_w,
            panel_h,
            [f"N={g}" for g in node_groups],
            series_labels,
            colors,
            values,
            y_label,
            x_label,
            caption,
            2,
            1e-4,
        )
        for label, vals in values.items():
            for group, value in zip(node_groups, vals):
                source_rows.append({"figure": "scalability", "panel": caption, "series": label, "x": group, "value": value})

    panels_bottom = [
        ("computation_time_ms_mean", "Runtime (ms)", "(d) Runtime by candidate count", "Candidate count"),
        ("frame_length_s_mean", "Frame length (s)", "(e) Frame length by candidate count", "Candidate count"),
        ("mean_packet_delay_s_mean", "Packet delay (s)", "(f) Packet delay by candidate count", "Candidate count"),
    ]
    for idx, (metric, y_label, caption, x_label) in enumerate(panels_bottom):
        values = runtime_values(runtime_rows, "candidate_count", candidate_groups, metric, bottom_filters, topologies)
        draw_lines(
            parts,
            x_positions[idx],
            y_bottom,
            panel_w,
            panel_h,
            candidate_groups,
            series_labels,
            colors,
            values,
            y_label,
            x_label,
            caption,
            2,
            1e-4,
        )
        for label, vals in values.items():
            for group, value in zip(candidate_groups, vals):
                source_rows.append({"figure": "scalability", "panel": caption, "series": label, "x": group, "value": value})

    write_svg(out / "fig_asmac_style_scalability_grid.svg", width, height, parts)
    return source_rows


def fig_mechanism(mechanism_rows: list[dict[str, str]], out: Path) -> list[dict[str, object]]:
    width, height = 960, 348
    panel_w, panel_h = 224, 168
    x_positions = [76, 380, 684]
    y = 42
    parts: list[str] = []
    source_rows: list[dict[str, object]] = []

    filters = {"comparison": "full_scheduler", "traffic_load": "medium", "candidate_count": "8", "window": "5"}
    schemes = SCHEME_ORDER
    labels = [SCHEME_LABELS[s] for s in schemes]
    colors = SERIES_COLORS_5
    models = MODEL_ORDER
    groups = [MODEL_LABELS[m] for m in models]
    panels = [
        ("timing_collision_rate_mean", 100.0, "Collision rate (%)", "(a) Timing collision probability", "Residual regime", 1e-3),
        ("frame_length_s_mean", 1.0, "Frame length (s)", "(b) Frame duration", "Residual regime", 1e-2),
        ("mean_packet_delay_s_mean", 1.0, "Packet delay (s)", "(c) Mean packet delay", "Residual regime", 1e-2),
    ]
    for idx, (metric, multiplier, y_label, caption, x_label, floor) in enumerate(panels):
        values = mechanism_values(mechanism_rows, metric, multiplier, filters, schemes, models)
        draw_grouped_bars(
            parts,
            x_positions[idx],
            y,
            panel_w,
            panel_h,
            groups,
            labels,
            colors,
            values,
            y_label,
            x_label,
            caption,
            2,
            floor,
        )
        for label, vals in values.items():
            for group, value in zip(groups, vals):
                source_rows.append({"figure": "mechanism", "panel": caption, "series": label, "x": group, "value": value})

    write_svg(out / "fig_asmac_style_mechanism_comparison.svg", width, height, parts)
    return source_rows


def replay_case_label(scenario_id: str) -> str:
    chunks = scenario_id.split("_")
    if len(chunks) >= 3 and chunks[1] == "val":
        return f"VAL-{chunks[2]}"
    return scenario_id


def replay_values(
    rows: list[dict[str, str]],
    cases: list[str],
    metric: str,
    multiplier: float,
) -> dict[str, list[float]]:
    grouped: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        grouped[replay_case_label(row.get("scenario_id", ""))].append(as_float(row, metric) * multiplier)
    return {"Replay": [mean(grouped[case]) if grouped.get(case) else 0.0 for case in cases]}


def fig_ns3_replay(replay_rows: list[dict[str, str]], out: Path) -> list[dict[str, object]]:
    if not replay_rows:
        return []
    width, height = 960, 348
    panel_w, panel_h = 224, 168
    x_positions = [76, 380, 684]
    y = 42
    parts: list[str] = []
    source_rows: list[dict[str, object]] = []

    cases = sorted({replay_case_label(row.get("scenario_id", "")) for row in replay_rows})
    color = [ASMAC_COLORS["blue"]]
    panels = [
        ("abs_delay_residual_p95_s", 1000.0, "Residual p95 (ms)", "(a) ToA residual tail", "Validation case", 1e-2),
        ("snr_mean_db", 1.0, "SNR (dB)", "(b) Mean received SNR", "Validation case", 1.0),
        ("ray_delay_spread_p95_s", 1.0, "Ray spread (s)", "(c) Multipath delay spread", "Validation case", 1e-3),
    ]
    for idx, (metric, multiplier, y_label, caption, x_label, floor) in enumerate(panels):
        values = replay_values(replay_rows, cases, metric, multiplier)
        draw_grouped_bars(
            parts,
            x_positions[idx],
            y,
            panel_w,
            panel_h,
            cases,
            ["Replay"],
            color,
            values,
            y_label,
            x_label,
            caption,
            1,
            floor,
        )
        for label, vals in values.items():
            for group, value in zip(cases, vals):
                source_rows.append({"figure": "ns3_replay", "panel": caption, "series": label, "x": group, "value": value})

    write_svg(out / "fig_asmac_style_ns3_factory_replay.svg", width, height, parts)
    return source_rows


def write_source_table(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["figure", "panel", "series", "x", "value"])
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, default=Path("experiments/rc_mac_closed_loop/results"))
    parser.add_argument("--out-dir", type=Path, default=None)
    args = parser.parse_args()

    results_dir: Path = args.results_dir
    out_dir: Path = args.out_dir or results_dir / "paper_figures_asmac"

    mechanism_path = results_dir / "mechanism_validation_full" / "summary.csv"
    runtime_path = results_dir / "scalability_runtime_full" / "runtime_summary.csv"
    if not mechanism_path.exists():
        raise FileNotFoundError(mechanism_path)
    if not runtime_path.exists():
        raise FileNotFoundError(runtime_path)

    mechanism_rows = read_csv(mechanism_path)
    runtime_rows = read_csv(runtime_path)
    source_rows = []
    source_rows.extend(fig_scalability(runtime_rows, out_dir))
    source_rows.extend(fig_mechanism(mechanism_rows, out_dir))
    replay_path = results_dir / "ns3_factory_replay" / "ns3_factory_replay_characteristics.csv"
    if replay_path.exists():
        source_rows.extend(fig_ns3_replay(read_csv(replay_path), out_dir))
    write_source_table(out_dir / "asmac_style_source_values.csv", source_rows)
    print(f"Wrote AS-MAC style figures to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
