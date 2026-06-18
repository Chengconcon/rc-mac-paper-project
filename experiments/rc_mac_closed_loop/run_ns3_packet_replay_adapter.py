#!/usr/bin/env python3
"""Read-only NS3Factory packet replay adapter scaffold."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import utils_metrics as u
from platform_adapters.ns3_factory_readonly_adapter import NS3FactoryReadonlyAdapter, write_json


DEFAULT_CONFIG = Path(__file__).parent / "configs" / "woa_bellhop_ns3_case_matrix.yaml"
DEFAULT_OUTPUT = Path(__file__).parent / "results" / "ns3_factory_adapted"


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
    runner_candidates = adapter.walk_files(suffixes=(".py", ".exe", ".bat", ".ps1"), name_contains=("ns3", "replay", "packet"), limit=200)
    template = [
        "Set NS3_FACTORY_ROOT to the external project.",
        "Generate WOA/Bellhop case files inside this repository.",
        "Invoke the selected NS3Factory runner with output redirected to experiments/rc_mac_closed_loop/results/ns3_factory_adapted/ns3_packet_event_raw/.",
        "Do not pass output paths inside NS3_FACTORY_ROOT.",
    ]
    adapter.safe_write_text(raw_dir / "adapter_command_template.txt", "\n".join(template) + "\n")
    normalized = args.output_dir / "ns3_packet_event_normalized.csv"
    outcome = args.output_dir / "ns3_packet_outcome_summary.csv"
    u.write_csv(normalized, [])
    u.write_csv(
        outcome,
        [
            {
                "packet_outcome_available": False,
                "ns3_replay_executed": False,
                "runner_candidates": len(runner_candidates),
                "blocker": "No safe runner invocation was selected automatically; adapter scaffold and command template were generated.",
            }
        ],
    )
    for candidate in runner_candidates[:20]:
        adapter.log_command([str(candidate), "--output", str(raw_dir)], root, False, None, "candidate only; not executed")
    after = adapter.snapshot()
    manifest = args.output_dir / "ns3_adapter_manifest.json"
    write_json(
        manifest,
        {
            "experiment": "ns3_packet_replay_adapter",
            "status": "blocked_no_safe_runner_selected",
            "execute_requested": bool(args.execute),
            "ns3_replay_executed": False,
            "packet_outcome_available": False,
            "runner_candidates": [str(p) for p in runner_candidates[:30]],
            "outputs": [str(raw_dir), str(normalized), str(outcome)],
            "no_touch_verified_limited_snapshot": before.get("file_count_limited") == after.get("file_count_limited") and before.get("latest_mtime_ns_limited") == after.get("latest_mtime_ns_limited"),
        },
    )
    print(f"wrote {manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

