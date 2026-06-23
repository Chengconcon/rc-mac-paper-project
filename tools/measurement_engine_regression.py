#!/usr/bin/env python3
"""量测引擎专项回归脚本。"""

from __future__ import annotations

import argparse
import csv
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.main import _prepare_ascii_run_scene  # noqa: E402


DEFAULT_SCENARIO = "bellhop_env_db_runtime_regression"
ADAPTIVE_SCENARIO = "measurement_regression_adaptive_ranging"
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
        reader = csv.DictReader(handle)
        row = next(reader, None)
    if row is None:
        raise RuntimeError(f"结果 CSV 为空: {csv_path}")
    return row


def run_scenario(exe_path: Path, scenario_name: str) -> dict[str, str]:
    prepared_scene, expected_csv_path = _prepare_ascii_run_scene(scenario_name)
    try:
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
                f"场景 {scenario_name} 执行失败，exit_code={proc.returncode}: {message[-400:]}"
            )
        if not expected_csv_path.exists():
            raise RuntimeError(f"场景 {scenario_name} 未生成结果 CSV: {expected_csv_path}")
        return _read_first_row(expected_csv_path)
    finally:
        if prepared_scene.exists():
            prepared_scene.unlink()


def as_float(row: dict[str, str], key: str) -> float:
    try:
        return float(row[key])
    except KeyError as exc:
        raise RuntimeError(f"CSV 缺少字段 {key}") from exc


def main() -> int:
    parser = argparse.ArgumentParser(description="量测引擎专项回归")
    parser.add_argument("--exe", help="仿真引擎路径，默认自动查找 Debug/Release 产物")
    args = parser.parse_args()

    exe_path = resolve_exe(args.exe)
    if not exe_path.exists():
        raise FileNotFoundError(f"仿真引擎不存在: {exe_path}")

    print(f"[measurement-regression] exe: {exe_path}")
    default_row = run_scenario(exe_path, DEFAULT_SCENARIO)
    adaptive_row = run_scenario(exe_path, ADAPTIVE_SCENARIO)

    default_multipath = int(as_float(default_row, "multipath_count"))
    adaptive_multipath = int(as_float(adaptive_row, "multipath_count"))
    if default_multipath < 2 or adaptive_multipath < 2:
        raise RuntimeError(
            "量测引擎回归场景未暴露出足够多径分量，无法验证 adaptive 行为。"
        )

    default_first_arrival = as_float(default_row, "first_arrival_delay_s")
    adaptive_first_arrival = as_float(adaptive_row, "first_arrival_delay_s")
    default_received_level = as_float(default_row, "received_level_db")
    adaptive_received_level = as_float(adaptive_row, "received_level_db")
    default_pseudo_range = as_float(default_row, "pseudo_range_m")
    adaptive_pseudo_range = as_float(adaptive_row, "pseudo_range_m")

    if adaptive_first_arrival <= default_first_arrival + EPSILON:
        raise RuntimeError(
            "adaptive_ranging_engine 未提高 first_arrival_delay，说明多径 spread 惩罚未生效。"
        )
    if adaptive_received_level >= default_received_level - EPSILON:
        raise RuntimeError(
            "adaptive_ranging_engine 未降低 received_level，说明复杂度惩罚未生效。"
        )
    if adaptive_pseudo_range + EPSILON < default_pseudo_range:
        raise RuntimeError(
            "adaptive_ranging_engine 的 pseudo_range 异常小于默认引擎，结果不符合设计预期。"
        )

    print("[measurement-regression] comparison")
    print(f"  multipath_count: default={default_multipath}, adaptive={adaptive_multipath}")
    print(
        "  first_arrival_delay_s: "
        f"default={default_first_arrival:.9f}, adaptive={adaptive_first_arrival:.9f}, "
        f"delta={adaptive_first_arrival - default_first_arrival:.9f}"
    )
    print(
        "  received_level_db: "
        f"default={default_received_level:.6f}, adaptive={adaptive_received_level:.6f}, "
        f"delta={adaptive_received_level - default_received_level:.6f}"
    )
    print(
        "  pseudo_range_m: "
        f"default={default_pseudo_range:.6f}, adaptive={adaptive_pseudo_range:.6f}, "
        f"delta={adaptive_pseudo_range - default_pseudo_range:.6f}"
    )
    print("[measurement-regression] PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())