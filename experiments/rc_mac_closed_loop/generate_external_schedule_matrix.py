#!/usr/bin/env python3
"""Generate paper-side external schedules for native NS3-Bellhop execution."""

from __future__ import annotations

import argparse
import hashlib
import math
import random
from pathlib import Path
from typing import Any

from external_schedule_native_common import (
    DEFAULT_OUTPUT,
    NODE_POSITIONS,
    PACKET_SIZE_BYTES,
    SCENARIO_CONFIG,
    SCHEDULERS,
    SLOT_DURATION_SECONDS,
    TIER1_SCENARIOS,
    TIER2_SCENARIOS,
    TX_DURATION_SECONDS,
    WORKLOADS,
    node_name,
    relpath,
    repo_root_from,
    write_csv,
    write_json,
)


def stable_seed(*parts: object) -> int:
    digest = hashlib.sha256("|".join(str(part) for part in parts).encode("utf-8")).hexdigest()
    return int(digest[:12], 16)


def pair_for(route: list[int]) -> list[int]:
    return [route[0], route[-1]]


def direct_pairs_for(indices: set[int]) -> list[list[int]]:
    pairs: list[list[int]] = []
    for index in indices:
        route = WORKLOADS[index]["direct"]
        pairs.append(pair_for(route))
        pairs.append([route[-1], route[0]])
    return pairs


def unique_pairs(pairs: list[list[int]]) -> list[list[int]]:
    seen: set[tuple[int, int]] = set()
    out: list[list[int]] = []
    for pair in pairs:
        key = (pair[0], pair[1])
        if key not in seen:
            seen.add(key)
            out.append(pair)
    return out


def scenario_config_for(scenario: str, residual_risk_scale: float | None = None) -> dict[str, Any]:
    conf = dict(SCENARIO_CONFIG[scenario])
    conf["risky_indices"] = set(conf["risky_indices"])
    conf["topology_pairs"] = [list(pair) for pair in conf["topology_pairs"]]
    if residual_risk_scale is None:
        return conf

    scale = float(residual_risk_scale)
    if scale <= 0.0:
        risky: set[int] = set()
        topology = unique_pairs(conf["topology_pairs"] + direct_pairs_for({0, 4, 5}))
    elif scale <= 0.5:
        risky = {0}
        topology = unique_pairs(conf["topology_pairs"] + direct_pairs_for({4, 5}))
    elif scale <= 1.0:
        risky = {0, 4}
        topology = unique_pairs(conf["topology_pairs"] + direct_pairs_for({5}))
    else:
        risky = {0, 4, 5}
        topology = [pair for pair in conf["topology_pairs"] if pair not in direct_pairs_for({0, 4, 5})]
    conf["risky_indices"] = risky
    conf["topology_pairs"] = topology
    conf["risk"] = max(0.02, min(0.98, float(SCENARIO_CONFIG[scenario]["risk"]) * max(scale, 0.1)))
    conf["snr_offset"] = float(conf["snr_offset"]) - max(0.0, scale - 1.0) * 1.5
    return conf


def route_for(
    scenario: str,
    scheduler_id: str,
    workload_index: int,
    seed: int,
    conf: dict[str, Any] | None = None,
    occurrence: int = 0,
) -> tuple[list[int], str]:
    conf = conf or scenario_config_for(scenario)
    base_index = workload_index % len(WORKLOADS)
    workload = WORKLOADS[base_index]
    risky = base_index in conf["risky_indices"]
    mode = SCHEDULERS[scheduler_id]["route_mode"]
    if scenario == "aligned_benign" and mode != "rand_rafo":
        return workload["direct"], "direct_aligned"
    if mode == "safe" or mode == "full":
        return workload["safe"], "stable_relay" if len(workload["safe"]) > 2 else "direct_safe"
    if mode == "tail":
        if risky and (workload_index + seed) % 3 == 0:
            return workload["direct"], "tail_direct_residual_miss"
        return workload["safe"], "tail_guarded_relay" if len(workload["safe"]) > 2 else "tail_direct_safe"
    if mode == "covariance":
        if risky and (workload_index + seed) % 2 == 0:
            return workload["direct"], "covariance_direct_variance_miss"
        return workload["safe"], "covariance_relay" if len(workload["safe"]) > 2 else "covariance_direct_safe"
    if mode == "quality":
        if risky:
            return workload["safe"], "link_quality_available_relay" if len(workload["safe"]) > 2 else "link_quality_direct_available"
        return workload["direct"], "link_quality_direct_available"
    if mode == "lq_ps":
        if risky:
            return workload["safe"], "lq_ps_available_relay" if len(workload["safe"]) > 2 else "lq_ps_direct_available"
        return workload["direct"], "lq_ps_direct_available"
    if mode == "rand_rafo":
        if scenario == "aligned_benign":
            return workload["direct"], "rand_aligned_direct"
        rng = random.Random(stable_seed("rand_rafo_route", scenario, seed, workload_index, occurrence))
        candidates = [workload["safe"]]
        if workload["direct"] != workload["safe"]:
            candidates.append(workload["direct"])
        selected = rng.choice(candidates)
        if selected == workload["safe"]:
            return selected, "rand_candidate_safe" if len(selected) > 2 else "rand_candidate_direct_safe"
        return selected, "rand_candidate_direct_risky" if risky else "rand_candidate_direct_available"
    return workload["direct"], "nominal_direct"


