#!/usr/bin/env python3
"""Generate the eight IEEE journal figures for the refined broadcast study."""

from __future__ import annotations

import hashlib
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, Rectangle

RUN_ROOT = Path(__file__).resolve().parents[1]
FIGURES = RUN_ROOT / "figures"
FIGURES.mkdir(parents=True, exist_ok=True)

COLORS = {
    "Fixed-TDMA": "#6B7280",
    "AB-style Det.": "#1F77B4",
    "Marginal-Guard": "#2CA02C",
    "Gaussian-Differential": "#9467BD",
    "RDVS-MAC": "#E64A19",
}
MARKERS = {
    "Fixed-TDMA": "s",
    "AB-style Det.": "D",
    "Marginal-Guard": "^",
    "Gaussian-Differential": "P",
    "RDVS-MAC": "o",
}
METHOD_LABELS = {
    "Fixed-TDMA": "Fixed-TDMA",
    "AB-style Det.": "AB-style Det.",
    "Marginal-Guard": "Marginal-Guard",
    "Gaussian-Differential": "Gaussian-Diff.",
    "RDVS-MAC": "RDVS-MAC",
}


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.size": 8.2,
            "axes.labelsize": 8.5,
            "axes.titlesize": 8.5,
            "legend.fontsize": 7.0,
            "xtick.labelsize": 7.5,
            "ytick.labelsize": 7.5,
            "axes.linewidth": 0.75,
            "lines.linewidth": 1.35,
            "lines.markersize": 4.4,
            "figure.dpi": 160,
            "savefig.dpi": 300,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


def finish(fig: plt.Figure, stem: str) -> None:
    fig.savefig(FIGURES / f"{stem}.pdf", bbox_inches="tight")
    fig.savefig(FIGURES / f"{stem}.svg", bbox_inches="tight")
    fig.savefig(FIGURES / f"{stem}.png", bbox_inches="tight")
    plt.close(fig)


def panel(ax: plt.Axes, label: str) -> None:
    ax.text(
        0.98,
        0.98,
        f"({label})",
        transform=ax.transAxes,
        va="top",
        ha="right",
        fontweight="bold",
        bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.75, "pad": 0.5},
    )


def line_methods(
    ax: plt.Axes,
    data: pd.DataFrame,
    x_column: str,
    y_column: str,
    methods: list[str],
) -> None:
    for method in methods:
        subset = data[data["method"] == method].sort_values(x_column)
        ax.plot(
            subset[x_column],
            subset[y_column],
            color=COLORS[method],
            marker=MARKERS[method],
            label=METHOD_LABELS[method],
        )
    ax.grid(True, linestyle=":", linewidth=0.55, alpha=0.7)


def fig1_scenario() -> None:
    fig, axes = plt.subplots(1, 3, figsize=(7.16, 2.25))
    ax = axes[0]
    angles = np.linspace(0, 2 * np.pi, 6, endpoint=False)
    points = np.column_stack((np.cos(angles), 0.72 * np.sin(angles)))
    for index, (x, y) in enumerate(points):
        ax.scatter(x, y, s=80, color="#F2F2F2", edgecolor="#333333", zorder=3)
        ax.text(x, y, f"U{index+1}", ha="center", va="center", fontsize=7)
    for left in range(len(points)):
        for right in range(left + 1, len(points)):
            ax.plot(
                [points[left, 0], points[right, 0]],
                [points[left, 1], points[right, 1]],
                color="#B9C2CC",
                linewidth=0.45,
                alpha=0.55,
            )
    ax.text(0, -1.05, "One state broadcast per member and cycle", ha="center")
    ax.set_xlim(-1.35, 1.35)
    ax.set_ylim(-1.2, 1.05)
    ax.axis("off")
    panel(ax, "a")

    ax = axes[1]
    colors = ["#1F77B4", "#E64A19"]
    for receiver, y_base in enumerate((1.0, 0.0)):
        ax.text(-0.12, y_base + 0.18, f"Receiver k{receiver+1}", ha="right")
        starts = (0.35 + 0.10 * receiver, 1.08 - 0.08 * receiver)
        widths = (0.64, 0.62)
        for index, (start, width) in enumerate(zip(starts, widths)):
            ax.add_patch(
                Rectangle(
                    (start, y_base),
                    width,
                    0.28,
                    facecolor=colors[index],
                    edgecolor="#333333",
                    alpha=0.78,
                )
            )
            ax.text(start + width / 2, y_base + 0.14, f"U{index+1}", color="white", ha="center", va="center")
    ax.axvline(1.0, color="#555555", linestyle="--", linewidth=0.8)
    ax.text(1.0, -0.42, "same transmission starts,\ndifferent receiver windows", ha="center")
    ax.set_xlim(-0.2, 2.0)
    ax.set_ylim(-0.55, 1.55)
    ax.set_xlabel("Time")
    ax.set_yticks([])
    ax.spines[["left", "right", "top"]].set_visible(False)
    panel(ax, "b")

    ax = axes[2]
    boxes = [
        (0.08, 0.64, 0.84, 0.22, "common-receiver constraints"),
        (0.08, 0.36, 0.84, 0.22, "next-transmitter half duplex"),
        (0.20, 0.05, 0.60, 0.22, r"directed cost $c_{ij}^{(\epsilon)}$"),
    ]
    for x, y, width, height, text in boxes:
        ax.add_patch(
            Rectangle((x, y), width, height, facecolor="#F7F7F7", edgecolor="#444444")
        )
        ax.text(x + width / 2, y + height / 2, text, ha="center", va="center")
    for x in (0.34, 0.66):
        ax.add_patch(
            FancyArrowPatch((x, 0.64), (0.5, 0.28), arrowstyle="-|>", mutation_scale=10)
        )
    ax.text(0.5, 0.89, r"ordered transition $i\rightarrow j$", ha="center", fontweight="bold")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.05)
    ax.axis("off")
    panel(ax, "c")
    fig.subplots_adjust(wspace=0.30)
    finish(fig, "fig1_broadcast_scenario")


