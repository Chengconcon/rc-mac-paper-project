#!/usr/bin/env python3
"""Normalize NS3Factory packet event traces for packet-level evidence audits."""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DEFAULT_INPUTS = [
    ROOT / "results" / "ns3_factory_adapted" / "ns3_packet_event_raw",
    ROOT / "results" / "ns3_factory_replay" / "traffic_smoke",
    ROOT / "results" / "ns3_factory_replay" / "smoke_run",
]
DEFAULT_OUTPUT = Path("codex_runs/2026-06-18_packet_level_matrix_final_eval")

FAILURE_REASON_MAP = {
    "received": "success",
    "scheduled": "success",
    "cbr": "success",
    "out_of_range": "channel_drop",
    "no_multipath": "channel_drop",
    "no_route": "no_path",
    "loop_prevented": "route_drop",
    "duplicate_packet": "route_drop",
    "hop_limit_exceeded": "route_drop",
    "aloha_contention": "timing_collision",
    "aloha_wait": "queue_drop",
    "csma_channel_busy": "queue_drop",
    "csma_wait": "queue_drop",
    "tdma_wait_slot": "queue_drop",
    "tdma_next_frame": "queue_drop",
    "polling_wait_turn": "queue_drop",
    "polling_next_cycle": "queue_drop",
}

REQUIRED_COLUMNS = [
    "scenario_name",
    "case_name",
    "seed",
    "cycle",
    "scheduler_name",
    "packet_id",
    "flow_id",
    "src",
    "dst",
    "relay_path",
    "hop_index",
    "tx_node",
    "rx_node",
    "tx_time",
    "scheduled_start_time",
    "actual_arrival_time",
    "rx_time",
    "packet_duration",
    "success",
    "failure_reason",
    "collision_flag",
    "timing_collision_flag",
    "route_drop_flag",
    "timeout_drop_flag",
    "channel_drop_flag",
    "queue_drop_flag",
    "delay",
    "end_to_end_delay",
    "frame_id",
    "slot_id",
    "guard_used",
    "residual_used_for_planning",
    "current_residual_used_for_evaluation",
    "event_type",
    "event_source",
    "evidence_scope",
    "raw_event",
]


