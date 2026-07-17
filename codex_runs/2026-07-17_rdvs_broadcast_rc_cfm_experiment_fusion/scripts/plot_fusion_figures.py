#!/usr/bin/env python3
"""Plot the compact Fig. 2-Fig. 10 RDVS-MAC evidence matrix."""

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
    "Fixed-TDMA",
    "AST-TDMA scheduling core",
    "AB-MAC scheduling core",
    "Marginal-Guard",
    "Gaussian-Differential",
    "RDVS-MAC",
)
LABELS = {
    "Fixed-TDMA": "Fixed-TDMA",
    "AST-TDMA scheduling core": "AST-TDMA",
    "AB-MAC scheduling core": "AB-MAC",
    "Marginal-Guard": "Marginal-Guard",
    "Gaussian-Differential": "Gaussian-Diff.",
    "RDVS-MAC": "RDVS-MAC",
}
COLORS = {
    "Fixed-TDMA": "#0072BD",
    "AST-TDMA scheduling core": "#EDB120",
    "AB-MAC scheduling core": "#7E2F8E",
    "Marginal-Guard": "#4DBEEE",
    "Gaussian-Differential": "#2CA02C",
    "RDVS-MAC": "#D95319",
}
MARKERS = {
    "Fixed-TDMA": "o",
    "AST-TDMA scheduling core": "v",
    "AB-MAC scheduling core": "^",
    "Marginal-Guard": "D",
    "Gaussian-Differential": "s",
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
            "legend.fontsize": 6.7,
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
        (0.02, "WOA23\nT/S/depth", "#DCEAF7", 0.13),
        (0.19, "Bellhop\ndirected arrivals", "#E6F2E2", 0.14),
        (0.37, "Residual history\nE1-E6", "#F7E7CF", 0.14),
        (0.55, "RDVS scheduler\ncycle + slots", "#F7D9CC", 0.14),
        (0.73, "Packet events\nSINR/PER/HD", "#E8E0F2", 0.13),
        (0.89, "Broadcast metrics\nT/AoI/PDR", "#E3ECEC", 0.10),
    ]
    for x, label, color, width in boxes:
        ax.add_patch(Rectangle((x, 0.38), width, 0.28, facecolor=color, edgecolor="#333333", linewidth=0.8))
        ax.text(x + width / 2, 0.52, label, ha="center", va="center", fontsize=7.5)
    for left, right in zip(boxes[:-1], boxes[1:]):
        ax.add_patch(FancyArrowPatch((left[0] + left[3] + 0.006, 0.52), (right[0] - 0.006, 0.52), arrowstyle="-|>", mutation_scale=8, linewidth=0.8, color="#333333"))
    ax.add_patch(FancyArrowPatch((0.795, 0.35), (0.44, 0.35), connectionstyle="arc3,rad=-0.22", arrowstyle="-|>", mutation_scale=8, linewidth=0.8, linestyle="--", color="#555555"))
    ax.text(0.615, 0.12, "settled receptions update observable directed residual history", ha="center", va="center", fontsize=7, color="#444444")
    finish(fig, "fig2_woa_bellhop_broadcast_platform")


def figure3_calibration() -> None:
    data = pd.read_csv(SUMMARY / "fig3_calibration_summary.csv").sort_values("alpha")
    selected = json.loads((SUMMARY / "selected_operating_points.json").read_text(encoding="utf-8"))
    alpha = float(selected["selected"]["RDVS-MAC"]["alpha"])
    fig, ax = plt.subplots(figsize=(3.5, 2.7))
    x = data.mean_average_aoi_s.to_numpy(float)
    y = 100 * data.mean_scheduling_conflict_rate.to_numpy(float)
    ax.plot(x, y, color=COLORS["RDVS-MAC"], marker=MARKERS["RDVS-MAC"], label="RDVS-MAC")
    point = data.iloc[(data.alpha - alpha).abs().argsort()[:1]]
    px = float(point.mean_average_aoi_s.iloc[0])
    py = 100 * float(point.mean_scheduling_conflict_rate.iloc[0])
    ax.scatter(px, py, marker="*", s=90, color=COLORS["RDVS-MAC"], edgecolor="black", linewidth=0.5, zorder=5)
    ax.annotate(rf"Selected $\alpha={alpha:.3f}$", (px, py), xytext=(5, 5), textcoords="offset points", fontsize=6.8)
    ax.set_xlabel("Average pair AoI (s)")
    ax.set_ylabel("Scheduling-conflict rate (%)")
    ax.legend(loc="upper right", frameon=True, fancybox=False, edgecolor="black")
    polish(ax)
    finish(fig, "fig3_rdvs_parameter_calibration")


def line_figure(number: int, metric: str, ylabel: str, percent: bool = False) -> None:
    data = pd.read_csv(SUMMARY / "network_scale_summary.csv")
    fig, ax = plt.subplots(figsize=(3.5, 2.7))
    for method in METHODS:
        block = data[data.method == method].sort_values("node_count")
        y = block[f"mean_{metric}"].to_numpy(float)
        low = block[f"ci95_low_{metric}"].to_numpy(float)
        high = block[f"ci95_high_{metric}"].to_numpy(float)
        if percent:
            y, low, high = 100 * y, 100 * low, 100 * high
        ax.errorbar(block.node_count, y, yerr=np.vstack((y - low, high - y)), color=COLORS[method], marker=MARKERS[method], capsize=1.5, elinewidth=0.65, label=LABELS[method])
    ax.set_xlabel("Node number")
    ax.set_ylabel(ylabel)
    ax.set_xticks([5, 10, 15, 20, 25, 30])
    ax.legend(loc="best", ncol=2, frameon=True, fancybox=False, edgecolor="black", columnspacing=0.7, handletextpad=0.3)
    polish(ax)
    finish(fig, f"fig{number}_network_scale_{metric}")