def fig2_pipeline() -> None:
    fig, ax = plt.subplots(figsize=(7.16, 2.0))
    labels = [
        ("WOA + Bellhop\nfull directed links", "#DCEAF7"),
        ("observable residual\nhistory", "#E4F1E5"),
        ("directed samples and\ncalibrated costs", "#F8E7D8"),
        ("ATSP order +\nvariable starts", "#EEE3F4"),
        ("continuous-cycle\npacket settlement", "#F4E8E8"),
    ]
    x_positions = np.linspace(0.02, 0.82, len(labels))
    for index, ((text, color), x) in enumerate(zip(labels, x_positions)):
        ax.add_patch(
            Rectangle((x, 0.38), 0.16, 0.30, facecolor=color, edgecolor="#444444")
        )
        ax.text(x + 0.08, 0.53, text, ha="center", va="center", fontsize=6.8)
        if index < len(labels) - 1:
            ax.add_patch(
                FancyArrowPatch(
                    (x + 0.16, 0.53),
                    (x_positions[index + 1], 0.53),
                    arrowstyle="-|>",
                    mutation_scale=11,
                    color="#444444",
                )
            )
    ax.text(
        0.90,
        0.20,
        "local packet-level receiver-event simulator\n"
        "SINR, capture, PER, half duplex, wrap-around",
        ha="center",
        va="center",
        fontsize=7.4,
    )
    ax.text(
        0.50,
        0.90,
        "Causal information path",
        ha="center",
        fontweight="bold",
    )
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    finish(fig, "fig2_broadcast_evaluation_pipeline")


def fig3_calibration() -> None:
    data = pd.read_csv(RUN_ROOT / "data" / "fig3_calibration_summary.csv")
    selected = pd.read_json(
        RUN_ROOT / "data" / "selected_risk_parameters.json", typ="series"
    )
    fig, axes = plt.subplots(1, 3, figsize=(7.16, 2.35))
    methods = ["Gaussian-Differential", "RDVS-MAC"]
    for method in methods:
        subset = data[data["method"] == method].sort_values("epsilon")
        label = METHOD_LABELS[method]
        axes[0].plot(
            subset["epsilon"],
            100 * subset["worst_case_transition_violation_ucb95"],
            marker=MARKERS[method],
            color=COLORS[method],
            label=label,
        )
        axes[1].plot(
            subset["epsilon"],
            100 * subset["mean_receiver_overlap_rate"],
            marker=MARKERS[method],
            color=COLORS[method],
            label=label,
        )
        axes[2].plot(
            subset["epsilon"],
            subset["mean_cycle_length_s"],
            marker=MARKERS[method],
            color=COLORS[method],
            label=label,
        )
        chosen = float(selected[method])
        row = subset[np.isclose(subset["epsilon"], chosen)].iloc[0]
        axes[0].scatter(
            [chosen],
            [100 * row["worst_case_transition_violation_ucb95"]],
            marker="*",
            s=75,
            facecolor="#F4C542",
            edgecolor="#222222",
            zorder=5,
        )
    axes[0].axhline(10.0, color="#333333", linestyle="--", linewidth=0.9, label="risk requirement")
    axes[0].set_ylabel("Worst-case risk UCB95 (%)")
    axes[1].set_ylabel("Receiver overlap (%)")
    axes[2].set_ylabel("Broadcast cycle length (s)")
    for index, ax in enumerate(axes):
        ax.set_xlabel(r"Empirical tail index $\epsilon$")
        ax.grid(True, linestyle=":", linewidth=0.55)
        panel(ax, chr(ord("a") + index))
    axes[0].legend(loc="upper left", frameon=True, ncol=1)
    fig.subplots_adjust(wspace=0.34)
    finish(fig, "fig3_risk_calibration")


