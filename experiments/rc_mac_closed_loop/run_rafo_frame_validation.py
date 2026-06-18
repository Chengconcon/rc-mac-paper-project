#!/usr/bin/env python3
"""Validate residual-aware route, order, and reuse choices in a mini frame."""

from __future__ import annotations

import argparse
import itertools
import json
import math
import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import residual_aware_frame_organizer as rafo
import utils_metrics as u


SCHEMES = [
    "ShortestPath-Serial-TDMA",
    "BestNominalDelay-RouteThenSchedule",
    "RouteThen-RCGuard",
    "GraphReuse-NoResidual",
    "GraphReuse-FixedGuard",
    "ResidualAware-Sequence",
    "ResidualAware-RouteSchedule",
    "Full-RAFO",
]

SHORT_LABELS = {
    "ShortestPath-Serial-TDMA": "SP-Serial",
    "BestNominalDelay-RouteThenSchedule": "Nominal",
    "RouteThen-RCGuard": "RT-RC",
    "GraphReuse-NoResidual": "Reuse-NoR",
    "GraphReuse-FixedGuard": "Reuse-Fixed",
    "ResidualAware-Sequence": "RA-Seq",
    "ResidualAware-RouteSchedule": "RA-Route",
    "Full-RAFO": "Full-RAFO",
}


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "font.size": 8,
            "axes.labelsize": 8,
            "axes.titlesize": 8,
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


def all_opportunities() -> list[rafo.TransmissionOpportunity]:
    return [
        rafo.TransmissionOpportunity("S_A", "S", "A", "S_update", 0.705, 0.044, 1.2, "S-via-A"),
        rafo.TransmissionOpportunity("A_G", "A", "G", "relay_A", 0.742, 0.046, 1.2, "A-to-G"),
        rafo.TransmissionOpportunity("S_B", "S", "B", "S_update", 0.772, 0.044, 1.2, "S-via-B"),
        rafo.TransmissionOpportunity("B_G", "B", "G", "relay_B", 0.815, 0.046, 1.2, "B-to-G"),
        rafo.TransmissionOpportunity("C_G", "C", "G", "C_update", 0.912, 0.040, 1.0, "C-direct"),
        rafo.TransmissionOpportunity("D_A", "D", "A", "D_update", 0.690, 0.042, 1.0, "D-via-A"),
        rafo.TransmissionOpportunity("D_B", "D", "B", "D_update", 0.838, 0.042, 1.0, "D-via-B"),
    ]


def precedence_for(ids: list[str]) -> list[tuple[str, str]]:
    pairs = []
    if "S_A" in ids and "A_G" in ids:
        pairs.append(("S_A", "A_G"))
    if "D_A" in ids and "A_G" in ids:
        pairs.append(("D_A", "A_G"))
    if "S_B" in ids and "B_G" in ids:
        pairs.append(("S_B", "B_G"))
    if "D_B" in ids and "B_G" in ids:
        pairs.append(("D_B", "B_G"))
    return pairs


def route_candidates() -> dict[str, list[str]]:
    return {
        "S:A,D:A": ["S_A", "D_A", "A_G", "C_G"],
        "S:B,D:B": ["S_B", "D_B", "B_G", "C_G"],
        "S:A,D:B": ["S_A", "A_G", "D_B", "B_G", "C_G"],
        "S:B,D:A": ["S_B", "B_G", "D_A", "A_G", "C_G"],
    }


def laplace(rng: random.Random, scale: float) -> float:
    x = rng.random() - 0.5
    return -scale * math.copysign(math.log(1.0 - 2.0 * abs(x)), x)


def residual_histories(opp_ids: list[str], cycles: int, seed: int) -> dict[str, list[float]]:
    rng = random.Random(seed)
    histories = {opp_id: [] for opp_id in opp_ids}
    common_a = [rng.gauss(0.0, 0.005) for _ in range(cycles)]
    common_b = [rng.gauss(0.0, 0.002) for _ in range(cycles)]
    for t in range(cycles):
        burst_a = 0.028 + rng.random() * 0.020 if t % 23 in {3, 4} else 0.0
        burst_d = 0.020 + rng.random() * 0.014 if t % 29 == 6 else 0.0
        for opp_id in opp_ids:
            if opp_id in {"S_A", "A_G", "D_A"}:
                sign = -1.0 if opp_id == "D_A" else 1.0
                extra = burst_a if opp_id in {"S_A", "A_G"} else burst_d
                value = sign * common_a[t] + laplace(rng, 0.0037) + extra
            elif opp_id in {"S_B", "B_G", "D_B"}:
                value = common_b[t] + rng.gauss(0.0, 0.0017)
            else:
                seasonal = 0.0025 * math.sin(2.0 * math.pi * t / 37.0)
                value = seasonal + rng.gauss(0.0, 0.0023)
            histories[opp_id].append(value)
    return histories


