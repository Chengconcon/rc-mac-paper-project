#!/usr/bin/env python3
"""Build lightweight RC-MAC result dashboards and artifact indexes.

This script intentionally uses only the Python standard library. The goal is to
make the experiment outputs browsable without adding plotting dependencies.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import math
from datetime import datetime
from pathlib import Path
from statistics import mean
from typing import Iterable


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SMOKE_DIR = ROOT / "experiment_smoke_outputs"
DEFAULT_OUTPUT_DIR = ROOT / "artifacts" / "smoke_queue_aware_dashboard"

BASELINE_LABELS = {
    "nominal": "Nominal",
    "fixed_guard": "Fixed guard",
    "link_level": "Link-level",
    "tail_only": "Tail-only",
    "covariance_only": "Cov-only",
    "full_rc_mac": "Full RC-MAC",
    "full_rc_mac_equal_slot": "Equal-slot",
    "full_rc_mac_one_opportunity": "One-opportunity",
}

BASELINE_ORDER = [
    "nominal",
    "fixed_guard",
    "link_level",
    "tail_only",
    "covariance_only",
    "full_rc_mac",
    "full_rc_mac_equal_slot",
    "full_rc_mac_one_opportunity",
]

MAIN_BASELINES = [
    "nominal",
    "fixed_guard",
    "link_level",
    "full_rc_mac",
    "full_rc_mac_equal_slot",
    "full_rc_mac_one_opportunity",
]

COMPACT_BASELINES = ["nominal", "link_level", "full_rc_mac", "full_rc_mac_equal_slot"]

COLORS = {
    "nominal": "#6b7280",
    "fixed_guard": "#d97706",
    "link_level": "#2563eb",
    "tail_only": "#7c3aed",
    "covariance_only": "#059669",
    "full_rc_mac": "#dc2626",
    "full_rc_mac_equal_slot": "#0891b2",
    "full_rc_mac_one_opportunity": "#9333ea",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def fnum(row: dict[str, str], key: str, default: float = 0.0) -> float:
    try:
        return float(row.get(key, "") or default)
    except ValueError:
        return default


def finite_max(values: Iterable[float], fallback: float = 1.0) -> float:
    vals = [v for v in values if math.isfinite(v)]
    if not vals:
        return fallback
    return max(max(vals), fallback)


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def rel_display(path: Path, root: Path = ROOT) -> str:
    full = path if path.is_absolute() else root / path
    try:
        return str(full.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(full)


def line_count(path: Path) -> int:
    try:
        with path.open("r", encoding="utf-8-sig", errors="replace") as f:
            return sum(1 for _ in f)
    except UnicodeDecodeError:
        return 0


def svg_header(width: int, height: int) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img">',
        "<style>",
        "text{font-family:Arial,Helvetica,sans-serif;fill:#111827}",
        ".title{font-size:20px;font-weight:700}",
        ".axis{font-size:11px;fill:#4b5563}",
        ".tick{stroke:#e5e7eb;stroke-width:1}",
        ".label{font-size:12px}",
        ".legend{font-size:12px;fill:#374151}",
        ".note{font-size:11px;fill:#6b7280}",
        "</style>",
    ]


def write_grouped_bar_svg(
    path: Path,
    rows: list[dict[str, str]],
    title: str,
    metric: str,
    baselines: list[str],
    scale: float = 1.0,
    suffix: str = "",
    decimals: int = 2,
) -> None:
    cases = sorted({row["case_id"] for row in rows})
    lookup = {(row["case_id"], row["baseline"]): fnum(row, metric) * scale for row in rows}
    max_val = finite_max(lookup.values())

    width = 1180
    height = 620
    left = 80
    right = 40
    top = 72
    bottom = 112
    plot_w = width - left - right
    plot_h = height - top - bottom
    group_w = plot_w / max(len(cases), 1)
    bar_gap = 5
    bar_w = max(10, (group_w - 34) / max(len(baselines), 1) - bar_gap)

    lines = svg_header(width, height)
    lines.append(f'<text class="title" x="{left}" y="36">{esc(title)}</text>')
    lines.append(f'<text class="note" x="{left}" y="58">Source: demand-aware smoke case-baseline summary</text>')

    ticks = 5
    for i in range(ticks + 1):
        val = max_val * i / ticks
        y = top + plot_h - (val / max_val) * plot_h
        lines.append(f'<line class="tick" x1="{left}" y1="{y:.1f}" x2="{width-right}" y2="{y:.1f}"/>')
        lines.append(f'<text class="axis" x="{left-8}" y="{y+4:.1f}" text-anchor="end">{val:.{decimals}f}{suffix}</text>')

    for ci, case_id in enumerate(cases):
        group_x = left + ci * group_w + 18
        for bi, baseline in enumerate(baselines):
            value = lookup.get((case_id, baseline), 0.0)
            h = (value / max_val) * plot_h if max_val else 0.0
            x = group_x + bi * (bar_w + bar_gap)
            y = top + plot_h - h
            color = COLORS.get(baseline, "#4b5563")
            lines.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{h:.1f}" '
                f'rx="2" fill="{color}"><title>{esc(case_id)} {esc(BASELINE_LABELS.get(baseline, baseline))}: '
                f'{value:.{decimals}f}{suffix}</title></rect>'
            )
        lines.append(
            f'<text class="axis" x="{left + ci * group_w + group_w / 2:.1f}" '
            f'y="{height-70}" text-anchor="middle">{esc(case_id)}</text>'
        )

    legend_x = left
    legend_y = height - 42
    for baseline in baselines:
        color = COLORS.get(baseline, "#4b5563")
        label = BASELINE_LABELS.get(baseline, baseline)
        lines.append(f'<rect x="{legend_x}" y="{legend_y-10}" width="12" height="12" fill="{color}" rx="2"/>')
        lines.append(f'<text class="legend" x="{legend_x+18}" y="{legend_y}">{esc(label)}</text>')
        legend_x += max(104, len(label) * 7 + 34)

    lines.append("</svg>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def write_scatter_svg(path: Path, rows: list[dict[str, str]], title: str) -> None:
    points = [
        {
            "case_id": row["case_id"],
            "baseline": row["baseline"],
            "x": fnum(row, "frame_length_s_mean"),
            "y": fnum(row, "collision_rate_mean") * 100.0,
        }
        for row in rows
        if row["baseline"] in MAIN_BASELINES
    ]
    max_x = finite_max((p["x"] for p in points))
    max_y = finite_max((p["y"] for p in points), fallback=0.5)
    min_x = min((p["x"] for p in points), default=0.0)
    x_pad = max((max_x - min_x) * 0.08, 0.2)
    min_x = max(0.0, min_x - x_pad)
    max_x += x_pad
    max_y *= 1.12

    width = 980
    height = 620
    left = 88
    right = 190
    top = 72
    bottom = 80
    plot_w = width - left - right
    plot_h = height - top - bottom

    def sx(value: float) -> float:
        return left + ((value - min_x) / max(max_x - min_x, 1e-9)) * plot_w

    def sy(value: float) -> float:
        return top + plot_h - (value / max(max_y, 1e-9)) * plot_h

    lines = svg_header(width, height)
    lines.append(f'<text class="title" x="{left}" y="36">{esc(title)}</text>')
    lines.append(f'<text class="note" x="{left}" y="58">Lower-left is better: shorter frame and fewer timing conflicts.</text>')

    for i in range(6):
        yv = max_y * i / 5
        y = sy(yv)
        lines.append(f'<line class="tick" x1="{left}" y1="{y:.1f}" x2="{left+plot_w}" y2="{y:.1f}"/>')
        lines.append(f'<text class="axis" x="{left-10}" y="{y+4:.1f}" text-anchor="end">{yv:.2f}%</text>')
    for i in range(6):
        xv = min_x + (max_x - min_x) * i / 5
        x = sx(xv)
        lines.append(f'<line class="tick" x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{top+plot_h}"/>')
        lines.append(f'<text class="axis" x="{x:.1f}" y="{top+plot_h+24}" text-anchor="middle">{xv:.2f}s</text>')

    lines.append(f'<text class="axis" x="{left + plot_w / 2}" y="{height-18}" text-anchor="middle">Mean frame length</text>')
    lines.append(
        f'<text class="axis" transform="translate(22 {top + plot_h / 2}) rotate(-90)" text-anchor="middle">Mean collision rate</text>'
    )
    lines.append(f'<line x1="{left}" y1="{top+plot_h}" x2="{left+plot_w}" y2="{top+plot_h}" stroke="#9ca3af"/>')
    lines.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top+plot_h}" stroke="#9ca3af"/>')

    case_marks = {"SMK_01": "1", "SMK_02": "2", "SMK_03": "3", "SMK_04": "4"}
    for point in points:
        x = sx(point["x"])
        y = sy(point["y"])
        color = COLORS.get(point["baseline"], "#4b5563")
        label = case_marks.get(point["case_id"], point["case_id"][-1:])
        lines.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="{color}" opacity="0.86"/>')
        lines.append(f'<text class="axis" x="{x:.1f}" y="{y+3.8:.1f}" text-anchor="middle" fill="#ffffff">{esc(label)}</text>')

    legend_x = width - right + 35
    legend_y = top + 12
    for baseline in MAIN_BASELINES:
        color = COLORS.get(baseline, "#4b5563")
        lines.append(f'<rect x="{legend_x}" y="{legend_y-10}" width="12" height="12" fill="{color}" rx="2"/>')
        lines.append(f'<text class="legend" x="{legend_x+18}" y="{legend_y}">{esc(BASELINE_LABELS[baseline])}</text>')
        legend_y += 24
    legend_y += 12
    for case_id, mark in case_marks.items():
        lines.append(f'<text class="legend" x="{legend_x}" y="{legend_y}">{esc(mark)} = {esc(case_id)}</text>')
        legend_y += 20

    lines.append("</svg>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def write_wait_svg(path: Path, rows: list[dict[str, str]]) -> None:
    selected = [row for row in rows if row["baseline"] == "full_rc_mac"]
    cases = sorted(row["case_id"] for row in selected)
    metrics = [
        ("mean_packet_delay_s_mean", "Packet delay", "#dc2626"),
        ("mean_service_wait_s_mean", "Service wait", "#2563eb"),
        ("mean_link_queue_wait_s_mean", "Same-link queue", "#059669"),
    ]
    max_val = finite_max(fnum(row, metric) for row in selected for metric, _, _ in metrics)

    width = 920
    height = 560
    left = 82
    right = 40
    top = 72
    bottom = 108
    plot_w = width - left - right
    plot_h = height - top - bottom
    group_w = plot_w / max(len(cases), 1)
    bar_w = 48

    lines = svg_header(width, height)
    lines.append(f'<text class="title" x="{left}" y="36">Full RC-MAC Delay and Waiting Components</text>')
    lines.append(f'<text class="note" x="{left}" y="58">Representative stress demand; queue wait is a subset of service wait, not an additive stack.</text>')

    for i in range(6):
        val = max_val * i / 5
        y = top + plot_h - (val / max_val) * plot_h
        lines.append(f'<line class="tick" x1="{left}" y1="{y:.1f}" x2="{width-right}" y2="{y:.1f}"/>')
        lines.append(f'<text class="axis" x="{left-8}" y="{y+4:.1f}" text-anchor="end">{val:.1f}s</text>')

    lookup = {row["case_id"]: row for row in selected}
    for ci, case_id in enumerate(cases):
        row = lookup[case_id]
        group_x = left + ci * group_w + group_w / 2 - (bar_w * len(metrics) + 12 * (len(metrics) - 1)) / 2
        for mi, (metric, label, color) in enumerate(metrics):
            value = fnum(row, metric)
            h = (value / max_val) * plot_h if max_val else 0.0
            x = group_x + mi * (bar_w + 12)
            y = top + plot_h - h
            lines.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w}" height="{h:.1f}" rx="2" fill="{color}">'
                f'<title>{esc(case_id)} {esc(label)}: {value:.3f}s</title></rect>'
            )
        lines.append(f'<text class="axis" x="{left + ci * group_w + group_w / 2:.1f}" y="{height-70}" text-anchor="middle">{esc(case_id)}</text>')

    legend_x = left
    legend_y = height - 42
    for _, label, color in metrics:
        lines.append(f'<rect x="{legend_x}" y="{legend_y-10}" width="12" height="12" fill="{color}" rx="2"/>')
        lines.append(f'<text class="legend" x="{legend_x+18}" y="{legend_y}">{esc(label)}</text>')
        legend_x += max(120, len(label) * 7 + 34)

    lines.append("</svg>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def write_count_svg(path: Path, rows: list[dict[str, str]], title: str) -> None:
    grouped: dict[str, list[float]] = {}
    for row in rows:
        grouped.setdefault(row["case_id"], []).append(fnum(row, "packet_count"))
    cases = sorted(grouped)
    values = {case: mean(grouped[case]) for case in cases}
    max_val = finite_max(values.values())

    width = 760
    height = 460
    left = 78
    right = 36
    top = 70
    bottom = 88
    plot_w = width - left - right
    plot_h = height - top - bottom
    bar_w = min(82, plot_w / max(len(cases), 1) * 0.45)

    lines = svg_header(width, height)
    lines.append(f'<text class="title" x="{left}" y="36">{esc(title)}</text>')
    lines.append(f'<text class="note" x="{left}" y="58">Mean packets per 600 s smoke run, grouped over three seeds.</text>')

    for i in range(5):
        val = max_val * i / 4
        y = top + plot_h - (val / max_val) * plot_h
        lines.append(f'<line class="tick" x1="{left}" y1="{y:.1f}" x2="{width-right}" y2="{y:.1f}"/>')
        lines.append(f'<text class="axis" x="{left-8}" y="{y+4:.1f}" text-anchor="end">{val:.0f}</text>')

    for ci, case_id in enumerate(cases):
        value = values[case_id]
        cx = left + (ci + 0.5) * plot_w / len(cases)
        h = (value / max_val) * plot_h if max_val else 0.0
        x = cx - bar_w / 2
        y = top + plot_h - h
        lines.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{h:.1f}" rx="2" fill="#2563eb"/>')
        lines.append(f'<text class="label" x="{cx:.1f}" y="{y-8:.1f}" text-anchor="middle">{value:.0f}</text>')
        lines.append(f'<text class="axis" x="{cx:.1f}" y="{height-48}" text-anchor="middle">{esc(case_id)}</text>')

    lines.append("</svg>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def core_table(rows: list[dict[str, str]]) -> list[dict[str, object]]:
    out: list[dict[str, object]] = []
    for row in rows:
        if row["baseline"] not in MAIN_BASELINES:
            continue
        out.append(
            {
                "case_id": row["case_id"],
                "baseline": BASELINE_LABELS.get(row["baseline"], row["baseline"]),
                "frame_length_s": f"{fnum(row, 'frame_length_s_mean'):.4f}",
                "collision_rate_pct": f"{fnum(row, 'collision_rate_mean') * 100.0:.4f}",
                "mean_packet_delay_s": f"{fnum(row, 'mean_packet_delay_s_mean'):.4f}",
                "mean_service_wait_s": f"{fnum(row, 'mean_service_wait_s_mean'):.4f}",
                "mean_link_queue_wait_s": f"{fnum(row, 'mean_link_queue_wait_s_mean'):.4f}",
                "objective": f"{fnum(row, 'objective_mean'):.4f}",
            }
        )
    return out


def delta_table(rows: list[dict[str, str]]) -> list[dict[str, object]]:
    by_case = {(row["case_id"], row["baseline"]): row for row in rows}
    out: list[dict[str, object]] = []
    for case_id in sorted({row["case_id"] for row in rows}):
        nominal = by_case[(case_id, "nominal")]
        full = by_case[(case_id, "full_rc_mac")]
        equal_slot = by_case[(case_id, "full_rc_mac_equal_slot")]
        out.append(
            {
                "case_id": case_id,
                "full_collision_drop_pp": f"{(fnum(nominal, 'collision_rate_mean') - fnum(full, 'collision_rate_mean')) * 100.0:.4f}",
                "full_frame_overhead_s": f"{fnum(full, 'frame_length_s_mean') - fnum(nominal, 'frame_length_s_mean'):.4f}",
                "full_delay_overhead_s": f"{fnum(full, 'mean_packet_delay_s_mean') - fnum(nominal, 'mean_packet_delay_s_mean'):.4f}",
                "equal_slot_frame_penalty_vs_full_s": f"{fnum(equal_slot, 'frame_length_s_mean') - fnum(full, 'frame_length_s_mean'):.4f}",
            }
        )
    return out


def inventory(paths: list[Path], root: Path) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for path in paths:
        path = path if path.is_absolute() else ROOT / path
        if not path.exists():
            rows.append({"path": str(path), "status": "missing"})
            continue
        display_path = str(path)
        try:
            display_path = str(path.resolve().relative_to(root.resolve()))
        except ValueError:
            pass
        rows.append(
            {
                "path": display_path,
                "status": "present",
                "bytes": path.stat().st_size,
                "lines": line_count(path) if path.suffix.lower() in {".csv", ".json", ".md", ".txt"} else "",
                "sha256": sha256_file(path),
                "last_write_time": datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds"),
            }
        )
    return rows


def markdown_table(rows: list[dict[str, object]], limit: int | None = None) -> str:
    items = rows[:limit] if limit else rows
    if not items:
        return ""
    fields = list(items[0].keys())
    lines = ["| " + " | ".join(fields) + " |", "| " + " | ".join("---" for _ in fields) + " |"]
    for row in items:
        lines.append("| " + " | ".join(esc(row.get(field, "")) for field in fields) + " |")
    return "\n".join(lines)


def build_dashboard(args: argparse.Namespace) -> None:
    stage_dir: Path = args.stage_dir
    out_dir: Path = args.output_dir
    stage_label: str = args.stage_label
    demand_label: str = args.demand_label
    stage_slug = stage_label.strip().lower().replace(" ", "_")
    fig_dir = out_dir / "figures"
    table_dir = out_dir / "tables"
    out_dir.mkdir(parents=True, exist_ok=True)
    fig_dir.mkdir(parents=True, exist_ok=True)
    table_dir.mkdir(parents=True, exist_ok=True)

    case_summary_path = stage_dir / args.case_summary_name
    candidate_summary_path = stage_dir / args.candidate_summary_name
    candidate_cycle_path = stage_dir / args.cycle_metrics_name
    run_meta_path = stage_dir / args.run_meta_name
    stage_run_summary_path = stage_dir / (args.stage_run_summary_name or f"{stage_slug}_run_summary.csv")
    adapter_summary_path = stage_dir / (args.adapter_summary_name or f"{stage_slug}_adapter_summary.csv")
    representative_demand_path = stage_dir / args.representative_demand_summary_name
    traffic_demand_path = stage_dir / args.traffic_demand_summary_name

    rows = read_csv(case_summary_path)
    traffic_rows = read_csv(traffic_demand_path) if traffic_demand_path.exists() else []

    write_grouped_bar_svg(
        fig_dir / "collision_rate_by_case.svg",
        rows,
        "Collision Rate by Case and Baseline",
        "collision_rate_mean",
        MAIN_BASELINES,
        scale=100.0,
        suffix="%",
        decimals=2,
    )
    write_grouped_bar_svg(
        fig_dir / "frame_length_by_case.svg",
        rows,
        "Frame Length by Case and Baseline",
        "frame_length_s_mean",
        MAIN_BASELINES,
        suffix="s",
        decimals=2,
    )
    write_grouped_bar_svg(
        fig_dir / "mean_packet_delay_by_case.svg",
        rows,
        f"Mean Packet Delay under {demand_label}",
        "mean_packet_delay_s_mean",
        COMPACT_BASELINES,
        suffix="s",
        decimals=1,
    )
    write_scatter_svg(fig_dir / "frame_collision_tradeoff.svg", rows, "Frame-Collision Tradeoff")
    write_wait_svg(fig_dir / "full_rc_mac_wait_components.svg", rows)
    if traffic_rows:
        write_count_svg(fig_dir / "traffic_rate_packet_counts.svg", traffic_rows, "Traffic-Rate Demand Volume")

    core_rows = core_table(rows)
    delta_rows = delta_table(rows)
    write_csv(table_dir / "selected_case_baseline_metrics.csv", core_rows)
    write_csv(table_dir / "full_rc_mac_deltas_vs_nominal.csv", delta_rows)

    managed_inputs = [
        case_summary_path,
        candidate_summary_path,
        candidate_cycle_path,
        run_meta_path,
        stage_run_summary_path,
        adapter_summary_path,
        representative_demand_path,
        traffic_demand_path,
        stage_dir / "candidate_traffic_rate_regression" / args.candidate_summary_name,
        stage_dir / "candidate_queue_regression" / args.candidate_summary_name,
    ]
    inventory_rows = inventory(managed_inputs, ROOT)
    write_csv(table_dir / "managed_data_inventory.csv", inventory_rows)

    with run_meta_path.open("r", encoding="utf-8-sig") as f:
        run_meta = json.load(f)

    manifest = {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "stage_label": stage_label,
        "dashboard_dir": rel_display(out_dir),
        "source_stage_dir": rel_display(stage_dir),
        "scenario_count": run_meta.get("scenario_count"),
        "summary_rows": run_meta.get("combined_row_count"),
        "cycle_metric_rows": run_meta.get("combined_cycle_row_count"),
        "explicit_packet_demand_scenario_count": run_meta.get("explicit_packet_demand_scenario_count"),
        "figures": sorted(str(path.relative_to(out_dir)) for path in fig_dir.glob("*.svg")),
        "tables": sorted(str(path.relative_to(out_dir)) for path in table_dir.glob("*.csv")),
        "notes": [
            f"Packet-delay figures use {demand_label}.",
            "Check whether this dashboard is a first-pass sample or a full validation/main run before citing it.",
        ],
    }
    (out_dir / "artifact_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    cleanup_text = f"""# Data Management and Cleanup Plan

