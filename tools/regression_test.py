#!/usr/bin/env python3
"""NS3 Factory 批量回归测试脚本。

遍历 scenarios/ 下的所有 JSON 场景文件，逐一执行仿真引擎，
检查退出码、CSV 输出文件是否生成、HIL 报告文件是否生成（如适用），
统一汇总通过/失败状态。

用法:
    python tools/regression_test.py                    # 测试全部场景
    python tools/regression_test.py project_a project_b  # 只测试匹配的场景
    python tools/regression_test.py --exe path/to/exe  # 指定仿真引擎路径
"""

import argparse
import csv
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from backend.main import _prepare_ascii_run_scene  # noqa: E402

# 默认路径
DEFAULT_EXE = "build/bin/Release/ns3_factory_demo.exe"
SCENARIOS_DIR = "scenarios"

# 排除列表：已知不是正式场景的文件
EXCLUDE_PATTERNS = {"ccc", "ces2_variant", "测试", "测试2"}


def find_scenarios(base_dir: str, filters: list[str]) -> list[Path]:
    """查找并排序场景文件。"""
    scenarios = []
    for f in sorted(Path(base_dir).glob("*.json")):
        stem = f.stem
        if stem in EXCLUDE_PATTERNS:
            continue
        if filters and not any(filt in stem for filt in filters):
            continue
        scenarios.append(f)
    return scenarios


def parse_stats_file(scenario_path: Path) -> str | None:
    """从场景 JSON 中提取 stats_file 路径。"""
    try:
        with open(scenario_path, "r", encoding="utf-8") as fp:
            data = json.load(fp)
        return data.get("output", {}).get("stats_file")
    except Exception:
        return None


def parse_scenario_id(scenario_path: Path) -> str | None:
    """从场景 JSON 中提取 scenario_id。"""
    try:
        with open(scenario_path, "r", encoding="utf-8") as fp:
            data = json.load(fp)
        return data.get("scenario_metadata", {}).get("scenario_id")
    except Exception:
        return None


def has_hil_nodes(scenario_path: Path) -> bool:
    """检查场景是否包含 HIL 节点。"""
    try:
        with open(scenario_path, "r", encoding="utf-8") as fp:
            data = json.load(fp)
        for node in data.get("nodes", []):
            if node.get("role") == "hil" or "bridge" in node:
                return True
    except Exception:
        pass
    return False


def uses_environment_database(scenario_path: Path) -> bool:
    try:
        with open(scenario_path, "r", encoding="utf-8") as fp:
            data = json.load(fp)
        transmission = data.get("transmission") or {}
        params = transmission.get("params") or {}
        return transmission.get("type") == "bellhop" and bool(params.get("environment_database_id"))
    except Exception:
        return False


def validate_csv(csv_path: str) -> tuple[bool, int]:
    """验证 CSV 文件可读且包含数据行。返回 (有效, 行数)。"""
    try:
        with open(csv_path, "r", encoding="utf-8") as fp:
            reader = csv.reader(fp)
            header = next(reader, None)
            if header is None:
                return False, 0
            rows = sum(1 for _ in reader)
            return rows > 0, rows
    except Exception:
        return False, 0


