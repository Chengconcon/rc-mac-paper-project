#!/usr/bin/env python3
"""Read-only NS3Factory packet replay adapter scaffold."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

import utils_metrics as u
from map_ns3_packet_events import is_packet_event_file, iter_events, normalize_event, summarize
from platform_adapters.ns3_factory_readonly_adapter import NS3FactoryReadonlyAdapter, write_json


DEFAULT_CONFIG = Path(__file__).parent / "configs" / "woa_bellhop_ns3_case_matrix.yaml"
DEFAULT_OUTPUT = Path(__file__).parent / "results" / "ns3_factory_adapted"


def choose_ns3_runner(adapter: NS3FactoryReadonlyAdapter) -> Path | None:
    known = [
        adapter.root / "build-vs" / "bin" / "Release" / "ns3_factory_demo.exe",
        adapter.root / "build" / "bin" / "Release" / "ns3_factory_demo.exe",
        adapter.root / "build" / "bin" / "Debug" / "ns3_factory_demo.exe",
    ]
    for path in known:
        if path.exists():
            return path
    candidates = adapter.find_executables(("ns3_factory_demo",), limit=100)
    release = [p for p in candidates if "Release" in p.parts]
    return (release or candidates)[0] if candidates else None


def has_non_ascii(path: Path) -> bool:
    return any(ord(ch) > 127 for ch in str(path))


def create_subst_alias(target: Path) -> tuple[Path, str]:
    for letter in ("R", "S", "T", "U", "V", "W"):
        drive = f"{letter}:"
        probe = Path(drive + "\\")
        if probe.exists():
            continue
        subprocess.run(["cmd", "/c", "subst", drive, str(target)], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        return probe, drive
    raise RuntimeError("No free drive letter available for ASCII path alias.")


def remove_subst_alias(drive: str) -> None:
    subprocess.run(["cmd", "/c", "subst", drive, "/D"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def alias_path(path: Path, original_root: Path, alias_root: Path) -> Path:
    return alias_root / path.resolve().relative_to(original_root.resolve())


def build_smoke_scenario(adapter: NS3FactoryReadonlyAdapter, raw_dir: Path, stats_path_for_runner: Path) -> Path:
    source = adapter.root / "scenarios" / "star_monitoring_demo_simple.json"
    payload = json.loads(source.read_text(encoding="utf-8"))
    payload["simulation"]["duration"] = 20
    payload["simulation"]["time_step_ms"] = 1000
    payload["simulation"]["seed"] = 20260618
    payload["scenario_metadata"]["scenario_id"] = "rc_mac_packet_replay_smoke"
    payload["scenario_metadata"]["name"] = "RC-MAC packet replay smoke test"
    payload["scenario_metadata"]["description"] = "Read-only NS3_Factory smoke run with outputs redirected to rc-mac-paper-project."
    payload["transmission"] = {
        "type": "simple",
        "params": {
            "sound_speed_mps": "1500",
            "source_level_db": 185,
            "spreading_factor": 20,
            "absorption_db_per_km": 0.2,
        },
    }
    node_ids = [node["id"] for node in payload["nodes"]]
    for node in payload["nodes"]:
        targets = [str(other) for other in node_ids if other != node["id"]]
        node["application"] = {
            "type": "cbr",
            "interval_seconds": "2.0",
            "packet_size": "128",
            "destination_ids": ",".join(targets),
        }
        node["mac"] = {"protocol": "no_mac"}
        node["routing"] = {"protocol": "static", "max_hops": "2"}
        node["communication_range_m"] = max(float(node.get("communication_range_m", 0.0)), 10000.0)
    payload["output"] = {
        "trace": "json",
        "stats_file": str(stats_path_for_runner),
        "archive_experiment": False,
    }
    scenario_path = raw_dir / "rc_mac_packet_replay_smoke.json"
    adapter.safe_write_text(scenario_path, json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    return scenario_path


def normalize_raw_events(raw_dir: Path, output_dir: Path) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    raw_events: list[dict[str, object]] = []
    for path in sorted(raw_dir.glob("**/*")):
        if path.suffix.lower() in {".json", ".csv"} and is_packet_event_file(path):
            raw_events.extend(iter_events(path))
    normalized = [normalize_event(e) for e in raw_events]
    summary = summarize(normalized)
    u.write_csv(output_dir / "ns3_packet_event_normalized.csv", normalized)
    u.write_csv(output_dir / "ns3_packet_outcome_summary.csv", summary)
    return normalized, summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    cfg = u.read_config(args.config)
    root = Path(os.environ.get(str(cfg.get("ns3_factory_root_env", "NS3_FACTORY_ROOT")), cfg.get("default_ns3_factory_root", r"D:\Desktop\NS3_Factory")))
    adapter = NS3FactoryReadonlyAdapter(root=root, workspace_output=args.output_dir)
    before = adapter.snapshot()
    raw_dir = args.output_dir / "ns3_packet_event_raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    runner_candidates = adapter.walk_files(suffixes=(".py", ".exe", ".bat", ".ps1"), name_contains=("ns3", "replay", "packet", "factory_demo"), limit=300)
    selected_runner = choose_ns3_runner(adapter)
    repo_root = Path(__file__).resolve().parents[2]
    subst_drive = ""
    alias_root = repo_root
    try:
        if has_non_ascii(repo_root):
            alias_root, subst_drive = create_subst_alias(repo_root)
        stats_for_runner = alias_path(raw_dir / "rc_mac_packet_replay_smoke_summary.csv", repo_root, alias_root)
        smoke_scenario = build_smoke_scenario(adapter, raw_dir, stats_for_runner)
        smoke_scenario_for_runner = alias_path(smoke_scenario, repo_root, alias_root)
    except Exception:
        if subst_drive:
            remove_subst_alias(subst_drive)
        raise
    template = [
        f"Selected runner: {selected_runner}",
        f"Smoke scenario: {smoke_scenario}",
        f"Smoke scenario path passed to runner: {smoke_scenario_for_runner}",
        f"Output directory: {raw_dir}",
        f"Output directory path passed to runner: {alias_path(raw_dir, repo_root, alias_root)}",
        "Run command:",
        f"{selected_runner} {smoke_scenario_for_runner}" if selected_runner else "<missing ns3_factory_demo.exe>",
        "All output paths are redirected to this repository.",
    ]
    adapter.safe_write_text(raw_dir / "adapter_command_template.txt", "\n".join(template) + "\n")
    normalized = args.output_dir / "ns3_packet_event_normalized.csv"
    outcome = args.output_dir / "ns3_packet_outcome_summary.csv"
    executed = False
    returncode = None
    blocker = ""
    if args.execute and selected_runner:
        try:
            result = adapter.run_readonly_command([str(selected_runner), str(smoke_scenario_for_runner)], cwd=root, timeout_s=120)
            adapter.write_command_artifacts("ns3_packet_event_raw/ns3_factory_demo_smoke", result)
            executed = result.returncode == 0
            returncode = result.returncode
            if result.returncode != 0:
                blocker = "runner_exec_failed"
        except Exception as exc:
            blocker = f"runner_execution_rejected_or_failed:{exc}"
            adapter.write_command_artifacts("ns3_packet_event_raw/ns3_factory_demo_smoke", error=str(exc))
    elif not selected_runner:
        blocker = "missing_ns3_factory_demo_runner"
    else:
        blocker = "execute_flag_not_set"
    normalized_rows, outcome_rows = normalize_raw_events(raw_dir, args.output_dir)
    if not normalized_rows and not outcome_rows:
        u.write_csv(normalized, [])
        u.write_csv(outcome, [{"packet_outcome_available": False, "mapping_mode": "no_events", "blocker": blocker or "no_event_files"}])
    elif outcome_rows and not bool(outcome_rows[0].get("packet_outcome_available")) and blocker:
        outcome_rows[0]["runner_blocker"] = blocker
        u.write_csv(outcome, outcome_rows)
    for candidate in runner_candidates[:20]:
        adapter.log_command([str(candidate), "--output", str(raw_dir)], root, False, None, "candidate only; not executed")
    after = adapter.snapshot()
    if subst_drive:
        remove_subst_alias(subst_drive)
    manifest = args.output_dir / "ns3_adapter_manifest.json"
    write_json(
        manifest,
        {
            "experiment": "ns3_packet_replay_adapter",
            "status": "real_run_completed" if executed and outcome_rows and bool(outcome_rows[0].get("packet_outcome_available")) else "real_run_attempted",
            "execute_requested": bool(args.execute),
            "ns3_replay_executed": executed,
            "selected_runner": str(selected_runner) if selected_runner else "",
            "selected_scenario": str(smoke_scenario),
            "returncode": returncode,
            "packet_outcome_available": bool(outcome_rows and outcome_rows[0].get("packet_outcome_available")),
            "blocker": blocker,
            "runner_candidates": [str(p) for p in runner_candidates[:30]],
            "outputs": [str(raw_dir), str(normalized), str(outcome)],
            "no_touch_verified_limited_snapshot": before.get("file_count_limited") == after.get("file_count_limited") and before.get("latest_mtime_ns_limited") == after.get("latest_mtime_ns_limited"),
        },
    )
    print(f"wrote {manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
