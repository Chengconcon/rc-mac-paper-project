#!/usr/bin/env python3
"""Normalize native packet events emitted by external schedule runs."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from external_schedule_native_common import DEFAULT_OUTPUT, EVIDENCE_SCOPE, as_float, as_int, read_csv, read_json, write_csv


FIELDS = [
    "scenario_name",
    "seed",
    "scheduler_id",
    "scheduler_name",
    "schedule_id",
    "frame_id",
    "slot_id",
    "packet_id",
    "original_packet_id",
    "flow_id",
    "src",
    "dst",
    "tx_node",
    "rx_node",
    "relay_path",
    "hop_index",
    "event_type",
    "tx_time",
    "scheduled_start_time",
    "actual_arrival_time",
    "rx_time",
    "packet_size_bytes",
    "success",
    "failure_reason",
    "delay",
    "end_to_end_delay",
    "guard_used",
    "risk_score",
    "route_choice",
    "reuse_group",
    "channel_model",
    "bellhop_profile",
    "snr_db",
    "is_nlos",
    "evidence_scope",
]


def load_packet_map(output: Path) -> dict[str, dict[str, str]]:
    rows = read_csv(output / "tables" / "external_schedule_packet_map.csv")
    return {row["packet_id"]: row for row in rows}


def load_events(path: Path) -> list[dict[str, Any]]:
    parsed = read_json(path)
    return parsed if isinstance(parsed, list) else parsed.get("events", [])


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--manifest", type=Path, default=None)
    args = parser.parse_args()
    packet_map = load_packet_map(args.output)
    manifest = args.manifest or (args.output / "native_run_manifest.csv")
    run_rows = read_csv(manifest)
    out_rows: list[dict[str, Any]] = []
    for run in run_rows:
        if str(run.get("events_exists", "")).lower() not in {"true", "1", "yes"}:
            continue
        events_file = Path(run["events_file"])
        events = load_events(events_file)
        for event in events:
            packet_id = str(event.get("packet_id", ""))
            meta = packet_map.get(packet_id, {})
            out_rows.append(
                {
                    "scenario_name": run["scenario_name"],
                    "seed": run["seed"],
                    "scheduler_id": run["scheduler_id"],
                    "scheduler_name": event.get("scheduler_name") or run["scheduler_name"],
                    "schedule_id": event.get("schedule_id") or run.get("schedule_id", ""),
                    "frame_id": event.get("frame_id", ""),
                    "slot_id": event.get("slot_id", ""),
                    "packet_id": packet_id,
                    "original_packet_id": meta.get("original_packet_id", packet_id),
                    "flow_id": event.get("flow_id", ""),
                    "src": event.get("src", ""),
                    "dst": event.get("dst", ""),
                    "tx_node": event.get("tx_node", ""),
                    "rx_node": event.get("rx_node", ""),
                    "relay_path": meta.get("relay_path", ""),
                    "hop_index": meta.get("hop_index", ""),
                    "event_type": event.get("event_type") or event.get("eventCode", ""),
                    "tx_time": event.get("tx_time_s", event.get("tx_time", 0.0)),
                    "scheduled_start_time": event.get("scheduled_start_time", 0.0),
                    "actual_arrival_time": event.get("actual_arrival_time", event.get("rx_time_s", 0.0)),
                    "rx_time": event.get("rx_time_s", event.get("rx_time", 0.0)),
                    "packet_size_bytes": event.get("packet_size", meta.get("packet_size_bytes", "")),
                    "success": as_int(event.get("success", 0)),
                    "failure_reason": event.get("failure_reason", ""),
                    "delay": event.get("delay_s", event.get("delay", 0.0)),
                    "end_to_end_delay": event.get("end_to_end_delay", 0.0),
                    "guard_used": event.get("guard_used", meta.get("guard_used", 0.0)),
                    "risk_score": event.get("risk_score", meta.get("risk_score", 0.0)),
                    "route_choice": event.get("route_choice", meta.get("route_choice", "")),
                    "reuse_group": event.get("reuse_group", ""),
                    "channel_model": event.get("channel_model", ""),
                    "bellhop_profile": event.get("bellhop_profile", ""),
                    "snr_db": event.get("snr_db", 0.0),
                    "is_nlos": event.get("is_nlos", 0),
                    "evidence_scope": EVIDENCE_SCOPE,
                }
            )
    write_csv(args.output / "tables" / "native_packet_event_log_normalized.csv", out_rows, FIELDS)
    print(f"normalized {len(out_rows)} native event rows")
    return 0 if out_rows else 1


if __name__ == "__main__":
    raise SystemExit(main())