## Keep as Canonical {stage_label} Outputs

- `{rel_display(candidate_summary_path)}`
- `{rel_display(candidate_cycle_path)}`
- `{rel_display(case_summary_path)}`
- `{rel_display(run_meta_path)}`
- `{rel_display(representative_demand_path)}`
- `{rel_display(traffic_demand_path)}`

## Keep as Generated Human-Facing View

- `{rel_display(out_dir / 'index.html')}`
- `{rel_display(out_dir / 'README.md')}`
- `{rel_display(fig_dir / '*.svg')}`
- `{rel_display(table_dir / '*.csv')}`

## Scratch / Regression Outputs

These are useful while debugging but should not be cited as primary evidence:

- `{rel_display(stage_dir / 'candidate_queue_regression')}/`
- `{rel_display(stage_dir / 'candidate_traffic_rate_regression')}/`

Recommended policy: keep scratch directories until validation traces run once,
then archive or remove them after the dashboard manifest has been checked.

## Next Runs

For validation/main stages, write each stage to a separate stage directory and
immediately generate a dashboard. Do not mix validation outputs into the smoke
directory.
"""
    (out_dir / "cleanup_plan.md").write_text(cleanup_text, encoding="utf-8")

    figure_cards = [
        ("collision_rate_by_case.svg", "Collision Rate"),
        ("frame_length_by_case.svg", "Frame Length"),
        ("frame_collision_tradeoff.svg", "Frame-Collision Tradeoff"),
        ("mean_packet_delay_by_case.svg", "Mean Packet Delay"),
        ("full_rc_mac_wait_components.svg", "Full RC-MAC Wait Components"),
    ]
    if traffic_rows:
        figure_cards.append(("traffic_rate_packet_counts.svg", "Traffic-Rate Demand Volume"))

    summary_lines = [
        f"# RC-MAC {stage_label} Queue-Aware Dashboard",
        "",
        f"This dashboard is the human-facing view of the current {stage_label} outputs.",
        "",
        "## Scope",
        "",
        f"- scenarios: {run_meta.get('scenario_count')}",
        f"- summary rows: {run_meta.get('combined_row_count')}",
        f"- cycle metric rows: {run_meta.get('combined_cycle_row_count')}",
        f"- explicit packet-demand scenarios: {run_meta.get('explicit_packet_demand_scenario_count')}",
        "",
        f"Packet-delay figures use {demand_label}. Check the manifest notes before citing them.",
        "",
        "## Figures",
        "",
    ]
    for filename, title in figure_cards:
        summary_lines.extend([f"### {title}", "", f"![{title}](figures/{filename})", ""])
    summary_lines.extend(
        [
            "## Full RC-MAC Deltas vs Nominal",
            "",
            markdown_table(delta_rows),
            "",
            "## Managed Data Inventory",
            "",
            markdown_table(inventory_rows),
            "",
            "## Cleanup Plan",
            "",
            "See `cleanup_plan.md` in this directory.",
            "",
        ]
    )
    (out_dir / "README.md").write_text("\n".join(summary_lines), encoding="utf-8")

    html_cards = "\n".join(
        f'<section><h2>{esc(title)}</h2><img src="figures/{esc(filename)}" alt="{esc(title)}"/></section>'
        for filename, title in figure_cards
    )
    html_doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <title>RC-MAC {esc(stage_label)} Queue-Aware Dashboard</title>
  <style>
    body{{font-family:Arial,Helvetica,sans-serif;margin:32px;color:#111827;background:#f9fafb}}
    header,section{{background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:18px 22px;margin-bottom:20px}}
    h1{{margin:0 0 8px;font-size:26px}}
    h2{{font-size:18px;margin:0 0 14px}}
    p,li{{line-height:1.55}}
    img{{max-width:100%;height:auto;border:1px solid #e5e7eb;background:#fff}}
    code{{background:#f3f4f6;padding:2px 4px;border-radius:4px}}
    table{{border-collapse:collapse;width:100%;font-size:13px;background:#fff}}
    th,td{{border:1px solid #e5e7eb;padding:7px;text-align:left}}
    th{{background:#f3f4f6}}
  </style>
</head>
<body>
  <header>
    <h1>RC-MAC {esc(stage_label)} Queue-Aware Dashboard</h1>
    <p>Human-facing view generated from {esc(stage_label)} CSV outputs.</p>
    <ul>
      <li>Scenarios: {esc(run_meta.get('scenario_count'))}</li>
      <li>Summary rows: {esc(run_meta.get('combined_row_count'))}</li>
      <li>Cycle metric rows: {esc(run_meta.get('combined_cycle_row_count'))}</li>
      <li>Explicit packet-demand scenarios: {esc(run_meta.get('explicit_packet_demand_scenario_count'))}</li>
    </ul>
    <p><strong>Boundary:</strong> packet-delay figures use {esc(demand_label)}. Check the manifest notes before citing them.</p>
  </header>
  {html_cards}
  <section>
    <h2>Full RC-MAC Deltas vs Nominal</h2>
    {markdown_to_html_table(delta_rows)}
  </section>
  <section>
    <h2>Managed Files</h2>
    {markdown_to_html_table(inventory_rows)}
  </section>
</body>
</html>
"""
    (out_dir / "index.html").write_text(html_doc, encoding="utf-8")

    print(json.dumps(manifest, ensure_ascii=False, indent=2))


