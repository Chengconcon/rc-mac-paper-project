#!/usr/bin/env python3
"""Plot IEEE-style original-packet and baseline comparison figures."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt

from external_schedule_native_common import as_float, read_csv


SCHED_ORDER = [
    "nominal",
    "channel_quality_route_only",
    "fixed_guard",
    "tail_only",
    "covariance_only",
    "full_drr_rafo",
]
SCHED_LABELS = {
    "nominal": "Nominal",
    "channel_quality_route_only": "CQ-route",
    "fixed_guard": "Fixed",
    "tail_only": "Tail",
    "covariance_only": "Cov.",
    "full_drr_rafo": "Full",
}


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.size": 8,
            "axes.linewidth": 0.8,
            "xtick.direction": "in",
            "ytick.direction": "in",
            "legend.frameon": True,
            "legend.fancybox": False,
            "savefig.transparent": False,
        }
    )


def save_all(fig, out_dir: Path, name: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for ext in ["svg", "pdf", "png"]:
        fig.savefig(out_dir / f"{name}.{ext}", bbox_inches="tight", dpi=300)


def avg(rows: list[dict[str, str]], key: str) -> float:
    values = [as_float(row.get(key, 0.0)) for row in rows]
    return sum(values) / len(values) if values else 0.0


def original_by_scenario(rows: list[dict[str, str]], out_dir: Path) -> None:
    scenarios = sorted({row["scenario_name"] for row in rows})
    width = 0.12
    x = list(range(len(scenarios)))
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    for index, sched in enumerate(SCHED_ORDER):
        values = [avg([r for r in rows if r["scenario_name"] == scenario and r["scheduler_id"] == sched], "original_packet_delivery_ratio") for scenario in scenarios]
        ax.bar([value + (index - 2.5) * width for value in x], values, width=width, label=SCHED_LABELS[sched])
    ax.set_ylabel("Original-packet delivery")
    ax.set_ylim(0, 1.08)
    ax.set_xticks(x)
    ax.set_xticklabels([scenario.replace("_", "\n") for scenario in scenarios], fontsize=7)
    ax.legend(ncol=2, fontsize=6, loc="best")
    ax.grid(axis="y", alpha=0.25, linewidth=0.5)
    save_all(fig, out_dir, "fig_original_packet_delivery_by_scenario")
    plt.close(fig)


def original_by_scheduler(rows: list[dict[str, str]], out_dir: Path) -> None:
    values = [avg([r for r in rows if r["scheduler_id"] == sched], "original_packet_delivery_ratio") for sched in SCHED_ORDER]
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    ax.bar(range(len(SCHED_ORDER)), values, width=0.62)
    ax.set_ylabel("Original-packet delivery")
    ax.set_ylim(0, 1.08)
    ax.set_xticks(range(len(SCHED_ORDER)))
    ax.set_xticklabels([SCHED_LABELS[s] for s in SCHED_ORDER], rotation=25, ha="right")
    ax.grid(axis="y", alpha=0.25, linewidth=0.5)
    save_all(fig, out_dir, "fig_original_packet_delivery_by_scheduler")
    plt.close(fig)


def original_vs_hop(rows: list[dict[str, str]], out_dir: Path) -> None:
    x = range(len(SCHED_ORDER))
    original = [avg([r for r in rows if r["scheduler_id"] == sched], "original_packet_delivery_ratio") for sched in SCHED_ORDER]
    hop = [avg([r for r in rows if r["scheduler_id"] == sched], "hop_level_pdr") for sched in SCHED_ORDER]
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    ax.plot(x, original, marker="o", linewidth=1.0, markersize=3, label="original")
    ax.plot(x, hop, marker="s", linewidth=1.0, markersize=3, linestyle="--", label="hop-level")
    ax.set_ylabel("Delivery ratio")
    ax.set_ylim(0, 1.08)
    ax.set_xticks(list(x))
    ax.set_xticklabels([SCHED_LABELS[s] for s in SCHED_ORDER], rotation=25, ha="right")
    ax.legend(fontsize=6)
    ax.grid(axis="y", alpha=0.25, linewidth=0.5)
    save_all(fig, out_dir, "fig_original_vs_hop_level_pdr")
    plt.close(fig)


def baseline_comparison(rows: list[dict[str, str]], out_dir: Path) -> None:
    selected = ["nominal", "channel_quality_route_only", "full_drr_rafo", "fixed_guard"]
    fig, ax1 = plt.subplots(figsize=(3.5, 2.35))
    x = list(range(len(selected)))
    delivery = [avg([r for r in rows if r["scheduler_id"] == sched], "original_packet_delivery_ratio") for sched in selected]
    goodput = [avg([r for r in rows if r["scheduler_id"] == sched], "goodput_bps") for sched in selected]
    ax1.bar([v - 0.18 for v in x], delivery, width=0.36, label="delivery")
    ax1.set_ylabel("Original-packet delivery")
    ax1.set_ylim(0, 1.08)
    ax2 = ax1.twinx()
    ax2.plot([v + 0.18 for v in x], goodput, marker="d", linewidth=1.0, markersize=3, color="black", label="goodput")
    ax2.set_ylabel("Goodput (bps)")
    ax1.set_xticks(x)
    ax1.set_xticklabels([SCHED_LABELS[s] for s in selected], rotation=20, ha="right")
    ax1.grid(axis="y", alpha=0.25, linewidth=0.5)
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, fontsize=6, loc="best")
    save_all(fig, out_dir, "fig_baseline_comparison_with_channel_quality_route_only")
    plt.close(fig)


def guard_frame_tradeoff(rows: list[dict[str, str]], out_dir: Path) -> None:
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    markers = ["o", "s", "^", "v", "d", "P"]
    for marker, sched in zip(markers, SCHED_ORDER):
        sched_rows = [r for r in rows if r["scheduler_id"] == sched]
        ax.scatter(
            [as_float(r.get("guard_overhead_mean", 0.0)) for r in sched_rows],
            [as_float(r.get("frame_length_mean", 0.0)) for r in sched_rows],
            s=16,
            marker=marker,
            label=SCHED_LABELS[sched],
        )
    ax.set_xlabel("Mean guard overhead (s)")
    ax.set_ylabel("Mean frame length (s)")
    ax.legend(ncol=2, fontsize=6, loc="best")
    ax.grid(True, alpha=0.25, linewidth=0.5)
    save_all(fig, out_dir, "fig_guard_frame_tradeoff_with_baseline")
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--original-matrix", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    style()
    rows = read_csv(args.original_matrix)
    original_by_scenario(rows, args.output)
    original_by_scheduler(rows, args.output)
    original_vs_hop(rows, args.output)
    baseline_comparison(rows, args.output)
    guard_frame_tradeoff(rows, args.output)
    print(f"wrote original-packet figures to {args.output}")
    return 0 if rows else 1


if __name__ == "__main__":
    raise SystemExit(main())
