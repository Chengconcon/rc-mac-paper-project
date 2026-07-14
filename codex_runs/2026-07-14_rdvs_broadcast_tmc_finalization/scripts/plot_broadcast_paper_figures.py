#!/usr/bin/env python3
"""Generate the final eight IEEE journal figures from CSV evidence."""

from __future__ import annotations

import hashlib
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, Rectangle


RUN = Path(__file__).resolve().parents[1]
DATA = RUN / "data"
FIGURES = RUN / "figures"

METHODS = [
    "Fixed-TDMA",
    "AB-MAC (adapted)",
    "Gaussian-Differential",
    "RDVS-MAC",
]
COLORS = {
    "Fixed-TDMA": "#6B7280",
    "AB-MAC (adapted)": "#0072BD",
    "Gaussian-Differential": "#8E5BB7",
    "RDVS-MAC": "#E64A19",
    "Marginal-Guard": "#2CA02C",
}
MARKERS = {
    "Fixed-TDMA": "o",
    "AB-MAC (adapted)": "D",
    "Gaussian-Differential": "s",
    "RDVS-MAC": "^",
    "Marginal-Guard": "v",
}


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "font.size": 8.5,
            "axes.labelsize": 8.5,
            "xtick.labelsize": 7.5,
            "ytick.labelsize": 7.5,
            "legend.fontsize": 7.2,
            "axes.linewidth": 0.8,
            "lines.linewidth": 1.25,
            "lines.markersize": 4.2,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
        }
    )


def panel(ax: plt.Axes, label: str) -> None:
    ax.text(
        0.98,
        0.98,
        f"({label})",
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=9,
        fontweight="bold",
        bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.5, "alpha": 0.85},
    )


