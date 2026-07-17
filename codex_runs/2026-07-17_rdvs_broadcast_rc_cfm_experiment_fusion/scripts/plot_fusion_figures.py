#!/usr/bin/env python3
"""Generate the RC-CFM-style Fig. 2-Fig. 14 broadcast evidence set."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, Rectangle


ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
SUMMARY = ROOT / "data" / "summary"
RAW = ROOT / "data" / "raw"

METHODS = (
    "Aloha",
    "Fixed-TDMA",
    "AST-TDMA scheduling core",
    "AB-MAC scheduling core",
    "NSPP-style Gaussian scheduler",
    "RDVS-MAC",
)
LABELS = {
    "Aloha": "ALOHA",
    "Fixed-TDMA": "Fixed-TDMA",
    "AST-TDMA scheduling core": "AST-TDMA",
    "AB-MAC scheduling core": "AB-MAC",
    "NSPP-style Gaussian scheduler": "NSPP-MAC",
    "RDVS-MAC": "RDVS-MAC",
}
COLORS = {
    "Aloha": "#4DBEEE",
    "Fixed-TDMA": "#0072BD",
    "AST-TDMA scheduling core": "#EDB120",
    "AB-MAC scheduling core": "#7E2F8E",
    "NSPP-style Gaussian scheduler": "#2CA02C",
    "RDVS-MAC": "#D95319",
}
MARKERS = {
    "Aloha": "D",
    "Fixed-TDMA": "o",
    "AST-TDMA scheduling core": "v",
    "AB-MAC scheduling core": "^",
    "NSPP-style Gaussian scheduler": "s",
    "RDVS-MAC": ">",
}


def setup() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "DejaVu Serif"],
            "font.size": 8,
            "axes.labelsize": 8,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "legend.fontsize": 6.8,
            "axes.linewidth": 0.7,
            "lines.linewidth": 1.15,
            "lines.markersize": 4.0,
            "savefig.bbox": "tight",
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


def finish(fig: plt.Figure, stem: str) -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    for suffix in ("pdf", "png", "svg"):
        fig.savefig(FIG / f"{stem}.{suffix}", dpi=400, pad_inches=0.02)
    plt.close(fig)


def polish(ax: plt.Axes) -> None:
    ax.tick_params(direction="in", top=True, right=True, length=2.5, width=0.6)
    ax.grid(axis="y", color="#D8D8D8", linewidth=0.45, alpha=0.7)
    ax.set_axisbelow(True)


def figure2_platform() -> None:
    fig, ax = plt.subplots(figsize=(7.1, 2.35))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    boxes = [
        (0.02, "WOA23\nT/S/depth", "#DCEAF7"),
        (0.19, "Bellhop\ndirected arrivals", "#E6F2E2"),
        (0.37, "Residual history\nE1-E6", "#F7E7CF"),
        (0.55, "RDVS scheduler\norder + slots", "#F7D9CC"),
        (0.73, "Packet events\nSINR/PER/HD", "#E8E0F2"),
        (0.89, "Broadcast metrics\nT/AoI/conflict", "#E3ECEC"),
    ]
    widths = [0.13, 0.14, 0.14, 0.14, 0.13, 0.10]
    for (x, text, color), width in zip(boxes, widths):
        ax.add_patch(Rectangle((x, 0.38), width, 0.28, facecolor=color, edgecolor="#333333", linewidth=0.8))
        ax.text(x + width / 2, 0.52, text, ha="center", va="center", fontsize=7.5)
    for index in range(len(boxes) - 1):
        left = boxes[index][0] + widths[index]
        right = boxes[index + 1][0]
        ax.add_patch(FancyArrowPatch((left + 0.006, 0.52), (right - 0.006, 0.52), arrowstyle="-|>", mutation_scale=8, linewidth=0.8, color="#333333"))
    ax.add_patch(FancyArrowPatch((0.795, 0.35), (0.44, 0.35), connectionstyle="arc3,rad=-0.22", arrowstyle="-|>", mutation_scale=8, linewidth=0.8, linestyle="--", color="#555555"))
    ax.text(0.615, 0.12, "successful receptions update only observable directed residuals", ha="center", va="center", fontsize=7, color="#444444")
    finish(fig, "fig2_woa_bellhop_broadcast_platform")


def figure3_calibration() -> None:
    data = pd.read_csv(SUMMARY / "fig3_calibration_summary.csv")
    selected = json.loads((SUMMARY / "selected_operating_points.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(3.5, 2.7))
    for method in ("NSPP-style Gaussian scheduler", "RDVS-MAC"):
        block = data[data.method == method].sort_values("alpha")
        ax.plot(block.mean_average_aoi_s, 100 * block.mean_scheduling_conflict_rate, color=COLORS[method], marker=MARKERS[method], label=LABELS[method])
        key = "rdvs_selected" if method == "RDVS-MAC" else "nspp_selected"
        alpha = float(selected[key]["alpha"])
        point = block.iloc[(block.alpha - alpha).abs().argsort()[:1]]
        ax.scatter(point.mean_average_aoi_s, 100 * point.mean_scheduling_conflict_rate, marker="*", s=80, color=COLORS[method], edgecolor="black", linewidth=0.5, zorder=5)
        ax.annotate(rf"$\alpha={alpha:.2f}$", (float(point.mean_average_aoi_s.iloc[0]), 100 * float(point.mean_scheduling_conflict_rate.iloc[0])), xytext=(4, 4), textcoords="offset points", fontsize=6.5)
    ax.set_xlabel("Average pair AoI (s)")
    ax.set_ylabel("Scheduling-conflict rate (%)")
    ax.legend(loc="upper right", frameon=True, fancybox=False, edgecolor="black")
    polish(ax)
    finish(fig, "fig3_risk_operating_point")


def scale_figure(
    number: int,
    metric: str,
    ylabel: str,
    percent: bool = False,
    invert_pdr: bool = False,
    stem_metric: str | None = None,
) -> None:
    data = pd.read_csv(SUMMARY / "network_scale_summary.csv")
    fig, ax = plt.subplots(figsize=(3.5, 2.7))
    for method in METHODS:
        block = data[data.method == method].sort_values("node_count")
        y = block[f"mean_{metric}"].to_numpy(float)
        low = block[f"ci95_low_{metric}"].to_numpy(float)
        high = block[f"ci95_high_{metric}"].to_numpy(float)
        if invert_pdr:
            y, low, high = 1 - y, 1 - high, 1 - low
        if percent:
            y, low, high = 100 * y, 100 * low, 100 * high
        ax.errorbar(block.node_count, y, yerr=np.vstack((y - low, high - y)), color=COLORS[method], marker=MARKERS[method], capsize=1.5, elinewidth=0.65, label=LABELS[method])
    ax.set_xlabel("Node number")
    ax.set_ylabel(ylabel)
    ax.set_xticks([5, 10, 15, 20, 25, 30])
    ax.legend(loc="best", ncol=2, frameon=True, fancybox=False, edgecolor="black", columnspacing=0.8, handletextpad=0.35)
    polish(ax)
    finish(fig, f"fig{number}_network_scale_{stem_metric or metric}")


def environment_figure(number: int, metric: str, ylabel: str, percent: bool = False, invert_pdr: bool = False) -> None:
    data = pd.read_csv(SUMMARY / "environment_summary.csv")
    conditions = ["E1", "E2", "E3", "E4", "E5", "E6"]
    x = np.arange(len(conditions), dtype=float)
    width = 0.12
    fig, ax = plt.subplots(figsize=(3.5, 2.7))
    for index, method in enumerate(METHODS):
        block = data[data.method == method].set_index("condition").loc[conditions]
        y = block[f"mean_{metric}"].to_numpy(float)
        low = block[f"ci95_low_{metric}"].to_numpy(float)
        high = block[f"ci95_high_{metric}"].to_numpy(float)
        if invert_pdr:
            y, low, high = 1 - y, 1 - high, 1 - low
        if percent:
            y, low, high = 100 * y, 100 * low, 100 * high
        xpos = x + (index - 2.5) * width
        ax.bar(xpos, y, width=width, color=COLORS[method], edgecolor="black", linewidth=0.35, label=LABELS[method])
        ax.errorbar(xpos, y, yerr=np.vstack((y - low, high - y)), fmt="none", ecolor="black", elinewidth=0.45, capsize=1.0)
    ax.set_xticks(x, conditions)
    ax.set_xlabel("Residual condition")
    ax.set_ylabel(ylabel)
    ax.legend(loc="best", ncol=2, frameon=True, fancybox=False, edgecolor="black", columnspacing=0.7, handletextpad=0.3)
    polish(ax)
    finish(fig, f"fig{number}_environment_{metric if not invert_pdr else 'interruption_rate'}")


def figure12_ablation() -> None:
    data = pd.read_csv(SUMMARY / "fig12_ablation_summary.csv")
    variants = ["Full RDVS-MAC", "w/o empirical tail", "w/o variable slot", "w/o residual-aware order", "w/o multipath receive window"]
    short = ["Full", "No ET", "No VS", "No RO", "No RW"]
    colors = ["#D95319", "#77AC30", "#EDB120", "#7E2F8E", "#4DBEEE"]
    fig, axes = plt.subplots(2, 2, figsize=(7.1, 4.7))
    specs = [
        ("E4", "mean_data_frame_length_s", "Frame length (s)", False),
        ("E4", "mean_packet_delivery_ratio", "Packet interruption rate (%)", True),
        ("E6", "mean_data_frame_length_s", "Frame length (s)", False),
        ("E6", "mean_packet_delivery_ratio", "Packet interruption rate (%)", True),
    ]
    for ax, (condition, metric, ylabel, invert_percent) in zip(axes.flat, specs):
        block = data[data.condition == condition].set_index("variant").loc[variants]
        y = block[metric].to_numpy(float)
        if invert_percent:
            y = 100 * (1 - y)
        ax.bar(np.arange(len(variants)), y, color=colors, edgecolor="black", linewidth=0.45)
        ax.set_xticks(np.arange(len(variants)), short)
        ax.set_ylabel(ylabel)
        ax.text(0.03, 0.94, condition, transform=ax.transAxes, ha="left", va="top", fontweight="bold")
        polish(ax)
    fig.tight_layout(pad=0.8, w_pad=1.0, h_pad=0.8)
    finish(fig, "fig12_module_ablation")


def figure13_order() -> None:
    order = pd.read_csv(SUMMARY / "fig13_order_condition_summary.csv")
    runtime = pd.read_csv(SUMMARY / "fig13_solver_runtime_summary.csv")
    gap = pd.read_csv(SUMMARY / "fig13_solver_gap_summary.csv")
    conditions = ["E1", "E2", "E3", "E4", "E5", "E6"]
    fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.7))
    ax = axes[0]
    full = order[order.variant == "Full RDVS-MAC"].set_index("condition")
    for variant, label, color, marker in (("w/o residual-aware order", "Geometry order", "#7E2F8E", "s"), ("Fixed-ID order", "Fixed-ID order", "#0072BD", "o")):
        block = order[order.variant == variant].set_index("condition")
        penalty = 100 * (block.loc[conditions].mean_data_frame_length_s.to_numpy() / full.loc[conditions].mean_data_frame_length_s.to_numpy() - 1)
        ax.plot(conditions, penalty, color=color, marker=marker, label=label)
    ax.set_xlabel("Residual condition")
    ax.set_ylabel("Frame penalty vs. residual order (%)")
    ax.legend(loc="upper left", frameon=True, fancybox=False, edgecolor="black")
    polish(ax)
    ax = axes[1]
    ax.plot(runtime.node_count, runtime.mean_runtime_ms, color="#D95319", marker=">", label="Heuristic runtime")
    ax.set_yscale("log")
    ax.set_xlabel("Node number")
    ax.set_ylabel("Runtime (ms)")
    ax.set_xticks([5, 10, 15, 20, 25, 30])
    max_gap = float(gap.mean_optimality_gap_percent.max())
    ax.text(0.04, 0.93, f"Exact gap (N=5-8): {max_gap:.3f}%", transform=ax.transAxes, ha="left", va="top", fontsize=7)
    polish(ax)
    fig.tight_layout(pad=0.8, w_pad=1.1)
    finish(fig, "fig13_order_value_and_runtime")


def figure14_dynamic() -> None:
    data = pd.read_csv(RAW / "fig14_dynamic_frames.csv")
    grouped = data.groupby(["cycle_index", "method"], as_index=False).agg(interruption_rate=("interruption_rate", "mean"), mean_aoi=("mean_aoi_at_cycle_end_s", "mean"), frame=("data_frame_length_s", "mean"))
    methods = ("Fixed-TDMA", "AB-MAC scheduling core", "NSPP-style Gaussian scheduler", "RDVS-MAC")
    fig, axes = plt.subplots(3, 1, figsize=(7.1, 5.6), sharex=True)
    fields = (("interruption_rate", "Interruption rate"), ("mean_aoi", "Mean pair AoI (s)"), ("frame", "Frame length (s)"))
    for ax, (field, ylabel) in zip(axes, fields):
        for phase in range(6):
            if phase % 2 == 1:
                ax.axvspan(20 * phase, 20 * (phase + 1), color="#EEEEEE", zorder=0)
        for method in methods:
            block = grouped[grouped.method == method].sort_values("cycle_index")
            values = block[field].rolling(5, min_periods=1, center=True).mean()
            ax.plot(block.cycle_index, values, color=COLORS[method], label=LABELS[method])
        for boundary in (20, 40, 60, 80, 100):
            ax.axvline(boundary, color="#777777", linewidth=0.55, linestyle="--")
        ax.set_ylabel(ylabel)
        polish(ax)
    axes[0].legend(loc="upper left", ncol=2, frameon=True, fancybox=False, edgecolor="black")
    ymax = axes[0].get_ylim()[1]
    for phase, label in enumerate(("E1", "E2", "E3", "E4", "E5", "E6")):
        axes[0].text(10 + 20 * phase, 0.98 * ymax, label, ha="center", va="top", fontweight="bold")
    axes[-1].set_xlabel("Broadcast cycle index")
    axes[-1].set_xlim(0, 119)
    axes[-1].set_xticks([0, 20, 40, 60, 80, 100, 120])
    fig.tight_layout(pad=0.8, h_pad=0.45)
    finish(fig, "fig14_dynamic_e1_e6_adaptation")


def main() -> None:
    setup()
    figure2_platform()
    figure3_calibration()
    scale_figure(4, "all_member_throughput_packets_per_s_per_node", "Broadcast throughput")
    scale_figure(5, "scheduling_conflict_rate", "Scheduling-conflict rate (%)", percent=True)
    scale_figure(6, "average_aoi_s", "Average pair AoI (s)")
    scale_figure(7, "packet_delivery_ratio", "Packet interruption rate (%)", percent=True, invert_pdr=True, stem_metric="interruption_rate")
    environment_figure(8, "all_member_throughput_packets_per_s_per_node", "Broadcast throughput")
    environment_figure(9, "scheduling_conflict_rate", "Scheduling-conflict rate (%)", percent=True)
    environment_figure(10, "average_aoi_s", "Average pair AoI (s)")
    environment_figure(11, "packet_delivery_ratio", "Packet interruption rate (%)", percent=True, invert_pdr=True)
    figure12_ablation()
    figure13_order()
    figure14_dynamic()


if __name__ == "__main__":
    main()
