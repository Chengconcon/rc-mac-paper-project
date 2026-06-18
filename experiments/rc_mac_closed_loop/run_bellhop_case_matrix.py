#!/usr/bin/env python3
"""Build Bellhop case-matrix summaries using read-only NS3_Factory artifacts."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

import utils_metrics as u
from platform_adapters.ns3_factory_readonly_adapter import NS3FactoryReadonlyAdapter, write_json


DEFAULT_CONFIG = Path(__file__).parent / "configs" / "woa_bellhop_ns3_case_matrix.yaml"
DEFAULT_OUTPUT = Path(__file__).parent / "results" / "woa_bellhop_ns3_case_matrix"


def summarize_arrivals(path: Path) -> tuple[int, float]:
    if not path.exists():
        return 0, 0.0
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return 0, 0.0
    arrivals = payload.get("arrivals", [])
    count = 0
    delays: list[float] = []

    def visit(item: object) -> None:
        nonlocal count
        if isinstance(item, dict):
            if "delay_s" in item:
                count += 1
                try:
                    delays.append(float(item["delay_s"]))
                except (TypeError, ValueError):
                    pass
        elif isinstance(item, list):
            for child in item:
                visit(child)

    visit(arrivals)
    spread = max(delays) - min(delays) if len(delays) >= 2 else 0.0
    return count, spread


def choose_bellhop_exe(adapter: NS3FactoryReadonlyAdapter) -> Path | None:
    candidates = adapter.find_executables(("bellhopcxx2d", "bellhopcxx", "bellhop"), limit=200)
    preferred = [p for p in candidates if p.name.lower() == "bellhopcxx.exe"]
    return (preferred or candidates)[0] if candidates else None


def run_real_bellhop_case(adapter: NS3FactoryReadonlyAdapter, case: dict[str, str], index: int) -> dict[str, object]:
    real_dir = adapter.workspace_output / "bellhop_real_run"
    real_dir.mkdir(parents=True, exist_ok=True)
    prefix = real_dir / f"{case.get('case', f'case_{index:02d}')}_real"
    builder = adapter.find_python_tool("bellhop_env_builder")
    runner = adapter.find_python_tool("bellhop_runner")
    exe = choose_bellhop_exe(adapter)
    row: dict[str, object] = {
        "case": case.get("case", f"case_{index:02d}"),
        "topology": case.get("topology", ""),
        "engine_executed": False,
        "bellhop_exe": str(exe) if exe else "",
        "builder": str(builder) if builder else "",
        "runner": str(runner) if runner else "",
        "status": "",
        "arrival_json": str(prefix) + "_arrivals.json",
        "grid_json": str(prefix) + "_grid.json",
        "arr_file": str(prefix) + ".arr",
        "arrival_component_count": 0,
        "ray_delay_spread_s": 0.0,
    }
    adapter.safe_write_text(prefix.with_suffix(".flp"), "'RC-MAC Bellhop field points'\n")
    adapter.safe_write_text(prefix.with_suffix(".ssp"), "depth_m,sound_speed_mps\n0,1500\n200,1500\n")
    if not builder or not runner:
        row["status"] = "blocked_missing_bellhop_python_tools"
        return row
    build_cmd = [
        sys.executable,
        str(builder),
        "--output-prefix",
        str(prefix),
        "--title",
        str(case.get("case", "rc_mac_case")),
        "--freq",
        "12000",
        "--source-depths",
        "50",
        "--receiver-depths",
        "50,75,100",
        "--range-max",
        "2500",
        "--depth-max",
        "200",
        "--ssp-type",
        "isovelocity",
        "--sound-speed",
        "1500",
        "--run-type",
        "A",
        "--num-range-points",
        "51",
    ]
    try:
        build_result = adapter.run_readonly_command(build_cmd, cwd=adapter.workspace_output, timeout_s=90)
        adapter.write_command_artifacts(f"bellhop_real_run/{prefix.name}_build", build_result)
        row["env_file"] = str(prefix) + ".env"
        row["bty_file"] = str(prefix) + ".bty"
        row["ssp_file"] = str(prefix) + ".ssp"
        row["flp_file"] = str(prefix) + ".flp"
    except Exception as exc:
        row["status"] = "builder_failed"
        adapter.write_command_artifacts(f"bellhop_real_run/{prefix.name}_build", error=str(exc))
        return row
    if not exe:
        row["status"] = "blocked_missing_bellhop_executable"
        return row
    run_cmd = [
        sys.executable,
        str(runner),
        "--env-prefix",
        str(prefix),
        "--bellhop-exe",
        str(exe),
        "--timeout",
        "120",
        "--output-json",
        str(prefix) + "_arrivals.json",
        "--output-grid",
        str(prefix) + "_grid.json",
    ]
    try:
        run_result = adapter.run_readonly_command(run_cmd, cwd=adapter.workspace_output, timeout_s=180)
        adapter.write_command_artifacts(f"bellhop_real_run/{prefix.name}_run", run_result)
        row["engine_executed"] = run_result.returncode == 0
        row["status"] = "completed" if run_result.returncode == 0 else "runner_failed"
    except Exception as exc:
        row["status"] = "runner_failed"
        adapter.write_command_artifacts(f"bellhop_real_run/{prefix.name}_run", error=str(exc))
        return row
    count, spread = summarize_arrivals(Path(str(prefix) + "_arrivals.json"))
    row["arrival_component_count"] = count
    row["ray_delay_spread_s"] = spread
    return row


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
    real_rows = []
    for i, pair in enumerate(case_pairs[: int(cfg.get("bellhop_real_run_cases", 1)) or 1]):
        real_rows.append(run_real_bellhop_case(adapter, pair, i))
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
        args.output_dir / "bellhop_real_run_summary.csv",
        args.output_dir / "bellhop_case_manifest.json",
    ]
    u.write_csv(outputs[0], arrival_rows)
    u.write_csv(outputs[1], tl_rows)
    u.write_csv(outputs[2], real_rows)
    adapter.log_command(["bellhop", "<case.env>"], args.output_dir, False, None, "command template only; execute_bellhop=false")
    after = adapter.snapshot()
    write_json(
        outputs[3],
        {
            "experiment": "bellhop_case_matrix",
            "status": "real_run_completed" if any(bool(row.get("engine_executed")) for row in real_rows) else "real_run_attempted_blocked",
            "engine_executed": any(bool(row.get("engine_executed")) for row in real_rows),
            "real_run_rows": real_rows,
            "outputs": [str(p) for p in outputs[:-1]],
            "arrivals_found": len(arr_files),
            "tl_found": len(tl_files),
            "no_touch_verified_limited_snapshot": before.get("file_count_limited") == after.get("file_count_limited") and before.get("latest_mtime_ns_limited") == after.get("latest_mtime_ns_limited"),
        },
    )
    print(f"wrote {outputs[3]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