def finish(fig: plt.Figure, stem: str) -> None:
    FIGURES.mkdir(exist_ok=True)
    fig.savefig(FIGURES / f"{stem}.pdf", bbox_inches="tight")
    fig.savefig(FIGURES / f"{stem}.svg", bbox_inches="tight")
    fig.savefig(FIGURES / f"{stem}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig1_scenario() -> None:
    fig, axes = plt.subplots(1, 3, figsize=(7.16, 2.35))
    ax = axes[0]
    theta = np.linspace(0, 2 * np.pi, 6, endpoint=False)
    xy = np.column_stack((np.cos(theta), np.sin(theta)))
    for i in range(6):
        for j in range(i + 1, 6):
            ax.plot(xy[[i, j], 0], xy[[i, j], 1], color="#D5DCE5", lw=0.55, zorder=0)
    ax.scatter(xy[:, 0], xy[:, 1], s=100, facecolor="white", edgecolor="#333333", lw=1.0)
    for i, (x, y) in enumerate(xy):
        ax.text(x, y, f"U{i+1}", ha="center", va="center")
    ax.text(0, -1.28, "One broadcast per member and cycle", ha="center")
    ax.set_xlim(-1.35, 1.35); ax.set_ylim(-1.45, 1.3); ax.axis("off"); panel(ax, "a")

    ax = axes[1]
    ax.set_xlim(-0.2, 2.2); ax.set_ylim(-0.2, 2.5)
    for y, shift in [(1.55, 0.00), (0.65, 0.12)]:
        ax.add_patch(Rectangle((0.25 + shift, y), 0.72, 0.34, color="#4C92C3", ec="#333333"))
        ax.add_patch(Rectangle((1.05 + shift, y), 0.72, 0.34, color="#F06B45", ec="#333333"))
        ax.text(0.61 + shift, y + 0.17, "U1", color="white", ha="center", va="center")
        ax.text(1.41 + shift, y + 0.17, "U2", color="white", ha="center", va="center")
    ax.text(0.05, 2.15, "Receiver $k_1$", ha="left")
    ax.text(0.05, 1.25, "Receiver $k_2$", ha="left")
    ax.text(1.0, 0.18, "receiver-dependent arrival windows", ha="center")
    ax.axis("off"); panel(ax, "b")

    ax = axes[2]
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    boxes = [
        (0.08, 0.68, 0.84, 0.20, "common-receiver\nseparation"),
        (0.08, 0.38, 0.84, 0.20, "next-transmitter\nhalf duplex"),
        (0.22, 0.06, 0.56, 0.18, "$Y_{ij,t}$ samples\n$\\rightarrow c_{ij}^{(\\epsilon)}$"),
    ]
    for x, y, w, h, text in boxes:
        ax.add_patch(Rectangle((x, y), w, h, facecolor="#F7F7F7", edgecolor="#444444", lw=1.0))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center")
    for start in [(0.36, 0.68), (0.64, 0.38)]:
        ax.add_patch(FancyArrowPatch(start, (0.5, 0.24), arrowstyle="-|>", mutation_scale=9, lw=1.0))
    ax.text(0.5, 0.94, "ordered transition $i\\rightarrow j$", ha="center", fontweight="bold")
    ax.axis("off"); panel(ax, "c")
    fig.subplots_adjust(wspace=0.12)
    finish(fig, "fig1_broadcast_scenario")


def fig2_pipeline() -> None:
    fig, ax = plt.subplots(figsize=(7.16, 1.55))
    ax.set_xlim(0, 6.2); ax.set_ylim(0, 1.5)
    labels = [
        "WOA + Bellhop\nlink evidence",
        "observable residual\nhistory",
        "directed transition\ncosts",
        "joint order-slot\noptimization",
        "continuous-cycle\npacket reception",
        "delayed residual\nupdate",
    ]
    fills = ["#DCEAF5", "#E5F1E7", "#F4E8D8", "#EEE5F4", "#F4E4E1", "#E5F1E7"]
    for i, (label, fill) in enumerate(zip(labels, fills)):
        x = 0.08 + i * 1.02
        ax.add_patch(Rectangle((x, 0.48), 0.86, 0.48, facecolor=fill, edgecolor="#4A4A4A", lw=0.8))
        ax.text(x + 0.43, 0.72, label, ha="center", va="center", fontsize=7.5)
        if i < len(labels) - 1:
            ax.add_patch(FancyArrowPatch((x + 0.87, 0.72), (x + 1.01, 0.72), arrowstyle="-|>", mutation_scale=8, lw=0.8))
    ax.text(3.1, 1.23, "Causal scheduling and evaluation path", ha="center", fontweight="bold")
    ax.text(3.1, 0.18, "realized cycle $q$ updates only schedules for cycle $q+1$ or later", ha="center")
    ax.axis("off")
    finish(fig, "fig2_broadcast_evaluation_pipeline")


def fig3_calibration() -> None:
    summary = pd.read_csv(DATA / "fig3_calibration_summary.csv")
    selected = pd.read_json(DATA / "selected_risk_parameters.json", typ="series")
    fig, axes = plt.subplots(1, 3, figsize=(7.16, 2.18))
    specs = [
        ("worst_case_transition_violation_ucb95", "Violation UCB95 (%)", 100.0),
        ("mean_receiver_overlap_rate", "Collision rate (%)", 100.0),
        ("mean_cycle_length_s", "Cycle time (s)", 1.0),
    ]
    for ax, (metric, ylabel, scale), letter in zip(axes, specs, "abc"):
        for method in ["Gaussian-Differential", "RDVS-MAC"]:
            part = summary[summary["method"] == method].sort_values("epsilon")
            ax.plot(part["epsilon"], scale * part[metric], marker=MARKERS[method], color=COLORS[method], label=method)
            eps = float(selected[method])
            chosen = part[np.isclose(part["epsilon"], eps)].iloc[0]
            ax.scatter([eps], [scale * chosen[metric]], s=48, facecolor="none", edgecolor=COLORS[method], lw=1.2, zorder=5)
        ax.set_xscale("log"); ax.set_xlabel("Empirical tail parameter $\\epsilon$"); ax.set_ylabel(ylabel)
        ax.grid(True, ls=":", color="#B0B0B0"); panel(ax, letter)
    axes[0].axhline(10.0, color="#555555", ls="--", lw=0.9, label="Risk limit")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=True, bbox_to_anchor=(0.5, 1.05))
    fig.subplots_adjust(top=0.78, wspace=0.43)
    finish(fig, "fig3_risk_constrained_calibration")