def graph_for(opps: list[rafo.TransmissionOpportunity], complete: bool) -> rafo.ConflictGraph:
    explicit = [("S_A", "D_B"), ("S_B", "D_A")]
    return rafo.ConflictGraph.from_opportunities(opps, explicit_conflicts=explicit, complete=complete)


def nominal_order(ids: list[str]) -> list[str]:
    preferred = ["S_A", "D_A", "A_G", "S_B", "D_B", "B_G", "C_G"]
    return [opp for opp in preferred if opp in ids]


def residual_risk_order(ids: list[str], matrix: rafo.ResidualRiskMatrix, precedes: list[tuple[str, str]]) -> list[str]:
    remaining = set(ids)
    out: list[str] = []
    while remaining:
        ready = []
        for opp_id in remaining:
            deps = [before for before, after in precedes if after == opp_id]
            if all(dep in out or dep not in ids for dep in deps):
                ready.append(opp_id)
        if not ready:
            ready = sorted(remaining)
        ready.sort(key=lambda x: (sum(matrix.get(x, y).risk_cost_ij for y in ids if y != x), x))
        chosen = ready[0]
        out.append(chosen)
        remaining.remove(chosen)
    return out


def frame_from_ids(
    ids: list[str],
    all_opp_map: dict[str, rafo.TransmissionOpportunity],
    matrix: rafo.ResidualRiskMatrix,
    mode: str,
    complete_graph: bool = False,
) -> tuple[rafo.CandidateFrame, rafo.ConflictGraph]:
    opps = [all_opp_map[i] for i in ids]
    graph = graph_for(opps, complete=complete_graph)
    precedes = precedence_for(ids)
    if mode == "serial_nominal":
        return rafo.CandidateFrame.serial(nominal_order(ids), label=mode), graph
    if mode == "serial_residual_order":
        return rafo.CandidateFrame.serial(residual_risk_order(ids, matrix, precedes), label=mode), graph
    if mode == "reuse_nominal":
        return rafo.greedy_reuse_frame(nominal_order(ids), graph, label=mode, precedence=precedes), graph
    if mode == "reuse_residual_order":
        return rafo.greedy_reuse_frame(residual_risk_order(ids, matrix, precedes), graph, label=mode, precedence=precedes), graph
    raise ValueError(mode)


def evaluate_candidate(
    ids: list[str],
    all_opp_map: dict[str, rafo.TransmissionOpportunity],
    matrix: rafo.ResidualRiskMatrix,
    residuals: dict[str, float],
    route_tag: str,
    mode: str,
    guard_policy: str,
    complete_graph: bool = False,
) -> tuple[rafo.FrameEvaluation, str]:
    frame, graph = frame_from_ids(ids, all_opp_map, matrix, mode, complete_graph=complete_graph)
    opp_map = {i: all_opp_map[i] for i in ids}
    ev = rafo.evaluate_frame(opp_map, frame, matrix, graph, {i: residuals[i] for i in ids}, guard_policy, fixed_guard_s=0.012)
    return ev, route_tag