def fig4_full_comparison() -> None:
    data = pd.read_csv(RUN_ROOT / "data" / "fig4_environment_summary.csv")
    data["x"] = data["regime"].str[1:].astype(int)
    methods = list(COLORS)
    fig, axes = plt.subplots(2, 2, figsize=(7.16, 4.25))
    specs = [
        ("mean_cycle_length_s", "Broadcast cycle length (s)", 1.0),
        ("mean_receiver_overlap_rate", "Receiver overlap (%)", 100.0),
        ("mean_broadcast_reception_ratio", "Broadcast reception ratio (%)", 100.0),
        (
            "mean_aggregate_delivered_reception_goodput_bps",
            "Aggregate delivered-reception\ngoodput (kb/s)",
            0.001,
        ),
    ]
    for index, (ax, (column, label, factor)) in enumerate(zip(axes.flat, specs)):
        plot_data = data.copy()
        plot_data["value"] = factor * plot_data[column]
        line_methods(ax, plot_data, "x", "value", methods)
        ax.set_xticks(range(1, 7), [f"E{i}" for i in range(1, 7)])
        ax.set_xlabel("Environmental residual condition")
        ax.set_ylabel(label)
        panel(ax, chr(ord("a") + index))
    axes[0, 0].legend(
        loc="upper left",
        frameon=True,
        ncol=2,
        columnspacing=0.8,
        handletextpad=0.4,
    )
    fig.subplots_adjust(wspace=0.28, hspace=0.34)
    finish(fig, "fig4_full_algorithm_comparison")


def fig5_residual_models() -> None:
    data = pd.read_csv(RUN_ROOT / "data" / "fig5_residual_model_summary.csv")
    common = pd.read_csv(
        RUN_ROOT / "data" / "fig5_common_receiver_decomposition.csv"
    )
    common_summary = common.groupby("regime", as_index=False).mean(numeric_only=True)
    regimes = ["E2", "E3", "E4", "E6"]
    methods = ["Marginal-Guard", "Gaussian-Differential", "RDVS-MAC"]
    fig, axes = plt.subplots(2, 2, figsize=(7.16, 4.2))
    x = np.arange(len(regimes))
    width = 0.34
    axes[0, 0].bar(
        x - width / 2,
        1000 * common_summary.set_index("regime").loc[regimes]["mean_independent_marginal_margin_s"],
        width,
        label="Independent marginal",
        color=COLORS["Marginal-Guard"],
    )
    axes[0, 0].bar(
        x + width / 2,
        1000 * common_summary.set_index("regime").loc[regimes]["mean_empirical_paired_margin_s"],
        width,
        label="Empirical paired",
        color=COLORS["RDVS-MAC"],
    )
    axes[0, 0].set_ylabel("Common-receiver tail margin (ms)")
    axes[0, 0].set_xticks(x, regimes)
    axes[0, 0].legend(loc="upper left", frameon=True)
    axes[0, 0].grid(True, axis="y", linestyle=":", linewidth=0.55)
    panel(axes[0, 0], "a")

    specs = [
        ("mean_cycle_length_s", "Broadcast cycle length (s)", 1.0),
        ("mean_receiver_overlap_rate", "Receiver overlap (%)", 100.0),
        (
            "mean_broadcast_transition_violation_rate",
            "Transition violation rate (%)",
            100.0,
        ),
    ]
    for index, (ax, (column, label, factor)) in enumerate(
        zip((axes[0, 1], axes[1, 0], axes[1, 1]), specs), start=1
    ):
        for method in methods:
            subset = data[data["method"] == method].set_index("regime").loc[regimes]
            ax.plot(
                x,
                factor * subset[column],
                marker=MARKERS[method],
                color=COLORS[method],
                label=METHOD_LABELS[method],
            )
        ax.set_xticks(x, regimes)
        ax.set_xlabel("Residual mechanism")
        ax.set_ylabel(label)
        ax.grid(True, linestyle=":", linewidth=0.55)
        panel(ax, chr(ord("a") + index))
    axes[0, 1].legend(loc="upper left", frameon=True)
    fig.subplots_adjust(wspace=0.30, hspace=0.34)
    finish(fig, "fig5_residual_model_ablation")