def error_points(ax: plt.Axes, data: pd.DataFrame, metric: str, ylabel: str, scale: float = 1.0) -> None:
    categories = ["E1", "E2", "E3", "E4", "E5", "E6"]
    x = np.arange(len(categories)); offsets = np.linspace(-0.27, 0.27, len(METHODS))
    for offset, method in zip(offsets, METHODS):
        part = data[data["method"] == method].set_index("regime").loc[categories]
        mean = scale * part[f"mean_{metric}"].to_numpy()
        low = scale * part[f"ci95_low_{metric}"].to_numpy()
        high = scale * part[f"ci95_high_{metric}"].to_numpy()
        ax.errorbar(x + offset, mean, yerr=np.vstack((mean-low, high-mean)), fmt=MARKERS[method], color=COLORS[method], capsize=2, lw=0.9, label=method)
    ax.set_xticks(x, categories); ax.set_xlabel("Environmental condition"); ax.set_ylabel(ylabel); ax.grid(axis="y", ls=":", color="#B0B0B0")


def fig4_full() -> None:
    data = pd.read_csv(DATA / "fig4_environment_summary.csv")
    fig, axes = plt.subplots(2, 2, figsize=(7.16, 4.5))
    specs = [
        ("cycle_length_s", "Cycle time (s)", 1.0),
        ("receiver_overlap_rate", "Collision rate (%)", 100.0),
        ("packet_delivery_ratio", "PDR (%)", 100.0),
        ("aggregate_delivered_reception_goodput_bps", "Aggregate goodput (kb/s)", 0.001),
    ]
    for ax, spec, letter in zip(axes.flat, specs, "abcd"):
        error_points(ax, data, *spec); panel(ax, letter)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=True, bbox_to_anchor=(0.5, 1.01))
    fig.subplots_adjust(top=0.88, hspace=0.42, wspace=0.34)
    finish(fig, "fig4_full_algorithm_comparison")


def line_ci(ax: plt.Axes, data: pd.DataFrame, xname: str, metric: str, methods: list[str], scale: float = 1.0) -> None:
    for method in methods:
        part = data[data["method"] == method].sort_values(xname)
        x = part[xname].to_numpy(); mean = scale * part[f"mean_{metric}"].to_numpy()
        low = scale * part[f"ci95_low_{metric}"].to_numpy(); high = scale * part[f"ci95_high_{metric}"].to_numpy()
        ax.plot(x, mean, marker=MARKERS[method], color=COLORS[method], label=method)
        ax.fill_between(x, low, high, color=COLORS[method], alpha=0.12, linewidth=0)
    ax.grid(True, ls=":", color="#B0B0B0")


def fig5_data_driven() -> None:
    common = pd.read_csv(DATA / "fig5_common_mode_summary.csv")
    tail = pd.read_csv(DATA / "fig5_tail_evaluation_summary.csv")
    fig, axes = plt.subplots(2, 2, figsize=(7.16, 4.45))
    line_ci(axes[0, 0], common, "common_mode_ratio", "mean_common_receiver_margin_s", ["Marginal-Guard", "Gaussian-Differential", "RDVS-MAC"], 1000.0)
    axes[0, 0].set_xlabel("Common-mode ratio"); axes[0, 0].set_ylabel("Protection margin (ms)"); panel(axes[0, 0], "a")
    specs = [
        ("cycle_length_s", "Cycle time (s)", 1.0),
        ("receiver_overlap_rate", "Collision rate (%)", 100.0),
        ("packet_delivery_ratio", "PDR (%)", 100.0),
    ]
    for ax, spec, letter in zip([axes[0, 1], axes[1, 0], axes[1, 1]], specs, "bcd"):
        line_ci(ax, tail, "tail_severity", spec[0], ["Gaussian-Differential", "RDVS-MAC"], spec[2])
        ax.set_xlabel("Tail severity"); ax.set_ylabel(spec[1]); panel(ax, letter)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=True, bbox_to_anchor=(0.5, 1.01))
    fig.subplots_adjust(top=0.88, hspace=0.42, wspace=0.34)
    finish(fig, "fig5_data_driven_residual_validation")


