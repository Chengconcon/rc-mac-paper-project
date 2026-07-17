#!/usr/bin/env python3
"""Render mechanism-aligned IEEE-style main and supplementary figures."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


RUN = Path(__file__).resolve().parents[1]
SUMMARY = RUN / "data" / "summary"
RAW = RUN / "data" / "raw"
FIGURES = RUN / "figures"
SUPP = RUN / "supplementary" / "figures"

mpl.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
    "font.size": 8.0,
    "axes.labelsize": 8.5,
    "axes.titlesize": 8.5,
    "legend.fontsize": 7.0,
    "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5,
    "axes.linewidth": 0.8,
    "lines.linewidth": 1.35,
    "lines.markersize": 4.5,
    "legend.frameon": True,
    "legend.fancybox": False,
    "legend.framealpha": 1.0,
    "legend.edgecolor": "0.35",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "svg.fonttype": "none",
})

STYLE = {
    "Aloha": dict(color="#0072BD", marker="D", linestyle="--", markerfacecolor="white"),
    "Fixed-TDMA": dict(color="#4DBEEE", marker="s", linestyle=":"),
    "AST-TDMA scheduling core": dict(color="#A2142F", marker=">", linestyle="--", markerfacecolor="white"),
    "AB-MAC scheduling core": dict(color="#77AC30", marker="v", linestyle="-."),
    "NSPP-style Gaussian scheduler": dict(color="#7E2F8E", marker="^", linestyle="--", markerfacecolor="white"),
    "RDVS-MAC": dict(color="#D95319", marker="o", linestyle="-"),
}
DISPLAY = {
    "Aloha": "Aloha",
    "Fixed-TDMA": "Fixed-TDMA",
    "AST-TDMA scheduling core": "AST-TDMA core",
    "AB-MAC scheduling core": "AB-MAC core",
    "NSPP-style Gaussian scheduler": "NSPP-style",
    "RDVS-MAC": "RDVS-MAC",
}
CONDITION_DISPLAY = {
    "Gaussian Model-Matched": "Gaussian\nmatched",
    "Common-Mode Dominant": "Common\nmode",
    "Skewed Late-Multipath": "Late\nmultipath",
    "Compound Persistent-NLOS": "Persistent\nNLOS",
}


def save(fig: plt.Figure, name: str, supplementary: bool = False) -> None:
    target = SUPP if supplementary else FIGURES
    target.mkdir(parents=True, exist_ok=True)
    for suffix in ("pdf", "svg", "png"):
        fig.savefig(target / f"{name}.{suffix}", bbox_inches="tight", dpi=400 if suffix == "png" else None)
    plt.close(fig)


def ci(data: pd.DataFrame, metric: str) -> np.ndarray:
    mean = data[f"mean_{metric}"].to_numpy(float)
    low = data[f"ci95_low_{metric}"].to_numpy(float)
    high = data[f"ci95_high_{metric}"].to_numpy(float)
    return np.vstack((mean - low, high - mean))


def panel(ax: plt.Axes, label: str) -> None:
    ax.text(-0.14, -0.22, f"({label})", transform=ax.transAxes, fontsize=8.5)
    ax.tick_params(direction="in", top=True, right=True, length=3)
    ax.grid(False)


def fig1() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.12, 2.35), gridspec_kw={"width_ratios": [1.0, 1.35]})
    ax = axes[0]
    positions = np.asarray([[0.50, 0.82], [0.16, 0.53], [0.33, 0.16], [0.72, 0.18], [0.86, 0.57]])
    for left in range(len(positions)):
        for right in range(left + 1, len(positions)):
            ax.plot(positions[[left, right], 0], positions[[left, right], 1], color="0.80", lw=0.55, zorder=0)
    ax.scatter(positions[:, 0], positions[:, 1], s=150, color="#D95319", edgecolor="black", linewidth=0.7, zorder=2)
    for index, (x, y) in enumerate(positions, 1):
        ax.text(x, y, str(index), ha="center", va="center", color="white", fontweight="bold")
    ax.annotate("one source transaction", xy=positions[0], xytext=(0.02, 0.94), arrowprops=dict(arrowstyle="->", lw=0.8), fontsize=8)
    ax.set(xlim=(0, 1), ylim=(0, 1), title="All-member formation broadcast")
    ax.axis("off")
    panel(ax, "a")

    ax = axes[1]
    colors = ["#D95319", "#0072BD", "#77AC30", "#7E2F8E"]
    starts = [0.0, 1.35, 2.78, 4.08]
    widths = [1.05, 1.10, 1.02, 1.08]
    for index, (start, width, color) in enumerate(zip(starts, widths, colors), 1):
        ax.broken_barh([(start, width)], (0.68, 0.22), facecolors=color, edgecolors="black", linewidth=0.6)
        ax.text(start + width / 2, 0.79, f"Tx {index}", ha="center", va="center", color="white", fontsize=7)
    ax.broken_barh([(5.35, 0.55)], (0.68, 0.22), facecolors="0.75", edgecolors="black", linewidth=0.6)
    ax.text(5.625, 0.79, "Ctrl", ha="center", va="center", fontsize=7)
    ax.annotate("receiver separation", xy=(2.78, 0.57), xytext=(1.55, 0.20), arrowprops=dict(arrowstyle="-[,widthB=3.2", lw=0.8), fontsize=8)
    ax.annotate("control-protected wrap", xy=(5.62, 0.68), xytext=(3.92, 0.39), arrowprops=dict(arrowstyle="->", lw=0.8), fontsize=7.5)
    ax.set(xlim=(-0.1, 6.1), ylim=(0, 1.08), xlabel="Cycle time", title="Variable-slot broadcast cycle")
    ax.set_yticks([])
    ax.tick_params(direction="in", top=True)
    panel(ax, "b")
    fig.subplots_adjust(wspace=0.20, bottom=0.24)
    save(fig, "fig1_broadcast_transaction_model")


def nondominated(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    keep = np.ones(len(x), dtype=bool)
    for index in range(len(x)):
        keep[index] = not any(
            (x[other] <= x[index] and y[other] <= y[index])
            and (x[other] < x[index] or y[other] < y[index])
            for other in range(len(x)) if other != index
        )
    return keep


def fig2() -> None:
    data = pd.read_csv(SUMMARY / "fig2_pareto_summary.csv")
    selected = pd.read_csv(SUMMARY / "fig2_selected_operating_summary.csv")
    fig, ax = plt.subplots(figsize=(3.5, 2.75))
    styles = {
        "NSPP-style Gaussian scheduler": dict(color="#7E2F8E", marker="s"),
        "RDVS-MAC": dict(color="#D95319", marker="o"),
    }
    annotate = {0.005, 0.30}
    for method, style in styles.items():
        subset = data[data.method == method].sort_values("mean_average_aoi_s")
        x = subset.mean_average_aoi_s.to_numpy(float)
        y = 100.0 * subset.mean_scheduling_conflict_rate.to_numpy(float)
        mask = nondominated(x, y)
        ax.plot(x[mask], y[mask], color=style["color"], lw=1.4, label=DISPLAY[method])
        if np.any(~mask):
            ax.plot(x[~mask], y[~mask], color="0.65", ls="--", lw=0.8)
        ax.errorbar(x, y, xerr=ci(subset, "average_aoi_s"), yerr=100.0 * ci(subset, "scheduling_conflict_rate"), fmt=style["marker"], ms=4.1, color=style["color"], mfc="white" if method.startswith("NSPP") else style["color"], capsize=1.5, linestyle="none")
        for _, row in subset.iterrows():
            if round(float(row.alpha), 3) in annotate:
                offset = (5, 5) if method == "RDVS-MAC" else (5, -10)
                ax.annotate(rf"$\alpha={float(row.alpha):g}$", (row.mean_average_aoi_s, 100 * row.mean_scheduling_conflict_rate), xytext=offset, textcoords="offset points", fontsize=6.2, color=style["color"])
        point = selected[selected.method == method].iloc[0]
        ax.plot(point.mean_average_aoi_s, 100 * point.mean_scheduling_conflict_rate, marker="*", ms=10, color=style["color"], mec="black", mew=0.5)
    ax.set(xlabel="Average AoI (s)", ylabel="Scheduling-conflict rate (%)")
    ax.legend(loc="upper right")
    ax.tick_params(direction="in", top=True, right=True)
    save(fig, "fig2_pareto_operating_points")


def fig3() -> None:
    data = pd.read_csv(SUMMARY / "fig3_scale_summary.csv")
    metrics = (
        ("all_member_throughput_packets_per_s_per_node", "All-member throughput\n(packet/s/node)", 1.0),
        ("average_aoi_s", "Average AoI (s)", 1.0),
        ("scheduling_conflict_rate", "Scheduling-conflict rate (%)", 100.0),
        ("packet_delivery_ratio", "Per-reception PDR (%)", 100.0),
    )
    fig, axes = plt.subplots(2, 2, figsize=(7.12, 4.05))
    for ax, (metric, ylabel, scale), label in zip(axes.flat, metrics, "abcd"):
        for method in STYLE:
            subset = data[data.method == method].sort_values("node_count")
            ax.errorbar(subset.node_count, scale * subset[f"mean_{metric}"], yerr=scale * ci(subset, metric), capsize=1.8, label=DISPLAY[method], **STYLE[method])
        ax.set(xlabel="Node number", ylabel=ylabel)
        panel(ax, label)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.995), ncol=6, columnspacing=0.55, handletextpad=0.25, fontsize=6.5)
    fig.subplots_adjust(top=0.86, bottom=0.11, wspace=0.34, hspace=0.50)
    save(fig, "fig3_scale_transaction_metrics")


def fig4() -> None:
    data = pd.read_csv(SUMMARY / "fig4_mechanism_summary.csv")
    conditions = list(CONDITION_DISPLAY)
    methods = ["Fixed-TDMA", "AST-TDMA scheduling core", "AB-MAC scheduling core", "NSPP-style Gaussian scheduler", "RDVS-MAC"]
    metrics = (
        ("all_member_throughput_packets_per_s_per_node", "All-member throughput\n(packet/s/node)", 1.0),
        ("average_aoi_s", "Average AoI (s)", 1.0),
        ("scheduling_conflict_rate", "Scheduling-conflict rate (%)", 100.0),
        ("packet_delivery_ratio", "Per-reception PDR (%)", 100.0),
    )
    fig, axes = plt.subplots(2, 2, figsize=(7.12, 4.15))
    centers = np.arange(len(conditions))
    width = 0.15
    colors = [STYLE[method]["color"] for method in methods]
    for ax, (metric, ylabel, scale), label in zip(axes.flat, metrics, "abcd"):
        for index, (method, color) in enumerate(zip(methods, colors)):
            subset = data[data.method == method].set_index("condition").loc[conditions].reset_index()
            position = centers + (index - 2.0) * width
            ax.bar(position, scale * subset[f"mean_{metric}"], width=width, color=color, edgecolor="black", linewidth=0.45, label=DISPLAY[method])
            ax.errorbar(position, scale * subset[f"mean_{metric}"], yerr=scale * ci(subset, metric), color="black", linestyle="none", capsize=1.3, lw=0.55)
        ax.set_xticks(centers, [CONDITION_DISPLAY[name] for name in conditions])
        ax.set_ylabel(ylabel)
        panel(ax, label)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.995), ncol=5, columnspacing=0.65, handletextpad=0.25, fontsize=6.5)
    fig.subplots_adjust(top=0.86, bottom=0.12, wspace=0.34, hspace=0.52)
    save(fig, "fig4_mechanism_specific_comparison")


def fig5() -> None:
    data = pd.read_csv(SUMMARY / "fig5_ablation_summary.csv")
    fig, axes = plt.subplots(1, 3, figsize=(7.12, 2.50))
    colors = ["#4DBEEE", "#7E2F8E", "#D95319"]

    subset = data[data.panel == "a"].set_index("method")
    methods = ["Marginal", "Gaussian differential", "Empirical differential"]
    reference = float(subset.loc["Marginal", "mean_data_frame_length_s"])
    values = [100 * (float(subset.loc[method, "mean_data_frame_length_s"]) / reference - 1.0) for method in methods]
    axes[0].bar(range(3), values, color=colors, edgecolor="black", linewidth=0.5)
    axes[0].set_xticks(range(3), ["Marginal", "Gaussian\ndiff.", "Empirical\ndiff."])
    axes[0].set_ylabel("Frame-length change (%)")
    axes[0].set_title("Common-mode isolation")

    conditions = ["Gaussian Model-Matched", "Skewed Late-Multipath", "Compound Persistent-NLOS"]
    panel_b = data[data.panel == "b"]
    centers = np.arange(3)
    for index, method in enumerate(["Gaussian differential", "Empirical differential"]):
        values = []
        for condition in conditions:
            group = panel_b[panel_b.condition == condition].set_index("method")
            reference = float(group.loc["Gaussian differential", "mean_data_frame_length_s"])
            values.append(100 * (float(group.loc[method, "mean_data_frame_length_s"]) / reference - 1.0))
        axes[1].bar(centers + (index - 0.5) * 0.34, values, width=0.34, color=["#7E2F8E", "#D95319"][index], edgecolor="black", linewidth=0.5, label=method.replace(" differential", " diff."))
    axes[1].set_xticks(centers, ["Gaussian", "Late", "NLOS"])
    axes[1].set_title("Distribution assumption")
    axes[1].legend(loc="best")

    panel_c = data[data.panel == "c"]
    levels = ["Order-Asymmetry-Low", "Order-Asymmetry-Medium", "Order-Asymmetry-High"]
    methods_c = ["Fixed-ID", "Geometry", "Residual-aware"]
    for index, method in enumerate(methods_c):
        values = []
        for level in levels:
            group = panel_c[panel_c.condition == level].set_index("method")
            reference = float(group.loc["Geometry", "mean_data_frame_length_s"])
            values.append(100 * (float(group.loc[method, "mean_data_frame_length_s"]) / reference - 1.0))
        axes[2].bar(centers + (index - 1) * 0.25, values, width=0.25, color=colors[index], edgecolor="black", linewidth=0.5, label=method)
    axes[2].set_xticks(centers, ["Low", "Medium", "High"])
    axes[2].set_title("Directed-order boundary")
    axes[2].legend(loc="best")

    for ax, label in zip(axes, "abc"):
        panel(ax, label)
        ax.axhline(0.0, color="black", lw=0.65)
        ax.ticklabel_format(axis="y", style="plain", useOffset=False)
    fig.subplots_adjust(bottom=0.24, wspace=0.38)
    save(fig, "fig5_mechanism_ablation")


def supplementary() -> None:
    severity = pd.read_csv(SUMMARY / "supp_severity_summary.csv")
    metrics = (
        ("all_member_throughput_packets_per_s_per_node", "All-member throughput", 1.0),
        ("average_aoi_s", "Average AoI (s)", 1.0),
        ("scheduling_conflict_rate", "Conflict rate (%)", 100.0),
        ("packet_delivery_ratio", "PDR (%)", 100.0),
    )
    fig, axes = plt.subplots(2, 2, figsize=(7.12, 4.0))
    for ax, (metric, ylabel, scale), label in zip(axes.flat, metrics, "abcd"):
        for method in STYLE:
            subset = severity[severity.method == method].sort_values("severity_eta")
            ax.errorbar(subset.severity_eta, scale * subset[f"mean_{metric}"], yerr=scale * ci(subset, metric), capsize=1.5, label=DISPLAY[method], **STYLE[method])
        ax.set(xlabel="Residual severity", ylabel=ylabel)
        panel(ax, label)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.995), ncol=5)
    fig.subplots_adjust(top=0.86, bottom=0.11, wspace=0.31, hspace=0.48)
    save(fig, "figS1_continuous_severity", True)

    raw = pd.read_csv(RAW / "supp_dynamic_frames.csv")
    grouped = raw.groupby(["cycle_index", "method"], as_index=False).agg(
        throughput=("all_member_throughput_packets_per_s_per_node", "mean"),
        aoi=("mean_aoi_at_cycle_end_s", "mean"),
        conflict=("scheduling_conflict_rate", "mean"),
        pdr=("packet_delivery_ratio", "mean"),
    )
    dynamic_styles = {
        "AB-MAC scheduling core": STYLE["AB-MAC scheduling core"],
        "RDVS-MAC (frozen)": dict(color="#7E2F8E", linestyle="--"),
        "RDVS-MAC (causal online)": dict(color="#D95319", linestyle="-"),
    }
    fig, axes = plt.subplots(2, 2, figsize=(7.12, 4.1), sharex=True)
    dynamic_metrics = (("throughput", "All-member throughput", 1.0), ("aoi", "Cycle-end mean AoI (s)", 1.0), ("conflict", "Conflict rate (%)", 100.0), ("pdr", "PDR (%)", 100.0))
    for ax, (metric, ylabel, scale), label in zip(axes.flat, dynamic_metrics, "abcd"):
        for method, style in dynamic_styles.items():
            subset = grouped[grouped.method == method].sort_values("cycle_index")
            trailing = subset[metric].rolling(5, min_periods=1).mean()
            ax.plot(subset.cycle_index, scale * trailing, label=method.replace("RDVS-MAC ", "RDVS "), **style)
        for boundary in (30, 60, 90):
            ax.axvline(boundary, color="0.60", lw=0.7, ls=":")
        ax.set_ylabel(ylabel)
        panel(ax, label)
    axes[1, 0].set_xlabel("Cycle index")
    axes[1, 1].set_xlabel("Cycle index")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.995), ncol=3)
    fig.subplots_adjust(top=0.86, bottom=0.11, wspace=0.31, hspace=0.35)
    save(fig, "figS2_causal_dynamic_adaptation", True)

    runtime = pd.read_csv(SUMMARY / "supp_runtime_summary.csv")
    fig, ax = plt.subplots(figsize=(3.5, 2.55))
    ax.errorbar(runtime.node_count, runtime.mean_runtime_ms, yerr=ci(runtime, "runtime_ms"), color="#D95319", marker="o", capsize=2)
    ax.set(xlabel="Node number", ylabel="Scheduler runtime (ms)", yscale="log")
    ax.tick_params(direction="in", top=True, right=True)
    save(fig, "figS3_scheduler_runtime", True)


def main() -> None:
    fig1()
    fig2()
    fig3()
    fig4()
    fig5()
    supplementary()


if __name__ == "__main__":
    main()