def fig6_joint_ablation() -> None:
    data = pd.read_csv(RUN_ROOT / "data" / "fig6_joint_ablation_summary.csv")
    gains = pd.read_csv(RUN_ROOT / "data" / "fig6_order_gain_decomposition.csv")
    gain_summary = gains.groupby("regime", as_index=False).mean(numeric_only=True)
    regimes = ["E2", "E3", "E4", "E6"]
    variants = [
        "V0 deterministic + fixed",
        "V1 empirical slot + fixed",
        "V2 deterministic + optimized",
        "V3 empirical + optimized",
    ]
    labels = ["V0 Baseline", "V1 Slot-only", "V2 Order-only", "V3 Full"]
    colors = ["#6B7280", "#2CA02C", "#1F77B4", "#E64A19"]
    x = np.arange(len(regimes))
    width = 0.19
    fig, axes = plt.subplots(2, 2, figsize=(7.16, 4.25))
    specs = [
        ("mean_cycle_length_s", "Broadcast cycle length (s)", 1.0),
        ("mean_receiver_overlap_rate", "Receiver overlap (%)", 100.0),
        ("mean_broadcast_reception_ratio", "Broadcast reception ratio (%)", 100.0),
    ]
    for panel_index, (ax, (column, ylabel, factor)) in enumerate(
        zip((axes[0, 0], axes[0, 1], axes[1, 0]), specs)
    ):
        for variant_index, (variant, label, color) in enumerate(
            zip(variants, labels, colors)
        ):
            subset = data[data["variant"] == variant].set_index("regime").loc[regimes]
            ax.bar(
                x + (variant_index - 1.5) * width,
                factor * subset[column],
                width,
                label=label,
                color=color,
                edgecolor="#333333",
                linewidth=0.35,
            )
        ax.set_xticks(x, regimes)
        ax.set_xlabel("Residual mechanism")
        ax.set_ylabel(ylabel)
        ax.grid(True, axis="y", linestyle=":", linewidth=0.55)
        panel(ax, chr(ord("a") + panel_index))
    axes[0, 0].legend(loc="upper left", frameon=True, ncol=2)

    ax = axes[1, 1]
    ax.bar(
        x - width / 2,
        100 * gain_summary.set_index("regime").loc[regimes]["G_geom"],
        width,
        label="Geometry-driven",
        color="#1F77B4",
    )
    ax.bar(
        x + width / 2,
        100 * gain_summary.set_index("regime").loc[regimes]["G_residual_order"],
        width,
        label="Residual-driven",
        color="#E64A19",
    )
    ax.set_xticks(x, regimes)
    ax.set_xlabel("Residual mechanism")
    ax.set_ylabel("Order gain on empirical costs (%)")
    ax.legend(loc="center right", frameon=True)
    ax.grid(True, axis="y", linestyle=":", linewidth=0.55)
    panel(ax, "d")
    fig.subplots_adjust(wspace=0.30, hspace=0.34)
    finish(fig, "fig6_joint_order_slot_ablation")


