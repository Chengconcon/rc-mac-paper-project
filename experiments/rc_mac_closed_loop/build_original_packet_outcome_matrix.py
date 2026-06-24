#!/usr/bin/env python3
"""Build original-packet delivery matrices from native external-schedule events."""

from __future__ import annotations

import argparse
import collections
from pathlib import Path
from typing import Any

from external_schedule_native_common import DEFAULT_OUTPUT, as_float, as_int, mean, percentile, read_csv, write_csv


RUN_KEYS = ["scenario_name", "seed", "scheduler_id"]
GROUP_KEYS = [*RUN_KEYS, "original_packet_id"]
FAILURE_EVENTS = {"route_drop", "drop", "timeout", "queue_drop", "channel_drop", "unknown_drop"}
REQUIRED_HOP_EVENTS = {"slot_admit", "tx", "rx", *FAILURE_EVENTS}

MATRIX_FIELDS = [
    "scenario_name",
    "seed",
    "scheduler_id",
    "scheduler_name",
    "offered_original_packets",
    "delivered_original_packets",
    "failed_original_packets",
    "original_packet_delivery_ratio",
    "original_packet_loss_ratio",
    "hop_level_pdr",
    "route_failed_original_packets",
    "channel_failed_original_packets",
    "timeout_failed_original_packets",
    "unknown_failed_original_packets",
    "missing_rx_original_packets",
    "mean_original_end_to_end_delay",
    "p95_original_end_to_end_delay",
    "mean_required_hops",
    "mean_delivered_hops",
    "frame_length_mean",
    "guard_overhead_mean",
    "goodput_bps",
    "runtime_mean_ms",
    "number_of_runs",
]


def strip_hop_suffix(packet_id: str) -> str:
    marker = "_hop"
    if marker in packet_id:
        return packet_id.rsplit(marker, 1)[0]
    return packet_id


def group(rows: list[dict[str, str]], keys: list[str]) -> dict[tuple[str, ...], list[dict[str, str]]]:
    result: dict[tuple[str, ...], list[dict[str, str]]] = collections.defaultdict(list)
    for row in rows:
        result[tuple(row.get(key, "") for key in keys)].append(row)
    return result


def hop_matrix_by_run(rows: list[dict[str, str]]) -> dict[tuple[str, str, str], dict[str, str]]:
    return {(row["scenario_name"], row["seed"], row["scheduler_id"]): row for row in rows}


def original_id(row: dict[str, str]) -> str:
    value = row.get("original_packet_id", "").strip()
    if value:
        return value
    return strip_hop_suffix(row.get("packet_id", "").strip())


def run_matrix(events: list[dict[str, str]], hop_rows: list[dict[str, str]]) -> list[dict[str, Any]]:
    hop_by_run = hop_matrix_by_run(hop_rows)
    keyed_events: list[dict[str, str]] = []
    for row in events:
        if not row.get("packet_id"):
            continue
        item = dict(row)
        item["original_packet_id"] = original_id(row)
        keyed_events.append(item)

    rows: list[dict[str, Any]] = []
    by_run = group(keyed_events, RUN_KEYS)
    for run_key, run_events in sorted(by_run.items()):
        scenario, seed, scheduler_id = run_key
        scheduler_name = next((r.get("scheduler_name", "") for r in run_events if r.get("scheduler_name")), scheduler_id)
        delivered_original = 0
        route_failed = 0
        channel_failed = 0
        timeout_failed = 0
        unknown_failed = 0
        missing_rx_failed = 0
        required_hops: list[int] = []
        delivered_hops: list[int] = []
        delivered_delays: list[float] = []

        for _, packet_events in sorted(group(run_events, ["original_packet_id"]).items()):
            packet_ids = sorted(
                {
                    r["packet_id"]
                    for r in packet_events
                    if r.get("packet_id") and r.get("event_type") in REQUIRED_HOP_EVENTS
                }
            )
            rx_ids = {
                r["packet_id"]
                for r in packet_events
                if r.get("event_type") == "rx" and as_int(r.get("success", 0)) == 1 and r.get("packet_id")
            }
            failure_reasons = {
                r.get("failure_reason", "")
                for r in packet_events
                if r.get("event_type") in FAILURE_EVENTS
            }
            missing = [packet_id for packet_id in packet_ids if packet_id not in rx_ids]
            required_hops.append(len(packet_ids))
            delivered_hops.append(len(rx_ids))
            has_failure = bool(failure_reasons) or bool(missing)
            if not has_failure and len(rx_ids) == len(packet_ids):
                delivered_original += 1
                tx_times = [as_float(r.get("tx_time", 0.0)) for r in packet_events if r.get("event_type") == "tx"]
                rx_times = [as_float(r.get("rx_time", 0.0)) for r in packet_events if r.get("event_type") == "rx"]
                if tx_times and rx_times:
                    delivered_delays.append(max(rx_times) - min(tx_times))
                else:
                    delivered_delays.append(max(as_float(r.get("end_to_end_delay", 0.0)) for r in packet_events))
            else:
                if any(reason in {"no_path", "no_route", "route_drop"} for reason in failure_reasons):
                    route_failed += 1
                elif any(reason == "channel_drop" for reason in failure_reasons):
                    channel_failed += 1
                elif any(reason == "timeout" for reason in failure_reasons):
                    timeout_failed += 1
                elif missing:
                    missing_rx_failed += 1
                else:
                    unknown_failed += 1

        offered = len(group(run_events, ["original_packet_id"]))
        hop = hop_by_run.get(run_key, {})
        ratio = delivered_original / offered if offered else 0.0
        rows.append(
            {
                "scenario_name": scenario,
                "seed": seed,
                "scheduler_id": scheduler_id,
                "scheduler_name": scheduler_name,
                "offered_original_packets": offered,
                "delivered_original_packets": delivered_original,
                "failed_original_packets": offered - delivered_original,
                "original_packet_delivery_ratio": ratio,
                "original_packet_loss_ratio": 1.0 - ratio if offered else 0.0,
                "hop_level_pdr": as_float(hop.get("pdr", 0.0)),
                "route_failed_original_packets": route_failed,
                "channel_failed_original_packets": channel_failed,
                "timeout_failed_original_packets": timeout_failed,
                "unknown_failed_original_packets": unknown_failed,
                "missing_rx_original_packets": missing_rx_failed,
                "mean_original_end_to_end_delay": mean(delivered_delays),
                "p95_original_end_to_end_delay": percentile(delivered_delays, 0.95),
                "mean_required_hops": mean(required_hops),
                "mean_delivered_hops": mean(delivered_hops),
                "frame_length_mean": as_float(hop.get("frame_length_mean", 0.0)),
                "guard_overhead_mean": as_float(hop.get("guard_overhead_mean", 0.0)),
                "goodput_bps": as_float(hop.get("goodput_bps", 0.0)),
                "runtime_mean_ms": as_float(hop.get("runtime_mean_ms", 0.0)),
                "number_of_runs": 1,
            }
        )
    return rows


