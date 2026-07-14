#!/usr/bin/env python3
"""Generate IEEE-style figures for the RC-BFM broadcast study."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, Rectangle

RUN_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RUN_ROOT / "scripts"))

from broadcast_transition_model import formation_geometry  # noqa: E402

METHODS = ["ALOHA-Broadcast", "Fixed-TDMA", "AB-style Det.", "Gaussian-Chance", "RDVS-MAC"]
COLORS = {
    "ALOHA-Broadcast": "#0072BD",
    "Fixed-TDMA": "#77AC30",
    "AB-style Det.": "#7E2F8E",
    "Gaussian-Chance": "#4DBEEE",
    "RDVS-MAC": "#D95319",
}
MARKERS = {
    "ALOHA-Broadcast": "D",
    "Fixed-TDMA": "s",
    "AB-style Det.": "^",
    "Gaussian-Chance": "v",
    "RDVS-MAC": "o",
}
LINES = {
    "ALOHA-Broadcast": "--",
    "Fixed-TDMA": "-.",
    "AB-style Det.": ":",
    "Gaussian-Chance": "--",
    "RDVS-MAC": "-",
}
VARIANTS = [
    "V0 deterministic + fixed",
    "V1 residual + fixed",
    "V2 deterministic + optimized",
    "V3 residual + optimized",
]
VARIANT_COLORS = ["#7F7F7F", "#4DBEEE", "#EDB120", "#D95319"]


def configure() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "DejaVu Serif"],
            "font.size": 7.2,
            "axes.labelsize": 7.5,
            "axes.titlesize": 7.5,
            "legend.fontsize": 6.0,
            "xtick.labelsize": 6.7,
            "ytick.labelsize": 6.7,
            "axes.linewidth": 0.65,
            "lines.linewidth": 1.05,
            "lines.markersize": 3.8,
            "legend.frameon": True,
            "legend.fancybox": False,
            "legend.edgecolor": "0.3",
        }
    )


def read_csv(name: str) -> list[dict[str, str]]:
    with (RUN_ROOT / "data" / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def save(fig: plt.Figure, stem: str) -> None:
    target = RUN_ROOT / "figures" / stem
    target.parent.mkdir(parents=True, exist_ok=True)
    for suffix in ("pdf", "svg", "png"):
        fig.savefig(target.with_suffix(f".{suffix}"), dpi=400, bbox_inches="tight")
    plt.close(fig)


def style_axis(axis: plt.Axes) -> None:
    axis.grid(True, linestyle=":", linewidth=0.42, alpha=0.62)
    axis.tick_params(direction="in", top=True, right=True, width=0.55)


def plot_method_line(
    axis: plt.Axes,
    rows: list[dict[str, str]],
    method: str,
    x_key: str,
    y_key: str,
    low_key: str,
    high_key: str,
    scale: float = 1.0,
) -> None:
    subset = [row for row in rows if row["method"] == method]
    x = np.asarray([float(row[x_key]) for row in subset])
    order = np.argsort(x)
    x = x[order]
    y = np.asarray([float(row[y_key]) for row in subset])[order] * scale
    low = np.asarray([float(row[low_key]) for row in subset])[order] * scale
    high = np.asarray([float(row[high_key]) for row in subset])[order] * scale
    axis.errorbar(
        x, y, yerr=np.vstack((y - low, high - y)), color=COLORS[method],
        marker=MARKERS[method], linestyle=LINES[method], capsize=1.8, label=method,
    )


def fig1_scenario() -> None:
    geometry = formation_geometry(6)
    fig, axes = plt.subplots(1, 2, figsize=(7.05, 2.35), gridspec_kw={"width_ratios": [1.0, 1.35]})
    axis = axes[0]
    for source in range(6):
        for receiver in range(6):
            if source < receiver:
                axis.plot(
                    [geometry[source, 0], geometry[receiver, 0]],
                    [geometry[source, 1], geometry[receiver, 1]],
                    color="0.84", linewidth=0.45, zorder=0,
                )
    axis.scatter(geometry[:, 0], geometry[:, 1], s=25, color="#D95319", edgecolor="black", linewidth=0.5, zorder=2)
    for node, (x, y, _) in enumerate(geometry):
        offset = -120 if x > 1000 else 55
        axis.text(x + offset, y + 35, f"U{node + 1}", fontsize=6.5)
    axis.set_xlabel("Formation x (m)")
    axis.set_ylabel("Formation y (m)")
    axis.set_aspect("equal", adjustable="box")
    axis.margins(x=0.10, y=0.10)
    style_axis(axis)

    axis = axes[1]
    axis.set_xlim(0, 6.2)
    axis.set_ylim(-0.2, 3.4)
    colors = ["#0072BD", "#D95319", "#7E2F8E"]
    for index, (label, start) in enumerate((("U1 broadcast", 0.2), ("U2 broadcast", 2.0), ("U3 broadcast", 3.8))):
        axis.add_patch(Rectangle((start, 2.65 - index * 0.8), 0.75, 0.28, color=colors[index], alpha=0.9))
        axis.text(start, 3.02 - index * 0.8, label, fontsize=6.4)
    for receiver, y in (("at U4", 1.82), ("at U5", 0.52)):
        axis.hlines(y, 0.1, 6.0, color="0.25", linewidth=0.55)
        axis.text(0.12, y + 0.08, receiver, fontsize=6.4)
        for index, start in enumerate((1.05, 2.72, 4.22)):
            width = 0.72 + 0.08 * ((index + int(y * 10)) % 2)
            axis.add_patch(Rectangle((start, y - 0.12), width, 0.24, facecolor=colors[index], alpha=0.72, edgecolor="black", linewidth=0.35))
    axis.text(3.0, 0.08, "Receiver-side windows differ across destinations", ha="center", fontsize=6.5)
    axis.set_xlabel("Time within one cyclic broadcast frame")
    axis.set_yticks([])
    axis.tick_params(direction="in", top=True)
    fig.tight_layout(pad=0.65, w_pad=1.3)
    save(fig, "fig1_broadcast_scenario")


def fig2_platform() -> None:
    fig, axis = plt.subplots(figsize=(7.05, 1.78))
    axis.set_xlim(0, 10)
    axis.set_ylim(0, 2.1)
    axis.axis("off")
    boxes = [
        (0.2, "WOA\nT/S/depth"),
        (2.25, "Bellhop\ndirected arrivals"),
        (4.35, "RC-BFM\ncausal scheduler"),
        (6.55, "Packet receiver\nSINR/capture/PER/HD"),
        (8.65, "Broadcast evidence\nN(N-1) outcomes"),
    ]
    for index, (x, label) in enumerate(boxes):
        color = ["#4DBEEE", "#0072BD", "#D95319", "#7E2F8E", "#77AC30"][index]
        axis.add_patch(Rectangle((x, 0.62), 1.25, 0.78, facecolor="white", edgecolor=color, linewidth=1.1))
        axis.text(x + 0.625, 1.01, label, ha="center", va="center", fontsize=6.7)
        if index < len(boxes) - 1:
            axis.add_patch(FancyArrowPatch((x + 1.28, 1.01), (boxes[index + 1][0] - 0.05, 1.01), arrowstyle="->", mutation_scale=8, linewidth=0.75))
    axis.text(5.0, 0.20, "Immutable environmental evidence | causal residual history | same-seed packet physics", ha="center", fontsize=6.8)
    fig.tight_layout(pad=0.25)
    save(fig, "fig2_broadcast_cascade_platform")


def fig3_calibration() -> None:
    rows = read_csv("fig3_calibration_summary.csv")
    selected = json.loads((RUN_ROOT / "data" / "selected_epsilon.json").read_text(encoding="utf-8"))["epsilon_star"]
    x = np.asarray([float(row["epsilon"]) for row in rows])
    metrics = [
        ("worst_case_transition_violation_ucb95", "Worst-case transition UCB95", 100.0),
        ("mean_receiver_overlap_rate", "Receiver-side overlap (%)", 100.0),
        ("mean_cycle_length_s", "Broadcast cycle length (s)", 1.0),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(7.05, 2.15))
    for axis, (metric, ylabel, scale) in zip(axes, metrics):
        y = np.asarray([float(row[metric]) for row in rows]) * scale
        axis.plot(x, y, color=COLORS["RDVS-MAC"], marker="o")
        index = int(np.argmin(np.abs(x - float(selected))))
        axis.scatter([x[index]], [y[index]], marker="*", s=48, color="#EDB120", edgecolor="black", linewidth=0.45, zorder=4, label=rf"$\epsilon^*={selected:g}$")
        axis.set_xlabel(r"Risk budget $\epsilon$")
        axis.set_ylabel(ylabel)
        style_axis(axis)
        axis.legend(loc="best")
    fig.tight_layout(pad=0.6, w_pad=1.2)
    save(fig, "fig3_epsilon_calibration")


def fig4_scale() -> None:
    rows = read_csv("fig4_scale_summary.csv")
    panels = [
        ("cycle_length_s", "Broadcast cycle length (s)", 1.0, False),
        ("receiver_overlap_rate", "Receiver-side overlap (%)", 100.0, False),
        ("broadcast_reception_ratio", "Broadcast reception ratio (%)", 100.0, False),
        ("reliable_broadcast_throughput_bps", "Reliable throughput (kb/s)", 0.001, False),
        ("scheduler_runtime_ms", "Scheduler runtime (ms)", 1.0, True),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(7.05, 4.05))
    flat = axes.ravel()
    for axis, (metric, ylabel, scale, log_y) in zip(flat, panels):
        for method in METHODS:
            plot_method_line(
                axis, rows, method, "node_count", f"mean_{metric}",
                f"ci95_low_{metric}", f"ci95_high_{metric}", scale,
            )
        axis.set_xlabel("Node number")
        axis.set_ylabel(ylabel)
        if log_y:
            axis.set_yscale("log")
        style_axis(axis)
    flat[5].axis("off")
    handles, labels = flat[0].get_legend_handles_labels()
    flat[5].legend(handles, labels, loc="center", ncol=1)
    fig.tight_layout(pad=0.65, w_pad=1.0, h_pad=1.0)
    save(fig, "fig4_node_scale")


def fig5_environment() -> None:
    rows = read_csv("fig5_environment_summary.csv")
    regimes = ["E1", "E2", "E3", "E4", "E5", "E6"]
    panels = [
        ("cycle_length_s", "Broadcast cycle length (s)", 1.0),
        ("receiver_overlap_rate", "Receiver-side overlap (%)", 100.0),
        ("broadcast_reception_ratio", "Broadcast reception ratio (%)", 100.0),
        ("reliable_broadcast_throughput_bps", "Reliable throughput (kb/s)", 0.001),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(7.05, 4.0))
    for axis, (metric, ylabel, scale) in zip(axes.ravel(), panels):
        for method in METHODS:
            subset = [next(row for row in rows if row["method"] == method and row["regime"] == regime) for regime in regimes]
            y = np.asarray([float(row[f"mean_{metric}"]) for row in subset]) * scale
            low = np.asarray([float(row[f"ci95_low_{metric}"]) for row in subset]) * scale
            high = np.asarray([float(row[f"ci95_high_{metric}"]) for row in subset]) * scale
            axis.errorbar(np.arange(6), y, yerr=np.vstack((y-low, high-y)), color=COLORS[method], marker=MARKERS[method], linestyle=LINES[method], capsize=1.8, label=method)
        axis.set_xticks(np.arange(6), regimes)
        axis.set_xlabel("Residual regime")
        axis.set_ylabel(ylabel)
        style_axis(axis)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.01))
    fig.tight_layout(rect=(0, 0, 1, 0.94), pad=0.65, w_pad=1.0, h_pad=1.0)
    save(fig, "fig5_environment_comparison")


def fig6_ablation() -> None:
    rows = read_csv("fig6_ablation_summary.csv")
    regimes = ["E2", "E4", "E6"]
    panels = [
        ("cycle_length_s", "Broadcast cycle length (s)", 1.0),
        ("receiver_overlap_rate", "Receiver-side overlap (%)", 100.0),
        ("broadcast_reception_ratio", "Broadcast reception ratio (%)", 100.0),
        ("reliable_broadcast_throughput_bps", "Reliable throughput (kb/s)", 0.001),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(7.05, 4.0))
    width = 0.19
    x = np.arange(len(regimes))
    for axis, (metric, ylabel, scale) in zip(axes.ravel(), panels):
        for index, variant in enumerate(VARIANTS):
            subset = [next(row for row in rows if row["variant"] == variant and row["regime"] == regime) for regime in regimes]
            y = np.asarray([float(row[f"mean_{metric}"]) for row in subset]) * scale
            low = np.asarray([float(row[f"ci95_low_{metric}"]) for row in subset]) * scale
            high = np.asarray([float(row[f"ci95_high_{metric}"]) for row in subset]) * scale
            axis.bar(x + (index - 1.5) * width, y, width=width, color=VARIANT_COLORS[index], edgecolor="black", linewidth=0.35, label=variant.split()[0])
            axis.errorbar(x + (index - 1.5) * width, y, yerr=np.vstack((y-low, high-y)), fmt="none", ecolor="black", elinewidth=0.55, capsize=1.5)
        axis.set_xticks(x, regimes)
        axis.set_xlabel("Residual regime")
        axis.set_ylabel(ylabel)
        style_axis(axis)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 1.01))
    fig.tight_layout(rect=(0, 0, 1, 0.94), pad=0.65, w_pad=1.0, h_pad=1.0)
    save(fig, "fig6_two_factor_ablation")


def fig7_order_runtime() -> None:
    rows = read_csv("broadcast_order_feasibility_summary.csv")
    raw = read_csv("broadcast_order_feasibility_runs.csv")
    regimes = ["E2", "E4", "E6"]
    colors = {"E2": "#0072BD", "E4": "#7E2F8E", "E6": "#D95319"}
    markers = {"E2": "o", "E4": "s", "E6": "^"}
    fig, axes = plt.subplots(1, 3, figsize=(7.05, 2.25))
    for regime in regimes:
        subset = sorted([row for row in rows if row["regime"] == regime], key=lambda row: int(row["node_count"]))
        x = np.asarray([int(row["node_count"]) for row in subset])
        for axis, metric, low, high in (
            (axes[0], "mean_g_order_pct", "g_order_ci95_low_pct", "g_order_ci95_high_pct"),
            (axes[1], "mean_g_heur_pct", "g_heur_ci95_low_pct", "g_heur_ci95_high_pct"),
        ):
            y = np.asarray([float(row[metric]) for row in subset])
            lo = np.asarray([float(row[low]) for row in subset])
            hi = np.asarray([float(row[high]) for row in subset])
            axis.errorbar(x, y, yerr=np.vstack((y-lo, hi-y)), color=colors[regime], marker=markers[regime], capsize=1.8, label=regime)
    for solver, metric, color, marker in (("Exact", "exact_runtime_ms", "#4D4D4D", "s"), ("Heuristic", "heuristic_runtime_ms", "#D95319", "o")):
        x_values = sorted({int(row["node_count"]) for row in raw})
        means = [np.mean([float(row[metric]) for row in raw if int(row["node_count"]) == node]) for node in x_values]
        axes[2].plot(x_values, means, color=color, marker=marker, label=solver)
    axes[0].set_ylabel(r"Order value $G_{order}$ (%)")
    axes[1].set_ylabel(r"Heuristic error $G_{heur}$ (%)")
    axes[2].set_ylabel("Runtime (ms)")
    axes[2].set_yscale("log")
    axes[1].set_ylim(-0.002, 0.012)
    axes[1].text(7.0, 0.006, "Exact match in all 90 pilot cases", ha="center", fontsize=6.1)
    for axis in axes:
        axis.set_xlabel("Node number")
        axis.set_xticks([5, 7, 9])
        style_axis(axis)
        axis.legend(loc="best")
    fig.tight_layout(pad=0.6, w_pad=1.15)
    save(fig, "fig7_order_value_optimality_runtime")


def fig8_dynamic() -> None:
    rows = read_csv("fig8_dynamic_frames.csv")
    bursts = read_csv("fig8_failure_bursts.csv")
    fig, axes = plt.subplots(1, 3, figsize=(7.05, 2.35))
    for method in METHODS:
        means_failure = []
        means_age = []
        for frame in range(120):
            subset = [row for row in rows if row["method"] == method and int(row["frame_index"]) == frame]
            means_failure.append(np.mean([float(row["rolling_input_failure_rate"]) for row in subset]))
            means_age.append(np.mean([float(row["mean_state_age_s"]) for row in subset]))
        raw_failure = np.asarray(means_failure)
        rolling = np.asarray(
            [np.mean(raw_failure[max(0, index - 4):index + 1]) for index in range(len(raw_failure))]
        )
        axes[0].plot(np.arange(120), rolling, color=COLORS[method], linestyle=LINES[method], label=method)
        axes[1].plot(np.arange(120), means_age, color=COLORS[method], linestyle=LINES[method], label=method)
        values = np.sort([float(row["duration_s"]) for row in bursts if row["method"] == method])
        if values.size:
            ccdf = 1.0 - np.arange(values.size) / values.size
            axes[2].step(values, ccdf, where="post", color=COLORS[method], linestyle=LINES[method], label=method)
    for axis in axes[:2]:
        for index in range(6):
            axis.axvspan(index * 20, (index + 1) * 20, color=("0.96" if index % 2 == 0 else "0.90"), zorder=-3)
            axis.text(index * 20 + 10, 0.98, f"E{index + 1}", transform=axis.get_xaxis_transform(), ha="center", va="top", fontsize=6.2)
        axis.set_xlim(0, 119)
        axis.set_xticks(np.arange(0, 121, 20))
        axis.set_xlabel("Broadcast cycle")
    axes[0].set_ylabel("Five-cycle rolling failure rate")
    axes[1].set_ylabel("Mean state age (s)")
    axes[2].set_xlabel("Consecutive failure duration (s)")
    axes[2].set_ylabel("CCDF")
    axes[2].set_yscale("log")
    for axis in axes:
        style_axis(axis)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout(rect=(0, 0, 1, 0.91), pad=0.6, w_pad=1.05)
    save(fig, "fig8_dynamic_adaptation")


def write_manifest() -> None:
    rows = []
    for path in sorted((RUN_ROOT / "figures").glob("fig[1-8]_*.?*")):
        if path.suffix.lower() not in {".pdf", ".svg", ".png"}:
            continue
        rows.append(
            {
                "file": str(path.relative_to(RUN_ROOT)).replace("\\", "/"),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "bytes": path.stat().st_size,
            }
        )
    with (RUN_ROOT / "reports" / "figure_hash_manifest.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["file", "sha256", "bytes"])
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    configure()
    fig1_scenario()
    fig2_platform()
    fig3_calibration()
    fig4_scale()
    fig5_environment()
    fig6_ablation()
    fig7_order_runtime()
    fig8_dynamic()
    write_manifest()


if __name__ == "__main__":
    main()
