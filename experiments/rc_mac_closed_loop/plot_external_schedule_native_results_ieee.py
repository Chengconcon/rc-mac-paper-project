#!/usr/bin/env python3
"""Plot IEEE-style native external-schedule evaluation figures."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import matplotlib.pyplot as plt

from external_schedule_native_common import DEFAULT_OUTPUT, as_float, read_csv


SCHED_ORDER = ["nominal", "channel_quality_route_only", "fixed_guard", "tail_only", "covariance_only", "full_drr_rafo"]
SCHED_LABELS = {
    "nominal": "Nominal",
    "channel_quality_route_only": "CQ-route",
    "fixed_guard": "Fixed",
    "tail_only": "Tail",
    "covariance_only": "Cov.",
    "full_drr_rafo": "Full",
}


def avg_by(rows, x_key, y_key):
    data = {}
    for row in rows:
        key = row[x_key]
        data.setdefault(key, []).append(as_float(row[y_key]))
    return {k: sum(v) / len(v) for k, v in data.items() if v}


def save_all(fig, out_dir: Path, name: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for ext in ["svg", "pdf", "png"]:
        fig.savefig(out_dir / f"{name}.{ext}", bbox_inches="tight", dpi=300)


def style():
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.size": 8,
            "axes.linewidth": 0.8,
            "xtick.direction": "in",
            "ytick.direction": "in",
            "legend.frameon": True,
            "legend.fancybox": False,
        }
    )


def grouped_bar(rows, metric, ylabel, out_dir, name):
    scenarios = sorted({r["scenario_name"] for r in rows})
    width = 0.12
    x = list(range(len(scenarios)))
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    for si, sched in enumerate(SCHED_ORDER):
        values = []
        for scenario in scenarios:
            vals = [as_float(r[metric]) for r in rows if r["scenario_name"] == scenario and r["scheduler_id"] == sched]
            values.append(sum(vals) / len(vals) if vals else 0.0)
        ax.bar([v + (si - (len(SCHED_ORDER) - 1) / 2.0) * width for v in x], values, width=width, label=SCHED_LABELS[sched])
    ax.set_ylabel(ylabel)
    ax.set_xticks(x)
    ax.set_xticklabels([s.replace("_", "\n") for s in scenarios], fontsize=7)
    ax.legend(ncol=2, fontsize=6, loc="best")
    ax.grid(axis="y", alpha=0.25, linewidth=0.5)
    save_all(fig, out_dir, name)
    plt.close(fig)


def line_by_scheduler(rows, metric, ylabel, out_dir, name):
    scenarios = sorted({r["scenario_name"] for r in rows})
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    markers = ["o", "s", "^", "d", "v", "P"]
    for marker, sched in zip(markers, SCHED_ORDER):
        values = []
        for scenario in scenarios:
            vals = [as_float(r[metric]) for r in rows if r["scenario_name"] == scenario and r["scheduler_id"] == sched]
            values.append(sum(vals) / len(vals) if vals else 0.0)
        ax.plot(range(len(scenarios)), values, marker=marker, linewidth=1.0, markersize=3, label=SCHED_LABELS[sched])
    ax.set_ylabel(ylabel)
    ax.set_xticks(range(len(scenarios)))
    ax.set_xticklabels([s.replace("_", "\n") for s in scenarios], fontsize=7)
    ax.legend(ncol=2, fontsize=6, loc="best")
    ax.grid(axis="y", alpha=0.25, linewidth=0.5)
    save_all(fig, out_dir, name)
    plt.close(fig)


def drop_breakdown(rows, out_dir):
    selected = ["nominal", "channel_quality_route_only", "fixed_guard", "tail_only", "covariance_only", "full_drr_rafo"]
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    route = []
    channel = []
    unknown = []
    for sched in selected:
        sched_rows = [r for r in rows if r["scheduler_id"] == sched]
        route.append(sum(as_float(r["route_drops"]) for r in sched_rows) / max(len(sched_rows), 1))
        channel.append(sum(as_float(r["channel_drops"]) for r in sched_rows) / max(len(sched_rows), 1))
        unknown.append(sum(as_float(r["unknown_drops"]) for r in sched_rows) / max(len(sched_rows), 1))
    x = range(len(selected))
    ax.bar(x, route, label="route/no-path")
    ax.bar(x, channel, bottom=route, label="channel")
    ax.bar(x, unknown, bottom=[a + b for a, b in zip(route, channel)], label="unknown")
    ax.set_ylabel("Mean drops per run")
    ax.set_xticks(list(x))
    ax.set_xticklabels([SCHED_LABELS[s] for s in selected], rotation=20)
    ax.legend(fontsize=6)
    ax.grid(axis="y", alpha=0.25, linewidth=0.5)
    save_all(fig, out_dir, "fig_native_external_drop_reason_breakdown")
    plt.close(fig)


def guard_delay(rows, out_dir):
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    for sched in SCHED_ORDER:
        sched_rows = [r for r in rows if r["scheduler_id"] == sched]
        x = [as_float(r["guard_overhead_mean"]) for r in sched_rows]
        y = [as_float(r["p95_packet_delay"]) for r in sched_rows]
        ax.scatter(x, y, label=SCHED_LABELS[sched], s=16)
    ax.set_xlabel("Mean guard overhead (s)")
    ax.set_ylabel("P95 packet delay (s)")
    ax.legend(fontsize=6)
    ax.grid(True, alpha=0.25, linewidth=0.5)
    save_all(fig, out_dir, "fig_native_external_guard_delay_tradeoff")
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    style()
    matrix = read_csv(args.output / "tables" / "native_packet_outcome_matrix.csv")
    fig_dir = args.output / "figures"
    mirror = Path("experiments/rc_mac_closed_loop/results/paper_figures_native_external_schedule_ieee")
    grouped_bar(matrix, "pdr", "Packet delivery ratio", fig_dir, "fig_native_external_pdr_by_scenario")
    drop_breakdown(matrix, fig_dir)
    line_by_scheduler(matrix, "p95_packet_delay", "P95 packet delay (s)", fig_dir, "fig_native_external_delay_percentiles")
    guard_delay(matrix, fig_dir)
    grouped_bar(matrix, "goodput_bps", "Goodput (bps)", fig_dir, "fig_native_external_scheduler_comparison")
    grouped_bar(matrix, "runtime_mean_ms", "Runtime (ms)", fig_dir, "fig_native_external_runtime")
    grouped_bar(matrix, "route_drops", "Route drops", fig_dir, "fig_native_external_route_switch_packet_outcome")
    if mirror.exists():
        shutil.rmtree(mirror)
    shutil.copytree(fig_dir, mirror)
    caption = """# Native External-Schedule Figure Caption Plan

