#!/usr/bin/env python3
"""Prepare WOA case matrix metadata inside this repository."""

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
    args.output_dir.mkdir(parents=True, exist_ok=True)
    woa_files = adapter.walk_files(suffixes=(".nc",), name_contains=("woa",), limit=200)
    monthly_files = adapter.walk_files(suffixes=(".json", ".nc"), name_contains=("month", "m04", "m09"), limit=200)
    grid_files = adapter.walk_files(suffixes=(".json", ".csv"), name_contains=("grid",), limit=80)
    rows = []
    for i, case in enumerate(cfg["cases"]):
        src = woa_files[i % len(woa_files)] if woa_files else ""
        monthly = monthly_files[i % len(monthly_files)] if monthly_files else ""
        rows.append(
            {
                "case": case,
                "profile_id": f"{case}_proxy",
                "source_type": "monthly_proxy" if monthly else "metadata_only",
                "woa_source_file": str(src),
                "monthly_proxy_file": str(monthly),
                "sound_speed_mps_proxy": 1485.0 + 5.0 * i,
                "limitation": "annual/seasonal proxy generated as metadata in RC-MAC repo; no NS3_Factory writes",
            }
        )
    pair_rows = []
    for case in cfg["cases"]:
        for topology in cfg["topologies"]:
            pair_rows.append(
                {
                    "case": case,
                    "topology": topology,
                    "traffic_load": cfg["traffic_load"],
                    "profile_id": f"{case}_proxy",
                    "grid_metadata_source": str(grid_files[0]) if grid_files else "",
                    "output_scope": "rc_mac_repo_only",
                }
            )
    outputs = [
        args.output_dir / "woa_ssp_profiles.csv",
        args.output_dir / "woa_case_pairs.csv",
        args.output_dir / "woa_case_limitations.md",
        args.output_dir / "woa_case_manifest.json",
    ]
    u.write_csv(outputs[0], rows)
    u.write_csv(outputs[1], pair_rows)
    outputs[2].write_text(
        "# WOA Case Limitations\n\n"
        "- This script prepares a case matrix metadata scaffold in the RC-MAC repository only.\n"
        "- Monthly WOA examples are used as annual/seasonal proxy metadata when annual/seasonal fields are not directly discovered.\n"
        "- No files are written to NS3_Factory.\n",
        encoding="utf-8",
    )
    after = adapter.snapshot()
    write_json(
        outputs[3],
        {
            "experiment": "woa_case_matrix_prepare",
            "status": "completed",
            "outputs": [str(p) for p in outputs[:-1]],
            "woa_netcdf_examples": [str(p) for p in woa_files[:10]],
            "monthly_proxy_examples": [str(p) for p in monthly_files[:10]],
            "grid_examples": [str(p) for p in grid_files[:10]],
            "ns3_factory_snapshot_before": before,
            "ns3_factory_snapshot_after": after,
            "no_touch_verified_limited_snapshot": before.get("file_count_limited") == after.get("file_count_limited") and before.get("latest_mtime_ns_limited") == after.get("latest_mtime_ns_limited"),
        },
    )
    print(f"wrote {outputs[3]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

