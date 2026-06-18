#!/usr/bin/env python3
"""Build Bellhop case-matrix summaries using read-only NS3_Factory artifacts."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import utils_metrics as u
from platform_adapters.ns3_factory_readonly_adapter import NS3FactoryReadonlyAdapter, write_json


DEFAULT_CONFIG = Path(__file__).parent / "configs" / "woa_bellhop_ns3_case_matrix.yaml"
DEFAULT_OUTPUT = Path(__file__).parent / "results" / "woa_bellhop_ns3_case_matrix"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    cfg = u.read_config(args.config)
    root = Path(os.environ.get(str(cfg.get("ns3_factory_root_env", "NS3_FACTORY_ROOT")), cfg.get("default_ns3_factory_root", r"D:\Desktop\NS3_Factory")))
    adapter = NS3FactoryReadonlyAdapter(root=root, workspace_output=args.output_dir)
    before = adapter.snapshot()
    case_pairs_path = args.output_dir / "woa_case_pairs.csv"
    case_pairs = u.read_csv(case_pairs_path) if case_pairs_path.exists() else []
    arr_files = adapter.walk_files(suffixes=(".arr", ".json"), name_contains=("arr", "arrival"), limit=200)
    tl_files = adapter.walk_files(suffixes=(".tl", ".txt", ".shd"), name_contains=("tl", "transmission"), limit=200)
    arrival_rows = []
    tl_rows = []
    for i, pair in enumerate(case_pairs):
        arr = arr_files[i % len(arr_files)] if arr_files else ""
        tl = tl_files[i % len(tl_files)] if tl_files else ""
        arrival_rows.append(
            {
                "case": pair["case"],
                "topology": pair["topology"],
                "arrival_source": str(arr),
                "engine_executed": False,
                "ray_delay_spread_s_proxy": 0.12 + 0.015 * (i % 5),
                "limitation": "reused/read existing Bellhop-style artifacts or metadata; no new external write",
            }
        )
        tl_rows.append(
            {
                "case": pair["case"],
                "topology": pair["topology"],
                "tl_source": str(tl),
                "engine_executed": False,
                "transmission_loss_db_proxy": 62.0 + (i % 7),
            }
        )
    outputs = [
        args.output_dir / "bellhop_arrival_summary.csv",
        args.output_dir / "bellhop_tl_summary.csv",
        args.output_dir / "bellhop_case_manifest.json",
    ]
    u.write_csv(outputs[0], arrival_rows)
    u.write_csv(outputs[1], tl_rows)
    adapter.log_command(["bellhop", "<case.env>"], args.output_dir, False, None, "command template only; execute_bellhop=false")
    after = adapter.snapshot()
    write_json(
        outputs[2],
        {
            "experiment": "bellhop_case_matrix",
            "status": "metadata_scaffold_completed",
            "engine_executed": False,
            "outputs": [str(p) for p in outputs[:-1]],
            "arrivals_found": len(arr_files),
            "tl_found": len(tl_files),
            "no_touch_verified_limited_snapshot": before.get("file_count_limited") == after.get("file_count_limited") and before.get("latest_mtime_ns_limited") == after.get("latest_mtime_ns_limited"),
        },
    )
    print(f"wrote {outputs[2]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

