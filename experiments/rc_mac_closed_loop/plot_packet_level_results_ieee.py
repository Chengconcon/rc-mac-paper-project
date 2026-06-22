#!/usr/bin/env python3
"""Generate IEEE-style packet-level result figures."""

from __future__ import annotations

import argparse
import csv
import math
import shutil
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


DEFAULT_OUTPUT = Path("codex_runs/2026-06-18_packet_level_matrix_final_eval")
DEFAULT_MIRROR = Path(__file__).resolve().parent / "results" / "paper_figures_packet_level_ieee"

SCENARIO_LABELS = {
    "aligned_benign": "aligned",
    "seasonal_mismatch": "seasonal",
    "spatial_mismatch": "spatial",
    "compound_mismatch": "compound",
    "heavy_tail_stress": "stress",
}

SCHEDULER_ORDER = ["nominal", "fixed_guard", "link_level_guard", "tail_only", "covariance_only", "full_drr_rafo"]
SCHEDULER_LABELS = {
    "nominal": "Nominal",
    "fixed_guard": "Fixed guard",
    "link_level_guard": "Link-level",
    "tail_only": "Tail-only",
    "covariance_only": "Covariance",
    "full_drr_rafo": "Full DRR-RAFO",
}
COLORS = {
    "nominal": "#1f77b4",
    "fixed_guard": "#d95319",
    "link_level_guard": "#edb120",
    "tail_only": "#7e2f8e",
    "covariance_only": "#77ac30",
    "full_drr_rafo": "#0072bd",
}
MARKERS = {
    "nominal": "o",
    "fixed_guard": "s",
    "link_level_guard": "^",
    "tail_only": "v",
    "covariance_only": "D",
    "full_drr_rafo": "P",
}


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "font.size": 8,
            "axes.labelsize": 8,
            "legend.fontsize": 6.2,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "axes.linewidth": 0.7,
            "lines.linewidth": 1.05,
            "lines.markersize": 3.8,
            "figure.dpi": 300,
            "savefig.dpi": 300,
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
        }
    )


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def val(row: dict[str, str], key: str, default: float = math.nan) -> float:
    try:
        text = row.get(key, "")
        if text == "":
            return default
        return float(text)
    except (TypeError, ValueError):
        return default


