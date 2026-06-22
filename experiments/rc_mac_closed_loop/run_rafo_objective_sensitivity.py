#!/usr/bin/env python3
"""Objective weight sensitivity for no-leakage Full-RAFO."""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import residual_aware_frame_organizer as rafo
import run_rafo_frame_no_leakage_validation as frame_nl
import run_rafo_frame_validation as frame_base
import utils_metrics as u


RUN_DIR = Path(__file__).resolve().parents[2] / "codex_runs" / "2026-06-18_rafo_no_leakage_directed_validation"


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "font.size": 8,
            "axes.labelsize": 8,
            "legend.fontsize": 6.8,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "axes.linewidth": 0.7,
            "lines.linewidth": 1.05,
            "lines.markersize": 3.8,
            "figure.dpi": 300,
            "savefig.dpi": 300,
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
        }
    )


def run_combo(gamma: float, eta: float, lambda_route: float, seed_base: int, seed_count: int, cycles: int, window: int) -> dict[str, object]:
    weights = rafo.ObjectiveWeights(gamma=gamma, eta=eta, lambda_route=lambda_route)
    rows = []
    for seed_index in range(seed_count):
        seed = seed_base + seed_index
        opps = frame_base.all_opportunities()
        opp_map = {o.opp_id: o for o in opps}
        ids = [o.opp_id for o in opps]
        histories = frame_base.residual_histories(ids, cycles, seed)
        for cycle in range(window, cycles):
            matrix = rafo.ResidualRiskMatrix.from_histories({i: histories[i][cycle - window : cycle] for i in ids}, q_min_s=0.0015)
            residuals = {i: histories[i][cycle] for i in ids}
            _, ev, route_tag, _, _ = frame_nl.select_and_evaluate("Full-RAFO", opp_map, matrix, residuals, weights)
            rows.append({"route": route_tag, "collision": ev.timing_collision_rate, "frame": ev.frame_length_s, "delay": ev.mean_packet_delay_s, "guard": ev.guard_overhead_s, "objective": ev.objective_total})
    routes = sorted({r["route"] for r in rows})
    route_counts = {route: sum(1 for r in rows if r["route"] == route) for route in routes}
    selected_mode = max(route_counts, key=route_counts.get)
    return {
        "gamma_residual_risk": gamma,
        "eta_guard_overhead": eta,
        "lambda_route": lambda_route,
        "stable_B_route_ratio": sum(c for route, c in route_counts.items() if "B" in route) / max(len(rows), 1),
        "mean_collision_rate": rafo.mean(r["collision"] for r in rows),
        "mean_frame_length_s": rafo.mean(r["frame"] for r in rows),
        "mean_packet_delay_s": rafo.mean(r["delay"] for r in rows),
        "mean_guard_overhead_s": rafo.mean(r["guard"] for r in rows),
        "objective_total": rafo.mean(r["objective"] for r in rows),
        "selected_route_tags_mode": selected_mode,
        "route_tag_counts": str(route_counts),
        "seed_count": seed_count,
    }


def plot(rows: list[dict[str, object]], out: Path) -> None:
    style()
    fig_dir = out / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    default_eta = 0.7
    default_lambda = 0.35
    filtered = [r for r in rows if abs(float(r["eta_guard_overhead"]) - default_eta) < 1e-9 and abs(float(r["lambda_route"]) - default_lambda) < 1e-9]
    filtered = sorted(filtered, key=lambda r: float(r["gamma_residual_risk"]))
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    xs = [float(r["gamma_residual_risk"]) for r in filtered]
    ax.plot(xs, [float(r["stable_B_route_ratio"]) for r in filtered], marker="o", color="#0072BD", markerfacecolor="white", label="stable-B route")
    ax.set_xlabel("gamma residual risk")
    ax.set_ylabel("stable-B route ratio")
    ax.set_ylim(-0.02, 1.05)
    ax2 = ax.twinx()
    ax2.plot(xs, [float(r["mean_collision_rate"]) for r in filtered], marker="s", color="#D95319", markerfacecolor="white", label="collision")
    ax2.set_ylabel("mean collision rate")
    lines, names = ax.get_legend_handles_labels()
    lines2, names2 = ax2.get_legend_handles_labels()
    ax.legend(lines + lines2, names + names2, frameon=True, edgecolor="0.2", fancybox=False)
    fig.tight_layout(pad=0.55)
    fig.savefig(fig_dir / "fig_rafo_objective_sensitivity.pdf", bbox_inches="tight")
    fig.savefig(fig_dir / "fig_rafo_objective_sensitivity.svg", bbox_inches="tight")
    plt.close(fig)


def run(args: argparse.Namespace) -> None:
    rows = []
    for gamma in [4, 8, 12, 16, 20]:
        for eta in [0.3, 0.7, 1.1]:
            for lambda_route in [0.1, 0.35, 0.7, 1.2]:
                rows.append(run_combo(gamma, eta, lambda_route, args.seed_base, args.seed_count, args.cycles, args.window))
    tables = args.output_dir / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    u.write_csv(tables / "objective_sensitivity_summary.csv", rows)
    plot(rows, args.output_dir)
    print(f"wrote {tables / 'objective_sensitivity_summary.csv'}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=RUN_DIR)
    parser.add_argument("--seed-count", type=int, default=5)
    parser.add_argument("--seed-base", type=int, default=20260618)
    parser.add_argument("--cycles", type=int, default=80)
    parser.add_argument("--window", type=int, default=24)
    args = parser.parse_args()
    run(args)


if __name__ == "__main__":
    main()