def read_csv(path: Path) -> list[dict[str, object]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def read_json(path: Path) -> list[dict[str, object]]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    if isinstance(payload, dict):
        payload = payload.get("events", payload.get("packet_events", []))
    if not isinstance(payload, list):
        return []
    return [dict(item) for item in payload if isinstance(item, dict)]


def candidate_files(input_dirs: list[Path]) -> list[Path]:
    files: list[Path] = []
    for directory in input_dirs:
        if not directory.exists():
            continue
        for path in sorted(directory.rglob("*")):
            name = path.name.lower()
            if path.suffix.lower() not in {".json", ".csv"}:
                continue
            if name.endswith("_rays.json") or name.endswith(".scenario.json"):
                continue
            if "event" in name or "packet" in name:
                files.append(path)
    return files


def event_type_of(row: dict[str, object]) -> str:
    value = str(row.get("eventCode") or row.get("event_code") or row.get("event_type") or row.get("type") or "").lower()
    for token in ("route_drop", "drop", "rx", "tx", "mac_backoff", "mac_wait_slot", "mac_wait_poll", "collision", "timeout"):
        if token in value:
            return token
    return value or "unknown"


def standard_failure_reason(event_type: str, reason: str) -> str:
    reason_l = reason.lower()
    event_l = event_type.lower()
    if event_l == "rx":
        return "success"
    if event_l in {"tx", "route_update"}:
        return "not_observed"
    if event_l == "route_drop":
        return FAILURE_REASON_MAP.get(reason_l, "route_drop")
    if event_l in {"mac_backoff", "mac_wait_slot", "mac_wait_poll"}:
        return FAILURE_REASON_MAP.get(reason_l, "queue_drop")
    if event_l == "drop":
        return FAILURE_REASON_MAP.get(reason_l, "channel_drop")
    if event_l == "collision":
        return "timing_collision"
    if event_l == "timeout":
        return "timeout_drop"
    return FAILURE_REASON_MAP.get(reason_l, "unknown_drop")


def extract_case_seed(path: Path) -> tuple[str, str, str]:
    text = str(path)
    case = "unavailable"
    seed = "unavailable"
    scenario = "ns3_native_packet_trace"
    match = re.search(r"(rcmac_(?:val|smk)_(\d+)_seed_(\d+))", text, re.IGNORECASE)
    if match:
        case = f"VAL-{int(match.group(2)):02d}" if "val" in match.group(1).lower() else f"SMK-{int(match.group(2)):02d}"
        seed = match.group(3)
        scenario = match.group(1)
    elif "packet_replay_smoke" in text.lower():
        case = "SMOKE"
        seed = "20260618"
        scenario = "rc_mac_packet_replay_smoke"
    return scenario, case, seed


def packet_id(row: dict[str, object]) -> str:
    existing = row.get("packet_id") or row.get("uid") or row.get("id")
    if existing not in (None, ""):
        return str(existing)
    tx = row.get("tx_id", row.get("tx_node", row.get("src", "unavailable")))
    rx = row.get("rx_id", row.get("rx_node", row.get("dst", "unavailable")))
    seq = row.get("sequence", row.get("seq", "unavailable"))
    return f"{tx}-{rx}-{seq}"


def normalize(path: Path, row: dict[str, object]) -> dict[str, object]:
    scenario, case, seed = extract_case_seed(path)
    event_type = event_type_of(row)
    reason = standard_failure_reason(event_type, str(row.get("reason", "")))
    tx_time = row.get("tx_time_s", row.get("time_s", row.get("time", "")))
    rx_time = row.get("rx_time_s", "")
    tx_node = row.get("tx_id", row.get("tx_node", row.get("src", "")))
    rx_node = row.get("rx_id", row.get("rx_node", row.get("dst", "")))
    success = "1" if reason == "success" else "0" if reason not in {"not_observed", ""} else ""
    out = {key: "" for key in REQUIRED_COLUMNS}
    out.update(
        {
            "scenario_name": scenario,
            "case_name": case,
            "seed": seed,
            "cycle": "",
            "scheduler_name": "NS3Factory native MAC",
            "packet_id": packet_id(row),
            "flow_id": f"{tx_node}->{rx_node}",
            "src": tx_node,
            "dst": rx_node,
            "relay_path": "unavailable",
            "hop_index": "unavailable",
            "tx_node": tx_node,
            "rx_node": rx_node,
            "tx_time": tx_time,
            "scheduled_start_time": tx_time,
            "actual_arrival_time": rx_time,
            "rx_time": rx_time,
            "packet_duration": "unavailable",
            "success": success,
            "failure_reason": reason,
            "collision_flag": "1" if reason in {"timing_collision", "same_receiver_collision", "half_duplex_conflict"} else "0",
            "timing_collision_flag": "1" if reason == "timing_collision" else "0",
            "route_drop_flag": "1" if reason in {"route_drop", "no_path"} else "0",
            "timeout_drop_flag": "1" if reason == "timeout_drop" else "0",
            "channel_drop_flag": "1" if reason == "channel_drop" else "0",
            "queue_drop_flag": "1" if reason == "queue_drop" else "0",
            "delay": row.get("delay_s", ""),
            "end_to_end_delay": row.get("delay_s", ""),
            "frame_id": "unavailable",
            "slot_id": "unavailable",
            "guard_used": "unavailable",
            "residual_used_for_planning": "unavailable",
            "current_residual_used_for_evaluation": "unavailable",
            "event_type": event_type,
            "event_source": str(path),
            "evidence_scope": "ns3_native_packet_trace",
            "raw_event": json.dumps(row, ensure_ascii=False, sort_keys=True),
        }
    )
    return out


def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str] = REQUIRED_COLUMNS) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", action="append", type=Path, default=[])
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    input_dirs = args.input_dir or DEFAULT_INPUTS
    files = candidate_files(input_dirs)
    rows: list[dict[str, object]] = []
    for path in files:
        raw_rows = read_json(path) if path.suffix.lower() == ".json" else read_csv(path)
        rows.extend(normalize(path, row) for row in raw_rows)
    out_path = args.output / "tables" / "ns3_native_packet_event_log_normalized.csv"
    write_csv(out_path, rows)
    manifest = {
        "input_dirs": [str(p) for p in input_dirs],
        "event_files": [str(p) for p in files],
        "normalized_event_rows": len(rows),
        "native_packet_outcome_scope": "audit_only",
        "missing_fields_policy": "unavailable",
        "outputs": [str(out_path)],
    }
    (args.output / "tables").mkdir(parents=True, exist_ok=True)
    (args.output / "ns3_packet_event_extraction_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {out_path} rows={len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
