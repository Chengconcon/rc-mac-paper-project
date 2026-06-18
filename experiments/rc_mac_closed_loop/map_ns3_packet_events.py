#!/usr/bin/env python3
"""Normalize NS-3 packet event JSON/CSV files into packet outcome summaries."""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import utils_metrics as u


DEFAULT_INPUT = Path(__file__).parent / "results" / "ns3_factory_adapted" / "ns3_packet_event_raw"
DEFAULT_OUTPUT = Path(__file__).parent / "results" / "ns3_factory_adapted"


EVENT_TYPES = {"tx", "rx", "drop", "route_drop", "mac_backoff", "collision", "timeout"}


def is_packet_event_file(path: Path) -> bool:
    name = path.name.lower()
    if name.endswith("_summary.csv") or name.endswith("_rays.json") or name.endswith(".scenario.json"):
        return False
    if name.endswith("_events.json"):
        return True
    return "packet_event" in name or "events" in name


def iter_events(path: Path) -> list[dict[str, object]]:
    events: list[dict[str, object]] = []
    if path.suffix.lower() == ".json":
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return []
        if isinstance(payload, dict):
            raw = payload.get("events", payload.get("packet_events", []))
        else:
            raw = payload
        if isinstance(raw, list):
            for item in raw:
                if isinstance(item, dict):
                    events.append(dict(item, source_file=str(path)))
    elif path.suffix.lower() == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                row["source_file"] = str(path)
                events.append(row)
    return events


def normalize_event(event: dict[str, object]) -> dict[str, object]:
    sequence = event.get("sequence", "")
    tx_node = event.get("tx_node", event.get("tx_id", event.get("src", "")))
    rx_node = event.get("rx_node", event.get("rx_id", event.get("dst", "")))
    packet_id = event.get("packet_id") or event.get("uid") or event.get("id") or ""
    if not packet_id and sequence != "":
        packet_id = f"{event.get('tx_id', tx_node)}-{event.get('rx_id', rx_node)}-{sequence}"
    event_type = str(event.get("event_type") or event.get("type") or event.get("event") or event.get("eventCode") or "").lower()
    if event_type not in EVENT_TYPES:
        for candidate in EVENT_TYPES:
            if candidate in event_type:
                event_type = candidate
                break
    return {
        "source_file": event.get("source_file", ""),
        "time_s": event.get("time_s", event.get("time", "")),
        "packet_id": packet_id,
        "event_type": event_type,
        "tx_node": tx_node,
        "rx_node": rx_node,
        "raw_event": json.dumps(event, ensure_ascii=False),
    }


def summarize(events: list[dict[str, object]]) -> list[dict[str, object]]:
    if not events:
        return [
            {
                "packet_outcome_available": False,
                "mapping_mode": "no_events",
                "blocker": "No packet event JSON/CSV files found in input directory.",
            }
        ]
    by_packet: dict[str, set[str]] = defaultdict(set)
    event_counts: dict[str, int] = defaultdict(int)
    missing_packet_id = 0
    for event in events:
        event_type = str(event.get("event_type", ""))
        event_counts[event_type] += 1
        packet_id = str(event.get("packet_id", ""))
        if packet_id:
            by_packet[packet_id].add(event_type)
        else:
            missing_packet_id += 1
    if by_packet:
        delivered = sum(1 for types in by_packet.values() if "rx" in types)
        failed = sum(1 for types in by_packet.values() if types & {"drop", "route_drop", "collision", "timeout"})
        return [
            {
                "packet_outcome_available": True,
                "mapping_mode": "packet_id",
                "packet_count": len(by_packet),
                "delivered_packets": delivered,
                "failed_packets": failed,
                "delivery_ratio": delivered / len(by_packet) if by_packet else "",
                "failure_ratio": failed / len(by_packet) if by_packet else "",
                "missing_packet_id_events": missing_packet_id,
            }
        ]
    row = {"packet_outcome_available": False, "mapping_mode": "event_count_only", "missing_packet_id_events": missing_packet_id}
    for event_type, count in sorted(event_counts.items()):
        row[f"{event_type}_events"] = count
    row["blocker"] = "Events were found but packet_id is unavailable; only event-count outcome can be reported."
    return [row]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    raw_events: list[dict[str, object]] = []
    for path in sorted(args.input_dir.glob("**/*")):
        if path.suffix.lower() in {".json", ".csv"} and is_packet_event_file(path):
            raw_events.extend(iter_events(path))
    normalized = [normalize_event(e) for e in raw_events]
    outputs = [
        args.output_dir / "packet_event_normalized.csv",
        args.output_dir / "packet_outcome_summary.csv",
        args.output_dir / "packet_outcome_mapping_manifest.json",
    ]
    u.write_csv(outputs[0], normalized)
    u.write_csv(outputs[1], summarize(normalized))
    u.write_json(
        outputs[2],
        {
            "experiment": "packet_outcome_mapping",
            "input_dir": str(args.input_dir),
            "event_files": [str(p) for p in sorted(args.input_dir.glob("**/*")) if p.suffix.lower() in {".json", ".csv"} and is_packet_event_file(p)],
            "normalized_event_count": len(normalized),
            "traffic_smoke_as_main_result": False,
            "outputs": [str(p) for p in outputs[:-1]],
        },
    )
    print(f"wrote {outputs[2]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