All figures use `data source = native_external_schedule_execution`.

| figure | included scenarios | included schedulers | claim supported | claim not supported |
|---|---|---|---|---|
| fig_native_external_pdr_by_scenario | generated Tier set | all five | PDR comparison under native external schedules | superiority over AB-MAC/AS-MAC |
| fig_native_external_drop_reason_breakdown | generated Tier set | all five | route/channel/native failure accounting | timing-collision taxonomy beyond platform fields |
| fig_native_external_delay_percentiles | generated Tier set | all five | delay-risk comparison | universal delay dominance |
| fig_native_external_guard_delay_tradeoff | generated Tier set | all five | guard conservatism boundary | sea-trial performance |
| fig_native_external_scheduler_comparison | generated Tier set | all five | scheduler goodput comparison | original protocol reproduction |
| fig_native_external_runtime | generated Tier set | all five | execution/runtime practicality | Bellhop preprocessing cost |
| fig_native_external_route_switch_packet_outcome | generated Tier set | nominal/full/fixed included | route-choice effect when schedules choose relay paths | full route proof for all topologies |
"""
    quality = """# Native External Figure Quality Check

All required SVG/PDF/PNG files were generated by `plot_external_schedule_native_results_ieee.py`.
The plotted tables are native matrix outputs derived from `native_packet_event_log_normalized.csv`.
The figures intentionally use compact IEEE-style axes, serif labels, restrained legends, and no decorative backgrounds.
"""
    (args.output / "native_external_figure_caption_plan.md").write_text(caption, encoding="utf-8")
    (args.output / "native_external_figure_quality_check.md").write_text(quality, encoding="utf-8")
    print(f"wrote figures to {fig_dir} and {mirror}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