def evaluate_scheme(
    scheme: str,
    all_opp_map: dict[str, rafo.TransmissionOpportunity],
    matrix: rafo.ResidualRiskMatrix,
    residuals: dict[str, float],
) -> tuple[rafo.FrameEvaluation, str, str]:
    routes = route_candidates()
    route_a = routes["S:A,D:A"]
    if scheme == "ShortestPath-Serial-TDMA":
        ev, tag = evaluate_candidate(route_a, all_opp_map, matrix, residuals, "S:A,D:A", "serial_nominal", "fixed", complete_graph=True)
        return ev, tag, "complete-serial fixed shortest route"
    if scheme == "BestNominalDelay-RouteThenSchedule":
        ev, tag = evaluate_candidate(route_a, all_opp_map, matrix, residuals, "S:A,D:A", "reuse_nominal", "nominal")
        return ev, tag, "nominal route then graph schedule"
    if scheme == "RouteThen-RCGuard":
        ev, tag = evaluate_candidate(route_a, all_opp_map, matrix, residuals, "S:A,D:A", "serial_nominal", "full")
        return ev, tag, "fixed route/order residual guard"
    if scheme == "GraphReuse-NoResidual":
        ev, tag = evaluate_candidate(route_a, all_opp_map, matrix, residuals, "S:A,D:A", "reuse_nominal", "nominal")
        return ev, tag, "graph reuse without residual"
    if scheme == "GraphReuse-FixedGuard":
        ev, tag = evaluate_candidate(route_a, all_opp_map, matrix, residuals, "S:A,D:A", "reuse_nominal", "fixed")
        return ev, tag, "graph reuse fixed guard"
    if scheme == "ResidualAware-Sequence":
        ev, tag = evaluate_candidate(route_a, all_opp_map, matrix, residuals, "S:A,D:A", "reuse_residual_order", "full")
        return ev, tag, "fixed route residual sequence"
    candidates: list[tuple[rafo.FrameEvaluation, str, str]] = []
    for route_tag, ids in routes.items():
        modes = ["reuse_residual_order"] if scheme == "ResidualAware-RouteSchedule" else ["reuse_nominal", "reuse_residual_order", "serial_residual_order"]
        for mode in modes:
            ev, tag = evaluate_candidate(ids, all_opp_map, matrix, residuals, route_tag, mode, "full")
            candidates.append((ev, tag, mode))
    candidates.sort(key=lambda item: item[0].objective_total)
    ev, tag, mode = candidates[0]
    return ev, tag, mode


def run(args: argparse.Namespace) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    opps = all_opportunities()
    all_opp_map = {o.opp_id: o for o in opps}
    opp_ids = [o.opp_id for o in opps]
    histories = residual_histories(opp_ids, args.cycles, args.seed)
    rows: list[dict[str, object]] = []
    for cycle in range(args.window, args.cycles):
        window_hist = {opp_id: vals[cycle - args.window : cycle] for opp_id, vals in histories.items()}
        matrix = rafo.ResidualRiskMatrix.from_histories(window_hist, q_min_s=0.0015)
        residuals = {opp_id: histories[opp_id][cycle] for opp_id in opp_ids}
        for scheme in SCHEMES:
            ev, route_tag, frame_mode = evaluate_scheme(scheme, all_opp_map, matrix, residuals)
            rows.append(
                {
                    "experiment": "rafo_frame_validation",
                    "cycle": cycle,
                    "scheme": scheme,
                    "selected_route_tags": route_tag,
                    "frame_mode": frame_mode,
                    "slot_structure": "|".join("+".join(sorted(slot)) for slot in ev.frame.slots),
                    "slot_count": ev.slot_count,
                    "reuse_ratio": ev.reuse_ratio,
                    "average_opportunities_per_slot": ev.average_opportunities_per_slot,
                    "frame_length_s": ev.frame_length_s,
                    "mean_packet_delay_s": ev.mean_packet_delay_s,
                    "p95_packet_delay_s": ev.p95_packet_delay_s,
                    "timing_collision_rate": ev.timing_collision_rate,
                    "guard_overhead_s": ev.guard_overhead_s,
                    "mean_guard_s": ev.mean_guard_s,
                    "residual_risk_cost": ev.residual_risk_cost,
                    "route_nominal_cost": ev.route_nominal_cost,
                    "objective_total": ev.objective_total,
                    "objective_breakdown": json.dumps(ev.objective_breakdown, sort_keys=True),
                }
            )
    summary = rafo.summarize_rows(
        rows,
        ["scheme"],
        [
            "slot_count",
            "reuse_ratio",
            "average_opportunities_per_slot",
            "frame_length_s",
            "mean_packet_delay_s",
            "p95_packet_delay_s",
            "timing_collision_rate",
            "guard_overhead_s",
            "mean_guard_s",
            "residual_risk_cost",
            "route_nominal_cost",
            "objective_total",
        ],
    )
    for item in summary:
        scheme = str(item["scheme"])
        vals = [row for row in rows if row["scheme"] == scheme]
        route_counts = {tag: sum(1 for row in vals if row["selected_route_tags"] == tag) for tag in sorted({str(row["selected_route_tags"]) for row in vals})}
        item["selected_route_tags_mode"] = max(route_counts, key=route_counts.get)
        item["stable_B_route_ratio"] = sum(c for tag, c in route_counts.items() if "B" in tag) / max(len(vals), 1)
        item["route_tag_counts"] = json.dumps(route_counts, sort_keys=True)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    u.write_csv(args.output_dir / "frame_validation_cycle_metrics.csv", rows)
    u.write_csv(args.output_dir / "frame_validation_summary.csv", summary)
    plot(summary, args.output_dir)
    return rows, summary


