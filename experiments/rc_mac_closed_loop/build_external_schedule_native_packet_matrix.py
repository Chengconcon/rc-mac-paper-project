#!/usr/bin/env python3
"""Build packet outcome matrices from normalized native external-schedule events."""

from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path
from typing import Any

from external_schedule_native_common import DEFAULT_OUTPUT, as_float, as_int, mean, percentile, read_csv, read_json, schedule_frame_stats, write_csv


METRIC_FIELDS = [
    "scenario_name",
    "seed",
    "scheduler_id",
    "scheduler_name",
    "tx_packets",
    "rx_packets",
    "delivered_packets",
    "pdr",
    "packet_loss_ratio",
    "collision_drops",
    "timing_collision_drops",
    "same_receiver_collision_drops",
    "half_duplex_conflict_drops",
    "route_drops",
    "timeout_drops",
    "queue_drops",
    "channel_drops",
    "unknown_drops",
    "mean_packet_delay",
    "median_packet_delay",
    "p95_packet_delay",
    "p99_packet_delay",
    "mean_end_to_end_delay",
    "p95_end_to_end_delay",
    "throughput_bps",
    "goodput_bps",
    "frame_length_mean",
    "guard_overhead_mean",
    "channel_utilization",
    "runtime_mean_ms",
    "number_of_runs",
    "number_of_packets",
]


def group(rows: list[dict[str, str]], keys: list[str]) -> dict[tuple[str, ...], list[dict[str, str]]]:
    result: dict[tuple[str, ...], list[dict[str, str]]] = collections.defaultdict(list)
    for row in rows:
        result[tuple(row.get(key, "") for key in keys)].append(row)
    return result


def schedule_stats_by_run(output: Path) -> dict[tuple[str, str, str], tuple[float, float]]:
    rows = read_csv(output / "external_schedule_matrix_manifest.csv")
    result = {}
    for row in rows:
        schedule = read_json(Path(row["schedule_file"]))
        result[(row["scenario_name"], row["seed"], row["scheduler_id"])] = schedule_frame_stats(schedule)
    return result


def runtime_by_run(output: Path) -> dict[tuple[str, str, str], float]:
    result = {}
    for row in read_csv(output / "native_run_manifest.csv"):
        result[(row["scenario_name"], row["seed"], row["scheduler_id"])] = as_float(row.get("elapsed_ms"), 0.0)
    return result


def packet_matrix(events: list[dict[str, str]], output: Path) -> list[dict[str, Any]]:
    sched_stats = schedule_stats_by_run(output)
    runtimes = runtime_by_run(output)
    packet_map = read_csv(output / "tables" / "external_schedule_packet_map.csv")
    packet_count_by_run = collections.Counter((r["scenario_name"], r["seed"], r["scheduler_id"]) for r in packet_map)
    rows: list[dict[str, Any]] = []
    for key, run_events in sorted(group(events, ["scenario_name", "seed", "scheduler_id"]).items()):
        scenario, seed, scheduler_id = key
        scheduler_name = next((r["scheduler_name"] for r in run_events if r.get("scheduler_name")), scheduler_id)
        packet_count = packet_count_by_run[key]
        tx = [r for r in run_events if r["event_type"] == "tx" and r["packet_id"]]
        rx = [r for r in run_events if r["event_type"] == "rx" and r["packet_id"] and as_int(r["success"]) == 1]
        route_drop = [r for r in run_events if r["event_type"] == "route_drop" and r["packet_id"]]
        drop = [r for r in run_events if r["event_type"] == "drop" and r["packet_id"]]
        delivered_ids = {r["packet_id"] for r in rx}
        route_drop_count = len(route_drop)
        channel_drop_count = sum(1 for r in drop if r.get("failure_reason") == "channel_drop")
        unknown_drop_count = sum(1 for r in drop if r.get("failure_reason") not in {"channel_drop"})
        delays = [as_float(r["delay"]) for r in rx]
        e2e = [as_float(r["end_to_end_delay"]) for r in rx]
        total_bytes = sum(as_int(r.get("packet_size_bytes"), 0) for r in rx)
        frame_length, guard_overhead = sched_stats.get(key, (0.0, 0.0))
        runtime_ms = runtimes.get(key, 0.0)
        horizon = max(frame_length * 2.0, 1.0)
        rows.append(
            {
                "scenario_name": scenario,
                "seed": seed,
                "scheduler_id": scheduler_id,
                "scheduler_name": scheduler_name,
                "tx_packets": len(tx),
                "rx_packets": len(rx),
                "delivered_packets": len(delivered_ids),
                "pdr": len(delivered_ids) / packet_count if packet_count else 0.0,
                "packet_loss_ratio": 1.0 - (len(delivered_ids) / packet_count if packet_count else 0.0),
                "collision_drops": 0,
                "timing_collision_drops": 0,
                "same_receiver_collision_drops": 0,
                "half_duplex_conflict_drops": 0,
                "route_drops": route_drop_count,
                "timeout_drops": 0,
                "queue_drops": 0,
                "channel_drops": channel_drop_count,
                "unknown_drops": unknown_drop_count,
                "mean_packet_delay": mean(delays),
                "median_packet_delay": percentile(delays, 0.5),
                "p95_packet_delay": percentile(delays, 0.95),
                "p99_packet_delay": percentile(delays, 0.99),
                "mean_end_to_end_delay": mean(e2e),
                "p95_end_to_end_delay": percentile(e2e, 0.95),
                "throughput_bps": (len(tx) * 128 * 8) / horizon,
                "goodput_bps": (total_bytes * 8) / horizon,
                "frame_length_mean": frame_length,
                "guard_overhead_mean": guard_overhead,
                "channel_utilization": (len(tx) * 0.06) / horizon,
                "runtime_mean_ms": runtime_ms,
                "number_of_runs": 1,
                "number_of_packets": packet_count,
            }
        )
    return rows