def risk_score(
    scenario: str,
    scheduler_id: str,
    workload_index: int,
    seed: int,
    conf: dict[str, Any] | None = None,
) -> float:
    conf = conf or scenario_config_for(scenario)
    base = float(conf["risk"])
    scale = float(SCHEDULERS[scheduler_id]["risk_scale"])
    wobble = 0.015 * ((seed + workload_index) % 5)
    return round(base * scale + wobble, 6)


def distance_m(route_a: int, route_b: int) -> float:
    a = NODE_POSITIONS[route_a]
    b = NODE_POSITIONS[route_b]
    return math.sqrt(sum((float(a[i]) - float(b[i])) ** 2 for i in range(3)))


def slot_duration_for(scheduler_id: str, tx: int, rx: int, conf: dict[str, Any]) -> float:
    mode = SCHEDULERS[scheduler_id]["route_mode"]
    if mode != "lq_ps":
        return SLOT_DURATION_SECONDS
    propagation = distance_m(tx, rx) / float(conf["speed"])
    return round(max(0.18, TX_DURATION_SECONDS + propagation + 0.025), 6)


def ordered_workload_indices(scenario: str, scheduler_id: str, seed: int, offered_per_frame: int) -> list[int]:
    indices = list(range(offered_per_frame))
    mode = SCHEDULERS[scheduler_id]["route_mode"]
    if mode == "lq_ps":
        return sorted(
            indices,
            key=lambda idx: (
                len(WORKLOADS[idx % len(WORKLOADS)]["direct"]),
                distance_m(WORKLOADS[idx % len(WORKLOADS)]["direct"][0], WORKLOADS[idx % len(WORKLOADS)]["direct"][-1]),
                idx,
            ),
        )
    if mode == "rand_rafo":
        rng = random.Random(stable_seed("rand_rafo_order", scenario, scheduler_id, seed, offered_per_frame))
        rng.shuffle(indices)
    return indices


