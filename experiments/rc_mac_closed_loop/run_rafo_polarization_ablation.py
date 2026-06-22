#!/usr/bin/env python3
"""Residual polarization ablation for RAFO scheduling gain."""

from __future__ import annotations

import argparse
import itertools
import json
import math
import random
from collections import defaultdict
from dataclasses import replace
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import residual_aware_frame_organizer as rafo
import run_rafo_frame_no_leakage_validation as frame_nl
import run_rafo_frame_validation as frame_base
import utils_metrics as u


RUN_DIR = Path(__file__).resolve().parents[2] / "codex_runs" / "2026-06-18_rafo_polarization_ablation"
SCHEMES = [
    "Previous-RCGuard-Only",
    "GraphReuse-RCGuard-NoScheduling",
    "RAFO-NoResidualObjective",
    "RAFO-ResidualMagnitudeOnly",
    "RAFO-UndirectedResidualRisk",
    "RAFO-DirectedNoPolarizationLabel",
    "RAFO-PolarizationSequence",
    "RAFO-PolarizationRouteSchedule",
    "Full-RAFO-Polarization",
    "Oracle-Polarization-UpperBound",
]
MAIN_SCENARIOS = [
    "uniform_same_direction_control",
    "mild_polarization",
    "strong_same_direction_compatible",
    "opposite_direction_asymmetric",
    "mixed_relay_polarization",
    "burst_tail_with_false_short_route",
    "woa_derived_polarization_stress",
]
METRICS = [
    "frame_length_s",
    "mean_packet_delay_s",
    "timing_collision_rate",
    "guard_overhead_s",
    "directed_residual_risk_cost",
    "compatible_pair_adjacency_ratio",
    "asymmetric_risk_avoidance_ratio",
    "directed_order_gain_s",
    "risk_weighted_adjacency_cost",
    "undirected_vs_directed_risk_gap",
    "polarization_label_usage_count",
    "same_direction_pair_count",
    "opposite_asymmetric_pair_count",
    "heavy_tail_pair_count",
    "objective_total",
]


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "font.size": 8,
            "axes.labelsize": 8,
            "legend.fontsize": 6.4,
            "xtick.labelsize": 6.5,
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


def laplace(rng: random.Random, scale: float) -> float:
    x = rng.random() - 0.5
    return -scale * math.copysign(math.log(1.0 - 2.0 * abs(x)), x)


def opportunities(extra_b_delay_s: float = 0.0) -> list[rafo.TransmissionOpportunity]:
    opps = frame_base.all_opportunities()
    out = []
    for opp in opps:
        add = extra_b_delay_s * 8.0 if opp.opp_id in {"S_B", "B_G", "D_B"} else 0.0
        out.append(replace(opp, nominal_delay_s=opp.nominal_delay_s + add))
    return out


def residual_histories(
    scenario: str,
    opp_ids: list[str],
    cycles: int,
    seed: int,
    polarization_strength: float = 1.0,
) -> dict[str, list[float]]:
    rng = random.Random(seed)
    out = {opp_id: [] for opp_id in opp_ids}
    strength = max(0.0, min(1.0, polarization_strength))
    for t in range(cycles):
        common = rng.gauss(0.0, 0.0030)
        slow = 0.0025 * math.sin(2.0 * math.pi * t / 37.0)
        for idx, opp_id in enumerate(opp_ids):
            b_link = opp_id in {"S_B", "B_G", "D_B"}
            a_link = opp_id in {"S_A", "A_G", "D_A"}
            if scenario == "uniform_same_direction_control":
                value = common + rng.gauss(0.0, 0.0012)
            elif scenario == "mild_polarization":
                value = (0.75 if b_link else 1.0) * common + rng.gauss(0.0, 0.0018)
                if a_link and t % 31 == 5:
                    value += 0.010 * strength
            elif scenario == "strong_same_direction_compatible":
                value = (common + rng.gauss(0.0, 0.0010)) if b_link else (0.45 * common + laplace(rng, 0.0035))
            elif scenario == "opposite_direction_asymmetric":
                sign = -1.0 if opp_id in {"D_A", "D_B"} else 1.0
                value = sign * common * (0.4 + 0.8 * strength) + rng.gauss(0.0, 0.0020)
                if a_link and t % 17 in {1, 2}:
                    value += 0.022 * strength
            elif scenario == "mixed_relay_polarization":
                value = 0.35 * common + rng.gauss(0.0, 0.0016) if b_link else common + laplace(rng, 0.0038)
                if a_link and t % 23 == 4:
                    value += 0.018 * strength
            elif scenario == "polarization_strength_sweep":
                if b_link:
                    value = (1.0 - 0.55 * strength) * common + rng.gauss(0.0, 0.0015)
                elif a_link:
                    burst = 0.030 * strength + rng.random() * 0.018 * strength if t % 19 in {2, 3} else 0.0
                    direction = -1.0 if opp_id == "D_A" else 1.0
                    value = (1.0 - 0.30 * strength) * common + direction * common * 0.60 * strength + laplace(rng, 0.0013 + 0.0040 * strength) + burst
                else:
                    value = common * (1.0 - 0.40 * strength) + rng.gauss(0.0, 0.0018)
            elif scenario in {"burst_tail_with_false_short_route", "route_nominal_gap_sweep", "woa_derived_polarization_stress"}:
                if b_link:
                    value = 0.35 * common + rng.gauss(0.0, 0.0015)
                elif a_link:
                    burst = 0.028 * strength + rng.random() * 0.018 * strength if t % 19 in {2, 3} else 0.0
                    direction = -1.0 if opp_id == "D_A" else 1.0
                    value = direction * common * (0.6 + 0.5 * strength) + laplace(rng, 0.0038 + 0.0015 * strength) + burst
                else:
                    value = slow + rng.gauss(0.0, 0.0020)
            else:
                raise ValueError(scenario)
            out[opp_id].append(value)
    return out


