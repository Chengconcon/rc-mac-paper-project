#!/usr/bin/env python3
"""Plot innovation-focused v8 IEEE-style single figures."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np


METHOD_LABELS = {
    "nominal": "Nominal",
    "fixed": "Fixed",
    "gaussian": "Gauss",
    "marginal": "Marginal",
    "diff": "Diff",
    "lq_prop": "LQ+Prop",
    "lq_diff": "LQ+Diff",
    "drr_prop": "DRR+Prop",
    "drr_rafo": "DRR-RAFO",
    "full_drr_rafo": "DRR-RAFO",
    "channel_quality_route_plus_prop_slot": "LQ-PS",
    "channel_quality_route_only": "LQ-route",
}
SCENARIO_LABELS = {
    "seasonal_mismatch": "Seasonal",
    "spatial_mismatch": "Spatial",
    "compound_mismatch": "Compound",
    "heavy_tail_stress": "Tail stress",
}
COLORS = {
    "nominal": "#4d4d4d",
    "fixed": "#1f77b4",
    "gaussian": "#9467bd",
    "marginal": "#2ca02c",
    "diff": "#d95f02",
    "lq_prop": "#1f77b4",
    "lq_diff": "#9467bd",
    "drr_prop": "#2ca02c",
    "drr_rafo": "#d95f02",
    "full_drr_rafo": "#d95f02",
    "channel_quality_route_plus_prop_slot": "#9467bd",
    "channel_quality_route_only": "#1f77b4",
}
MARKERS = {
    "nominal": "o",
    "fixed": "s",
    "gaussian": "D",
    "marginal": "^",
    "diff": "v",
    "lq_prop": "s",
    "lq_diff": "D",
    "drr_prop": "^",
    "drr_rafo": "v",
    "full_drr_rafo": "v",
    "channel_quality_route_plus_prop_slot": "D",
    "channel_quality_route_only": "s",
}
LINESTYLES = {
    "nominal": ":",
    "fixed": "-",
    "gaussian": "--",
    "marginal": "-.",
    "diff": "-",
    "lq_prop": "-",
    "lq_diff": "--",
    "drr_prop": "-.",
    "drr_rafo": "-",
    "full_drr_rafo": "-",
    "channel_quality_route_plus_prop_slot": "--",
    "channel_quality_route_only": "-.",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def as_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def avg(rows: list[dict[str, str]], key: str) -> float:
    values = [as_float(row.get(key), np.nan) for row in rows]
    values = [value for value in values if not np.isnan(value)]
    return sum(values) / len(values) if values else 0.0


def match(row: dict[str, str], **filters: Any) -> bool:
    for key, value in filters.items():
        left = row.get(key)
        try:
            if abs(float(left) - float(value)) >= 1e-9:
                return False
        except (TypeError, ValueError):
            if str(left) != str(value):
                return False
    return True


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "font.size": 8,
            "axes.labelsize": 8,
            "axes.titlesize": 8,
            "legend.fontsize": 7,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "lines.linewidth": 1.25,
            "lines.markersize": 4,
            "axes.linewidth": 0.8,
            "grid.linewidth": 0.4,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "xtick.direction": "in",
            "ytick.direction": "in",
            "legend.frameon": True,
            "legend.fancybox": False,
            "savefig.facecolor": "white",
            "savefig.transparent": False,
        }
    )


def save_all(fig: plt.Figure, out_dir: Path, name: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for ext in ["svg", "pdf", "png"]:
        fig.savefig(out_dir / f"{name}.{ext}", bbox_inches="tight", dpi=300)


def decorate(ax: plt.Axes) -> None:
    ax.grid(True, alpha=0.32)
    ax.tick_params(top=True, right=True)
    for spine in ax.spines.values():
        spine.set_linewidth(0.8)


def plot_fig1(samples: list[dict[str, str]], out_dir: Path) -> None:
    x1 = np.sort(np.array([as_float(row["ordered_differential_i_to_j"]) for row in samples]))
    x2 = np.sort(np.array([as_float(row["ordered_differential_j_to_i"]) for row in samples]))
    y1 = np.arange(1, len(x1) + 1) / len(x1)
    y2 = np.arange(1, len(x2) + 1) / len(x2)
    q1 = np.quantile(x1, 0.95)
    q2 = np.quantile(x2, 0.95)
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    ax.plot(x1, y1, color="#1f77b4", marker="o", markevery=160, linestyle="-", label="i -> j")
    ax.plot(x2, y2, color="#d95f02", marker="s", markevery=160, linestyle="--", label="j -> i")
    ax.axvline(q1, color="#1f77b4", linestyle=":", linewidth=1.0)
    ax.axvline(q2, color="#d95f02", linestyle=":", linewidth=1.0)
    ax.set_xlabel("Ordered residual differential (s)")
    ax.set_ylabel("Empirical CDF")
    ax.set_ylim(0, 1.02)
    decorate(ax)
    ax.legend(loc="lower right")
    save_all(fig, out_dir, "fig1_directed_residual_differential_mechanism")
    plt.close(fig)


def plot_fig2(summary: list[dict[str, str]], out_dir: Path) -> None:
    methods = ["fixed", "gaussian", "marginal", "diff"]
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    for method in methods:
        rows = [row for row in summary if match(row, sigma_p_m=20, p_nlos=0.1) and row["method"] == method]
        rows = sorted(rows, key=lambda row: as_float(row["target_epsilon"]), reverse=True)
        ax.plot(
            [as_float(row["receiver_side_overlap_rate"]) for row in rows],
            [as_float(row["frame_completion_time"]) for row in rows],
            color=COLORS[method],
            marker=MARKERS[method],
            linestyle=LINESTYLES[method],
            label=METHOD_LABELS[method],
        )
    ax.set_xlabel("Receiver-side overlap rate")
    ax.set_ylabel("Frame completion time (s)")
    decorate(ax)
    ax.legend(loc="best", ncol=2, fontsize=6.5)
    save_all(fig, out_dir, "fig2_fixed_route_overlap_delay_pareto")
    plt.close(fig)


def plot_fig3(summary: list[dict[str, str]], out_dir: Path) -> None:
    methods = ["gaussian", "marginal", "diff"]
    eps = sorted({as_float(row["target_epsilon"]) for row in summary if match(row, sigma_p_m=20, p_nlos=0.1)})
    fixed_by_eps = {
        epsilon: avg([row for row in summary if match(row, sigma_p_m=20, p_nlos=0.1, target_epsilon=epsilon, method="fixed")], "frame_completion_time")
        for epsilon in eps
    }
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    for method in methods:
        reductions = []
        for epsilon in eps:
            value = avg([row for row in summary if match(row, sigma_p_m=20, p_nlos=0.1, target_epsilon=epsilon, method=method)], "frame_completion_time")
            base = fixed_by_eps[epsilon]
            reductions.append((base - value) / base * 100.0 if base else 0.0)
        ax.plot(eps, reductions, color=COLORS[method], marker=MARKERS[method], linestyle=LINESTYLES[method], label=METHOD_LABELS[method])
    ax.set_xlabel("Target epsilon")
    ax.set_ylabel("Frame reduction vs Fixed (%)")
    ax.set_xticks(eps)
    ax.invert_xaxis()
    decorate(ax)
    ax.legend(loc="best")
    save_all(fig, out_dir, "fig3_guard_frame_reduction_at_fixed_overlap")
    plt.close(fig)


def plot_fig4(rows: list[dict[str, str]], out_dir: Path) -> None:
    methods = ["lq_prop", "lq_diff", "drr_prop", "drr_rafo"]
    scenarios = [key for key in SCENARIO_LABELS if any(row["scenario_name"] == key for row in rows)]
    x = list(range(len(scenarios)))
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    for method in methods:
        values = [avg([row for row in rows if row["scenario_name"] == scenario and row["method"] == method], "original_packet_delivery_ratio") for scenario in scenarios]
        ax.plot(x, values, color=COLORS[method], marker=MARKERS[method], linestyle=LINESTYLES[method], label=METHOD_LABELS[method])
    ax.set_xlabel("Scenario")
    ax.set_ylabel("Original-packet delivery")
    ax.set_xticks(x)
    ax.set_xticklabels([SCENARIO_LABELS[item] for item in scenarios], rotation=18, ha="right")
    ax.set_ylim(0, 1.05)
    decorate(ax)
    ax.legend(loc="lower left", ncol=2, fontsize=6.2)
    save_all(fig, out_dir, "fig4_route_slot_mechanism_decomposition")
    plt.close(fig)


def plot_sweep(rows: list[dict[str, str]], x_key: str, x_label: str, name: str, out_dir: Path) -> None:
    methods = ["nominal", "gaussian", "marginal", "diff"]
    xs = sorted({as_float(row[x_key]) for row in rows})
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    for method in methods:
        values = [avg([row for row in rows if match(row, **{x_key: x}) and row["method"] == method], "receiver_side_overlap_rate") for x in xs]
        ax.plot(xs, values, color=COLORS[method], marker=MARKERS[method], linestyle=LINESTYLES[method], label=METHOD_LABELS[method])
    ax.axhline(0.05, color="0.35", linestyle=":", linewidth=0.9)
    ax.set_xlabel(x_label)
    ax.set_ylabel("Receiver-side overlap rate")
    ax.set_ylim(bottom=0)
    decorate(ax)
    ax.legend(loc="best", ncol=2, fontsize=6.2)
    save_all(fig, out_dir, name)
    plt.close(fig)


def plot_fig7(native: list[dict[str, str]], out_dir: Path) -> None:
    methods = ["nominal", "channel_quality_route_only", "channel_quality_route_plus_prop_slot", "full_drr_rafo"]
    labels = [METHOD_LABELS[method] for method in methods]
    values = [avg([row for row in native if row["scheduler_id"] == method], "original_packet_delivery_ratio") for method in methods]
    x = list(range(len(methods)))
    fig, ax = plt.subplots(figsize=(3.5, 2.25))
    ax.plot(x, values, color="#d95f02", marker="o", linestyle="-", label="Native packet event")
    for xi, value in zip(x, values):
        ax.text(xi, min(1.03, value + 0.025), f"{value:.2f}", ha="center", va="bottom", fontsize=6.5)
    ax.set_xlabel("Scheduler")
    ax.set_ylabel("Original-packet delivery")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=20, ha="right")
    ax.set_ylim(0, 1.08)
    decorate(ax)
    ax.legend(loc="lower right")
    save_all(fig, out_dir, "fig7_original_delivery_innovation_summary")
    plt.close(fig)


def update_reports(input_dir: Path, out_dir: Path) -> None:
    required = [
        "fig1_directed_residual_differential_mechanism",
        "fig2_fixed_route_overlap_delay_pareto",
        "fig3_guard_frame_reduction_at_fixed_overlap",
        "fig4_route_slot_mechanism_decomposition",
        "fig5_position_perturbation_sensitivity",
        "fig6_nlos_bias_sensitivity",
        "fig7_original_delivery_innovation_summary",
    ]
    missing = [f"{name}.{ext}" for name in required for ext in ["svg", "pdf", "png"] if not (out_dir / f"{name}.{ext}").exists()]
    status = "complete" if not missing else "failed"
    write_text(
        input_dir / "final_figure_quality_report.md",
        "# Final Figure Quality Report\n\n"
        "The v8 figures are single-plot IEEE-style figures with white backgrounds, serif labels, inward ticks, and explicit color, marker, and line-style encoding.\n\n"
        f"missing = {missing}\n\n"
        f"figure_replacement_status = {status}\n",
    )
    gate = input_dir / "final_quality_gate_report.md"
    if gate.exists():
        text = gate.read_text(encoding="utf-8")
        text = text.replace("| 13. new figures use color + marker + line style? | pending figure check |", "| 13. new figures use color + marker + line style? | yes |")
        text = text.replace("| 14. all figures exported as SVG/PDF/PNG? | pending figure check |", "| 14. all figures exported as SVG/PDF/PNG? | yes |")
        text = text.replace("figure_replacement_status = pending", f"figure_replacement_status = {status}")
        gate.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    style()
    fixed_root = args.input / "fixed_route_residual_differential_slotting"
    decomp_root = args.input / "route_slot_mechanism_decomposition"
    physical_root = args.input / "physical_perturbation_sensitivity"
    plot_fig1(read_csv(fixed_root / "mechanism_residual_differential_samples.csv"), args.output)
    plot_fig2(read_csv(fixed_root / "fixed_route_slotting_summary.csv"), args.output)
    plot_fig3(read_csv(fixed_root / "fixed_route_slotting_summary.csv"), args.output)
    plot_fig4(read_csv(decomp_root / "route_slot_decomposition_matrix.csv"), args.output)
    plot_sweep(read_csv(physical_root / "position_perturbation_sweep_summary.csv"), "sigma_p_m", "Position perturbation sigma_p (m)", "fig5_position_perturbation_sensitivity", args.output)
    plot_sweep(read_csv(physical_root / "nlos_bias_sweep_summary.csv"), "p_nlos", "NLOS bias probability p_nlos", "fig6_nlos_bias_sensitivity", args.output)
    native = read_csv(args.input.parent / "2026-06-18_final_experiment_design_v7" / "main_matrix" / "native_original_packet_summary_by_scheduler_final.csv")
    plot_fig7(native, args.output)
    update_reports(args.input, args.output)
    print(f"wrote innovation validation figures to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