def fig6_ablation() -> None:
    data = pd.read_csv(DATA / "fig6_joint_ablation_summary.csv")
    order = pd.read_csv(DATA / "fig6_cross_order_runs.csv")
    variants = [
        "V0 deterministic + fixed",
        "V1 empirical slot + fixed",
        "V2 deterministic + optimized",
        "V3 empirical + optimized",
    ]
    labels = ["V0 Baseline", "V1 Slot-only", "V2 Order-only", "V3 Full"]
    colors = ["#777E89", "#65A64A", "#3984B7", "#E64A19"]
    regimes = ["E2", "E3", "E4", "E6"]
    fig, axes = plt.subplots(2, 2, figsize=(7.16, 4.45))
    specs = [
        ("cycle_length_s", "Cycle time (s)", 1.0),
        ("scheduling_induced_packet_loss_rate", "Scheduling loss (%)", 100.0),
        ("packet_delivery_ratio", "PDR (%)", 100.0),
    ]
    x = np.arange(len(regimes)); width = 0.19
    for ax, spec, letter in zip(axes.flat[:3], specs, "abc"):
        for i, (variant, label, color) in enumerate(zip(variants, labels, colors)):
            part = data[data["variant"] == variant].set_index("regime").loc[regimes]
            mean = spec[2] * part[f"mean_{spec[0]}"].to_numpy()
            low = spec[2] * part[f"ci95_low_{spec[0]}"].to_numpy(); high = spec[2] * part[f"ci95_high_{spec[0]}"].to_numpy()
            ax.bar(x + (i-1.5)*width, mean, width, color=color, edgecolor="#333333", lw=0.35, label=label, yerr=np.vstack((mean-low, high-mean)), capsize=1.5)
        ax.set_xticks(x, regimes); ax.set_xlabel("Residual mechanism"); ax.set_ylabel(spec[1]); ax.grid(axis="y", ls=":", color="#B0B0B0"); panel(ax, letter)
    empirical_pivot = order.pivot_table(index=["regime", "seed"], columns="order_type", values="empirical_reevaluated_cycle_s").reset_index()
    deterministic_pivot = order.pivot_table(index=["regime", "seed"], columns="order_type", values="deterministic_reevaluated_cycle_s").reset_index()
    geom=[]; resid=[]
    for regime in regimes:
        det=deterministic_pivot[deterministic_pivot.regime==regime]
        emp=empirical_pivot[empirical_pivot.regime==regime]
        geom.append(100*np.mean((det["fixed nominal"]-det["deterministic optimal"])/det["fixed nominal"]))
        resid.append(100*np.mean((emp["deterministic optimal"]-emp["empirical optimal"])/emp["deterministic optimal"]))
    axes[1, 1].bar(x-0.18, geom, 0.36, color="#3984B7", label="Geometry-driven")
    axes[1, 1].bar(x+0.18, resid, 0.36, color="#E64A19", label="Residual-driven")
    axes[1, 1].set_xticks(x, regimes); axes[1, 1].set_xlabel("Residual mechanism"); axes[1, 1].set_ylabel("Order gain (%)"); axes[1, 1].grid(axis="y", ls=":", color="#B0B0B0"); axes[1, 1].legend(loc="best"); panel(axes[1, 1], "d")
    handles, legend_labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, legend_labels, loc="upper center", ncol=4, frameon=True, bbox_to_anchor=(0.5, 1.01))
    fig.subplots_adjust(top=0.88, hspace=0.42, wspace=0.34)
    finish(fig, "fig6_joint_slot_order_ablation")