def bar_figure(number: int, metric: str, ylabel: str, percent: bool = False) -> None:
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
        if percent:
            y, low, high = 100 * y, 100 * low, 100 * high
        xpos = x + (index - 2.5) * width
        ax.bar(xpos, y, width=width, color=COLORS[method], edgecolor="black", linewidth=0.35, label=LABELS[method])
        ax.errorbar(xpos, y, yerr=np.vstack((y - low, high - y)), fmt="none", ecolor="black", elinewidth=0.45, capsize=1.0)
    ax.set_xticks(x, conditions)
    ax.set_xlabel("Residual condition")
    ax.set_ylabel(ylabel)
    lower, upper = ax.get_ylim()
    ax.set_ylim(lower, upper + 0.20 * (upper - lower))
    ax.legend(loc="upper center", ncol=2, frameon=True, fancybox=False, edgecolor="black", columnspacing=0.6, handletextpad=0.25)
    polish(ax)
    finish(fig, f"fig{number}_environment_{metric}")


def figure10_ablation() -> None:
    data = pd.read_csv(SUMMARY / "fig10_factorial_ablation_summary.csv")
    conditions = ["E1", "E2", "E3", "E4", "E5", "E6"]
    variants = ["V0", "V1", "V2", "V3"]
    labels = {
        "V0": "V0: fixed slots + fixed cycle",
        "V1": "V1: residual slots",
        "V2": "V2: optimized cycle",
        "V3": "V3: joint RDVS-MAC",
    }
    colors = {"V0": "#0072BD", "V1": "#77AC30", "V2": "#7E2F8E", "V3": "#D95319"}
    specs = (
        ("mean_all_member_throughput_packets_per_s_per_node", "Broadcast throughput", 1.0),
        ("mean_data_frame_length_s", "Data-frame length (s)", 1.0),
        ("mean_packet_delivery_ratio", "Packet delivery ratio (%)", 100.0),
    )
    fig, axes = plt.subplots(2, 2, figsize=(3.5, 4.6))
    x = np.arange(len(conditions), dtype=float)
    width = 0.19
    for ax, (metric, ylabel, scale) in zip(axes.flat[:3], specs):
        for index, variant in enumerate(variants):
            block = data[data.variant == variant].set_index("condition").loc[conditions]
            values = scale * block[metric].to_numpy(float)
            raw_metric = metric.removeprefix("mean_")
            low = scale * block[f"ci95_low_{raw_metric}"].to_numpy(float)
            high = scale * block[f"ci95_high_{raw_metric}"].to_numpy(float)
            xpos = x + (index - 1.5) * width
            ax.bar(xpos, values, width=width, color=colors[variant], edgecolor="black", linewidth=0.35, label=labels[variant])
            ax.errorbar(xpos, values, yerr=np.vstack((values - low, high - values)), fmt="none", ecolor="black", elinewidth=0.45, capsize=1.0)
        ax.set_xticks(x, conditions)
        ax.set_xlabel("Residual condition")
        ax.set_ylabel(ylabel)
        polish(ax)
    raw = pd.read_csv(RAW / "fig10_factorial_ablation_runs.csv")
    paired = raw.pivot_table(index=["condition", "seed"], columns="variant", values="all_member_throughput_packets_per_s_per_node").reset_index()
    paired["order_gain"] = 100.0 * (paired["V3"] / paired["V1"] - 1.0)
    gain = paired.groupby("condition").order_gain.agg(["mean", "std", "count"]).loc[conditions]
    error = 1.96 * gain["std"].to_numpy(float) / np.sqrt(gain["count"].to_numpy(float))
    ax = axes.flat[3]
    ax.bar(x, gain["mean"].to_numpy(float), color=colors["V3"], edgecolor="black", linewidth=0.35)
    ax.errorbar(x, gain["mean"].to_numpy(float), yerr=error, fmt="none", ecolor="black", elinewidth=0.5, capsize=1.2)
    ax.axhline(0.0, color="#555555", linewidth=0.6)
    ax.set_xticks(x, conditions)
    ax.set_xlabel("Residual condition")
    ax.set_ylabel("Order gain, V3 vs. V1 (%)")
    polish(ax)
    handles, legend_labels = axes.flat[0].get_legend_handles_labels()
    fig.legend(handles, legend_labels, loc="upper center", ncol=2, frameon=True, fancybox=False, edgecolor="black", fontsize=6.0, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.88), pad=0.55, w_pad=0.55, h_pad=0.65)
    finish(fig, "fig10_two_factor_ablation")


def main() -> None:
    setup()
    figure2_platform()
    figure3_calibration()
    line_figure(4, "all_member_throughput_packets_per_s_per_node", "Broadcast throughput")
    line_figure(5, "average_aoi_s", "Average pair AoI (s)")
    line_figure(6, "packet_delivery_ratio", "Packet delivery ratio (%)", percent=True)
    bar_figure(7, "all_member_throughput_packets_per_s_per_node", "Broadcast throughput")
    bar_figure(8, "average_aoi_s", "Average pair AoI (s)")
    bar_figure(9, "packet_delivery_ratio", "Packet delivery ratio (%)", percent=True)
    figure10_ablation()


if __name__ == "__main__":
    main()