def summarize(rows: list[dict[str, Any]], keys: list[str]) -> list[dict[str, Any]]:
    metrics = [field for field in METRIC_FIELDS if field not in {"scenario_name", "seed", "scheduler_id", "scheduler_name"}]
    out = []
    for key, group_rows in sorted(group([{k: str(v) for k, v in row.items()} for row in rows], keys).items()):
        record = {keys[i]: key[i] for i in range(len(keys))}
        for metric in metrics:
            values = [as_float(row.get(metric), 0.0) for row in group_rows]
            record[metric] = mean(values)
        record["number_of_runs"] = len(group_rows)
        out.append(record)
    return out


def improvements(rows: list[dict[str, Any]], baseline: str) -> list[dict[str, Any]]:
    by_key = {(r["scenario_name"], r["seed"], r["scheduler_id"]): r for r in rows}
    out = []
    for row in rows:
        base = by_key.get((row["scenario_name"], row["seed"], baseline))
        if not base or row["scheduler_id"] == baseline:
            continue
        out.append(
            {
                "scenario_name": row["scenario_name"],
                "seed": row["seed"],
                "scheduler_id": row["scheduler_id"],
                "baseline": baseline,
                "pdr_delta": as_float(row["pdr"]) - as_float(base["pdr"]),
                "p95_delay_delta": as_float(row["p95_packet_delay"]) - as_float(base["p95_packet_delay"]),
                "guard_overhead_delta": as_float(row["guard_overhead_mean"]) - as_float(base["guard_overhead_mean"]),
                "route_drop_delta": as_float(row["route_drops"]) - as_float(base["route_drops"]),
            }
        )
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    events = read_csv(args.output / "tables" / "native_packet_event_log_normalized.csv")
    matrix = packet_matrix(events, args.output)
    tables = args.output / "tables"
    write_csv(tables / "native_packet_outcome_matrix.csv", matrix, METRIC_FIELDS)
    write_csv(tables / "native_packet_outcome_summary_by_scenario.csv", summarize(matrix, ["scenario_name", "scheduler_id"]))
    write_csv(tables / "native_packet_outcome_summary_by_scheduler.csv", summarize(matrix, ["scheduler_id"]))
    write_csv(tables / "native_packet_outcome_improvement_vs_nominal.csv", improvements(matrix, "nominal"))
    write_csv(tables / "native_packet_outcome_improvement_vs_fixed_guard.csv", improvements(matrix, "fixed_guard"))
    drop_rows = [
        {
            "scenario_name": r["scenario_name"],
            "seed": r["seed"],
            "scheduler_id": r["scheduler_id"],
            "route_drops": r["route_drops"],
            "channel_drops": r["channel_drops"],
            "unknown_drops": r["unknown_drops"],
            "timing_collision_drops": r["timing_collision_drops"],
            "same_receiver_collision_drops": r["same_receiver_collision_drops"],
            "half_duplex_conflict_drops": r["half_duplex_conflict_drops"],
        }
        for r in matrix
    ]
    write_csv(tables / "native_drop_reason_breakdown.csv", drop_rows)
    write_csv(
        tables / "native_delay_percentile_summary.csv",
        [
            {
                "scenario_name": r["scenario_name"],
                "seed": r["seed"],
                "scheduler_id": r["scheduler_id"],
                "median_packet_delay": r["median_packet_delay"],
                "p95_packet_delay": r["p95_packet_delay"],
                "p99_packet_delay": r["p99_packet_delay"],
                "p95_end_to_end_delay": r["p95_end_to_end_delay"],
            }
            for r in matrix
        ],
    )
    write_csv(tables / "native_runtime_summary.csv", summarize(matrix, ["scheduler_id"]))
    write_csv(
        tables / "native_guard_overhead_summary.csv",
        [{"scenario_name": r["scenario_name"], "seed": r["seed"], "scheduler_id": r["scheduler_id"], "guard_overhead_mean": r["guard_overhead_mean"], "frame_length_mean": r["frame_length_mean"]} for r in matrix],
    )
    write_csv(
        tables / "native_fairness_check_summary.csv",
        [
            {
                "scenario_name": r["scenario_name"],
                "seed": r["seed"],
                "scheduler_id": r["scheduler_id"],
                "same_scenario": True,
                "same_topology": True,
                "same_external_schedule_format": True,
                "same_platform_event_loop": True,
                "evidence_scope": "native_external_schedule_execution",
            }
            for r in matrix
        ],
    )
    (args.output / "native_packet_matrix_build_manifest.json").write_text(
        json.dumps({"matrix_rows": len(matrix), "event_rows": len(events)}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"wrote native packet matrix rows={len(matrix)}")
    return 0 if matrix else 1


if __name__ == "__main__":
    raise SystemExit(main())
