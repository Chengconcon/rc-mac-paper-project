#!/usr/bin/env python3
"""No-leakage serial RAFO validation with directed residual ordering."""

from __future__ import annotations

import argparse
import itertools
import math
import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import residual_aware_frame_organizer as rafo
import run_rafo_serial_validation as serial_base
import utils_metrics as u


RUN_DIR = Path(__file__).resolve().parents[2] / "codex_runs" / "2026-06-18_rafo_no_leakage_directed_validation"
GUARD_SCHEMES = [
    ("Serial-Nominal", "nominal"),
    ("Serial-FixedGuard", "fixed"),
    ("Serial-GaussianGuard", "gaussian"),
    ("Serial-RCGuard-Tail", "tail"),
    ("Serial-RCGuard-Cov", "cov"),
    ("Serial-RCGuard-Full", "full"),
]
ORDER_SCHEMES = [
    "Serial-FixedOrder-RCGuard",
    "Serial-DirectedRiskOrder-RCGuard",
    "Serial-OracleOrder-UpperBound",
]
METRICS = [
    "timing_collision_rate",
    "frame_length_s",
    "mean_packet_delay_s",
    "p95_packet_delay_s",
    "guard_overhead_s",
    "mean_guard_s",
    "directed_residual_risk_cost",
    "objective_total",
]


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


def directed_order(ids: list[str], matrix: rafo.ResidualRiskMatrix) -> list[str]:
    return min(itertools.permutations(ids), key=lambda perm: matrix.directed_sequence_risk(perm))


def oracle_order(
    ids: list[str],
    opp_map: dict[str, rafo.TransmissionOpportunity],
    graph: rafo.ConflictGraph,
    matrix: rafo.ResidualRiskMatrix,
    residuals: dict[str, float],
) -> list[str]:
    best_order = ids
    best_key = (1e9, 1e9, 1e9)
    for perm in itertools.permutations(ids):
        frame = rafo.CandidateFrame.serial(list(perm), label="oracle_serial")
        planned = rafo.plan_frame(opp_map, frame, matrix, graph, "full", fixed_guard_s=0.012)
        ev = rafo.evaluate_frame_realized(opp_map, planned, matrix, graph, residuals)
        key = (ev.timing_collision_rate, ev.frame_length_s, ev.mean_packet_delay_s)
        if key < best_key:
            best_key = key
            best_order = list(perm)
    return list(best_order)


def row_from_eval(
    seed: int,
    scenario: str,
    cycle: int,
    scheme: str,
    selected_order: list[str],
    planned: rafo.PlannedFrame,
    ev: rafo.FrameEvaluation,
    planner_uses_realized_residual: bool,
) -> dict[str, object]:
    return {
        "experiment": "serial_no_leakage_validation",
        "seed": seed,
        "scenario": scenario,
        "cycle": cycle,
        "scheme": scheme,
        "selected_order": "|".join(selected_order),
        "complete_conflict_graph": 1,
        "spatial_reuse_enabled": 0,
        "planner_uses_realized_residual": str(planner_uses_realized_residual).lower(),
        "timing_collision_rate": ev.timing_collision_rate,
        "frame_length_s": ev.frame_length_s,
        "mean_packet_delay_s": ev.mean_packet_delay_s,
        "p95_packet_delay_s": ev.p95_packet_delay_s,
        "guard_overhead_s": ev.guard_overhead_s,
        "mean_guard_s": ev.mean_guard_s,
        "directed_residual_risk_cost": ev.residual_risk_cost,
        "objective_total": ev.objective_total,
        "expected_objective_total": planned.objective_total,
    }


def run_one_seed(seed: int, cycles: int, window: int) -> list[dict[str, object]]:
    opps = serial_base.opportunities()
    opp_map = {o.opp_id: o for o in opps}
    ids = [o.opp_id for o in opps]
    graph = rafo.ConflictGraph.from_opportunities(opps, complete=True)
    rows: list[dict[str, object]] = []
    for si, scenario in enumerate(serial_base.RESIDUAL_SCENARIOS):
        histories = serial_base.residual_series(scenario, ids, cycles, seed + 1000 * si)
        for cycle in range(window, cycles):
            hist = {opp_id: values[cycle - window : cycle] for opp_id, values in histories.items()}
            matrix = rafo.ResidualRiskMatrix.from_histories(hist, q_min_s=0.0015)
            residuals = {opp_id: histories[opp_id][cycle] for opp_id in ids}
            fixed_frame = rafo.CandidateFrame.serial(ids, label="fixed_serial_order")
            for scheme, policy in GUARD_SCHEMES:
                planned = rafo.plan_frame(opp_map, fixed_frame, matrix, graph, policy, fixed_guard_s=0.012)
                ev = rafo.evaluate_frame_realized(opp_map, planned, matrix, graph, residuals)
                rows.append(row_from_eval(seed, scenario, cycle, scheme, ids, planned, ev, False))
            for scheme in ORDER_SCHEMES:
                if scheme == "Serial-FixedOrder-RCGuard":
                    order = ids
                    leakage = False
                elif scheme == "Serial-DirectedRiskOrder-RCGuard":
                    order = directed_order(ids, matrix)
                    leakage = False
                else:
                    order = oracle_order(ids, opp_map, graph, matrix, residuals)
                    leakage = True
                frame = rafo.CandidateFrame.serial(order, label=scheme)
                planned = rafo.plan_frame(opp_map, frame, matrix, graph, "full", fixed_guard_s=0.012)
                ev = rafo.evaluate_frame_realized(opp_map, planned, matrix, graph, residuals)
                rows.append(row_from_eval(seed, scenario, cycle, scheme, order, planned, ev, leakage))
    return rows