def run_scenario(exe: str, scenario: Path, root_dir: Path) -> dict:
    """执行单个场景并收集结果。"""
    result = {
        "scenario": scenario.stem,
        "status": "FAIL",
        "exit_code": -1,
        "csv_rows": 0,
        "hil_csv_rows": 0,
        "hil_report": False,
        "duration_s": 0.0,
        "error": "",
    }

    start = time.monotonic()
    prepared_scene: Path | None = None
    expected_csv_path: Path | None = None
    try:
        scenario_to_run = scenario
        if uses_environment_database(scenario):
            prepared_scene, expected_csv_path = _prepare_ascii_run_scene(scenario.stem)
            scenario_to_run = prepared_scene

        proc = subprocess.run(
            [str(exe), str(scenario_to_run)],
            capture_output=True,
            text=True,
            timeout=300,
            cwd=str(root_dir),
            encoding="utf-8",
            errors="replace",
        )
        result["exit_code"] = proc.returncode
        result["duration_s"] = round(time.monotonic() - start, 2)

        if proc.returncode != 0:
            # 取 stderr 最后 200 字符
            err = (proc.stderr or proc.stdout or "").strip()
            result["error"] = err[-200:] if len(err) > 200 else err
            return result

        # 验证 CSV 输出
        stats_file = parse_stats_file(scenario)
        if stats_file:
            csv_path = expected_csv_path or (root_dir / stats_file)
            valid, rows = validate_csv(str(csv_path))
            result["csv_rows"] = rows
            if not valid:
                result["error"] = f"CSV invalid or empty: {csv_path}"
                return result

        # 验证 HIL 输出
        if has_hil_nodes(scenario):
            scenario_id = parse_scenario_id(scenario)
            if scenario_id and stats_file:
                out_dir = Path(stats_file).parent
                hil_csv = root_dir / out_dir / f"{scenario_id}_hil_log.csv"
                hil_md = root_dir / out_dir / f"{scenario_id}_hil_report.md"

                if hil_csv.exists():
                    _, hil_rows = validate_csv(str(hil_csv))
                    result["hil_csv_rows"] = hil_rows
                else:
                    result["error"] = f"HIL CSV not found: {hil_csv.name}"
                    return result

                result["hil_report"] = hil_md.exists()
                if not result["hil_report"]:
                    result["error"] = f"HIL report not found: {hil_md.name}"
                    return result

        result["status"] = "PASS"
        return result

    except subprocess.TimeoutExpired:
        result["error"] = "TIMEOUT (300s)"
        result["duration_s"] = round(time.monotonic() - start, 2)
        return result
    except FileNotFoundError:
        result["error"] = f"exe not found: {exe}"
        return result
    finally:
        if prepared_scene and prepared_scene.exists():
            prepared_scene.unlink()


def print_summary(results: list[dict]):
    """打印汇总表格。"""
    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = len(results) - passed

    # 表头
    print()
    print("=" * 90)
    print(f"{'场景':<40} {'状态':<6} {'耗时(s)':<10} {'CSV行数':<10} {'HIL':<10}")
    print("-" * 90)

    for r in results:
        hil_info = ""
        if r["hil_csv_rows"] > 0:
            hil_info = f"{r['hil_csv_rows']}条"
            if r["hil_report"]:
                hil_info += "+MD"
        print(f"{r['scenario']:<40} {r['status']:<6} {r['duration_s']:<10} {r['csv_rows']:<10} {hil_info:<10}")
        if r["status"] == "FAIL" and r["error"]:
            print(f"  └─ {r['error']}")

    print("-" * 90)
    print(f"总计: {len(results)} 场景, {passed} 通过, {failed} 失败")
    print("=" * 90)


def main():
    parser = argparse.ArgumentParser(description="NS3 Factory 批量回归测试")
    parser.add_argument("filters", nargs="*", help="场景名称过滤器（子字符串匹配）")
    parser.add_argument("--exe", default=DEFAULT_EXE, help="仿真引擎路径")
    args = parser.parse_args()

    root_dir = Path(__file__).resolve().parent.parent
    exe_path = root_dir / args.exe
    scenarios_dir = root_dir / SCENARIOS_DIR

    if not exe_path.exists():
        print(f"[error] 仿真引擎不存在: {exe_path}")
        print("       请先执行 cmake --build build --config Release")
        sys.exit(1)

    scenarios = find_scenarios(str(scenarios_dir), args.filters)
    if not scenarios:
        print("[error] 未找到匹配的场景文件")
        sys.exit(1)

    print(f"[regression] 引擎: {exe_path}")
    print(f"[regression] 场景目录: {scenarios_dir}")
    print(f"[regression] 待测场景: {len(scenarios)} 个")
    print()

    results = []
    for i, scenario in enumerate(scenarios, 1):
        print(f"[{i}/{len(scenarios)}] {scenario.stem} ...", end=" ", flush=True)
        r = run_scenario(str(exe_path), scenario, root_dir)
        print(r["status"])
        results.append(r)

    print_summary(results)

    failed = sum(1 for r in results if r["status"] == "FAIL")
    sys.exit(1 if failed > 0 else 0)


if __name__ == "__main__":
    main()