def markdown_to_html_table(rows: list[dict[str, object]]) -> str:
    if not rows:
        return "<p>No rows.</p>"
    fields = list(rows[0].keys())
    head = "".join(f"<th>{esc(field)}</th>" for field in fields)
    body = []
    for row in rows:
        body.append("<tr>" + "".join(f"<td>{esc(row.get(field, ''))}</td>" for field in fields) + "</tr>")
    return "<table><thead><tr>" + head + "</tr></thead><tbody>" + "".join(body) + "</tbody></table>"


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate RC-MAC SVG dashboard and data-management files.")
    parser.add_argument("--stage-dir", "--smoke-dir", type=Path, default=DEFAULT_SMOKE_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--stage-label", default="Smoke")
    parser.add_argument("--demand-label", default="Representative Demand")
    parser.add_argument("--case-summary-name", default="demand_aware_candidate_smoke_case_baseline_summary.csv")
    parser.add_argument("--candidate-summary-name", default="candidate_smoke_evaluator_summary.csv")
    parser.add_argument("--cycle-metrics-name", default="candidate_smoke_cycle_metrics.csv")
    parser.add_argument("--run-meta-name", default="candidate_smoke_evaluator_summary.json")
    parser.add_argument("--stage-run-summary-name", default="")
    parser.add_argument("--adapter-summary-name", default="")
    parser.add_argument("--representative-demand-summary-name", default="packet_demand_summary.csv")
    parser.add_argument("--traffic-demand-summary-name", default="packet_demand_traffic_rate_summary.csv")
    args = parser.parse_args()
    build_dashboard(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
