#!/usr/bin/env python3
"""Pre-registered feasibility gate for residual-driven broadcast ordering."""

from __future__ import annotations

import csv
import json
import sys
from dataclasses import asdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

RUN_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RUN_ROOT / "scripts"))

from broadcast_scheduler import (  # noqa: E402
    cycle_length,
    fixed_nominal_order,
    solve_exact_held_karp,
    solve_heuristic,
)
from broadcast_transition_model import (  # noqa: E402
    BellhopArrivalDatabase,
    formation_geometry,
    generate_link_residuals,
    materialize_directed_links,
    transition_cost_matrix,
)


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"No rows for {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def bootstrap_ci(values: list[float], seed: int, resamples: int) -> tuple[float, float]:
    array = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    means = np.mean(
        rng.choice(array, size=(resamples, len(array)), replace=True), axis=1
    )
    return float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))


def summarize(
    rows: list[dict[str, object]], resamples: int
) -> list[dict[str, object]]:
    summary: list[dict[str, object]] = []
    groups = sorted({(str(row["regime"]), int(row["node_count"])) for row in rows})
    for regime, node_count in groups:
        subset = [
            row for row in rows
            if row["regime"] == regime and row["node_count"] == node_count
        ]
        order_values = [float(row["g_order_pct"]) for row in subset]
        heuristic_values = [float(row["g_heur_pct"]) for row in subset]
        lower_order, upper_order = bootstrap_ci(
            order_values, 7000 + node_count, resamples
        )
        lower_heur, upper_heur = bootstrap_ci(
            heuristic_values, 9000 + node_count, resamples
        )
        summary.append(
            {
                "regime": regime,
                "node_count": node_count,
                "sample_count": len(subset),
                "mean_g_order_pct": float(np.mean(order_values)),
                "g_order_ci95_low_pct": lower_order,
                "g_order_ci95_high_pct": upper_order,
                "mean_g_heur_pct": float(np.mean(heuristic_values)),
                "g_heur_ci95_low_pct": lower_heur,
                "g_heur_ci95_high_pct": upper_heur,
                "median_g_order_pct": float(np.median(order_values)),
                "positive_seed_fraction": float(np.mean(np.asarray(order_values) > 0.0)),
            }
        )
    return summary


def configure_plot() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "DejaVu Serif"],
            "font.size": 7.0,
            "axes.labelsize": 7.5,
            "legend.fontsize": 6.2,
            "xtick.labelsize": 6.8,
            "ytick.labelsize": 6.8,
            "axes.linewidth": 0.65,
            "lines.linewidth": 1.1,
            "lines.markersize": 4.0,
            "legend.frameon": True,
            "legend.fancybox": False,
        }
    )


