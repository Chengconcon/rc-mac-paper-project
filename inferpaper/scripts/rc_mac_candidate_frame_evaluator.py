#!/usr/bin/env python3
"""Bounded RC-FTM / RC-PDM candidate-frame evaluator.

This evaluator is the next step after the pilot greedy scheduler. It keeps the
same residual and guard definitions, but evaluates a bounded finite candidate
set per cycle and selects the minimum RC-PDM objective among feasible RC-FTM
timings.

It is still an experiment-layer implementation: when an explicit packet-demand
file is supplied, RC-PDM is evaluated over routed packet chains; otherwise the
legacy one-packet-per-opportunity proxy is used as a fallback.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path
from statistics import mean

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import rc_mac_pilot_scheduler as sched  # noqa: E402


BASELINES = sched.BASELINES


def finite(values: list[float]) -> list[float]:
    return [v for v in values if math.isfinite(v)]


def quantile(values: list[float], q: float) -> float:
    vals = sorted(finite(values))
    if not vals:
        return math.nan
    if len(vals) == 1:
        return vals[0]
    pos = (len(vals) - 1) * q
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return vals[lo]
    frac = pos - lo
    return vals[lo] * (1.0 - frac) + vals[hi] * frac


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def parse_packet_demand(path: Path) -> dict[int, list[dict[str, object]]]:
    by_cycle: dict[int, list[dict[str, object]]] = defaultdict(list)
    if not path.exists():
        raise FileNotFoundError(path)
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            cycle_id = int(float(row.get("cycle_id", "0") or 0))
            route_links = [
                item.strip()
                for item in str(row.get("route_links", "")).split(";")
                if item.strip()
            ]
            if not route_links:
                continue
            by_cycle[cycle_id].append(
                {
                    "packet_id": row.get("packet_id", ""),
                    "generation_offset_s": float(row.get("generation_offset_s", "0") or 0.0),
                    "src_id": int(float(row.get("src_id", "0") or 0)),
                    "dst_id": int(float(row.get("dst_id", "0") or 0)),
                    "weight": float(row.get("weight", "1") or 1.0),
                    "payload_bits": float(row.get("payload_bits", "0") or 0.0),
                    "route_links": route_links,
                    "hop_count": len(route_links),
                    "demand_mode": row.get("demand_mode", ""),
                }
            )
    return dict(by_cycle)


def fallback_opportunity_packets(opp_by_id: dict[str, dict[str, object]]) -> list[dict[str, object]]:
    packets: list[dict[str, object]] = []
    for link_id, opp in sorted(opp_by_id.items()):
        packets.append(
            {
                "packet_id": f"opp_{link_id}",
                "generation_offset_s": 0.0,
                "src_id": int(opp["tx_id"]),
                "dst_id": int(opp["rx_id"]),
                "weight": 1.0,
                "payload_bits": 0.0,
                "route_links": [link_id],
                "hop_count": 1,
                "demand_mode": "opportunity_proxy",
            }
        )
    return packets


def slot_signature(slots: list[list[str]]) -> tuple[tuple[str, ...], ...]:
    return tuple(tuple(sorted(slot)) for slot in slots)


def conflict_degree(opps: list[dict[str, object]]) -> dict[str, int]:
    out: dict[str, int] = {}
    for left in opps:
        lid = str(left["link_id"])
        out[lid] = sum(1 for right in opps if sched.conflicts(left, right))
    return out


def greedy_slots_from_order(opps: list[dict[str, object]]) -> list[list[str]]:
    slots: list[list[str]] = []
    by_id = {str(o["link_id"]): o for o in opps}
    for opp in opps:
        opp_id = str(opp["link_id"])
        placed = False
        for slot in slots:
            if all(not sched.conflicts(opp, by_id[existing]) for existing in slot):
                slot.append(opp_id)
                placed = True
                break
        if not placed:
            slots.append([opp_id])
    return slots


def validate_same_slot(slots: list[list[str]], opp_by_id: dict[str, dict[str, object]]) -> bool:
    for slot in slots:
        for i, left_id in enumerate(slot):
            for right_id in slot[i + 1 :]:
                if sched.conflicts(opp_by_id[left_id], opp_by_id[right_id]):
                    return False
    return True


def ordered_slot_variants(
    slots: list[list[str]],
    opp_by_id: dict[str, dict[str, object]],
) -> list[list[list[str]]]:
    def slot_delay(slot: list[str]) -> float:
        return max(float(opp_by_id[x]["nominal_delay_s"]) for x in slot)

    variants = [
        slots,
        list(reversed(slots)),
        sorted(slots, key=lambda s: (-len(s), min(s))),
        sorted(slots, key=lambda s: (slot_delay(s), min(s))),
        sorted(slots, key=lambda s: (-slot_delay(s), min(s))),
    ]
    if len(slots) > 2:
        rotated = slots[1:] + slots[:1]
        variants.append(rotated)
    return [[list(slot) for slot in variant] for variant in variants]


def generate_reusable_candidates(
    opp_by_id: dict[str, dict[str, object]],
    max_candidates: int,
) -> list[dict[str, object]]:
    opps = list(opp_by_id.values())
    degree = conflict_degree(opps)
    orderings: list[tuple[str, list[dict[str, object]]]] = [
        ("link_id", sorted(opps, key=lambda o: str(o["link_id"]))),
        ("tx_rx", sorted(opps, key=lambda o: (int(o["tx_id"]), int(o["rx_id"])))),
        ("rx_tx", sorted(opps, key=lambda o: (int(o["rx_id"]), int(o["tx_id"])))),
        ("nominal_asc", sorted(opps, key=lambda o: float(o["nominal_delay_s"]))),
        ("nominal_desc", sorted(opps, key=lambda o: -float(o["nominal_delay_s"]))),
        ("degree_desc", sorted(opps, key=lambda o: (-degree[str(o["link_id"])], str(o["link_id"])))),
    ]

    candidates: list[dict[str, object]] = []
    seen: set[tuple[tuple[str, ...], ...]] = set()
    for order_name, ordered in orderings:
        base_slots = greedy_slots_from_order(ordered)
        for variant_index, slots in enumerate(ordered_slot_variants(base_slots, opp_by_id), start=1):
            if not validate_same_slot(slots, opp_by_id):
                continue
            signature = slot_signature(slots)
            if signature in seen:
                continue
            seen.add(signature)
            candidates.append(
                {
                    "candidate_id": f"{order_name}_v{variant_index}",
                    "candidate_source": order_name,
                    "slots": slots,
                }
            )
            if len(candidates) >= max_candidates:
                return candidates
    return candidates


def generate_one_opportunity_candidates(
    opp_by_id: dict[str, dict[str, object]],
    max_candidates: int,
) -> list[dict[str, object]]:
    opps = list(opp_by_id.values())
    orderings: list[tuple[str, list[dict[str, object]]]] = [
        ("link_id", sorted(opps, key=lambda o: str(o["link_id"]))),
        ("tx_rx", sorted(opps, key=lambda o: (int(o["tx_id"]), int(o["rx_id"])))),
        ("rx_tx", sorted(opps, key=lambda o: (int(o["rx_id"]), int(o["tx_id"])))),
        ("nominal_asc", sorted(opps, key=lambda o: float(o["nominal_delay_s"]))),
        ("nominal_desc", sorted(opps, key=lambda o: -float(o["nominal_delay_s"]))),
    ]
    candidates: list[dict[str, object]] = []
    seen: set[tuple[tuple[str, ...], ...]] = set()
    for order_name, ordered in orderings:
        slots = [[str(opp["link_id"])] for opp in ordered]
        signature = slot_signature(slots)
        if signature in seen:
            continue
        seen.add(signature)
        candidates.append(
            {
                "candidate_id": f"one_{order_name}",
                "candidate_source": order_name,
                "slots": slots,
            }
        )
        if len(candidates) >= max_candidates:
            break
    return candidates


def guard_mode_for_baseline(baseline: str) -> str:
    if baseline in {"full_rc_mac_equal_slot", "full_rc_mac_one_opportunity"}:
        return "full_rc_mac"
    return baseline


def evaluate_candidate(
    cycles: dict[int, dict[str, dict[str, object]]],
    cycle_id: int,
    baseline: str,
    candidate: dict[str, object],
    window: int,
    tx_duration_s: float,
    q_min_s: float,
    gamma: float,
    rho: float,
    fixed_guard_s: float,
    control_overhead_s: float,
    lambda_update: float,
    lambda_max_delay: float,
    interval_bound_s: float,
    packet_demands: dict[int, list[dict[str, object]]] | None,
    processing_time_s: float,
    infeasible_packet_penalty_s: float,
) -> dict[str, object]:
    opp_by_id = cycles[cycle_id]
    slots = candidate["slots"]  # type: ignore[assignment]
    guard_mode = guard_mode_for_baseline(baseline)

    histories = {
        link_id: sched.residual_history(cycles, cycle_id, link_id, window)
        for link_id in opp_by_id
    }
    centers = {link_id: sched.residual_center(vals) for link_id, vals in histories.items()}
    tilde_delay: dict[str, float] = {}
    for link_id, opp in opp_by_id.items():
        nominal = float(opp["nominal_delay_s"])
        if guard_mode in {"nominal", "fixed_guard"}:
            tilde_delay[link_id] = nominal
        else:
            tilde_delay[link_id] = nominal + centers[link_id]

    guards: dict[tuple[str, str], float] = {}
    fallback_flags: list[int] = []
    guard_values: list[float] = []
    for left_id, left in opp_by_id.items():
        for right_id, right in opp_by_id.items():
            if left_id == right_id or not sched.conflicts(left, right):
                continue
            q_tail, q_cov, q_final, fallback = sched.guard_value(
                guard_mode,
                left_id,
                right_id,
                histories,
                centers,
                q_min_s,
                gamma,
                rho,
                fixed_guard_s,
            )
            guards[(left_id, right_id)] = q_final
            fallback_flags.append(int(fallback))
            guard_values.append(q_final)

    sep = sched.compute_pair_matrices(slots, opp_by_id, tilde_delay, guards, tx_duration_s)
    if baseline == "full_rc_mac_equal_slot":
        starts, frame_length_s = sched.schedule_equal_slots(slots, sep, tx_duration_s)
    else:
        starts, frame_length_s = sched.schedule_variable_slots(slots, sep, tx_duration_s)

    finite_frame = math.isfinite(frame_length_s) and frame_length_s > 0.0
    bound_ok = interval_bound_s <= 0.0 or frame_length_s <= interval_bound_s
    feasible = bool(finite_frame and bound_ok)
    if not feasible:
        return {
            "candidate_id": candidate["candidate_id"],
            "candidate_source": candidate["candidate_source"],
            "feasible": 0,
            "objective": math.inf,
            "frame_length_s": frame_length_s,
        }

    slot_start_by_opp = {
        opp_id: start for slot, start in zip(slots, starts) for opp_id in slot
    }
    update_interval_s = control_overhead_s + frame_length_s
    raw_packets = (
        packet_demands.get(cycle_id, []) if packet_demands is not None else fallback_opportunity_packets(opp_by_id)
    )
    if packet_demands is not None:
        packets = sorted(
            raw_packets,
            key=lambda packet: (
                float(packet.get("generation_offset_s", 0.0)),
                str(packet.get("packet_id", "")),
            ),
        )
    else:
        packets = raw_packets
    packet_delays: list[float] = []
    service_waits: list[float] = []
    link_queue_waits: list[float] = []
    weighted_delay_sum = 0.0
    weight_sum = 0.0
    infeasible_packets = 0
    route_hops: list[int] = []
    link_next_available_s: dict[str, float] = {}

    def next_repetition(base_start: float, earliest: float) -> float:
        if earliest <= base_start:
            return base_start
        periods = math.ceil((earliest - base_start) / update_interval_s)
        return base_start + periods * update_interval_s

    for packet in packets:
        ready_time = float(packet.get("generation_offset_s", 0.0))
        generation_offset = ready_time
        route_links = list(packet.get("route_links", []))
        route_hops.append(len(route_links))
        feasible_packet = True
        for link_id in route_links:
            if link_id not in slot_start_by_opp or link_id not in tilde_delay:
                feasible_packet = False
                break
            base_start = control_overhead_s + float(slot_start_by_opp[link_id])
            earliest = ready_time + processing_time_s
            no_queue_start = next_repetition(base_start, earliest)
            service_ready = max(earliest, link_next_available_s.get(link_id, base_start))
            tx_start = next_repetition(base_start, service_ready)
            service_waits.append(max(0.0, tx_start - earliest))
            link_queue_waits.append(max(0.0, tx_start - no_queue_start))
            link_next_available_s[link_id] = tx_start + update_interval_s
            ready_time = tx_start + tx_duration_s + tilde_delay[link_id]
        weight = float(packet.get("weight", 1.0))
        if feasible_packet:
            delay = ready_time - generation_offset
        else:
            infeasible_packets += 1
            delay = infeasible_packet_penalty_s
        packet_delays.append(delay)
        weighted_delay_sum += weight * delay
        weight_sum += weight

    mean_delay = weighted_delay_sum / weight_sum if weight_sum > 0 else 0.0
    max_delay = max(packet_delays) if packet_delays else 0.0
    p95_delay = quantile(packet_delays, 0.95)
    packet_count = len(packets)
    infeasible_packet_rate = infeasible_packets / packet_count if packet_count else 0.0
    mean_hop_count = mean(route_hops) if route_hops else 0.0
    objective = (
        mean_delay
        + lambda_max_delay * max_delay
        + lambda_update * update_interval_s
        + infeasible_packets * infeasible_packet_penalty_s
    )

    collisions, checks, cross_collisions, cross_checks = sched.evaluate_collisions(
        slots, starts, frame_length_s, opp_by_id, tx_duration_s
    )
    total_tx = len(opp_by_id) * tx_duration_s
    return {
        "candidate_id": candidate["candidate_id"],
        "candidate_source": candidate["candidate_source"],
        "feasible": 1,
        "objective": objective,
        "slot_count": len(slots),
        "opportunity_count": len(opp_by_id),
        "frame_length_s": frame_length_s,
        "update_interval_s": update_interval_s,
        "mean_packet_delay_s": mean_delay,
        "p95_packet_delay_s": p95_delay,
        "max_packet_delay_s": max_delay,
        "packet_count": packet_count,
        "infeasible_packet_count": infeasible_packets,
        "infeasible_packet_rate": infeasible_packet_rate,
        "mean_hop_count": mean_hop_count,
        "mean_service_wait_s": mean(service_waits) if service_waits else 0.0,
        "max_service_wait_s": max(service_waits) if service_waits else 0.0,
        "mean_link_queue_wait_s": mean(link_queue_waits) if link_queue_waits else 0.0,
        "max_link_queue_wait_s": max(link_queue_waits) if link_queue_waits else 0.0,
        "collision_checks": checks,
        "collisions": collisions,
        "collision_rate": collisions / checks if checks else 0.0,
        "cross_frame_checks": cross_checks,
        "cross_frame_collisions": cross_collisions,
        "cross_frame_collision_rate": cross_collisions / cross_checks if cross_checks else 0.0,
        "channel_utilization": total_tx / frame_length_s if frame_length_s > 0 else math.nan,
        "fallback_rate": mean(fallback_flags) if fallback_flags else 0.0,
        "mean_guard_s": mean(guard_values) if guard_values else 0.0,
        "max_guard_s": max(guard_values) if guard_values else 0.0,
    }


def evaluate_cycle(
    cycles: dict[int, dict[str, dict[str, object]]],
    cycle_id: int,
    baseline: str,
    window: int,
    tx_duration_s: float,
    q_min_s: float,
    gamma: float,
    rho: float,
    fixed_guard_s: float,
    control_overhead_s: float,
    lambda_update: float,
    lambda_max_delay: float,
    interval_bound_s: float,
    max_candidates: int,
    packet_demands: dict[int, list[dict[str, object]]] | None = None,
    processing_time_s: float = 0.0,
    infeasible_packet_penalty_s: float = 1000.0,
) -> dict[str, object]:
    opp_by_id = cycles[cycle_id]
    if baseline == "full_rc_mac_one_opportunity":
        candidates = generate_one_opportunity_candidates(opp_by_id, max_candidates)
    else:
        candidates = generate_reusable_candidates(opp_by_id, max_candidates)
    if not candidates:
        raise ValueError(f"no candidates for cycle {cycle_id}")

    evaluated = [
        evaluate_candidate(
            cycles,
            cycle_id,
            baseline,
            candidate,
            window,
            tx_duration_s,
            q_min_s,
            gamma,
            rho,
            fixed_guard_s,
            control_overhead_s,
            lambda_update,
            lambda_max_delay,
            interval_bound_s,
            packet_demands,
            processing_time_s,
            infeasible_packet_penalty_s,
        )
        for candidate in candidates
    ]
    feasible = [row for row in evaluated if int(row.get("feasible", 0)) == 1]
    if feasible:
        best = min(feasible, key=lambda row: (float(row["objective"]), float(row["frame_length_s"])))
    else:
        best = min(evaluated, key=lambda row: float(row.get("frame_length_s", math.inf)))

    return {
        "cycle_id": cycle_id,
        "baseline": baseline,
        "candidate_count": len(candidates),
        "feasible_candidate_count": len(feasible),
        "selected_candidate_id": best.get("candidate_id", ""),
        "selected_candidate_source": best.get("candidate_source", ""),
        **best,
    }


def summarize(values: list[float]) -> dict[str, float]:
    vals = finite(values)
    if not vals:
        return {"mean": math.nan, "p95": math.nan, "max": math.nan}
    return {"mean": mean(vals), "p95": quantile(vals, 0.95), "max": max(vals)}


def aggregate(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    by_baseline: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        by_baseline[str(row["baseline"])].append(row)

    out: list[dict[str, object]] = []
    for baseline in BASELINES:
        items = by_baseline.get(baseline, [])
        if not items:
            continue
        record: dict[str, object] = {"baseline": baseline, "cycle_count": len(items)}
        for key in [
            "candidate_count",
            "feasible_candidate_count",
            "objective",
            "frame_length_s",
            "update_interval_s",
            "mean_packet_delay_s",
            "p95_packet_delay_s",
            "max_packet_delay_s",
            "packet_count",
            "infeasible_packet_count",
            "infeasible_packet_rate",
            "mean_hop_count",
            "mean_service_wait_s",
            "max_service_wait_s",
            "mean_link_queue_wait_s",
            "max_link_queue_wait_s",
            "collision_rate",
            "cross_frame_collision_rate",
            "channel_utilization",
            "fallback_rate",
            "mean_guard_s",
            "max_guard_s",
        ]:
            values = [float(item.get(key, math.nan)) for item in items]
            s = summarize(values)
            record[f"{key}_mean"] = s["mean"]
            record[f"{key}_p95"] = s["p95"]
            record[f"{key}_max"] = s["max"]
        record["infeasible_cycle_rate"] = mean(
            [1.0 if int(item.get("feasible_candidate_count", 0)) == 0 else 0.0 for item in items]
        )
        out.append(record)

    nominal = next((row for row in out if row["baseline"] == "nominal"), None)
    if nominal:
        nominal_frame = float(nominal["frame_length_s_mean"])
        nominal_obj = float(nominal["objective_mean"])
        for row in out:
            row["mean_frame_overhead_vs_nominal_s"] = float(row["frame_length_s_mean"]) - nominal_frame
            row["objective_delta_vs_nominal"] = float(row["objective_mean"]) - nominal_obj
    return out


def choose_cycle_ids(
    cycles: dict[int, dict[str, dict[str, object]]],
    window: int,
    cycle_stride: int,
    max_eval_cycles: int,
) -> list[int]:
    cycle_ids = sorted(cycles)
    if not cycle_ids:
        return []
    eval_ids = [c for c in cycle_ids if c >= min(cycle_ids) + window]
    if cycle_stride > 1:
        eval_ids = eval_ids[::cycle_stride]
    if max_eval_cycles > 0:
        eval_ids = eval_ids[:max_eval_cycles]
    return eval_ids


def main() -> int:
    parser = argparse.ArgumentParser(description="Bounded RC-FTM / RC-PDM candidate-frame evaluator.")
    parser.add_argument("--cycle-trace", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--window", type=int, default=5)
    parser.add_argument("--tx-duration-s", type=float, default=0.3)
    parser.add_argument("--q-min-s", type=float, default=0.002)
    parser.add_argument("--gamma", type=float, default=1.2)
    parser.add_argument("--rho", type=float, default=1.0)
    parser.add_argument("--fixed-guard-s", type=float, default=0.02)
    parser.add_argument("--control-overhead-s", type=float, default=1.0)
    parser.add_argument("--lambda-update", type=float, default=1.0)
    parser.add_argument("--lambda-max-delay", type=float, default=0.1)
    parser.add_argument("--interval-bound-s", type=float, default=0.0)
    parser.add_argument("--max-candidates", type=int, default=8)
    parser.add_argument("--cycle-stride", type=int, default=1)
    parser.add_argument("--max-eval-cycles", type=int, default=0)
    parser.add_argument("--packet-demand", type=Path, default=None)
    parser.add_argument("--processing-time-s", type=float, default=0.0)
    parser.add_argument("--infeasible-packet-penalty-s", type=float, default=1000.0)
    args = parser.parse_args()

    cycles = sched.load_cycle_trace(args.cycle_trace)
    packet_demands = parse_packet_demand(args.packet_demand) if args.packet_demand else None
    eval_cycle_ids = choose_cycle_ids(cycles, args.window, args.cycle_stride, args.max_eval_cycles)
    if not eval_cycle_ids:
        raise SystemExit("no evaluation cycles selected")

    start = time.perf_counter()
    cycle_rows: list[dict[str, object]] = []
    for cycle_id in eval_cycle_ids:
        for baseline in BASELINES:
            cycle_rows.append(
                evaluate_cycle(
                    cycles,
                    cycle_id,
                    baseline,
                    args.window,
                    args.tx_duration_s,
                    args.q_min_s,
                    args.gamma,
                    args.rho,
                    args.fixed_guard_s,
                    args.control_overhead_s,
                    args.lambda_update,
                    args.lambda_max_delay,
                    args.interval_bound_s,
                    args.max_candidates,
                    packet_demands,
                    args.processing_time_s,
                    args.infeasible_packet_penalty_s,
                )
            )
    runtime_ms = (time.perf_counter() - start) * 1000.0
    summary = aggregate(cycle_rows)
    for row in summary:
        row["candidate_eval_runtime_ms_total"] = runtime_ms

    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.output_dir / "candidate_frame_cycle_metrics.csv", cycle_rows)
    write_csv(args.output_dir / "candidate_frame_summary_metrics.csv", summary)
    meta = {
        "cycle_trace": str(args.cycle_trace),
        "output_dir": str(args.output_dir),
        "input_cycle_count": len(cycles),
        "evaluated_cycle_count": len(eval_cycle_ids),
        "cycle_stride": args.cycle_stride,
        "max_eval_cycles": args.max_eval_cycles,
        "max_candidates": args.max_candidates,
        "window": args.window,
        "tx_duration_s": args.tx_duration_s,
        "q_min_s": args.q_min_s,
        "gamma": args.gamma,
        "rho": args.rho,
        "fixed_guard_s": args.fixed_guard_s,
        "control_overhead_s": args.control_overhead_s,
        "lambda_update": args.lambda_update,
        "lambda_max_delay": args.lambda_max_delay,
        "interval_bound_s": args.interval_bound_s,
        "packet_demand": str(args.packet_demand) if args.packet_demand else None,
        "packet_demand_mode": "explicit" if packet_demands is not None else "opportunity_proxy",
        "processing_time_s": args.processing_time_s,
        "infeasible_packet_penalty_s": args.infeasible_packet_penalty_s,
        "baselines": BASELINES,
        "candidate_eval_runtime_ms_total": runtime_ms,
        "summary": summary,
        "note": (
            "Bounded candidate-frame evaluator using explicit packet-demand route chains."
            if packet_demands is not None
            else "Bounded candidate-frame evaluator using one-packet-per-opportunity fallback demand."
        ),
    }
    with (args.output_dir / "candidate_frame_eval_summary.json").open("w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