def route_candidates() -> dict[str, list[str]]:
    return frame_base.route_candidates()


def link_magnitude(hist: dict[str, list[float]]) -> dict[str, float]:
    out = {}
    for opp_id, values in hist.items():
        out[opp_id] = rafo.quantile((max(0.0, v - rafo.mean(values)) for v in values), 0.95) + rafo.stdev(values)
    return out


def polarization_order(ids: list[str], matrix: rafo.ResidualRiskMatrix, precedes: list[tuple[str, str]], use_labels: bool) -> list[str]:
    remaining = set(ids)
    out: list[str] = []
    while remaining:
        ready = []
        for opp_id in remaining:
            deps = [before for before, after in precedes if after == opp_id]
            if all(dep in out or dep not in ids for dep in deps):
                ready.append(opp_id)
        ready = ready or sorted(remaining)
        def score(opp_id: str) -> tuple[float, str]:
            base = sum(matrix.directed_get(opp_id, other).risk_cost_before_after for other in remaining if other != opp_id)
            if use_labels:
                for prev in out[-1:]:
                    label = matrix.directed_get(prev, opp_id).residual_pair_type
                    if label == "same_direction_compatible":
                        base -= 0.018
                    elif label in {"opposite_or_asymmetric_residual_risk", "heavy_tail_bursty_pair"}:
                        base += 0.020
            return base, opp_id
        chosen = min(ready, key=score)
        out.append(chosen)
        remaining.remove(chosen)
    return out


