#!/usr/bin/env python3
"""No-leakage controlled frame organization validation."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import residual_aware_frame_organizer as rafo
import run_rafo_frame_validation as frame_base
import utils_metrics as u


RUN_DIR = Path(__file__).resolve().parents[2] / "codex_runs" / "2026-06-18_rafo_no_leakage_directed_validation"
SCHEMES = [
    "ShortestPath-Serial-TDMA",
    "BestNominalDelay-RouteThenSchedule",
    "RouteThen-RCGuard",
    "GraphReuse-NoResidual",
    "GraphReuse-FixedGuard",
    "ResidualAware-Sequence",
    "ResidualAware-RouteSchedule",
    "Full-RAFO",
    "Oracle-RAFO-UpperBound",
]
SHORT = {
    "ShortestPath-Serial-TDMA": "SP-Serial",
    "BestNominalDelay-RouteThenSchedule": "Nominal",
    "RouteThen-RCGuard": "RT-RC",
    "GraphReuse-NoResidual": "Reuse-NoR",
    "GraphReuse-FixedGuard": "Reuse-Fixed",
    "ResidualAware-Sequence": "RA-Seq",
    "ResidualAware-RouteSchedule": "RA-Route",
    "Full-RAFO": "Full",
    "Oracle-RAFO-UpperBound": "Oracle",
}
METRICS = [
    "slot_count",
    "reuse_ratio",
    "average_opportunities_per_slot",
    "frame_length_s",
    "mean_packet_delay_s",
    "p95_packet_delay_s",
    "timing_collision_rate",
    "guard_overhead_s",
    "directed_residual_risk_cost",
    "route_nominal_cost",
    "objective_total",
]


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "font.size": 8,
            "axes.labelsize": 8,
            "legend.fontsize": 6.6,
            "xtick.labelsize": 6.4,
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


def nominal_order(ids: list[str]) -> list[str]:
    preferred = ["S_A", "D_A", "A_G", "S_B", "D_B", "B_G", "C_G"]
    return [opp for opp in preferred if opp in ids]


def residual_order(ids: list[str], matrix: rafo.ResidualRiskMatrix, precedes: list[tuple[str, str]]) -> list[str]:
    remaining = set(ids)
    out: list[str] = []
    while remaining:
        ready = []
        for opp_id in remaining:
            deps = [before for before, after in precedes if after == opp_id]
            if all(dep in out or dep not in ids for dep in deps):
                ready.append(opp_id)
        ready.sort(key=lambda x: (sum(matrix.directed_get(x, y).risk_cost_before_after for y in remaining if y != x), x))
        chosen = ready[0] if ready else sorted(remaining)[0]
        out.append(chosen)
        remaining.remove(chosen)
    return out


def frame_from_ids(
    ids: list[str],
    opp_map: dict[str, rafo.TransmissionOpportunity],
    matrix: rafo.ResidualRiskMatrix,
    mode: str,
    complete_graph: bool = False,
) -> tuple[rafo.CandidateFrame, rafo.ConflictGraph]:
    opps = [opp_map[i] for i in ids]
    graph = frame_base.graph_for(opps, complete=complete_graph)
    precedes = frame_base.precedence_for(ids)
    if mode == "serial_nominal":
        return rafo.CandidateFrame.serial(nominal_order(ids), label=mode), graph
    if mode == "serial_residual":
        return rafo.CandidateFrame.serial(residual_order(ids, matrix, precedes), label=mode), graph
    if mode == "reuse_nominal":
        return rafo.greedy_reuse_frame(nominal_order(ids), graph, label=mode, precedence=precedes), graph
    if mode == "reuse_residual":
        return rafo.greedy_reuse_frame(residual_order(ids, matrix, precedes), graph, label=mode, precedence=precedes), graph
    raise ValueError(mode)


def planned_candidate(
    ids: list[str],
    route_tag: str,
    mode: str,
    guard_policy: str,
    opp_map: dict[str, rafo.TransmissionOpportunity],
    matrix: rafo.ResidualRiskMatrix,
    weights: rafo.ObjectiveWeights,
    complete_graph: bool = False,
) -> tuple[rafo.PlannedFrame, rafo.ConflictGraph, str, str]:
    frame, graph = frame_from_ids(ids, opp_map, matrix, mode, complete_graph=complete_graph)
    subset = {i: opp_map[i] for i in ids}
    planned = rafo.plan_frame(subset, frame, matrix, graph, guard_policy, weights=weights, fixed_guard_s=0.012)
    return planned, graph, route_tag, mode


def candidate_set(
    scheme: str,
    opp_map: dict[str, rafo.TransmissionOpportunity],
    matrix: rafo.ResidualRiskMatrix,
    weights: rafo.ObjectiveWeights,
) -> list[tuple[rafo.PlannedFrame, rafo.ConflictGraph, str, str]]:
    routes = frame_base.route_candidates()
    route_a = routes["S:A,D:A"]
    if scheme == "ShortestPath-Serial-TDMA":
        return [planned_candidate(route_a, "S:A,D:A", "serial_nominal", "fixed", opp_map, matrix, weights, complete_graph=True)]
    if scheme == "BestNominalDelay-RouteThenSchedule":
        return [planned_candidate(route_a, "S:A,D:A", "reuse_nominal", "nominal", opp_map, matrix, weights)]
    if scheme == "RouteThen-RCGuard":
        return [planned_candidate(route_a, "S:A,D:A", "serial_nominal", "full", opp_map, matrix, weights)]
    if scheme == "GraphReuse-NoResidual":
        return [planned_candidate(route_a, "S:A,D:A", "reuse_nominal", "nominal", opp_map, matrix, weights)]
    if scheme == "GraphReuse-FixedGuard":
        return [planned_candidate(route_a, "S:A,D:A", "reuse_nominal", "fixed", opp_map, matrix, weights)]
    if scheme == "ResidualAware-Sequence":
        return [planned_candidate(route_a, "S:A,D:A", "reuse_residual", "full", opp_map, matrix, weights)]
    candidates = []
    for tag, ids in routes.items():
        modes = ["reuse_residual"] if scheme == "ResidualAware-RouteSchedule" else ["reuse_nominal", "reuse_residual", "serial_residual"]
        for mode in modes:
            candidates.append(planned_candidate(ids, tag, mode, "full", opp_map, matrix, weights))
    return candidates


def select_and_evaluate(
    scheme: str,
    opp_map: dict[str, rafo.TransmissionOpportunity],
    matrix: rafo.ResidualRiskMatrix,
    residuals: dict[str, float],
    weights: rafo.ObjectiveWeights | None = None,
) -> tuple[rafo.PlannedFrame, rafo.FrameEvaluation, str, str, bool]:
    weights = weights or rafo.ObjectiveWeights()
    oracle = scheme == "Oracle-RAFO-UpperBound"
    candidates = candidate_set("Full-RAFO" if oracle else scheme, opp_map, matrix, weights)
    if oracle:
        scored = []
        for planned, graph, route_tag, mode in candidates:
            subset = {i: opp_map[i] for i in planned.frame.opportunity_ids}
            ev = rafo.evaluate_frame_realized(subset, planned, matrix, graph, residuals)
            scored.append((ev.timing_collision_rate, ev.mean_packet_delay_s, ev.frame_length_s, planned, ev, route_tag, mode))
        _, _, _, planned, ev, route_tag, mode = min(scored, key=lambda x: x[:3])
        return planned, ev, route_tag, mode, True
    planned, graph, route_tag, mode = min(candidates, key=lambda c: c[0].objective_total)
    subset = {i: opp_map[i] for i in planned.frame.opportunity_ids}
    ev = rafo.evaluate_frame_realized(subset, planned, matrix, graph, residuals)
    return planned, ev, route_tag, mode, False


def row(seed: int, cycle: int, scheme: str, planned: rafo.PlannedFrame, ev: rafo.FrameEvaluation, route_tag: str, mode: str, leakage: bool) -> dict[str, object]:
    return {
        "experiment": "rafo_frame_no_leakage_validation",
        "seed": seed,
        "cycle": cycle,
        "scheme": scheme,
        "selected_route_tags": route_tag,
        "selected_order": "|".join(ev.frame.opportunity_ids),
        "slot_structure": "|".join("+".join(sorted(slot)) for slot in ev.frame.slots),
        "frame_mode": mode,
        "slot_count": ev.slot_count,
        "reuse_ratio": ev.reuse_ratio,
        "average_opportunities_per_slot": ev.average_opportunities_per_slot,
        "frame_length_s": ev.frame_length_s,
        "mean_packet_delay_s": ev.mean_packet_delay_s,
        "p95_packet_delay_s": ev.p95_packet_delay_s,
        "timing_collision_rate": ev.timing_collision_rate,
        "guard_overhead_s": ev.guard_overhead_s,
        "directed_residual_risk_cost": ev.residual_risk_cost,
        "route_nominal_cost": ev.route_nominal_cost,
        "objective_total": ev.objective_total,
        "objective_breakdown": json.dumps(ev.objective_breakdown, sort_keys=True),
        "planner_uses_realized_residual": str(leakage).lower(),
        "expected_objective_total": planned.objective_total,
    }


def run_one_seed(seed: int, cycles: int, window: int, weights: rafo.ObjectiveWeights | None = None) -> list[dict[str, object]]:
    opps = frame_base.all_opportunities()
    opp_map = {o.opp_id: o for o in opps}
    ids = [o.opp_id for o in opps]
    histories = frame_base.residual_histories(ids, cycles, seed)
    rows: list[dict[str, object]] = []
    for cycle in range(window, cycles):
        hist = {opp_id: values[cycle - window : cycle] for opp_id, values in histories.items()}
        matrix = rafo.ResidualRiskMatrix.from_histories(hist, q_min_s=0.0015)
        residuals = {opp_id: histories[opp_id][cycle] for opp_id in ids}
        for scheme in SCHEMES:
            planned, ev, route_tag, mode, leakage = select_and_evaluate(scheme, opp_map, matrix, residuals, weights)
            rows.append(row(seed, cycle, scheme, planned, ev, route_tag, mode, leakage))
    return rows


def summarize(rows: list[dict[str, object]], group_keys: list[str]) -> list[dict[str, object]]:
    summary = rafo.summarize_rows(rows, group_keys, METRICS)
    for item in summary:
        vals = [r for r in rows if all(r.get(k) == item.get(k) for k in group_keys)]
        route_counts = {tag: sum(1 for r in vals if r["selected_route_tags"] == tag) for tag in sorted({str(r["selected_route_tags"]) for r in vals})}
        item["selected_route_tags_mode"] = max(route_counts, key=route_counts.get) if route_counts else ""
        item["stable_B_route_ratio"] = sum(c for tag, c in route_counts.items() if "B" in tag) / max(len(vals), 1)
        item["planner_uses_realized_residual"] = "true" if any(str(r["planner_uses_realized_residual"]) == "true" for r in vals) else "false"
        item["route_tag_counts"] = json.dumps(route_counts, sort_keys=True)
    return summary


def route_counts(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    out = []
    for scheme in SCHEMES:
        vals = [r for r in rows if r["scheme"] == scheme]
        for tag in sorted({str(r["selected_route_tags"]) for r in vals}):
            out.append({"scheme": scheme, "selected_route_tags": tag, "count": sum(1 for r in vals if r["selected_route_tags"] == tag), "ratio": sum(1 for r in vals if r["selected_route_tags"] == tag) / max(len(vals), 1)})
    return out


def mean_ci(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    seed_summary = summarize(rows, ["seed", "scheme"])
    out = []
    for scheme in SCHEMES:
        vals = [r for r in seed_summary if r["scheme"] == scheme]
        item: dict[str, object] = {"scheme": scheme, "seed_count": len(vals)}
        for metric in METRICS:
            series = [float(v[f"{metric}_mean"]) for v in vals]
            m = rafo.mean(series)
            sd = rafo.stdev(series)
            item[f"{metric}_mean"] = m
            item[f"{metric}_std"] = sd
            item[f"{metric}_ci95"] = 1.96 * sd / math.sqrt(max(len(series), 1))
        item["stable_B_route_ratio_mean"] = rafo.mean(float(v["stable_B_route_ratio"]) for v in vals)
        item["failure_seed_count"] = sum(1 for v in vals if scheme == "Full-RAFO" and float(v["timing_collision_rate_mean"]) > float(next(x for x in vals if x["scheme"] == scheme)["timing_collision_rate_mean"]) + 1.0)
        out.append(item)
    return out


def plot(summary: list[dict[str, object]], out: Path) -> None:
    style()
    fig_dir = out / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    rows = [r for r in summary if r["scheme"] in SCHEMES]
    x = list(range(len(rows)))
    labels = [SHORT[str(r["scheme"])] for r in rows]
    frame = [float(r["frame_length_s_mean"]) for r in rows]
    coll = [float(r["timing_collision_rate_mean"]) for r in rows]
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    ax.bar(x, frame, color="#4F81BD", edgecolor="0.2", linewidth=0.5, label="frame length")
    ax.set_ylabel("frame length (s)")
    ax.set_xticks(x, labels, rotation=28, ha="right")
    ax2 = ax.twinx()
    ax2.plot(x, coll, marker="o", color="#D95319", markerfacecolor="white", label="collision")
    ax2.set_ylabel("timing collision rate")
    lines, names = ax.get_legend_handles_labels()
    lines2, names2 = ax2.get_legend_handles_labels()
    ax.legend(lines + lines2, names + names2, frameon=True, edgecolor="0.2", fancybox=False)
    fig.tight_layout(pad=0.55)
    fig.savefig(fig_dir / "fig_rafo_no_leakage_frame_optimization.pdf", bbox_inches="tight")
    fig.savefig(fig_dir / "fig_rafo_no_leakage_frame_optimization.svg", bbox_inches="tight")
    plt.close(fig)
    b_ratio = [float(r["stable_B_route_ratio"]) for r in rows]
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    ax.plot(x, b_ratio, marker="s", color="#7E2F8E", markerfacecolor="white", label="stable-B route ratio")
    ax.set_ylabel("route selection ratio")
    ax.set_xticks(x, labels, rotation=28, ha="right")
    ax.set_ylim(-0.02, 1.05)
    ax.legend(frameon=True, edgecolor="0.2", fancybox=False)
    fig.tight_layout(pad=0.55)
    fig.savefig(fig_dir / "fig_rafo_no_leakage_route_selection.pdf", bbox_inches="tight")
    fig.savefig(fig_dir / "fig_rafo_no_leakage_route_selection.svg", bbox_inches="tight")
    plt.close(fig)
    full = next(r for r in rows if r["scheme"] == "Full-RAFO")
    oracle = next(r for r in rows if r["scheme"] == "Oracle-RAFO-UpperBound")
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    ax.bar([0, 1], [float(full["objective_total_mean"]), float(oracle["objective_total_mean"])], color=["#4F81BD", "#D95319"], edgecolor="0.2", linewidth=0.5)
    ax.set_xticks([0, 1], ["Full", "Oracle"])
    ax.set_ylabel("objective total")
    fig.tight_layout(pad=0.55)
    fig.savefig(fig_dir / "fig_rafo_oracle_gap.pdf", bbox_inches="tight")
    fig.savefig(fig_dir / "fig_rafo_oracle_gap.svg", bbox_inches="tight")
    plt.close(fig)


def run(args: argparse.Namespace) -> None:
    rows: list[dict[str, object]] = []
    for seed_index in range(args.seed_count):
        rows.extend(run_one_seed(args.seed_base + seed_index, args.cycles, args.window))
    tables = args.output_dir / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    u.write_csv(tables / "frame_no_leakage_cycle_metrics.csv", rows)
    summary = summarize(rows, ["scheme"])
    u.write_csv(tables / "frame_no_leakage_summary.csv", summary)
    u.write_csv(tables / "frame_no_leakage_route_counts.csv", route_counts(rows))
    u.write_csv(tables / "multiseed_frame_summary.csv", mean_ci(rows))
    plot(summary, args.output_dir)
    print(f"wrote {tables / 'frame_no_leakage_summary.csv'}")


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