def summarize(rows: list[dict[str, object]], group_keys: list[str]) -> list[dict[str, object]]:
    summary = rafo.summarize_rows(rows, group_keys, METRICS)
    for item in summary:
        vals = [r for r in rows if all(r.get(k) == item.get(k) for k in group_keys)]
        orders = sorted({str(r["selected_order"]) for r in vals})
        item["selected_order_mode"] = max(orders, key=lambda order: sum(1 for r in vals if r["selected_order"] == order)) if orders else ""
        item["planner_uses_realized_residual"] = "true" if any(str(r["planner_uses_realized_residual"]) == "true" for r in vals) else "false"
    return summary


def mean_ci(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    seed_summary = summarize(rows, ["seed", "scheme"])
    groups: dict[str, list[dict[str, object]]] = {}
    for row in seed_summary:
        groups.setdefault(str(row["scheme"]), []).append(row)
    out = []
    for scheme, vals in sorted(groups.items()):
        item: dict[str, object] = {"scheme": scheme, "seed_count": len(vals)}
        for metric in METRICS:
            series = [float(v[f"{metric}_mean"]) for v in vals]
            m = rafo.mean(series)
            sd = rafo.stdev(series)
            item[f"{metric}_mean"] = m
            item[f"{metric}_std"] = sd
            item[f"{metric}_ci95"] = 1.96 * sd / math.sqrt(max(len(series), 1))
        item["failure_seed_count"] = sum(1 for v in vals if float(v["timing_collision_rate_mean"]) > 0.05 and scheme == "Serial-RCGuard-Full")
        out.append(item)
    return out


def plot(summary: list[dict[str, object]], order_summary: list[dict[str, object]], out: Path) -> None:
    style()
    fig_dir = out / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    guard_rows = [r for r in summary if r["scheme"] in {s for s, _ in GUARD_SCHEMES}]
    agg = []
    for scheme, _ in GUARD_SCHEMES:
        vals = [r for r in guard_rows if r["scheme"] == scheme]
        agg.append({"scheme": scheme.replace("Serial-", ""), "delay": rafo.mean(float(v["mean_packet_delay_s_mean"]) for v in vals), "collision": rafo.mean(float(v["timing_collision_rate_mean"]) for v in vals)})
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    for idx, row in enumerate(agg):
        ax.plot(row["delay"], row["collision"], marker=["o", "s", "^", "D", "v", "P"][idx], color=["#0072BD", "#D95319", "#7E2F8E", "#77AC30", "#4DBEEE", "#A2142F"][idx], markerfacecolor="white", linestyle="None", label=row["scheme"])
    ax.set_xlabel("mean packet delay (s)")
    ax.set_ylabel("timing collision rate")
    ax.legend(frameon=True, edgecolor="0.2", fancybox=False)
    fig.tight_layout(pad=0.55)
    fig.savefig(fig_dir / "fig_rafo_no_leakage_serial_tradeoff.pdf", bbox_inches="tight")
    fig.savefig(fig_dir / "fig_rafo_no_leakage_serial_tradeoff.svg", bbox_inches="tight")
    plt.close(fig)
    order_rows = [r for r in order_summary if r["scheme"] in ORDER_SCHEMES]
    x = list(range(len(order_rows)))
    labels = [str(r["scheme"]).replace("Serial-", "").replace("-RCGuard", "") for r in order_rows]
    collision = [float(r["timing_collision_rate_mean"]) for r in order_rows]
    frame_len = [float(r["frame_length_s_mean"]) for r in order_rows]
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    ax.bar(x, frame_len, color="#4F81BD", edgecolor="0.2", linewidth=0.5, label="frame length")
    ax.set_ylabel("frame length (s)")
    ax.set_xticks(x, labels, rotation=25, ha="right")
    ax2 = ax.twinx()
    ax2.plot(x, collision, marker="o", color="#D95319", markerfacecolor="white", label="collision")
    ax2.set_ylabel("timing collision rate")
    lines, names = ax.get_legend_handles_labels()
    lines2, names2 = ax2.get_legend_handles_labels()
    ax.legend(lines + lines2, names + names2, frameon=True, edgecolor="0.2", fancybox=False)
    fig.tight_layout(pad=0.55)
    fig.savefig(fig_dir / "fig_rafo_directed_serial_ordering.pdf", bbox_inches="tight")
    fig.savefig(fig_dir / "fig_rafo_directed_serial_ordering.svg", bbox_inches="tight")
    plt.close(fig)


def run(args: argparse.Namespace) -> None:
    out = args.output_dir
    rows: list[dict[str, object]] = []
    for seed_index in range(args.seed_count):
        rows.extend(run_one_seed(args.seed_base + seed_index, args.cycles, args.window))
    tables = out / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    u.write_csv(tables / "serial_no_leakage_cycle_metrics.csv", rows)
    summary = summarize(rows, ["scenario", "scheme"])
    order_summary = summarize([r for r in rows if r["scheme"] in ORDER_SCHEMES], ["scheme"])
    u.write_csv(tables / "serial_no_leakage_summary.csv", summary)
    u.write_csv(tables / "serial_directed_order_summary.csv", order_summary)
    u.write_csv(tables / "multiseed_serial_summary.csv", mean_ci(rows))
    plot(summary, order_summary, out)
    print(f"wrote {tables / 'serial_no_leakage_summary.csv'}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=RUN_DIR)
    parser.add_argument("--seed-count", type=int, default=20)
    parser.add_argument("--seed-base", type=int, default=20260618)
    parser.add_argument("--cycles", type=int, default=96)
    parser.add_argument("--window", type=int, default=24)
    args = parser.parse_args()
    run(args)


if __name__ == "__main__":
    main()