def build_schedule(
    root: Path,
    output_dir: Path,
    scenario: str,
    scheduler_id: str,
    seed: int,
    scenario_config: dict[str, Any] | None = None,
    offered_per_frame: int | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    scheduler = SCHEDULERS[scheduler_id]
    conf = scenario_config or scenario_config_for(scenario)
    offered = offered_per_frame or len(WORKLOADS)
    schedule_id = f"{scenario}_seed_{seed:04d}_{scheduler_id}"
    frame_slots: list[dict[str, Any]] = []
    packet_rows: list[dict[str, Any]] = []
    guard_total = float(scheduler["guard"])
    guard_before = guard_total / 2.0
    guard_after = guard_total / 2.0
    cursor = 0.0
    slot_index = 0
    original_index = 0
    for frame_index in range(2):
        slots: list[dict[str, Any]] = []
        frame_start = frame_index * 8.0
        for occurrence, workload_index in enumerate(ordered_workload_indices(scenario, scheduler_id, seed + frame_index * 1000, offered)):
            workload = WORKLOADS[workload_index % len(WORKLOADS)]
            route, route_choice = route_for(scenario, scheduler_id, workload_index, seed, conf, occurrence)
            original_packet_id = f"pkt_{frame_index:02d}_{original_index:03d}"
            for hop_index in range(len(route) - 1):
                tx = route[hop_index]
                rx = route[hop_index + 1]
                packet_id = f"{original_packet_id}_hop{hop_index}"
                slot_id = f"slot_{slot_index:04d}"
                slot_duration = slot_duration_for(scheduler_id, tx, rx, conf)
                reuse_group = f"g{(workload_index + hop_index) % 3}"
                if scheduler["route_mode"] == "rand_rafo":
                    reuse_group = f"g{random.Random(stable_seed('rand_rafo_reuse', scenario, seed, slot_index)).randrange(3)}"
                packet = {
                    "packet_id": packet_id,
                    "flow_id": f"flow_{workload['src']}_{workload['dst']}",
                    "src": node_name(workload["src"]),
                    "dst": node_name(workload["dst"]),
                    "relay_path": [node_name(n) for n in route],
                    "tx_node": node_name(tx),
                    "rx_node": node_name(rx),
                    "packet_size_bytes": PACKET_SIZE_BYTES,
                    "metadata": {
                        "original_packet_id": original_packet_id,
                        "hop_index": hop_index,
                        "relay_path": [node_name(n) for n in route],
                        "risk_score": risk_score(scenario, scheduler_id, workload_index, seed, conf),
                        "guard_used": guard_total,
                        "route_choice": route_choice,
                        "scheduler_id": scheduler_id,
                        "scenario_name": scenario,
                        "seed": seed,
                    },
                }
                slots.append(
                    {
                        "slot_id": slot_id,
                        "start_time": round(cursor, 6),
                        "duration": slot_duration,
                        "guard_before": guard_before,
                        "guard_after": guard_after,
                        "reuse_group": reuse_group,
                        "packets": [packet],
                    }
                )
                packet_rows.append(
                    {
                        "scenario_name": scenario,
                        "seed": seed,
                        "scheduler_id": scheduler_id,
                        "schedule_id": schedule_id,
                        "frame_id": f"frame_{frame_index:04d}",
                        "slot_id": slot_id,
                        "packet_id": packet_id,
                        "original_packet_id": original_packet_id,
                        "hop_index": hop_index,
                        "relay_path": ">".join(node_name(n) for n in route),
                        "route_choice": route_choice,
                        "guard_used": guard_total,
                        "risk_score": risk_score(scenario, scheduler_id, workload_index, seed, conf),
                    }
                )
                cursor += slot_duration + guard_total
                slot_index += 1
            original_index += 1
        frame_duration = max(cursor, SLOT_DURATION_SECONDS)
        frame_slots.append(
            {
                "frame_id": f"frame_{frame_index:04d}",
                "frame_start_time": frame_start,
                "frame_duration": round(frame_duration + 0.2, 6),
                "slots": slots,
            }
        )
        cursor = 0.0
    schedule = {
        "schedule_id": schedule_id,
        "time_unit": "s",
        "schedule_source": "paper_project_historical_residual_only",
        "scheduler_name": str(scheduler["name"]),
        "offered_original_packets_per_frame": offered,
        "frames": frame_slots,
    }
    return schedule, packet_rows


def build_scene(
    root: Path,
    output_dir: Path,
    scenario: str,
    scheduler_id: str,
    seed: int,
    schedule_path: Path,
    schedule: dict[str, Any],
    scenario_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    conf = scenario_config or scenario_config_for(scenario)
    rel_schedule = relpath(schedule_path, root)
    stats_file = output_dir / "native_runs" / scenario / f"seed_{seed:04d}" / f"{scheduler_id}_summary.csv"
    duration = max(float(frame["frame_start_time"]) + float(frame["frame_duration"]) for frame in schedule["frames"]) + 2.0
    nodes = []
    for node_id, pos in NODE_POSITIONS.items():
        nodes.append(
            {
                "id": node_id,
                "role": "sensor",
                "position": pos,
                "communication_range_m": 900.0,
                "mobility": {"model": "static"},
                "mac": {
                    "protocol": "external_schedule",
                    "external_schedule_file": rel_schedule,
                    "strict_schedule": True,
                    "emit_scheduler_events": True,
                },
                "routing": {"protocol": "static", "max_hops": 1},
            }
        )
    return {
        "simulation": {
            "duration": round(duration, 6),
            "scheduler": "virtual",
            "seed": 2026061800 + seed,
            "time_step_ms": 100,
        },
        "scenario_metadata": {
            "scenario_id": f"{scenario}_seed_{seed:04d}_{scheduler_id}",
            "name": f"{scenario}_{scheduler_id}",
            "version": "1.0.0",
            "project_tags": ["native_external_schedule", scenario, scheduler_id],
            "description": f"{conf['label']} native external schedule run for {scheduler['name'] if (scheduler := SCHEDULERS[scheduler_id]) else scheduler_id}.",
        },
        "nodes": nodes,
        "topology": {
            "deployment_type": "p2p",
            "logical_type": scenario,
            "pairs": conf["topology_pairs"],
        },
        "environment": {"boundary": {"surface": "calm", "bottom": "sand"}},
        "noise": {"composition": [{"type": "ambient_constant", "value_db": 45.0 - float(conf["snr_offset"])}]},
        "transmission": {
            "type": "simple",
            "params": {
                "propagation_speed_mps": float(conf["speed"]),
                "attenuation_db_per_km": 0.0,
                "source_level_db": 180.0,
            },
        },
        "measurement": {
            "engine_name": "default_measurement_engine",
            "outputs": ["first_arrival_delay", "multipath_profile", "received_level", "pseudo_range"],
            "noise_std": 0.0,
            "dr_noise_std": 0.0,
        },
        "output": {
            "trace": "ascii",
            "stats_file": relpath(stats_file, root),
            "archive_experiment": False,
        },
        "ui": {"theme": "ocean_tech", "enable_3d_view": False, "default_dashboard": "studio"},
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--tier", choices=["tier1", "tier2"], default="tier1")
    parser.add_argument("--seeds", type=int, default=0)
    parser.add_argument(
        "--scenario-ids",
        default="",
        help="Comma-separated scenario IDs. Empty means selected tier scenarios.",
    )
    parser.add_argument("--residual-risk-scale", type=float, default=None)
    parser.add_argument("--workloads-per-frame", type=int, default=0)
    parser.add_argument(
        "--scheduler-ids",
        default="",
        help="Comma-separated scheduler IDs. Empty means all configured schedulers.",
    )
    args = parser.parse_args()
    root = repo_root_from()
    scenarios = [item.strip() for item in args.scenario_ids.split(",") if item.strip()] or (TIER1_SCENARIOS if args.tier == "tier1" else TIER2_SCENARIOS)
    seed_count = args.seeds or (3 if args.tier == "tier1" else 5)
    scheduler_ids = [item.strip() for item in args.scheduler_ids.split(",") if item.strip()] or list(SCHEDULERS)
    unknown = [item for item in scheduler_ids if item not in SCHEDULERS]
    if unknown:
        raise ValueError(f"unknown scheduler IDs: {unknown}")
    matrix_root = args.output / "external_schedule_matrix"
    rows: list[dict[str, Any]] = []
    packet_map_rows: list[dict[str, Any]] = []
    for scenario in scenarios:
        conf = scenario_config_for(scenario, args.residual_risk_scale)
        for seed in range(1, seed_count + 1):
            run_dir = matrix_root / scenario / f"seed_{seed:04d}"
            for scheduler_id in scheduler_ids:
                schedule, packet_rows = build_schedule(
                    root,
                    args.output,
                    scenario,
                    scheduler_id,
                    seed,
                    scenario_config=conf,
                    offered_per_frame=args.workloads_per_frame or None,
                )
                schedule_path = run_dir / f"{scheduler_id}_schedule.json"
                scene_path = run_dir / f"{scheduler_id}_scene.json"
                scene = build_scene(root, args.output, scenario, scheduler_id, seed, schedule_path, schedule, scenario_config=conf)
                write_json(schedule_path, schedule)
                write_json(scene_path, scene)
                packet_map_rows.extend(packet_rows)
                rows.append(
                    {
                        "scenario_name": scenario,
                        "seed": seed,
                        "scheduler_id": scheduler_id,
                        "scheduler_name": SCHEDULERS[scheduler_id]["name"],
                        "scene_file": relpath(scene_path, root),
                        "schedule_file": relpath(schedule_path, root),
                        "packet_count": len(packet_rows),
                        "tier": args.tier,
                        "residual_risk_scale": "" if args.residual_risk_scale is None else args.residual_risk_scale,
                        "offered_original_packets_per_frame": args.workloads_per_frame or len(WORKLOADS),
                    }
                )
    write_csv(args.output / "external_schedule_matrix_manifest.csv", rows)
    write_csv(args.output / "tables" / "external_schedule_packet_map.csv", packet_map_rows)
    write_json(
        args.output / "external_schedule_generation_manifest.json",
        {
            "tier": args.tier,
            "scenarios": scenarios,
            "seed_count": seed_count,
            "scheduler_ids": scheduler_ids,
            "run_count": len(rows),
            "evidence_scope": "schedule_generation_uses_historical_residual_proxy_only",
            "tx_duration_s": TX_DURATION_SECONDS,
            "residual_risk_scale": args.residual_risk_scale,
            "offered_original_packets_per_frame": args.workloads_per_frame or len(WORKLOADS),
        },
    )
    print(f"generated {len(rows)} external schedule runs under {matrix_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