def summarize(rows: list[dict[str, Any]], keys: list[str]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    grouped = group([{k: str(v) for k, v in row.items()} for row in rows], keys)
    metrics = [field for field in MATRIX_FIELDS if field not in {"scenario_name", "seed", "scheduler_id", "scheduler_name"}]
    for key, grouped_rows in sorted(grouped.items()):
        record: dict[str, Any] = {keys[i]: key[i] for i in range(len(keys))}
        if "scheduler_id" in keys:
            record["scheduler_name"] = next((r.get("scheduler_name", "") for r in grouped_rows if r.get("scheduler_name")), record.get("scheduler_id", ""))
        for metric in metrics:
            values = [as_float(row.get(metric), 0.0) for row in grouped_rows]
            record[metric] = mean(values)
        record["number_of_runs"] = len(grouped_rows)
        out.append(record)
    return out


def improvements(rows: list[dict[str, Any]], baseline: str) -> list[dict[str, Any]]:
    by_key = {(r["scenario_name"], r["seed"], r["scheduler_id"]): r for r in rows}
    out = []
    for row in rows:
        if row["scheduler_id"] == baseline:
            continue
        base = by_key.get((row["scenario_name"], row["seed"], baseline))
        if not base:
            continue
        out.append(
            {
                "scenario_name": row["scenario_name"],
                "seed": row["seed"],
                "scheduler_id": row["scheduler_id"],
                "baseline": baseline,
                "original_delivery_delta": as_float(row["original_packet_delivery_ratio"]) - as_float(base["original_packet_delivery_ratio"]),
                "hop_level_pdr_delta": as_float(row["hop_level_pdr"]) - as_float(base["hop_level_pdr"]),
                "route_failed_original_delta": as_float(row["route_failed_original_packets"]) - as_float(base["route_failed_original_packets"]),
                "guard_overhead_delta": as_float(row["guard_overhead_mean"]) - as_float(base["guard_overhead_mean"]),
            }
        )
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--event-log", type=Path, default=None)
    parser.add_argument("--hop-matrix", type=Path, default=None)
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--suffix", default="")
    args = parser.parse_args()
    tables = args.output / "tables"
    event_log = args.event_log or tables / "native_packet_event_log_normalized.csv"
    hop_matrix = args.hop_matrix or tables / "native_packet_outcome_matrix.csv"
    output_dir = args.output_dir or tables
    suffix = args.suffix
    events = read_csv(event_log)
    hop_rows = read_csv(hop_matrix)
    matrix = run_matrix(events, hop_rows)
    output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(output_dir / f"native_original_packet_outcome_matrix{suffix}.csv", matrix, MATRIX_FIELDS)
    write_csv(output_dir / f"native_original_packet_outcome_summary_by_scheduler{suffix}.csv", summarize(matrix, ["scheduler_id"]))
    write_csv(output_dir / f"native_original_packet_outcome_summary_by_scenario{suffix}.csv", summarize(matrix, ["scenario_name", "scheduler_id"]))
    write_csv(output_dir / f"native_original_packet_improvement_vs_nominal{suffix}.csv", improvements(matrix, "nominal"))
    print(f"wrote original-packet outcome matrix rows={len(matrix)} suffix={suffix or '<none>'}")
    return 0 if matrix else 1


if __name__ == "__main__":
    raise SystemExit(main())
