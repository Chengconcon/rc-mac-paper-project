#!/usr/bin/env python3
"""Bellhop arrivals 运行态插值专项回归脚本。"""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.main import _prepare_ascii_run_scene  # noqa: E402


DEFAULT_SCENARIO = "star_monitoring_demo_simple"
EPSILON = 1e-6
DEFAULT_EXE_CANDIDATES = (
    ROOT / "build" / "bin" / "Debug" / "ns3_factory_demo.exe",
    ROOT / "build" / "bin" / "Release" / "ns3_factory_demo.exe",
)


def resolve_exe(explicit_path: str | None) -> Path:
    if explicit_path:
        candidate = Path(explicit_path)
        return candidate if candidate.is_absolute() else ROOT / candidate

    for candidate in DEFAULT_EXE_CANDIDATES:
        if candidate.exists():
            return candidate
    raise FileNotFoundError("未找到 ns3_factory_demo.exe，请先完成 CMake 构建。")


def _read_first_row(csv_path: Path) -> dict[str, str]:
    with csv_path.open("r", encoding="utf-8") as handle:
        row = next(csv.DictReader(handle), None)
    if row is None:
        raise RuntimeError(f"结果 CSV 为空: {csv_path}")
    return row


def _run_scenario_with_mode(exe_path: Path, scenario_name: str, mode: str) -> dict[str, float]:
    prepared_scene, expected_csv_path = _prepare_ascii_run_scene(scenario_name)
    csv_path = ROOT / "results" / f"tmp_arrivals_query_{mode}.csv"
    try:
        payload = json.loads(prepared_scene.read_text(encoding="utf-8"))
        payload.setdefault("transmission", {}).setdefault("params", {})["arrivals_query_mode"] = mode
        payload.setdefault("output", {})["stats_file"] = f"results/{csv_path.name}"
        prepared_scene.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        proc = subprocess.run(
            [str(exe_path), str(prepared_scene)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=300,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if proc.returncode != 0:
            message = (proc.stderr or proc.stdout or "").strip()
            raise RuntimeError(
                f"场景 {scenario_name} / mode={mode} 执行失败，exit_code={proc.returncode}: {message[-400:]}"
            )
        if not csv_path.exists():
            raise RuntimeError(f"场景 {scenario_name} / mode={mode} 未生成结果 CSV: {csv_path}")

        row = _read_first_row(csv_path)
        return {
            "first_arrival_delay_s": float(row["first_arrival_delay_s"]),
            "received_level_db": float(row["received_level_db"]),
            "multipath_count": float(row["multipath_count"]),
            "pseudo_range_m": float(row["pseudo_range_m"]),
        }
    finally:
        if prepared_scene.exists():
            prepared_scene.unlink()
        if expected_csv_path.exists():
            expected_csv_path.unlink()
        if csv_path.exists():
            csv_path.unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description="Bellhop arrivals 运行态插值专项回归")
    parser.add_argument("--exe", help="仿真引擎路径，默认自动查找 Debug/Release 产物")
    parser.add_argument("--scenario", default=DEFAULT_SCENARIO, help="回归场景名，默认 star_monitoring_demo_simple")
    args = parser.parse_args()

    exe_path = resolve_exe(args.exe)
    if not exe_path.exists():
        raise FileNotFoundError(f"仿真引擎不存在: {exe_path}")

    nearest = _run_scenario_with_mode(exe_path, args.scenario, "nearest")
    interpolate = _run_scenario_with_mode(exe_path, args.scenario, "interpolate")

    deltas = {
        key: interpolate[key] - nearest[key]
        for key in nearest
    }
    if all(abs(delta) <= EPSILON for delta in deltas.values()):
        raise RuntimeError(
            "nearest 与 interpolate 结果完全一致，说明运行态 arrivals 插值未实际生效。"
        )

    print(f"[arrivals-interp-regression] exe: {exe_path}")
    print(f"[arrivals-interp-regression] scenario: {args.scenario}")
    print("[arrivals-interp-regression] nearest", nearest)
    print("[arrivals-interp-regression] interpolate", interpolate)
    print("[arrivals-interp-regression] deltas", deltas)
    print("[arrivals-interp-regression] PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())