def plot(summary: list[dict[str, object]]) -> None:
    configure_plot()
    colors = {"E2": "#0072BD", "E4": "#7E2F8E", "E6": "#D95319"}
    markers = {"E2": "o", "E4": "s", "E6": "^"}
    fig, axes = plt.subplots(1, 2, figsize=(7.05, 2.45))
    for regime in ("E2", "E4", "E6"):
        subset = sorted(
            [row for row in summary if row["regime"] == regime],
            key=lambda row: int(row["node_count"]),
        )
        x = [int(row["node_count"]) for row in subset]
        for axis, metric, low, high, label in (
            (axes[0], "mean_g_order_pct", "g_order_ci95_low_pct", "g_order_ci95_high_pct", regime),
            (axes[1], "mean_g_heur_pct", "g_heur_ci95_low_pct", "g_heur_ci95_high_pct", regime),
        ):
            y = np.asarray([float(row[metric]) for row in subset])
            lower = y - np.asarray([float(row[low]) for row in subset])
            upper = np.asarray([float(row[high]) for row in subset]) - y
            axis.errorbar(
                x, y, yerr=np.vstack((lower, upper)), color=colors[regime],
                marker=markers[regime], capsize=2.0, label=label,
            )
    axes[0].set_ylabel(r"Order value $G_{order}$ (%)")
    axes[1].set_ylabel(r"Heuristic error $G_{heur}$ (%)")
    for axis in axes:
        axis.set_xlabel("Node number")
        axis.set_xticks([5, 7, 9])
        axis.grid(True, linestyle=":", linewidth=0.45, alpha=0.65)
        axis.legend(loc="best", ncol=1)
    fig.tight_layout(pad=0.7, w_pad=1.4)
    target = RUN_ROOT / "figures" / "fig_pilot_order_value"
    target.parent.mkdir(parents=True, exist_ok=True)
    for suffix in ("pdf", "svg", "png"):
        fig.savefig(target.with_suffix(f".{suffix}"), dpi=400, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    config = json.loads(
        (RUN_ROOT / "configs" / "broadcast_experiment.json").read_text(encoding="utf-8")
    )
    database = BellhopArrivalDatabase(
        RUN_ROOT / "source_inputs" / "bellhop" / "woa23_april_18n150e_native_arrivals.json"
    )
    rows: list[dict[str, object]] = []
    link_rows: list[dict[str, object]] = []
    for node_count in config["pilot_node_counts"]:
        geometry = formation_geometry(node_count)
        links, nominal, windows, _ = materialize_directed_links(database, geometry)
        if len(links) != node_count * (node_count - 1):
            raise RuntimeError("Incomplete directed Bellhop link set")
        link_rows.extend(
            {"node_count": node_count, **asdict(link)} for link in links
        )
        fixed_order = fixed_nominal_order(nominal)
        for regime in config["pilot_regimes"]:
            for seed in config["pilot_seeds"]:
                history = generate_link_residuals(
                    regime, config["history_frames"], nominal, windows, seed
                )
                transition = transition_cost_matrix(
                    history,
                    nominal,
                    windows,
                    config["packet_duration_s"],
                    config["switch_time_s"],
                    config["epsilon_pilot"],
                )
                fixed_length = cycle_length(fixed_order, transition.costs_s)
                exact = solve_exact_held_karp(transition.costs_s)
                heuristic = solve_heuristic(transition.costs_s, nominal)
                g_order = 100.0 * (fixed_length - exact.cycle_length_s) / exact.cycle_length_s
                g_heur = 100.0 * (heuristic.cycle_length_s - exact.cycle_length_s) / exact.cycle_length_s
                rows.append(
                    {
                        "regime": regime,
                        "node_count": node_count,
                        "seed": seed,
                        "epsilon": config["epsilon_pilot"],
                        "fixed_cycle_s": fixed_length,
                        "exact_cycle_s": exact.cycle_length_s,
                        "heuristic_cycle_s": heuristic.cycle_length_s,
                        "g_order_pct": g_order,
                        "g_heur_pct": g_heur,
                        "exact_runtime_ms": exact.runtime_ms,
                        "heuristic_runtime_ms": heuristic.runtime_ms,
                        "heuristic_candidate_count": heuristic.candidate_count,
                        "fallback_count": transition.fallback_count,
                        "fixed_order": "-".join(map(str, fixed_order)),
                        "exact_order": "-".join(map(str, exact.order)),
                        "heuristic_order": "-".join(map(str, heuristic.order)),
                    }
                )
                print(
                    f"[pilot] N={node_count} {regime} seed={seed} "
                    f"G_order={g_order:.3f}% G_heur={g_heur:.3f}%",
                    flush=True,
                )
    summary = summarize(rows, int(config["bootstrap_resamples"]))
    write_csv(RUN_ROOT / "data" / "broadcast_order_feasibility_runs.csv", rows)
    write_csv(RUN_ROOT / "data" / "broadcast_order_feasibility_summary.csv", summary)
    write_csv(RUN_ROOT / "data" / "pilot_directed_bellhop_links.csv", link_rows)
    plot(summary)

    threshold = float(config["order_value_threshold_pct"])
    regime_means = {
        regime: float(np.mean([float(row["g_order_pct"]) for row in rows if row["regime"] == regime]))
        for regime in config["pilot_regimes"]
    }
    qualifying_regimes = [name for name, value in regime_means.items() if value >= threshold]
    node_ci = {}
    for node_count in config["pilot_node_counts"]:
        values = [float(row["g_order_pct"]) for row in rows if row["node_count"] == node_count]
        node_ci[node_count] = bootstrap_ci(
            values, 12000 + node_count, int(config["bootstrap_resamples"])
        )
    positive_nodes = [node for node, ci in node_ci.items() if ci[0] > 0.0]
    heuristic_smaller = all(
        float(row["mean_g_heur_pct"]) < float(row["mean_g_order_pct"])
        for row in summary
    )
    robust_seeds = all(float(row["positive_seed_fraction"]) >= 0.8 for row in summary)
    passed = (
        len(qualifying_regimes) >= 2
        and len(positive_nodes) >= 2
        and heuristic_smaller
        and robust_seeds
    )
    lines = [
        "# Broadcast Order Feasibility Gate",
        "",
        f"order_value_gate_pass = {'yes' if passed else 'no'}",
        "",
        "## Pre-registered design",
        "",
        f"- node counts: {config['pilot_node_counts']}",
        f"- residual regimes: {config['pilot_regimes']}",
        f"- independent seeds: {len(config['pilot_seeds'])}",
        f"- history length: {config['history_frames']} cycles",
        f"- epsilon: {config['epsilon_pilot']}",
        "- comparison: fixed nominal-delay order vs exact residual order vs heuristic residual order",
        "",
        "## Gate evidence",
        "",
        *[f"- mean G_order in {key}: {value:.3f}%" for key, value in regime_means.items()],
        *[f"- pooled paired-bootstrap G_order CI at N={node}: [{ci[0]:.3f}%, {ci[1]:.3f}%]" for node, ci in node_ci.items()],
        f"- regimes meeting mean G_order >= {threshold:.1f}%: {qualifying_regimes}",
        f"- node counts with paired-bootstrap lower bound > 0: {positive_nodes}",
        f"- heuristic error smaller than fixed-order gap in every regime/scale group: {'yes' if heuristic_smaller else 'no'}",
        f"- at least 80% of seeds positive in every group: {'yes' if robust_seeds else 'no'}",
        "",
        "## Decision",
        "",
        (
            "The gate passes. The residual-calibrated directed transition matrix creates reproducible cyclic-order value without traffic priorities, routes, relays, or artificial deadlines. Full broadcast reconstruction may proceed."
            if passed
            else "The gate fails. Full broadcast reconstruction must stop; the pilot code, data, and failure explanation are retained without parameter amplification."
        ),
        "",
    ]
    (RUN_ROOT / "reports" / "broadcast_order_feasibility_gate.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )
    (RUN_ROOT / "reports" / "human_intervention_gate_report.md").write_text(
        "# Human Intervention Gate Report\n\n"
        "No post-hoc environment scaling, seed deletion, or cost amplification was applied. "
        f"The pre-registered gate result is {'PASS' if passed else 'FAIL'}.\n",
        encoding="utf-8",
    )
    print(f"order_value_gate_pass = {'yes' if passed else 'no'}", flush=True)


if __name__ == "__main__":
    main()