def fig7_scale() -> None:
    data = pd.read_csv(DATA / "fig7_scale_summary.csv")
    fig, axes = plt.subplots(2, 2, figsize=(7.16, 4.45))
    specs = [
        ("cycle_length_s", "Cycle time (s)", 1.0),
        ("receiver_overlap_rate", "Collision rate (%)", 100.0),
        ("scheduler_runtime_ms", "Scheduler runtime (ms)", 1.0),
        ("control_overhead_ratio", "Control overhead ratio (%)", 100.0),
    ]
    for ax, spec, letter in zip(axes.flat, specs, "abcd"):
        line_ci(ax, data, "node_count", spec[0], METHODS, spec[2])
        ax.axvline(11, color="#777777", ls="--", lw=0.8)
        ax.text(0.03, 0.93, "exact $N\\leq10$", transform=ax.transAxes, va="top")
        ax.text(0.63, 0.93, "heuristic", transform=ax.transAxes, va="top")
        ax.set_xlabel("Number of formation members"); ax.set_ylabel(spec[1]); panel(ax, letter)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=True, bbox_to_anchor=(0.5, 1.01))
    fig.subplots_adjust(top=0.88, hspace=0.42, wspace=0.34)
    finish(fig, "fig7_scale_runtime_control")


def fig8_dynamic() -> None:
    raw = pd.read_csv(DATA / "fig8_dynamic_frames.csv")
    mean = raw.groupby(["method", "frame_index"], as_index=False).mean(numeric_only=True)
    fig, axes = plt.subplots(2, 2, figsize=(7.16, 4.45))
    specs = [
        ("packet_delivery_ratio", "PDR (%)", 100.0),
        ("mean_state_information_age_s", "Mean state-information age (s)", 1.0),
        ("residual_observation_ratio", "Residual availability (%)", 100.0),
        ("fallback_rate", "Fallback activation (%)", 100.0),
    ]
    phase_colors = ["#F4F4F4", "#E7F0F7", "#F8E5E1", "#E7F3E8"]
    phase_names = ["E1 stable", "E4 multipath", "E6 NLOS", "E1 recovery"]
    for ax, spec, letter in zip(axes.flat, specs, "abcd"):
        for i, color in enumerate(phase_colors):
            ax.axvspan(i*60, (i+1)*60, color=color, zorder=0)
        for method in METHODS:
            p=mean[mean.method==method].sort_values("frame_index")
            y=spec[2]*p[spec[0]].rolling(5,center=True,min_periods=1).mean()
            ax.plot(p.frame_index, y, color=COLORS[method], label=method)
        for boundary in [60,120,180]: ax.axvline(boundary, color="#666666", ls="--", lw=0.75)
        ax.set_xlim(0,239); ax.set_xlabel("Broadcast cycle"); ax.set_ylabel(spec[1]); ax.grid(True, ls=":", color="#B0B0B0"); panel(ax, letter)
    for i,name in enumerate(phase_names): axes[0,0].text((i+0.5)*60, axes[0,0].get_ylim()[1], name, ha="center", va="top", fontsize=7.0)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=True, bbox_to_anchor=(0.5, 1.01))
    fig.subplots_adjust(top=0.88, hspace=0.42, wspace=0.34)
    finish(fig, "fig8_dynamic_observable_adaptation")


def write_manifest() -> None:
    rows=[]
    for path in sorted(FIGURES.glob("fig[1-8]_*.pdf")):
        rows.append({"file":path.name,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"bytes":path.stat().st_size})
    pd.DataFrame(rows).to_csv(RUN / "reports" / "figure_hash_manifest.csv", index=False)


def main() -> None:
    style()
    fig1_scenario(); fig2_pipeline(); fig3_calibration(); fig4_full()
    fig5_data_driven(); fig6_ablation(); fig7_scale(); fig8_dynamic()
    write_manifest()
    print("[figures] final eight figures complete")


if __name__ == "__main__":
    main()