def save(fig: plt.Figure, out_dir: Path, mirror: Path, name: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    mirror.mkdir(parents=True, exist_ok=True)
    for ext in ("svg", "pdf", "png"):
        path = out_dir / f"{name}.{ext}"
        fig.savefig(path, bbox_inches="tight")
        shutil.copy2(path, mirror / path.name)
    plt.close(fig)


def group(rows: list[dict[str, str]], *keys: str) -> dict[tuple, list[dict[str, str]]]:
    out: dict[tuple, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        out[tuple(row.get(k, "") for k in keys)].append(row)
    return out


def figure_pdr(summary: list[dict[str, str]], out: Path, mirror: Path) -> None:
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    scenarios = list(SCENARIO_LABELS)
    for scheduler in SCHEDULER_ORDER:
        ys = []
        for scenario in scenarios:
            row = next((r for r in summary if r["scenario_name"] == scenario and r["scheduler_id"] == scheduler), None)
            ys.append(val(row or {}, "pdr_mean"))
        ax.plot(range(len(scenarios)), ys, marker=MARKERS[scheduler], color=COLORS[scheduler], markerfacecolor="white", label=SCHEDULER_LABELS[scheduler])
    ax.set_xticks(range(len(scenarios)), [SCENARIO_LABELS[s] for s in scenarios], rotation=18)
    ax.set_ylabel("packet delivery ratio")
    ax.set_ylim(0.90, 1.005)
    ax.grid(True, axis="y", linewidth=0.35, alpha=0.35)
    ax.legend(frameon=True, fancybox=False, edgecolor="0.2", ncol=2)
    save(fig, out, mirror, "fig_packet_pdr_by_scenario")


def figure_drop_breakdown(rows: list[dict[str, str]], out: Path, mirror: Path) -> None:
    selected = ["nominal", "fixed_guard", "full_drr_rafo"]
    reasons = ["timing_collision", "same_receiver_collision", "half_duplex_conflict", "channel", "route", "queue", "unknown"]
    reason_map = {
        "timing_collision": "timing_collision",
        "same_receiver_collision": "same_receiver_collision",
        "half_duplex_conflict": "half_duplex_conflict",
        "channel": "channel",
        "route": "route",
        "queue": "queue",
        "unknown": "unknown",
    }
    totals = {s: defaultdict(float) for s in selected}
    for row in rows:
        scheduler = row.get("scheduler_id", "")
        if scheduler not in selected:
            continue
        failure = row.get("failure_reason", "")
        count = val(row, "drop_count", 0.0)
        for label, token in reason_map.items():
            if token in failure:
                totals[scheduler][label] += count
                break
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    bottoms = [0.0] * len(selected)
    colors = ["#1f77b4", "#d95319", "#edb120", "#7e2f8e", "#77ac30", "#4d4d4d", "#bdbdbd"]
    for reason, color in zip(reasons, colors):
        vals = [totals[s][reason] for s in selected]
        ax.bar(range(len(selected)), vals, bottom=bottoms, width=0.58, color=color, edgecolor="0.2", linewidth=0.35, label=reason.replace("_", " "))
        bottoms = [b + v for b, v in zip(bottoms, vals)]
    ax.set_ylim(0.0, max(bottoms) * 1.18 if bottoms else 1.0)
    ax.set_xticks(range(len(selected)), [SCHEDULER_LABELS[s] for s in selected], rotation=12)
    ax.set_ylabel("drop count")
    ax.legend(frameon=True, fancybox=False, edgecolor="0.2", fontsize=5.8)
    save(fig, out, mirror, "fig_packet_drop_reason_breakdown")


def figure_delay(summary: list[dict[str, str]], out: Path, mirror: Path) -> None:
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    scenarios = list(SCENARIO_LABELS)
    for scheduler in ["nominal", "fixed_guard", "tail_only", "full_drr_rafo"]:
        ys = []
        for scenario in scenarios:
            row = next((r for r in summary if r["scenario_name"] == scenario and r["scheduler_id"] == scheduler), None)
            ys.append(val(row or {}, "p95_packet_delay_mean"))
        ax.plot(range(len(scenarios)), ys, marker=MARKERS[scheduler], color=COLORS[scheduler], markerfacecolor="white", label=SCHEDULER_LABELS[scheduler])
    ax.set_xticks(range(len(scenarios)), [SCENARIO_LABELS[s] for s in scenarios], rotation=18)
    ax.set_ylabel("p95 packet delay (s)")
    ax.grid(True, axis="y", linewidth=0.35, alpha=0.35)
    ax.legend(frameon=True, fancybox=False, edgecolor="0.2")
    save(fig, out, mirror, "fig_packet_delay_percentiles")


def figure_collision_pdr(summary: list[dict[str, str]], out: Path, mirror: Path) -> None:
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    for scheduler in SCHEDULER_ORDER:
        vals = [r for r in summary if r["scheduler_id"] == scheduler]
        tx = [val(r, "timing_collision_drops_mean", 0.0) / max(val(r, "number_of_packets", 1.0), 1.0) for r in vals]
        ys = [val(r, "pdr_mean") for r in vals]
        ax.plot(tx, ys, marker=MARKERS[scheduler], linestyle="None", color=COLORS[scheduler], markerfacecolor="white", label=SCHEDULER_LABELS[scheduler])
    ax.set_xlabel("timing-collision drops / packets")
    ax.set_ylabel("packet delivery ratio")
    ax.set_ylim(0.0, 1.02)
    ax.grid(True, linewidth=0.35, alpha=0.35)
    ax.legend(frameon=True, fancybox=False, edgecolor="0.2", ncol=2)
    save(fig, out, mirror, "fig_timing_collision_vs_pdr_tradeoff")


def figure_guard_frame(summary: list[dict[str, str]], out: Path, mirror: Path) -> None:
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    for scheduler in SCHEDULER_ORDER:
        vals = [r for r in summary if r["scheduler_id"] == scheduler]
        ax.plot(
            [val(r, "guard_overhead_mean_mean") for r in vals],
            [val(r, "frame_length_mean_mean") for r in vals],
            marker=MARKERS[scheduler],
            linestyle="None",
            color=COLORS[scheduler],
            markerfacecolor="white",
            label=SCHEDULER_LABELS[scheduler],
        )
    ax.set_xlabel("guard overhead (s)")
    ax.set_ylabel("frame length (s)")
    ax.grid(True, linewidth=0.35, alpha=0.35)
    ax.legend(frameon=True, fancybox=False, edgecolor="0.2", ncol=2)
    save(fig, out, mirror, "fig_guard_overhead_frame_length")


def figure_route_switch(summary: list[dict[str, str]], out: Path, mirror: Path) -> None:
    fig, ax1 = plt.subplots(figsize=(3.45, 2.25))
    scenario = "heavy_tail_stress"
    selected = ["nominal", "fixed_guard", "route_then_guard", "full_drr_rafo"]
    selected = [s for s in selected if any(r["scheduler_id"] == s for r in summary)]
    if "route_then_guard" not in selected:
        selected = ["nominal", "fixed_guard", "tail_only", "full_drr_rafo"]
    pdr = []
    delay = []
    for scheduler in selected:
        row = next((r for r in summary if r["scenario_name"] == scenario and r["scheduler_id"] == scheduler), None)
        pdr.append(val(row or {}, "pdr_mean"))
        delay.append(val(row or {}, "p95_packet_delay_mean"))
    x = range(len(selected))
    ax1.bar([i - 0.18 for i in x], pdr, width=0.36, color="#4f81bd", edgecolor="0.2", linewidth=0.4, label="PDR")
    ax1.set_ylabel("PDR")
    ax1.set_ylim(0.0, 1.02)
    ax2 = ax1.twinx()
    ax2.bar([i + 0.18 for i in x], delay, width=0.36, color="#d95319", edgecolor="0.2", linewidth=0.4, label="p95 delay")
    ax2.set_ylabel("p95 delay (s)")
    ax1.set_xticks(list(x), [SCHEDULER_LABELS.get(s, s) for s in selected], rotation=15)
    lines, labels = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines + lines2, labels + labels2, frameon=True, fancybox=False, edgecolor="0.2")
    save(fig, out, mirror, "fig_route_switch_packet_outcome")


def figure_runtime(runtime: list[dict[str, str]], out: Path, mirror: Path) -> None:
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    vals = [next((r for r in runtime if r["scheduler_id"] == s), None) for s in SCHEDULER_ORDER]
    xs = range(len(SCHEDULER_ORDER))
    ax.bar(xs, [val(r or {}, "runtime_mean_ms_mean") for r in vals], color=[COLORS[s] for s in SCHEDULER_ORDER], edgecolor="0.2", linewidth=0.4)
    ax.set_xticks(xs, [SCHEDULER_LABELS[s] for s in SCHEDULER_ORDER], rotation=22)
    ax.set_ylabel("scheduler runtime (ms)")
    ax.grid(True, axis="y", linewidth=0.35, alpha=0.35)
    save(fig, out, mirror, "fig_runtime_packet_eval")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--mirror", type=Path, default=DEFAULT_MIRROR)
    args = parser.parse_args()
    style()
    tables = args.output / "tables"
    fig_dir = args.output / "figures"
    summary = read_csv(tables / "packet_outcome_summary_by_scenario.csv")
    drop = read_csv(tables / "drop_reason_breakdown.csv")
    runtime = read_csv(tables / "runtime_packet_eval_summary.csv")
    figure_pdr(summary, fig_dir, args.mirror)
    figure_drop_breakdown(drop, fig_dir, args.mirror)
    figure_delay(summary, fig_dir, args.mirror)
    figure_collision_pdr(summary, fig_dir, args.mirror)
    figure_guard_frame(summary, fig_dir, args.mirror)
    figure_route_switch(summary, fig_dir, args.mirror)
    figure_runtime(runtime, fig_dir, args.mirror)
    print(f"wrote figures to {fig_dir} and {args.mirror}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
