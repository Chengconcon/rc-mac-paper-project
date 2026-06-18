#!/usr/bin/env python3
"""Run a copied NS3Factory validation scene with CBR traffic enabled.

The archived validation scenes intentionally have no application layer traffic,
which makes their events JSON empty. This runner leaves NS3_Factory untouched:
it copies one validation scene to an ASCII staging directory, injects simple CBR
applications and ALOHA MAC settings, runs ns3_factory_demo.exe, and copies the
resulting packet event trace back to this project.
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import subprocess
from collections import Counter
from pathlib import Path


DEFAULT_NS3_ROOT = Path(r"D:\Desktop\NS3_Factory")
DEFAULT_SCENARIO = Path(r"D:\Desktop\NS3_Factory\scenarios\rc_mac_validation\rcmac_val_01_seed_2026061801.json")
DEFAULT_OUT_DIR = Path("experiments/rc_mac_closed_loop/results/ns3_factory_replay/traffic_smoke")
DEFAULT_STAGE_DIR = Path(r"D:\Desktop\rcmac_ns3_traffic_smoke")


def inject_traffic(scene: dict, period_s: float, packet_size: int, mac_protocol: str) -> None:
    node_ids = [int(node["id"]) for node in scene.get("nodes", [])]
    for idx, node in enumerate(scene.get("nodes", [])):
        node_id = int(node["id"])
        targets = [str(other) for other in node_ids if other != node_id]
        # Keep the traffic deterministic and dense enough to produce events in
        # short smoke runs, while still avoiding source-file modifications.
        node["application"] = {
            "type": "cbr",
            "period_seconds": period_s,
            "packet_size": packet_size,
            "destination_ids": ",".join(targets),
        }
        node["mac"] = {
            "protocol": mac_protocol,
        }
        node.setdefault("routing", {"protocol": "static"})
    metadata = scene.setdefault("scenario_metadata", {})
    metadata["scenario_id"] = f"{metadata.get('scenario_id', 'scene')}_traffic_smoke"
    metadata["name"] = f"{metadata.get('name', 'scene')}_traffic_smoke"
    tags = metadata.setdefault("project_tags", [])
    if "traffic_smoke" not in tags:
        tags.append("traffic_smoke")


def summarize_events(path: Path) -> dict[str, object]:
    if not path.exists():
        return {"event_count": 0, "event_code_counts": {}, "rx_count": 0, "drop_count": 0}
    try:
        events = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"event_count": 0, "event_code_counts": {"json_decode_error": 1}, "rx_count": 0, "drop_count": 0}
    codes = Counter(str(event.get("eventCode", event.get("event_code", ""))) for event in events)
    reasons = Counter(str(event.get("reason", "")) for event in events)
    return {
        "event_count": len(events),
        "event_code_counts": dict(sorted(codes.items())),
        "reason_counts": dict(sorted(reasons.items())),
        "rx_count": codes.get("rx", 0),
        "drop_count": codes.get("drop", 0),
        "tx_count": codes.get("tx", 0),
        "mac_backoff_count": codes.get("mac_backoff", 0),
        "route_drop_count": codes.get("route_drop", 0),
    }


def write_event_summary_csv(path: Path, manifest: dict[str, object]) -> None:
    row = {
        "duration_s": manifest["duration_s"],
        "period_s": manifest["period_s"],
        "packet_size": manifest["packet_size"],
        "mac": manifest["mac"],
        "returncode": manifest["returncode"],
        "event_count": manifest["event_count"],
        "tx_count": manifest["tx_count"],
        "rx_count": manifest["rx_count"],
        "drop_count": manifest["drop_count"],
        "mac_backoff_count": manifest["mac_backoff_count"],
        "route_drop_count": manifest["route_drop_count"],
        "delivery_ratio_rx_over_tx": (
            float(manifest["rx_count"]) / float(manifest["tx_count"]) if manifest["tx_count"] else 0.0
        ),
    }
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ns3-root", type=Path, default=DEFAULT_NS3_ROOT)
    parser.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--stage-dir", type=Path, default=DEFAULT_STAGE_DIR)
    parser.add_argument("--duration", type=float, default=120.0)
    parser.add_argument("--period-s", type=float, default=20.0)
    parser.add_argument("--packet-size", type=int, default=256)
    parser.add_argument("--mac", type=str, default="aloha", choices=["aloha", "csma", "tdma", "polling", "no_mac"])
    parser.add_argument("--timeout", type=int, default=240)
    args = parser.parse_args()

    ns3_root = args.ns3_root.resolve()
    source_scenario = args.scenario.resolve()
    out_dir = args.out_dir.resolve()
    stage_dir = args.stage_dir.resolve()
    exe = ns3_root / "build-vs" / "bin" / "Release" / "ns3_factory_demo.exe"
    if not exe.exists():
        raise FileNotFoundError(exe)
    if not source_scenario.exists():
        raise FileNotFoundError(source_scenario)
    out_dir.mkdir(parents=True, exist_ok=True)
    stage_dir.mkdir(parents=True, exist_ok=True)

    scene = json.loads(source_scenario.read_text(encoding="utf-8"))
    inject_traffic(scene, args.period_s, args.packet_size, args.mac)
    scene.setdefault("simulation", {})["duration"] = float(args.duration)
    scenario_id = scene["scenario_metadata"]["scenario_id"]
    staged_stats = stage_dir / f"{scenario_id}_summary.csv"
    scene.setdefault("output", {})["stats_file"] = str(staged_stats)
    scene["output"]["archive_experiment"] = False
    staged_scene = stage_dir / f"{scenario_id}.json"
    staged_scene.write_text(json.dumps(scene, ensure_ascii=False, indent=2), encoding="utf-8")

    completed = subprocess.run(
        [str(exe), str(staged_scene)],
        cwd=ns3_root,
        text=True,
        capture_output=True,
        timeout=args.timeout,
        check=False,
    )
    (out_dir / "ns3_factory_traffic_smoke_stdout.log").write_text(completed.stdout, encoding="utf-8")
    (out_dir / "ns3_factory_traffic_smoke_stderr.log").write_text(completed.stderr, encoding="utf-8")
    copied_scene = out_dir / staged_scene.name
    shutil.copyfile(staged_scene, copied_scene)
    copied_stats = out_dir / staged_stats.name
    if staged_stats.exists():
        shutil.copyfile(staged_stats, copied_stats)
    staged_events = staged_stats.with_name(f"{staged_stats.stem}_events.json")
    copied_events = out_dir / staged_events.name
    if staged_events.exists():
        shutil.copyfile(staged_events, copied_events)
    staged_rays = staged_stats.with_name(f"{staged_stats.stem}_rays.json")
    copied_rays = out_dir / staged_rays.name
    if staged_rays.exists():
        shutil.copyfile(staged_rays, copied_rays)

    event_summary = summarize_events(copied_events)
    manifest = {
        "ns3_root": str(ns3_root),
        "source_scenario": str(source_scenario),
        "stage_dir": str(stage_dir),
        "copied_scene": str(copied_scene),
        "duration_s": float(args.duration),
        "period_s": float(args.period_s),
        "packet_size": int(args.packet_size),
        "mac": args.mac,
        "returncode": completed.returncode,
        "stats_file": str(copied_stats) if copied_stats.exists() else "",
        "events_file": str(copied_events) if copied_events.exists() else "",
        "rays_file": str(copied_rays) if copied_rays.exists() else "",
        **event_summary,
    }
    (out_dir / "ns3_factory_traffic_smoke_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    write_event_summary_csv(out_dir / "ns3_factory_traffic_smoke_event_summary.csv", manifest)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