def plot(summary: list[dict[str, object]], output_dir: Path) -> None:
    style()
    rows = sorted(summary, key=lambda r: SCHEMES.index(str(r["scheme"])))
    x = list(range(len(rows)))
    labels = [SHORT_LABELS[str(r["scheme"])] for r in rows]
    frame = [float(r["frame_length_s_mean"]) for r in rows]
    coll = [float(r["timing_collision_rate_mean"]) for r in rows]
    reuse = [float(r["reuse_ratio_mean"]) for r in rows]
    b_ratio = [float(r["stable_B_route_ratio"]) for r in rows]
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    ax.bar(x, frame, color="#4F81BD", edgecolor="0.2", linewidth=0.5, label="frame length")
    ax.set_ylabel("frame length (s)")
    ax.set_xticks(x, labels, rotation=32, ha="right")
    ax2 = ax.twinx()
    ax2.plot(x, coll, marker="o", color="#D95319", markerfacecolor="white", label="collision rate")
    ax2.set_ylabel("timing collision rate")
    lines, names = ax.get_legend_handles_labels()
    lines2, names2 = ax2.get_legend_handles_labels()
    ax.legend(lines + lines2, names + names2, frameon=True, edgecolor="0.2", fancybox=False, loc="upper right")
    fig.tight_layout(pad=0.55)
    fig.savefig(output_dir / "fig_rafo_frame_scheduling_optimization.svg", bbox_inches="tight")
    fig.savefig(output_dir / "fig_rafo_frame_scheduling_optimization.pdf", bbox_inches="tight")
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    ax.plot(x, b_ratio, marker="s", color="#7E2F8E", markerfacecolor="white", label="stable relay-B route ratio")
    ax.plot(x, reuse, marker="^", color="#77AC30", markerfacecolor="white", label="reuse ratio")
    ax.set_xticks(x, labels, rotation=32, ha="right")
    ax.set_ylabel("ratio")
    ax.set_ylim(-0.02, 1.05)
    ax.legend(frameon=True, edgecolor="0.2", fancybox=False, loc="best")
    fig.tight_layout(pad=0.55)
    fig.savefig(output_dir / "fig_rafo_route_schedule_selection.svg", bbox_inches="tight")
    fig.savefig(output_dir / "fig_rafo_route_schedule_selection.pdf", bbox_inches="tight")
    plt.close(fig)
    u.write_csv(
        output_dir / "fig_rafo_frame_scheduling_optimization_source.csv",
        [
            {
                "scheme": str(r["scheme"]),
                "short_label": SHORT_LABELS[str(r["scheme"])],
                "frame_length_s_mean": r["frame_length_s_mean"],
                "timing_collision_rate_mean": r["timing_collision_rate_mean"],
                "reuse_ratio_mean": r["reuse_ratio_mean"],
                "stable_B_route_ratio": r["stable_B_route_ratio"],
                "selected_route_tags_mode": r["selected_route_tags_mode"],
            }
            for r in rows
        ],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent / "results" / "rafo_frame_validation")
    parser.add_argument("--cycles", type=int, default=128)
    parser.add_argument("--window", type=int, default=28)
    parser.add_argument("--seed", type=int, default=20260618)
    args = parser.parse_args()
    _, summary = run(args)
    print(f"wrote {args.output_dir / 'frame_validation_summary.csv'} ({len(summary)} rows)")


if __name__ == "__main__":
    main()
