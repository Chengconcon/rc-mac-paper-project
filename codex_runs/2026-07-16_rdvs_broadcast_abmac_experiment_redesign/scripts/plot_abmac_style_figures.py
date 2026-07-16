#!/usr/bin/env python3
"""Render the redesigned main and supplementary experiment figures."""

from __future__ import annotations

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RUN = Path(__file__).resolve().parents[1]
SUMMARY = RUN / "data" / "summary"
FIGURES = RUN / "figures"
SUPPLEMENT = RUN / "supplementary" / "figures"

mpl.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
        "font.size": 8.0,
        "axes.labelsize": 8.5,
        "axes.titlesize": 8.5,
        "legend.fontsize": 7.2,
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
    }
)

METHOD_STYLE = {
    "Aloha": dict(color="#0072BD", marker="D", linestyle="--", markerfacecolor="white"),
    "Fixed-TDMA": dict(color="#4DBEEE", marker="s", linestyle=":"),
    "AST-TDMA scheduling core": dict(color="#7E2F8E", marker="^", linestyle="--", markerfacecolor="white"),
    "AB-MAC scheduling core": dict(color="#77AC30", marker="v", linestyle="-."),
    "RDVS-MAC": dict(color="#D95319", marker="o", linestyle="-"),
}

DISPLAY_METHOD = {
    "Aloha": "Aloha",
    "Fixed-TDMA": "Fixed-TDMA",
    "AST-TDMA scheduling core": "AST-TDMA core",
    "AB-MAC scheduling core": "AB-MAC core",
    "RDVS-MAC": "RDVS-MAC",
}


def save(fig: plt.Figure, stem: str, *, supplementary: bool = False) -> None:
    target = SUPPLEMENT if supplementary else FIGURES
    target.mkdir(parents=True, exist_ok=True)
    for suffix in ("pdf", "svg", "png"):
        fig.savefig(
            target / f"{stem}.{suffix}",
            bbox_inches="tight",
            dpi=400 if suffix == "png" else None,
        )
    plt.close(fig)


def ci(summary: pd.DataFrame, metric: str) -> np.ndarray:
    mean = summary[f"mean_{metric}"].to_numpy(float)
    low = summary[f"ci95_low_{metric}"].to_numpy(float)
    high = summary[f"ci95_high_{metric}"].to_numpy(float)
    return np.vstack((mean - low, high - mean))


def panel(ax: plt.Axes, label: str) -> None:
    ax.text(-0.16, -0.23, f"({label})", transform=ax.transAxes, fontsize=8.5)
    ax.tick_params(direction="in", top=True, right=True, length=3)
    ax.grid(False)


def plot_fig2() -> None:
    data = pd.read_csv(SUMMARY / "exp1_alpha_calibration_summary.csv")
    fig, axes = plt.subplots(1, 2, figsize=(7.12, 2.35))
    labels = {"Gaussian-Differential": "Gaussian differential", "RDVS-MAC": "Empirical differential"}
    styles = {
        "Gaussian-Differential": dict(color="#7E2F8E", marker="s", linestyle="--", markerfacecolor="white"),
        "RDVS-MAC": METHOD_STYLE["RDVS-MAC"],
    }
    for method in labels:
        subset = data[data.method == method].sort_values("alpha")
        x = subset.alpha.to_numpy(float)
        axes[0].errorbar(x, subset.mean_average_update_interval_s, yerr=ci(subset, "average_update_interval_s"), capsize=2, label=labels[method], **styles[method])
        axes[1].errorbar(x, 100 * subset.mean_collision_rate, yerr=100 * ci(subset, "collision_rate"), capsize=2, label=labels[method], **styles[method])
    axes[0].set(xlabel=r"Tail parameter $\alpha$", ylabel="Average update interval (s)")
    axes[1].set(xlabel=r"Tail parameter $\alpha$", ylabel="Collision rate (%)")
    axes[0].legend(loc="upper right")
    axes[1].legend(loc="upper left")
    panel(axes[0], "a")
    panel(axes[1], "b")
    fig.subplots_adjust(wspace=0.29, bottom=0.24)
    save(fig, "fig2_tail_parameter_sweep")


def plot_four_panel(data: pd.DataFrame, x_name: str, x_label: str, stem: str) -> None:
    metrics = (
        ("network_throughput_packets_per_s_per_node", "Network throughput (packet/s/node)", 1.0),
        ("average_update_interval_s", "Average update interval (s)", 1.0),
        ("collision_rate", "Collision rate (%)", 100.0),
        ("packet_delivery_ratio", "Packet delivery ratio (%)", 100.0),
    )
    fig, axes = plt.subplots(2, 2, figsize=(7.12, 4.00))
    for ax, (metric, ylabel, scale), label in zip(axes.flat, metrics, "abcd"):
        for method, style in METHOD_STYLE.items():
            subset = data[data.method == method].sort_values(x_name)
            x = subset[x_name].to_numpy(float)
            ax.errorbar(
                x,
                scale * subset[f"mean_{metric}"].to_numpy(float),
                yerr=scale * ci(subset, metric),
                capsize=2,
                label=DISPLAY_METHOD[method],
                **style,
            )
        ax.set_xlabel(x_label)
        ax.set_ylabel(ylabel)
        panel(ax, label)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.995),
        ncol=5,
        columnspacing=0.8,
        handletextpad=0.35,
    )
    fig.subplots_adjust(wspace=0.31, hspace=0.48, bottom=0.11, top=0.86)
    save(fig, stem)


