#!/usr/bin/env python3
"""Run one copied NS3_Factory validation scene without touching source outputs."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path


DEFAULT_NS3_ROOT = Path(r"D:\Desktop\NS3_Factory")
DEFAULT_SCENARIO = Path(r"D:\Desktop\NS3_Factory\scenarios\rc_mac_validation\rcmac_val_01_seed_2026061801.json")
DEFAULT_OUT_DIR = Path("experiments/rc_mac_closed_loop/results/ns3_factory_replay/smoke_run")
DEFAULT_STAGE_DIR = Path(r"D:\Desktop\rcmac_ns3_smoke")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ns3-root", type=Path, default=DEFAULT_NS3_ROOT)
    parser.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIO)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--stage-dir", type=Path, default=DEFAULT_STAGE_DIR)
    parser.add_argument("--duration", type=float, default=120.0)
    parser.add_argument("--timeout", type=int, default=180)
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
    scenario_id = scene.get("scenario_metadata", {}).get("scenario_id", source_scenario.stem)
    scene.setdefault("simulation", {})["duration"] = float(args.duration)
    staged_stats = stage_dir / f"{scenario_id}_smoke_summary.csv"
    scene.setdefault("output", {})["stats_file"] = str(staged_stats)
    scene["output"]["archive_experiment"] = False
    copied_scene = stage_dir / f"{scenario_id}_smoke_scene.json"
    copied_scene.write_text(json.dumps(scene, ensure_ascii=False, indent=2), encoding="utf-8")

    completed = subprocess.run(
        [str(exe), str(copied_scene)],
        cwd=ns3_root,
        text=True,
        capture_output=True,
        timeout=args.timeout,
        check=False,
    )
    (out_dir / "ns3_factory_smoke_stdout.log").write_text(completed.stdout, encoding="utf-8")
    (out_dir / "ns3_factory_smoke_stderr.log").write_text(completed.stderr, encoding="utf-8")
    copied_stats = out_dir / staged_stats.name
    if staged_stats.exists():
        shutil.copyfile(staged_stats, copied_stats)
    shutil.copyfile(copied_scene, out_dir / copied_scene.name)
    manifest = {
        "ns3_root": str(ns3_root),
        "source_scenario": str(source_scenario),
        "stage_dir": str(stage_dir),
        "copied_scene": str(copied_scene),
        "duration_s": float(args.duration),
        "returncode": completed.returncode,
        "stats_file": scene["output"]["stats_file"],
        "copied_stats_file": str(copied_stats) if copied_stats.exists() else "",
        "stdout_log": str(out_dir / "ns3_factory_smoke_stdout.log"),
        "stderr_log": str(out_dir / "ns3_factory_smoke_stderr.log"),
    }
    (out_dir / "ns3_factory_smoke_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