def fig7_scale() -> None:
    data = pd.read_csv(RUN_ROOT / "data" / "fig7_scale_summary.csv")
    methods = ["Fixed-TDMA", "AB-style Det.", "Gaussian-Differential", "RDVS-MAC"]
    fig, axes = plt.subplots(2, 2, figsize=(7.16, 4.2))
    specs = [
        ("mean_cycle_length_s", "Broadcast cycle length (s)", 1.0),
        ("mean_receiver_overlap_rate", "Receiver overlap (%)", 100.0),
        ("mean_scheduler_runtime_ms", "Scheduler runtime (ms)", 1.0),
    ]
    for index, (ax, (column, ylabel, factor)) in enumerate(
        zip((axes[0, 0], axes[0, 1], axes[1, 0]), specs)
    ):
        plot_data = data.copy()
        plot_data["value"] = factor * plot_data[column]
        line_methods(ax, plot_data, "node_count", "value", methods)
        ax.set_xlabel("Number of formation members")
        ax.set_ylabel(ylabel)
        panel(ax, chr(ord("a") + index))
    axes[0, 0].legend(loc="upper left", frameon=True, ncol=2)
    ax = axes[1, 1]
    subset = data[data["method"] == "RDVS-MAC"].sort_values("node_count")
    ax.plot(
        subset["node_count"],
        100 * subset["mean_control_overhead_ratio"],
        marker="o",
        color="#1F77B4",
        label="Control overhead",
    )
    ax.plot(
        subset["node_count"],
        100 * subset["mean_fallback_rate"],
        marker="s",
        color="#E64A19",
        label="Fallback",
    )
    ax.set_xlabel("Number of formation members")
    ax.set_ylabel("Fraction of cycle or transitions (%)")
    ax.grid(True, linestyle=":", linewidth=0.55)
    ax.legend(loc="upper left", frameon=True)
    panel(ax, "d")
    fig.subplots_adjust(wspace=0.30, hspace=0.34)
    finish(fig, "fig7_scale_runtime_overhead")


def fig8_dynamic() -> None:
    data = pd.read_csv(RUN_ROOT / "data" / "fig8_dynamic_frames.csv")
    mean = (
        data.groupby(["method", "frame_index"], as_index=False)
        .mean(numeric_only=True)
        .sort_values(["method", "frame_index"])
    )
    mean["rolling_failure"] = mean.groupby("method")["receiver_failure_rate"].transform(
        lambda values: values.rolling(5, min_periods=1).mean()
    )
    methods = ["Fixed-TDMA", "AB-style Det.", "Gaussian-Differential", "RDVS-MAC"]
    fig, axes = plt.subplots(2, 2, figsize=(7.16, 4.25))
    specs = [
        ("rolling_failure", "Receiver failure rate (%)", 100.0),
        ("mean_state_information_age_s", "Mean state-information age (s)", 1.0),
        ("fallback_rate", "Transition fallback rate (%)", 100.0),
        ("residual_observation_ratio", "Residual observation ratio (%)", 100.0),
    ]
    phase_spans = [
        (0, 60, "Stable"),
        (60, 120, "Late multipath"),
        (120, 180, "Severe NLOS"),
        (180, 240, "Recovery"),
    ]
    phase_colors = ["#F4F4F4", "#E8F0F7", "#F8E4E0", "#E7F3E8"]
    for index, (ax, (column, ylabel, factor)) in enumerate(zip(axes.flat, specs)):
        for (left, right, label), color in zip(phase_spans, phase_colors):
            ax.axvspan(left, right, color=color, alpha=0.75, zorder=0)
            if index == 0:
                ax.text(
                    (left + right) / 2,
                    0.97,
                    label,
                    transform=ax.get_xaxis_transform(),
                    ha="center",
                    va="top",
                    fontsize=6.8,
                    bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.65, "pad": 0.5},
                )
        for method in methods:
            subset = mean[mean["method"] == method]
            ax.plot(
                subset["frame_index"],
                factor * subset[column],
                color=COLORS[method],
                label=METHOD_LABELS[method],
            )
        for boundary in (60, 120, 180):
            ax.axvline(boundary, color="#666666", linestyle="--", linewidth=0.65)
        ax.set_xlim(0, 239)
        ax.set_xlabel("Broadcast cycle")
        ax.set_ylabel(ylabel)
        ax.grid(True, linestyle=":", linewidth=0.5)
        panel(ax, chr(ord("a") + index))
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 1.01),
        frameon=True,
        ncol=4,
    )
    fig.subplots_adjust(wspace=0.30, hspace=0.35, top=0.91)
    finish(fig, "fig8_dynamic_mobility_adaptation")


def write_manifest() -> None:
    rows = []
    for path in sorted(FIGURES.glob("fig*.*")):
        rows.append(
            {
                "file": path.name,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "bytes": path.stat().st_size,
            }
        )
    pd.DataFrame(rows).to_csv(
        RUN_ROOT / "reports" / "figure_hash_manifest.csv", index=False
    )


def main() -> None:
    style()
    fig1_scenario()
    fig2_pipeline()
    fig3_calibration()
    fig4_full_comparison()
    fig5_residual_models()
    fig6_joint_ablation()
    fig7_scale()
    fig8_dynamic()
    write_manifest()
    print("[figures] complete")


if __name__ == "__main__":
    main()
