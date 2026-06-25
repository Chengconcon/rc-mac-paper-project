#!/usr/bin/env python3
"""Plot v9 full-manuscript IEEE-style figures."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np


V8 = Path("codex_runs") / "2026-06-18_innovation_validation_v8"
COLORS = {
    "Fixed": "#1f77b4",
    "Gauss": "#9467bd",
    "Marginal": "#2ca02c",
    "Diff": "#d95f02",
    "DRR-RAFO": "#d95f02",
    "LQ+Prop": "#1f77b4",
    "LQ+Diff": "#9467bd",
    "DRR+Prop": "#2ca02c",
    "Nominal": "#4d4d4d",
}
MARKERS = {
    "Fixed": "s",
    "Gauss": "D",
    "Marginal": "^",
    "Diff": "v",
    "DRR-RAFO": "v",
    "LQ+Prop": "s",
    "LQ+Diff": "D",
    "DRR+Prop": "^",
    "Nominal": "o",
}
LINESTYLES = {
    "Fixed": "-",
    "Gauss": "--",
    "Marginal": "-.",
    "Diff": "-",
    "DRR-RAFO": "-",
    "LQ+Prop": "-",
    "LQ+Diff": "--",
    "DRR+Prop": "-.",
    "Nominal": ":",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def as_float(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def same(left: Any, right: Any) -> bool:
    try:
        return abs(float(left) - float(right)) < 1e-9
    except (TypeError, ValueError):
        return str(left) == str(right)


def avg(rows: list[dict[str, str]], key: str) -> float:
    return sum(as_float(row.get(key)) for row in rows) / len(rows) if rows else 0.0


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "font.size": 8,
            "axes.labelsize": 8,
            "axes.titlesize": 8,
            "legend.fontsize": 6.4,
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


def fig1_scenario(out_dir: Path) -> None:
    coords = {
        "u0": (0.10, 0.70),
        "u1": (0.28, 0.28),
        "u2": (0.45, 0.80),
        "u3": (0.62, 0.32),
        "u4": (0.78, 0.72),
        "u5": (0.90, 0.42),
    }
    receiver = "u2"
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    for node, (x, y) in coords.items():
        color = "#d95f02" if node == receiver else "#1f77b4"
        marker = "s" if node == receiver else "o"
        ax.scatter([x], [y], s=55, marker=marker, color=color, edgecolors="black", linewidths=0.6, zorder=3)
        ax.text(x, y + 0.045, node, ha="center", va="bottom", fontsize=7)
    for sender in ["u0", "u1", "u3", "u4"]:
        x0, y0 = coords[sender]
        x1, y1 = coords[receiver]
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops={"arrowstyle": "->", "lw": 0.8, "color": "#4d4d4d", "linestyle": "-"})
    ax.annotate("", xy=coords["u2"], xytext=coords["u5"], arrowprops={"arrowstyle": "->", "lw": 0.9, "color": "#2ca02c", "linestyle": "--"})
    ax.text(0.50, 0.08, "local receiver rotates: c_k = rho(k)", ha="center", fontsize=7)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(True)
    save_all(fig, out_dir, "fig1_peer_mobile_rotating_local_update_frame")
    plt.close(fig)


def fig2_distribution(samples: list[dict[str, str]], out_dir: Path) -> None:
    data = {
        "r_i": np.sort([as_float(row["r_i"]) for row in samples]),
        "r_j": np.sort([as_float(row["r_j"]) for row in samples]),
        "Z_i->j": np.sort([as_float(row["z_i_to_j"]) for row in samples]),
    }
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    labels = {"r_i": "Fixed", "r_j": "Gauss", "Z_i->j": "Diff"}
    for name, values in data.items():
        y = np.arange(1, len(values) + 1) / len(values)
        label = labels[name]
        ax.plot(values, y, color=COLORS[label], marker=MARKERS[label], markevery=180, linestyle=LINESTYLES[label], label=name)
    ax.set_xlabel("Residual or differential residual (s)")
    ax.set_ylabel("Empirical CDF")
    ax.set_ylim(0, 1.02)
    decorate(ax)
    ax.legend(loc="lower right")
    save_all(fig, out_dir, "fig2_residual_differential_distribution")
    plt.close(fig)


def fig3_asymmetry(matrix: list[dict[str, str]], out_dir: Path) -> None:
    labels = [row["from_to"] for row in matrix]
    values = np.array([[as_float(row[label]) for label in labels] for row in matrix])
    fig, ax = plt.subplots(figsize=(3.5, 2.55))
    vmax = max(abs(values.min()), abs(values.max()))
    im = ax.imshow(values, cmap="coolwarm", vmin=-vmax, vmax=vmax)
    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))
    ax.set_xticklabels(labels)
    ax.set_yticklabels(labels)
    ax.set_xlabel("to")
    ax.set_ylabel("from")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03, label="guard asymmetry (s)")
    save_all(fig, out_dir, "fig3_directional_guard_asymmetry_matrix")
    plt.close(fig)


def fig4_pareto(summary: list[dict[str, str]], out_dir: Path) -> None:
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    for method, label in [("fixed", "Fixed"), ("gaussian", "Gauss"), ("marginal", "Marginal"), ("diff", "Diff")]:
        rows = [row for row in summary if same(row["sigma_p_m"], 20) and same(row["p_nlos"], 0.1) and row["method"] == method]
        rows = sorted(rows, key=lambda row: as_float(row["target_epsilon"]), reverse=True)
        ax.plot([as_float(row["receiver_side_overlap_rate"]) for row in rows], [as_float(row["frame_completion_time"]) for row in rows], color=COLORS[label], marker=MARKERS[label], linestyle=LINESTYLES[label], label=label)
    ax.set_xlabel("Receiver-side overlap rate")
    ax.set_ylabel("Frame completion time (s)")
    ax.text(0.98, 0.06, "lower-left is better", transform=ax.transAxes, ha="right", fontsize=6.5)
    decorate(ax)
    ax.legend(ncol=2, loc="best")
    save_all(fig, out_dir, "fig4_fixed_route_overlap_delay_pareto")
    plt.close(fig)


def fig5_reduction(summary: list[dict[str, str]], out_dir: Path) -> None:
    eps = sorted({as_float(row["target_epsilon"]) for row in summary if same(row["sigma_p_m"], 20) and same(row["p_nlos"], 0.1)})
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    fixed = {epsilon: avg([row for row in summary if row["method"] == "fixed" and same(row["target_epsilon"], epsilon) and same(row["sigma_p_m"], 20) and same(row["p_nlos"], 0.1)], "frame_completion_time") for epsilon in eps}
    for method, label in [("gaussian", "Gauss"), ("marginal", "Marginal"), ("diff", "Diff")]:
        vals = []
        for epsilon in eps:
            value = avg([row for row in summary if row["method"] == method and same(row["target_epsilon"], epsilon) and same(row["sigma_p_m"], 20) and same(row["p_nlos"], 0.1)], "frame_completion_time")
            vals.append((fixed[epsilon] - value) / fixed[epsilon] * 100.0 if fixed[epsilon] else 0.0)
        ax.plot(eps, vals, color=COLORS[label], marker=MARKERS[label], linestyle=LINESTYLES[label], label=label)
    ax.invert_xaxis()
    ax.set_xticks(eps)
    ax.set_xlabel("Target epsilon")
    ax.set_ylabel("Frame reduction vs Fixed (%)")
    decorate(ax)
    ax.legend(loc="best")
    save_all(fig, out_dir, "fig5_slot_guard_reduction_at_target_overlap")
    plt.close(fig)


def fig6_decomposition(rows: list[dict[str, str]], out_dir: Path) -> None:
    scenarios = ["seasonal_mismatch", "spatial_mismatch", "compound_mismatch", "heavy_tail_stress"]
    scenario_labels = ["Seasonal", "Spatial", "Compound", "Tail stress"]
    methods = [("lq_prop", "LQ+Prop"), ("lq_diff", "LQ+Diff"), ("drr_prop", "DRR+Prop"), ("drr_rafo", "DRR-RAFO")]
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    for method, label in methods:
        vals = [avg([row for row in rows if row["scenario_name"] == scenario and row["method"] == method], "original_packet_delivery_ratio") for scenario in scenarios]
        ax.plot(range(len(scenarios)), vals, color=COLORS[label], marker=MARKERS[label], linestyle=LINESTYLES[label], label=label)
    ax.set_xticks(range(len(scenarios)))
    ax.set_xticklabels(scenario_labels, rotation=18, ha="right")
    ax.set_xlabel("Scenario")
    ax.set_ylabel("Original-packet delivery")
    ax.set_ylim(0, 1.05)
    decorate(ax)
    ax.legend(ncol=2, loc="lower left")
    save_all(fig, out_dir, "fig6_route_slot_mechanism_decomposition")
    plt.close(fig)


def fig7_physical(rows: list[dict[str, str]], out_dir: Path) -> None:
    xs = sorted({as_float(row["sigma_p_m"]) for row in rows})
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    for method, label in [("nominal", "Nominal"), ("gaussian", "Gauss"), ("marginal", "Marginal"), ("diff", "Diff")]:
        vals = [avg([row for row in rows if row["method"] == method and same(row["sigma_p_m"], x)], "receiver_side_overlap_rate") for x in xs]
        ax.plot(xs, vals, color=COLORS[label], marker=MARKERS[label], linestyle=LINESTYLES[label], label=label)
    ax.axhline(0.05, color="0.35", linestyle=":", linewidth=0.9)
    ax.set_xlabel("Position perturbation sigma_p (m)")
    ax.set_ylabel("Receiver-side overlap rate")
    ax.text(0.98, 0.07, "target epsilon", transform=ax.transAxes, ha="right", fontsize=6.5)
    decorate(ax)
    ax.legend(ncol=2, loc="best")
    save_all(fig, out_dir, "fig7_physical_perturbation_sensitivity")
    plt.close(fig)


def fig8_rotating(rows: list[dict[str, str]], out_dir: Path) -> None:
    fig, ax = plt.subplots(figsize=(3.5, 2.35))
    order = ["Fixed", "Gauss", "Marginal", "Diff", "DRR-RAFO"]
    for idx, label in enumerate(order):
        subset = [row for row in rows if row["method_label"] == label]
        ax.scatter(avg(subset, "receiver_side_overlap_rate"), avg(subset, "frame_completion_time"), color=COLORS[label], marker=MARKERS[label], s=42, label=label)
    ax.set_xlabel("Receiver-side overlap rate")
    ax.set_ylabel("Frame completion time (s)")
    ax.text(0.04, 0.06, "lower-left is better", transform=ax.transAxes, ha="left", fontsize=6.5)
    decorate(ax)
    ax.legend(loc="best", ncol=2)
    save_all(fig, out_dir, "fig8_rotating_local_receiver_check")
    plt.close(fig)


def update_reports(input_dir: Path, out_dir: Path) -> None:
    required = [
        "fig1_peer_mobile_rotating_local_update_frame",
        "fig2_residual_differential_distribution",
        "fig3_directional_guard_asymmetry_matrix",
        "fig4_fixed_route_overlap_delay_pareto",
        "fig5_slot_guard_reduction_at_target_overlap",
        "fig6_route_slot_mechanism_decomposition",
        "fig7_physical_perturbation_sensitivity",
        "fig8_rotating_local_receiver_check",
    ]
    missing = [f"{name}.{ext}" for name in required for ext in ["svg", "pdf", "png"] if not (out_dir / f"{name}.{ext}").exists()]
    status = "manuscript_ready" if not missing else "failed"
    write_text(
        input_dir / "figure_update_report.md",
        "# Figure Update Report\n\n"
        "The v9 figures are single-figure IEEE-style outputs using color, marker, and line-style encodings. Captions in the manuscript connect each figure to scenario closure, residual characterization, fixed-route slotting, decomposition, physical perturbation, or rotating receiver validation.\n\n"
        f"missing = {missing}\n\n"
        f"figure_status = {status}\n",
    )
    gate = input_dir / "final_quality_gate_report.md"
    if gate.exists():
        text = gate.read_text(encoding="utf-8")
        text = text.replace("figure_status = pending", f"figure_status = {status}")
        overall = "complete" if status == "manuscript_ready" and " = failed" not in text else "failed"
        text = text.replace("overall_status = pending", f"overall_status = {overall}")
        gate.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    style()
    fixed_summary = read_csv(V8 / "fixed_route_residual_differential_slotting" / "fixed_route_slotting_summary.csv")
    decomp_matrix = read_csv(V8 / "route_slot_mechanism_decomposition" / "route_slot_decomposition_matrix.csv")
    pos_summary = read_csv(V8 / "physical_perturbation_sensitivity" / "position_perturbation_sweep_summary.csv")
    samples = read_csv(args.input / "residual_characterization" / "residual_differential_distribution_samples.csv")
    asym = read_csv(args.input / "residual_characterization" / "directional_guard_asymmetry_matrix.csv")
    rotating = read_csv(args.input / "rotating_local_receiver_check" / "rotating_receiver_summary.csv")
    fig1_scenario(args.output)
    fig2_distribution(samples, args.output)
    fig3_asymmetry(asym, args.output)
    fig4_pareto(fixed_summary, args.output)
    fig5_reduction(fixed_summary, args.output)
    fig6_decomposition(decomp_matrix, args.output)
    fig7_physical(pos_summary, args.output)
    fig8_rotating(rotating, args.output)
    update_reports(args.input, args.output)
    print(f"wrote v9 figures to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