def candidate_frame(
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
        order = frame_nl.nominal_order(ids)
        return rafo.CandidateFrame.serial(order, label=mode), graph
    if mode == "reuse_nominal":
        return rafo.greedy_reuse_frame(frame_nl.nominal_order(ids), graph, label=mode, precedence=precedes), graph
    if mode == "reuse_undirected":
        order = sorted(ids, key=lambda x: (sum(matrix.get(x, y).risk_cost_ij for y in ids if y != x), x))
        return rafo.greedy_reuse_frame(order, graph, label=mode, precedence=precedes), graph
    if mode == "reuse_directed":
        order = frame_nl.residual_order(ids, matrix, precedes)
        return rafo.greedy_reuse_frame(order, graph, label=mode, precedence=precedes), graph
    if mode == "reuse_polarization":
        order = polarization_order(ids, matrix, precedes, use_labels=True)
        return rafo.greedy_reuse_frame(order, graph, label=mode, precedence=precedes), graph
    raise ValueError(mode)


def slot_metrics(frame: rafo.CandidateFrame, graph: rafo.ConflictGraph, matrix: rafo.ResidualRiskMatrix) -> dict[str, float]:
    slot_of = {opp_id: idx for idx, slot in enumerate(frame.slots) for opp_id in slot}
    same_total = same_adj = 0
    asym_total = asym_avoided = 0
    heavy_total = 0
    risk_adj = 0.0
    undirected_adj = 0.0
    label_usage = 0
    for a, b in itertools.combinations(slot_of, 2):
        si, sj = slot_of[a], slot_of[b]
        before, after = (a, b) if si <= sj else (b, a)
        dr = matrix.directed_get(before, after)
        ur = matrix.get(a, b)
        adjacent = abs(si - sj) <= 1
        if dr.residual_pair_type == "same_direction_compatible":
            same_total += 1
            same_adj += int(adjacent)
            label_usage += int(adjacent)
        if dr.residual_pair_type == "opposite_or_asymmetric_residual_risk":
            asym_total += 1
            asym_avoided += int(not adjacent)
            label_usage += int(adjacent)
        if dr.residual_pair_type == "heavy_tail_bursty_pair":
            heavy_total += 1
            label_usage += int(adjacent)
        if adjacent:
            risk_adj += dr.risk_cost_before_after
            undirected_adj += ur.risk_cost_ij
    return {
        "compatible_pair_adjacency_ratio": same_adj / same_total if same_total else 0.0,
        "asymmetric_risk_avoidance_ratio": asym_avoided / asym_total if asym_total else 1.0,
        "risk_weighted_adjacency_cost": risk_adj,
        "undirected_vs_directed_risk_gap": risk_adj - undirected_adj,
        "polarization_label_usage_count": label_usage,
        "same_direction_pair_count": same_total,
        "opposite_asymmetric_pair_count": asym_total,
        "heavy_tail_pair_count": heavy_total,
    }


def score_candidate(
    planned: rafo.PlannedFrame,
    graph: rafo.ConflictGraph,
    matrix: rafo.ResidualRiskMatrix,
    hist_quality: dict[str, float],
    scheme: str,
) -> float:
    if scheme == "RAFO-NoResidualObjective":
        return planned.objective_breakdown["frame_length"] + planned.objective_breakdown["mean_packet_delay"] + planned.objective_breakdown["guard_overhead"] + planned.objective_breakdown["route_nominal_cost"]
    if scheme == "RAFO-ResidualMagnitudeOnly":
        return planned.frame_length_s + 0.30 * planned.expected_mean_packet_delay_s + 0.70 * planned.guard_overhead_s + 0.35 * planned.route_nominal_cost + 10.0 * sum(hist_quality.get(i, 0.0) for i in planned.frame.opportunity_ids)
    if scheme == "RAFO-UndirectedResidualRisk":
        ids = planned.frame.opportunity_ids
        return planned.frame_length_s + 0.30 * planned.expected_mean_packet_delay_s + 0.70 * planned.guard_overhead_s + 0.35 * planned.route_nominal_cost + 14.0 * sum(matrix.get(a, b).risk_cost_ij for a, b in itertools.combinations(ids, 2))
    base = planned.objective_total
    if scheme in {"RAFO-PolarizationSequence", "RAFO-PolarizationRouteSchedule", "Full-RAFO-Polarization"}:
        m = slot_metrics(planned.frame, graph, matrix)
        base += 0.16 * m["risk_weighted_adjacency_cost"]
        base -= 0.035 * m["compatible_pair_adjacency_ratio"]
        base += 0.030 * (1.0 - m["asymmetric_risk_avoidance_ratio"])
    return base


def candidate_set(
    scheme: str,
    opp_map: dict[str, rafo.TransmissionOpportunity],
    matrix: rafo.ResidualRiskMatrix,
    hist_quality: dict[str, float],
) -> list[tuple[rafo.PlannedFrame, rafo.ConflictGraph, str, str, float]]:
    routes = route_candidates()
    route_a = routes["S:A,D:A"]
    if scheme == "Previous-RCGuard-Only":
        specs = [("S:A,D:A", route_a, "serial_nominal")]
    elif scheme == "GraphReuse-RCGuard-NoScheduling":
        specs = [("S:A,D:A", route_a, "reuse_nominal")]
    elif scheme == "RAFO-PolarizationSequence":
        specs = [("S:A,D:A", route_a, "reuse_polarization")]
    else:
        mode = {
            "RAFO-NoResidualObjective": "reuse_nominal",
            "RAFO-ResidualMagnitudeOnly": "reuse_nominal",
            "RAFO-UndirectedResidualRisk": "reuse_undirected",
            "RAFO-DirectedNoPolarizationLabel": "reuse_directed",
            "RAFO-PolarizationRouteSchedule": "reuse_polarization",
            "Full-RAFO-Polarization": "reuse_polarization",
        }.get(scheme, "reuse_polarization")
        specs = [(tag, ids, mode) for tag, ids in routes.items()]
    out = []
    for route_tag, ids, mode in specs:
        frame, graph = candidate_frame(ids, opp_map, matrix, mode, complete_graph=(scheme == "Previous-RCGuard-Only"))
        planned = rafo.plan_frame({i: opp_map[i] for i in ids}, frame, matrix, graph, "full", fixed_guard_s=0.012)
        score = score_candidate(planned, graph, matrix, hist_quality, scheme)
        out.append((planned, graph, route_tag, mode, score))
    return out


def plan_scheme(
    scheme: str,
    opp_map: dict[str, rafo.TransmissionOpportunity],
    matrix: rafo.ResidualRiskMatrix,
    hist_quality: dict[str, float],
) -> tuple[rafo.PlannedFrame, rafo.ConflictGraph, str, str]:
    planned, graph, route_tag, mode, _ = min(candidate_set(scheme, opp_map, matrix, hist_quality), key=lambda x: x[4])
    return planned, graph, route_tag, mode


def oracle_reference(
    opp_map: dict[str, rafo.TransmissionOpportunity],
    matrix: rafo.ResidualRiskMatrix,
    hist_quality: dict[str, float],
    residuals: dict[str, float],
) -> tuple[rafo.PlannedFrame, rafo.FrameEvaluation, str, str]:
    candidates = candidate_set("Full-RAFO-Polarization", opp_map, matrix, hist_quality)
    scored = []
    for planned, graph, route_tag, mode, _ in candidates:
        ev = rafo.evaluate_frame_realized({i: opp_map[i] for i in planned.frame.opportunity_ids}, planned, matrix, graph, residuals)
        scored.append((ev.timing_collision_rate, ev.mean_packet_delay_s, ev.frame_length_s, planned, ev, route_tag, mode))
    _, _, _, planned, ev, route_tag, mode = min(scored, key=lambda x: x[:3])
    return planned, ev, route_tag, mode


def evaluate_scheme(
    scheme: str,
    opp_map: dict[str, rafo.TransmissionOpportunity],
    matrix: rafo.ResidualRiskMatrix,
    hist_quality: dict[str, float],
    residuals: dict[str, float],
) -> tuple[rafo.PlannedFrame, rafo.FrameEvaluation, str, str, bool]:
    if scheme == "Oracle-Polarization-UpperBound":
        planned, ev, tag, mode = oracle_reference(opp_map, matrix, hist_quality, residuals)
        return planned, ev, tag, mode, True
    planned, graph, tag, mode = plan_scheme(scheme, opp_map, matrix, hist_quality)
    ev = rafo.evaluate_frame_realized({i: opp_map[i] for i in planned.frame.opportunity_ids}, planned, matrix, graph, residuals)
    return planned, ev, tag, mode, False


def row_from_eval(
    seed: int,
    scenario: str,
    scheme: str,
    cycle: int,
    planned: rafo.PlannedFrame,
    ev: rafo.FrameEvaluation,
    route_tag: str,
    mode: str,
    matrix: rafo.ResidualRiskMatrix,
    graph: rafo.ConflictGraph,
    polarization_strength: float,
    nominal_gap: float,
    leakage: bool,
) -> dict[str, object]:
    m = slot_metrics(ev.frame, graph, matrix)
    nominal_order = frame_nl.nominal_order(ev.frame.opportunity_ids)
    directed_order_gain = matrix.directed_sequence_risk(nominal_order) - matrix.directed_sequence_risk(ev.frame.opportunity_ids)
    return {
        "seed": seed,
        "scenario": scenario,
        "scheme": scheme,
        "cycle": cycle,
        "selected_route_tags": route_tag,
        "selected_order": "|".join(ev.frame.opportunity_ids),
        "slot_structure": "|".join("+".join(sorted(slot)) for slot in ev.frame.slots),
        "frame_mode": mode,
        "planner_uses_realized_residual": str(leakage).lower(),
        "frame_length_s": ev.frame_length_s,
        "mean_packet_delay_s": ev.mean_packet_delay_s,
        "p95_packet_delay_s": ev.p95_packet_delay_s,
        "timing_collision_rate": ev.timing_collision_rate,
        "guard_overhead_s": ev.guard_overhead_s,
        "directed_residual_risk_cost": ev.residual_risk_cost,
        "objective_total": ev.objective_total,
        "compatible_pair_adjacency_ratio": m["compatible_pair_adjacency_ratio"],
        "asymmetric_risk_avoidance_ratio": m["asymmetric_risk_avoidance_ratio"],
        "directed_order_gain_s": directed_order_gain,
        "risk_weighted_adjacency_cost": m["risk_weighted_adjacency_cost"],
        "undirected_vs_directed_risk_gap": m["undirected_vs_directed_risk_gap"],
        "polarization_label_usage_count": m["polarization_label_usage_count"],
        "same_direction_pair_count": m["same_direction_pair_count"],
        "opposite_asymmetric_pair_count": m["opposite_asymmetric_pair_count"],
        "heavy_tail_pair_count": m["heavy_tail_pair_count"],
        "polarization_strength": polarization_strength,
        "nominal_route_gap_s": nominal_gap,
    }


def run_scenario(
    scenario: str,
    seed: int,
    cycles: int,
    window: int,
    polarization_strength: float = 1.0,
    nominal_gap: float = 0.0,
) -> list[dict[str, object]]:
    opps = opportunities(nominal_gap)
    opp_map = {o.opp_id: o for o in opps}
    ids = [o.opp_id for o in opps]
    hist = residual_histories(scenario, ids, cycles, seed, polarization_strength=polarization_strength)
    rows = []
    for cycle in range(window, cycles):
        history_window = {i: hist[i][cycle - window : cycle] for i in ids}
        matrix = rafo.ResidualRiskMatrix.from_histories(history_window, q_min_s=0.0015)
        quality = link_magnitude(history_window)
        residuals = {i: hist[i][cycle] for i in ids}
        for scheme in SCHEMES:
            planned, ev, tag, mode, leakage = evaluate_scheme(scheme, opp_map, matrix, quality, residuals)
            graph = candidate_frame(planned.frame.opportunity_ids, opp_map, matrix, mode, complete_graph=(scheme == "Previous-RCGuard-Only"))[1]
            rows.append(row_from_eval(seed, scenario, scheme, cycle, planned, ev, tag, mode, matrix, graph, polarization_strength, nominal_gap, leakage))
    return rows


def summarize(rows: list[dict[str, object]], group_keys: list[str]) -> list[dict[str, object]]:
    groups: dict[tuple, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        groups[tuple(row.get(k, "") for k in group_keys)].append(row)
    out = []
    for key, vals in sorted(groups.items()):
        item = {k: v for k, v in zip(group_keys, key)}
        item["seed_count"] = len({v["seed"] for v in vals})
        item["cycle_count"] = len(vals)
        for metric in METRICS:
            series = [float(v[metric]) for v in vals]
            item[f"{metric}_mean"] = rafo.mean(series)
            item[f"{metric}_std"] = rafo.stdev(series)
            item[f"{metric}_ci95"] = 1.96 * rafo.stdev(series) / math.sqrt(max(len(series), 1))
        routes = {tag: sum(1 for v in vals if v["selected_route_tags"] == tag) for tag in sorted({str(v["selected_route_tags"]) for v in vals})}
        item["selected_route_tags_mode"] = max(routes, key=routes.get) if routes else ""
        item["polarization_route_change_ratio"] = 1.0 - routes.get("S:A,D:A", 0) / max(len(vals), 1)
        item["stable_route_selection_ratio"] = sum(c for tag, c in routes.items() if "B" in tag) / max(len(vals), 1)
        item["route_tag_counts"] = json.dumps(routes, sort_keys=True)
        out.append(item)
    return out


def add_gain_columns(summary: list[dict[str, object]]) -> list[dict[str, object]]:
    by_group = {(r.get("scenario"), r.get("polarization_strength", ""), r.get("nominal_route_gap_s", ""), r["scheme"]): r for r in summary}
    for row in summary:
        prev = by_group.get((row.get("scenario"), row.get("polarization_strength", ""), row.get("nominal_route_gap_s", ""), "Previous-RCGuard-Only"))
        graph = by_group.get((row.get("scenario"), row.get("polarization_strength", ""), row.get("nominal_route_gap_s", ""), "GraphReuse-RCGuard-NoScheduling"))
        full = by_group.get((row.get("scenario"), row.get("polarization_strength", ""), row.get("nominal_route_gap_s", ""), "Full-RAFO-Polarization"))
        if prev:
            row["guard_sizing_gain_vs_previous"] = 0.0 if row["scheme"] == "Previous-RCGuard-Only" else float(prev["timing_collision_rate_mean"]) - float(row["timing_collision_rate_mean"])
            row["scheduling_gain_vs_rcguard_only"] = float(prev["timing_collision_rate_mean"]) - float(row["timing_collision_rate_mean"])
        if graph and full:
            row["graph_reuse_reference_collision"] = graph["timing_collision_rate_mean"]
            row["full_reference_collision"] = full["timing_collision_rate_mean"]
    return summary


def contribution_decomposition(summary: list[dict[str, object]]) -> list[dict[str, object]]:
    rows = []
    scenarios = sorted({r["scenario"] for r in summary if "scenario" in r})
    for scenario in scenarios:
        def metric(scheme: str) -> float:
            match = next((r for r in summary if r.get("scenario") == scenario and r["scheme"] == scheme), None)
            return float(match["timing_collision_rate_mean"]) if match else math.nan
        prev = metric("Previous-RCGuard-Only")
        reuse = metric("GraphReuse-RCGuard-NoScheduling")
        directed = metric("RAFO-DirectedNoPolarizationLabel")
        seq = metric("RAFO-PolarizationSequence")
        route = metric("RAFO-PolarizationRouteSchedule")
        full = metric("Full-RAFO-Polarization")
        rows.append(
            {
                "scenario": scenario,
                "guard_only_gain": 0.0,
                "graph_reuse_gain": prev - reuse,
                "directed_order_gain": reuse - directed,
                "route_schedule_gain": directed - route,
                "polarization_label_gain": route - full,
                "full_gain": prev - full,
            }
        )
    return rows


def oracle_summary(rows: list[dict[str, object]], summary: list[dict[str, object]]) -> list[dict[str, object]]:
    out = []
    scenarios = sorted({r["scenario"] for r in rows})
    for scenario in scenarios:
        full = next(r for r in summary if r.get("scenario") == scenario and r["scheme"] == "Full-RAFO-Polarization")
        oracle = next(r for r in summary if r.get("scenario") == scenario and r["scheme"] == "Oracle-Polarization-UpperBound")
        out.append(
            {
                "scenario": scenario,
                "oracle_selection_rule": "minimize realized collision then delay using current residual",
                "oracle_uses_realized_residual": "true",
                "oracle_is_implementable": "false",
                "oracle_is_objective_upper_bound": "false",
                "oracle_is_collision_lower_bound": "true",
                "full_vs_oracle_collision_gap": float(full["timing_collision_rate_mean"]) - float(oracle["timing_collision_rate_mean"]),
                "full_vs_oracle_objective_gap": float(full["objective_total_mean"]) - float(oracle["objective_total_mean"]),
            }
        )
    return out


def pair_type_summary(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    summary = summarize(rows, ["scenario", "scheme"])
    return [
        {
            "scenario": r["scenario"],
            "scheme": r["scheme"],
            "same_direction_pair_count_mean": r["same_direction_pair_count_mean"],
            "opposite_asymmetric_pair_count_mean": r["opposite_asymmetric_pair_count_mean"],
            "heavy_tail_pair_count_mean": r["heavy_tail_pair_count_mean"],
            "polarization_label_usage_count_mean": r["polarization_label_usage_count_mean"],
            "compatible_pair_adjacency_ratio_mean": r["compatible_pair_adjacency_ratio_mean"],
            "asymmetric_risk_avoidance_ratio_mean": r["asymmetric_risk_avoidance_ratio_mean"],
        }
        for r in summary
    ]


def route_switch_threshold(gap_summary: list[dict[str, object]]) -> float:
    switched = [float(r["nominal_route_gap_s"]) for r in gap_summary if r["scheme"] == "Full-RAFO-Polarization" and float(r["stable_route_selection_ratio"]) >= 0.5]
    return max(switched) if switched else 0.0


def plot_tables(summary: list[dict[str, object]], strength: list[dict[str, object]], gap: list[dict[str, object]], contrib: list[dict[str, object]], out: Path) -> None:
    style()
    fig_dir = out / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    main = [r for r in summary if r["scenario"] in MAIN_SCENARIOS]
    selected = [r for r in main if r["scheme"] in {"Previous-RCGuard-Only", "RAFO-ResidualMagnitudeOnly", "RAFO-UndirectedResidualRisk", "RAFO-DirectedNoPolarizationLabel", "Full-RAFO-Polarization"}]
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    for scheme, marker in zip(["Previous-RCGuard-Only", "RAFO-ResidualMagnitudeOnly", "RAFO-UndirectedResidualRisk", "RAFO-DirectedNoPolarizationLabel", "Full-RAFO-Polarization"], ["o", "s", "^", "D", "P"]):
        vals = [r for r in selected if r["scheme"] == scheme]
        ax.plot([float(v["frame_length_s_mean"]) for v in vals], [float(v["timing_collision_rate_mean"]) for v in vals], marker=marker, markerfacecolor="white", linestyle="None", label=scheme.replace("RAFO-", "").replace("-Polarization", ""))
    ax.set_xlabel("frame length (s)")
    ax.set_ylabel("timing collision rate")
    ax.legend(frameon=True, edgecolor="0.2", fancybox=False)
    fig.tight_layout(pad=0.55)
    fig.savefig(fig_dir / "fig_rafo_polarization_ablation_tradeoff.pdf", bbox_inches="tight")
    fig.savefig(fig_dir / "fig_rafo_polarization_ablation_tradeoff.svg", bbox_inches="tight")
    plt.close(fig)

    scenarios = ["uniform_same_direction_control", "opposite_direction_asymmetric", "burst_tail_with_false_short_route"]
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    vals = [next(r for r in summary if r["scenario"] == s and r["scheme"] == "Full-RAFO-Polarization") for s in scenarios]
    ax.bar(range(len(vals)), [float(v["stable_route_selection_ratio"]) for v in vals], color="#4F81BD", edgecolor="0.2", linewidth=0.5)
    ax.set_xticks(range(len(vals)), ["uniform", "asym.", "false-short"], rotation=15)
    ax.set_ylabel("stable route ratio")
    fig.tight_layout(pad=0.55)
    fig.savefig(fig_dir / "fig_rafo_polarization_route_change.pdf", bbox_inches="tight")
    fig.savefig(fig_dir / "fig_rafo_polarization_route_change.svg", bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    undirected = [r for r in summary if r["scheme"] == "RAFO-UndirectedResidualRisk"]
    directed = [r for r in summary if r["scheme"] == "RAFO-DirectedNoPolarizationLabel"]
    ax.plot(range(len(undirected)), [float(r["timing_collision_rate_mean"]) for r in undirected], marker="s", markerfacecolor="white", label="undirected")
    ax.plot(range(len(directed)), [float(r["timing_collision_rate_mean"]) for r in directed], marker="o", markerfacecolor="white", label="directed")
    ax.set_ylabel("timing collision rate")
    ax.set_xlabel("scenario index")
    ax.legend(frameon=True, edgecolor="0.2", fancybox=False)
    fig.tight_layout(pad=0.55)
    fig.savefig(fig_dir / "fig_rafo_directed_vs_undirected_risk.pdf", bbox_inches="tight")
    fig.savefig(fig_dir / "fig_rafo_directed_vs_undirected_risk.svg", bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    vals = [r for r in summary if r["scheme"] == "Full-RAFO-Polarization" and r["scenario"] in MAIN_SCENARIOS]
    ax.bar(range(len(vals)), [float(r["polarization_label_usage_count_mean"]) for r in vals], color="#7E2F8E", edgecolor="0.2", linewidth=0.5)
    ax.set_ylabel("label usage count")
    ax.set_xlabel("scenario index")
    fig.tight_layout(pad=0.55)
    fig.savefig(fig_dir / "fig_rafo_polarization_pair_usage.pdf", bbox_inches="tight")
    fig.savefig(fig_dir / "fig_rafo_polarization_pair_usage.svg", bbox_inches="tight")
    plt.close(fig)

    full_strength = [r for r in strength if r["scheme"] == "Full-RAFO-Polarization"]
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    ax.plot([float(r["polarization_strength"]) for r in full_strength], [float(r["scheduling_gain_vs_rcguard_only"]) for r in full_strength], marker="o", markerfacecolor="white", label="scheduling gain")
    ax.set_xlabel("polarization strength")
    ax.set_ylabel("gain vs RCGuard-only")
    ax.legend(frameon=True, edgecolor="0.2", fancybox=False)
    fig.tight_layout(pad=0.55)
    fig.savefig(fig_dir / "fig_rafo_polarization_strength_sweep.pdf", bbox_inches="tight")
    fig.savefig(fig_dir / "fig_rafo_polarization_strength_sweep.svg", bbox_inches="tight")
    plt.close(fig)

    full_gap = [r for r in gap if r["scheme"] == "Full-RAFO-Polarization"]
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    ax.plot([float(r["nominal_route_gap_s"]) for r in full_gap], [float(r["stable_route_selection_ratio"]) for r in full_gap], marker="o", markerfacecolor="white")
    ax.set_xlabel("B route extra nominal delay (s)")
    ax.set_ylabel("stable route ratio")
    ax.set_ylim(-0.02, 1.05)
    fig.tight_layout(pad=0.55)
    fig.savefig(fig_dir / "fig_rafo_route_nominal_gap_sweep.pdf", bbox_inches="tight")
    fig.savefig(fig_dir / "fig_rafo_route_nominal_gap_sweep.svg", bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    vals = [r for r in contrib if r["scenario"] in {"uniform_same_direction_control", "opposite_direction_asymmetric", "burst_tail_with_false_short_route"}]
    x = range(len(vals))
    ax.bar(x, [float(r["graph_reuse_gain"]) for r in vals], label="reuse", color="#4F81BD", edgecolor="0.2", linewidth=0.5)
    ax.bar(x, [float(r["route_schedule_gain"]) for r in vals], bottom=[float(r["graph_reuse_gain"]) for r in vals], label="route", color="#D95319", edgecolor="0.2", linewidth=0.5)
    ax.set_xticks(list(x), ["uniform", "asym.", "false-short"], rotation=15)
    ax.set_ylabel("collision gain")
    ax.legend(frameon=True, edgecolor="0.2", fancybox=False)
    fig.tight_layout(pad=0.55)
    fig.savefig(fig_dir / "fig_rafo_contribution_decomposition.pdf", bbox_inches="tight")
    fig.savefig(fig_dir / "fig_rafo_contribution_decomposition.svg", bbox_inches="tight")
    plt.close(fig)


def run(args: argparse.Namespace) -> None:
    rows: list[dict[str, object]] = []
    for scenario in MAIN_SCENARIOS:
        for si in range(args.seed_count):
            rows.extend(run_scenario(scenario, args.seed_base + si, args.cycles, args.window))
    strength_rows: list[dict[str, object]] = []
    for strength in [0.0, 0.25, 0.5, 0.75, 1.0]:
        for si in range(args.sweep_seed_count):
            strength_rows.extend(run_scenario("polarization_strength_sweep", args.seed_base + si, args.cycles, args.window, polarization_strength=strength))
    gap_rows: list[dict[str, object]] = []
    for gap in [0.00, 0.02, 0.05, 0.08, 0.12, 0.18]:
        for si in range(args.sweep_seed_count):
            gap_rows.extend(run_scenario("route_nominal_gap_sweep", args.seed_base + si, args.cycles, args.window, nominal_gap=gap))

    tables = args.output_dir / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    u.write_csv(tables / "polarization_ablation_cycle_metrics.csv", rows)
    summary = add_gain_columns(summarize(rows, ["scenario", "scheme"]))
    u.write_csv(tables / "polarization_ablation_summary.csv", summary)
    u.write_csv(tables / "polarization_pair_type_summary.csv", pair_type_summary(rows))
    route_summary = [
        {
            "scenario": r["scenario"],
            "scheme": r["scheme"],
            "polarization_route_change_ratio": r["polarization_route_change_ratio"],
            "stable_route_selection_ratio": r["stable_route_selection_ratio"],
            "selected_route_tags_mode": r["selected_route_tags_mode"],
        }
        for r in summary
    ]
    u.write_csv(tables / "polarization_route_change_summary.csv", route_summary)
    directed_summary = [
        r for r in summary if r["scheme"] in {"RAFO-UndirectedResidualRisk", "RAFO-DirectedNoPolarizationLabel", "Full-RAFO-Polarization"}
    ]
    u.write_csv(tables / "polarization_directed_vs_undirected_summary.csv", directed_summary)
    strength_summary = add_gain_columns(summarize(strength_rows, ["scenario", "polarization_strength", "scheme"]))
    u.write_csv(tables / "polarization_strength_sweep_summary.csv", strength_summary)
    gap_summary = add_gain_columns(summarize(gap_rows, ["scenario", "nominal_route_gap_s", "scheme"]))
    threshold = route_switch_threshold(gap_summary)
    for row in gap_summary:
        row["route_switch_threshold_s"] = threshold
    u.write_csv(tables / "route_nominal_gap_sweep_summary.csv", gap_summary)
    contrib = contribution_decomposition(summary)
    u.write_csv(tables / "polarization_contribution_decomposition.csv", contrib)
    u.write_csv(tables / "oracle_reference_summary.csv", oracle_summary(rows, summary))
    plot_tables(summary, strength_summary, gap_summary, contrib, args.output_dir)
    print(f"wrote {tables / 'polarization_ablation_summary.csv'}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=RUN_DIR)
    parser.add_argument("--seed-count", type=int, default=20)
    parser.add_argument("--sweep-seed-count", type=int, default=5)
    parser.add_argument("--seed-base", type=int, default=20260618)
    parser.add_argument("--cycles", type=int, default=72)
    parser.add_argument("--window", type=int, default=24)
    args = parser.parse_args()
    run(args)


if __name__ == "__main__":
    main()