def plot_fig3_fig4() -> None:
    scale = pd.read_csv(SUMMARY / "exp2_scale_summary.csv")
    plot_four_panel(scale, "node_count", "Node number", "fig3_protocol_scale_sweep")
    severity = pd.read_csv(SUMMARY / "exp3_severity_summary.csv")
    plot_four_panel(severity, "severity_eta", r"Residual severity $\eta$", "fig4_residual_severity_sweep")


def categorical_points(
    ax: plt.Axes,
    data: pd.DataFrame,
    category: str,
    series: str,
    metric: str,
    ylabel: str,
    order: list[str],
    series_order: list[str],
    scale: float,
) -> None:
    colors = ["#0072BD", "#7E2F8E", "#77AC30", "#D95319"]
    markers = ["s", "D", "^", "o"]
    offsets = np.linspace(-0.24, 0.24, len(series_order))
    centers = np.arange(len(order), dtype=float)
    for index, value in enumerate(series_order):
        subset = data[data[series] == value].set_index(category).loc[order]
        mean = scale * subset[f"mean_{metric}"].to_numpy(float)
        error = scale * ci(subset.reset_index(), metric)
        ax.errorbar(
            centers + offsets[index],
            mean,
            yerr=error,
            linestyle="none",
            marker=markers[index],
            color=colors[index],
            markerfacecolor="white" if index in (0, 1) else colors[index],
            capsize=2,
            label=value,
        )
    ax.set_xticks(centers, ["Common\nmode", "Gaussian", "Late\nmultipath", "Persistent\nNLOS"])
    ax.set_ylabel(ylabel)


def plot_fig5() -> None:
    interval = pd.read_csv(SUMMARY / "exp4a_interval_ablation_summary.csv")
    order_data = pd.read_csv(SUMMARY / "exp4b_order_ablation_summary.csv")
    conditions = ["Common-Mode", "Gaussian", "Late-Multipath", "Persistent-NLOS"]
    estimators = ["Deterministic Interval", "Marginal Quantile", "Gaussian Differential", "Empirical Differential"]
    orders = ["Random Order", "Fixed-ID Order", "AB-MAC Geometry Order", "RDVS Residual-Aware Order"]
    fig, axes = plt.subplots(2, 2, figsize=(7.12, 4.25))
    categorical_points(axes[0, 0], interval, "condition", "estimator", "collision_rate", "Collision rate (%)", conditions, estimators, 100.0)
    categorical_points(axes[0, 1], interval, "condition", "estimator", "average_update_interval_s", "Average update interval (s)", conditions, estimators, 1.0)
    categorical_points(axes[1, 0], order_data, "condition", "order_variant", "data_frame_length_s", "Frame length (s)", conditions, orders, 1.0)
    categorical_points(axes[1, 1], order_data, "condition", "order_variant", "average_update_interval_s", "Average update interval (s)", conditions, orders, 1.0)
    for ax, label in zip(axes.flat, "abcd"):
        panel(ax, label)
    interval_handles, interval_labels = axes[0, 0].get_legend_handles_labels()
    order_handles, order_labels = axes[1, 0].get_legend_handles_labels()
    fig.legend(
        interval_handles,
        interval_labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.995),
        ncol=4,
        columnspacing=0.75,
        handletextpad=0.25,
    )
    fig.legend(
        order_handles,
        order_labels,
        loc="lower center",
        bbox_to_anchor=(0.5, -0.005),
        ncol=4,
        columnspacing=0.75,
        handletextpad=0.25,
    )
    fig.subplots_adjust(wspace=0.31, hspace=0.50, bottom=0.17, top=0.88)
    save(fig, "fig5_interval_order_ablation")


def plot_dynamic_supplement() -> None:
    raw = pd.read_csv(RUN / "data" / "raw" / "exp5_dynamic_frames.csv")
    grouped = raw.groupby(["cycle_index", "condition", "method"], as_index=False).agg(
        average_update_interval_s=("average_update_interval_s", "mean"),
        collision_rate=("collision_rate", "mean"),
        packet_delivery_ratio=("packet_delivery_ratio", "mean"),
    )
    styles = {
        "AB-MAC scheduling core": METHOD_STYLE["AB-MAC scheduling core"],
        "RDVS-MAC (frozen history)": dict(color="#7E2F8E", marker=None, linestyle="--"),
        "RDVS-MAC (online history)": METHOD_STYLE["RDVS-MAC"],
    }
    fig, axes = plt.subplots(3, 1, figsize=(7.12, 5.8), sharex=True)
    metrics = (
        ("average_update_interval_s", "Average update interval (s)", 1.0),
        ("collision_rate", "Collision rate (%)", 100.0),
        ("packet_delivery_ratio", "Packet delivery ratio (%)", 100.0),
    )
    for ax, (metric, ylabel, scale), label in zip(axes, metrics, "abc"):
        for method, style in styles.items():
            subset = grouped[grouped.method == method].sort_values("cycle_index")
            values = subset[metric].rolling(5, center=True, min_periods=1).mean()
            ax.plot(subset.cycle_index, scale * values, label=method, **style)
        for boundary in (40, 80, 120):
            ax.axvline(boundary, color="0.55", linewidth=0.7, linestyle=":")
        ax.set_ylabel(ylabel)
        panel(ax, label)
    axes[0].legend(loc="best", ncol=3)
    axes[-1].set_xlabel("Cycle index")
    fig.subplots_adjust(hspace=0.18, bottom=0.10)
    save(fig, "figS_dynamic_online_history", supplementary=True)


def main() -> None:
    plot_fig2()
    plot_fig3_fig4()
    plot_fig5()
    plot_dynamic_supplement()


if __name__ == "__main__":
    main()
