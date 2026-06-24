#!/usr/bin/env python3
"""Generate paper-side external schedules for native NS3-Bellhop execution."""

from __future__ import annotations

import argparse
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


def route_for(scenario: str, scheduler_id: str, workload_index: int, seed: int) -> tuple[list[int], str]:
    conf = SCENARIO_CONFIG[scenario]
    workload = WORKLOADS[workload_index]
    risky = workload_index in conf["risky_indices"]
    mode = SCHEDULERS[scheduler_id]["route_mode"]
    if scenario == "aligned_benign":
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
    return workload["direct"], "nominal_direct"


def risk_score(scenario: str, scheduler_id: str, workload_index: int, seed: int) -> float:
    base = float(SCENARIO_CONFIG[scenario]["risk"])
    scale = float(SCHEDULERS[scheduler_id]["risk_scale"])
    wobble = 0.015 * ((seed + workload_index) % 5)
    return round(base * scale + wobble, 6)


def build_schedule(root: Path, output_dir: Path, scenario: str, scheduler_id: str, seed: int) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    scheduler = SCHEDULERS[scheduler_id]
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
        for local_workload_index, workload in enumerate(WORKLOADS):
            workload_index = local_workload_index
            route, route_choice = route_for(scenario, scheduler_id, workload_index, seed)
            original_packet_id = f"pkt_{frame_index:02d}_{original_index:03d}"
            for hop_index in range(len(route) - 1):
                tx = route[hop_index]
                rx = route[hop_index + 1]
                packet_id = f"{original_packet_id}_hop{hop_index}"
                slot_id = f"slot_{slot_index:04d}"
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
                        "risk_score": risk_score(scenario, scheduler_id, workload_index, seed),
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
                        "duration": SLOT_DURATION_SECONDS,
                        "guard_before": guard_before,
                        "guard_after": guard_after,
                        "reuse_group": f"g{(workload_index + hop_index) % 3}",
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
                        "risk_score": risk_score(scenario, scheduler_id, workload_index, seed),
                    }
                )
                cursor += SLOT_DURATION_SECONDS + guard_total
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
        "frames": frame_slots,
    }
    return schedule, packet_rows


def build_scene(root: Path, output_dir: Path, scenario: str, scheduler_id: str, seed: int, schedule_path: Path, schedule: dict[str, Any]) -> dict[str, Any]:
    conf = SCENARIO_CONFIG[scenario]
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
        "--scheduler-ids",
        default="",
        help="Comma-separated scheduler IDs. Empty means all configured schedulers.",
    )
    args = parser.parse_args()
    root = repo_root_from()
    scenarios = TIER1_SCENARIOS if args.tier == "tier1" else TIER2_SCENARIOS
    seed_count = args.seeds or (3 if args.tier == "tier1" else 5)
    scheduler_ids = [item.strip() for item in args.scheduler_ids.split(",") if item.strip()] or list(SCHEDULERS)
    unknown = [item for item in scheduler_ids if item not in SCHEDULERS]
    if unknown:
        raise ValueError(f"unknown scheduler IDs: {unknown}")
    matrix_root = args.output / "external_schedule_matrix"
    rows: list[dict[str, Any]] = []
    packet_map_rows: list[dict[str, Any]] = []
    for scenario in scenarios:
        for seed in range(1, seed_count + 1):
            run_dir = matrix_root / scenario / f"seed_{seed:04d}"
            for scheduler_id in scheduler_ids:
                schedule, packet_rows = build_schedule(root, args.output, scenario, scheduler_id, seed)
                schedule_path = run_dir / f"{scheduler_id}_schedule.json"
                scene_path = run_dir / f"{scheduler_id}_scene.json"
                scene = build_scene(root, args.output, scenario, scheduler_id, seed, schedule_path, schedule)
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
        },
    )
    print(f"generated {len(rows)} external schedule runs under {matrix_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
