#!/usr/bin/env python3
"""NS3 Factory 试验归档与复现工具。

将一次仿真运行的全部产物（场景文件、CSV 数据、HIL 报告）
连同运行元数据一起打包为一个自描述的归档目录，
支持后续的查询、对比和一键复现。

用法:
    # 归档一次运行
    python tools/archive_experiment.py scenarios/project_a_star_monitoring.json

    # 归档并附加备注
    python tools/archive_experiment.py scenarios/project_a_star_monitoring.json --note "基线实验"

    # 列出已有归档
    python tools/archive_experiment.py --list

    # 复现某次归档实验
    python tools/archive_experiment.py --replay experiments/20260330_143201_project_a_star_monitoring

归档目录结构:
    experiments/
      20260330_143201_project_a_star_monitoring/
        manifest.json       # 元数据：时间、场景、引擎版本、运行参数
        scenario.json       # 场景文件快照（冻结版本）
        output.csv          # CSV 输出
        hil_log.csv         # HIL 日志（如适用）
        hil_report.md       # HIL 报告（如适用）
        stdout.txt          # 运行时标准输出
"""

import argparse
import datetime
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_EXE = "build/bin/Release/ns3_factory_demo.exe"
EXPERIMENTS_DIR = "experiments"


def compute_file_hash(path: str) -> str:
    """计算文件 SHA-256 摘要（前 12 字符）。"""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


def parse_scenario_metadata(scenario_path: Path) -> dict:
    """解析场景元数据。"""
    with open(scenario_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    meta = data.get("scenario_metadata", {})
    output = data.get("output", {})
    nodes = data.get("nodes", [])
    hil_nodes = [n for n in nodes if n.get("role") == "hil" or "bridge" in n]
    return {
        "scenario_id": meta.get("scenario_id", "unknown"),
        "name": meta.get("name", ""),
        "version": meta.get("version", ""),
        "project_tags": meta.get("project_tags", []),
        "description": meta.get("description", ""),
        "stats_file": output.get("stats_file", ""),
        "node_count": len(nodes),
        "hil_node_count": len(hil_nodes),
    }


def run_and_archive(scenario_path: Path, exe: str, root_dir: Path, note: str = ""):
    """执行仿真并归档所有产物。"""
    meta = parse_scenario_metadata(scenario_path)
    scenario_id = meta["scenario_id"]

    # 生成归档目录名
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    archive_name = f"{timestamp}_{scenario_id}"
    archive_dir = root_dir / EXPERIMENTS_DIR / archive_name
    archive_dir.mkdir(parents=True, exist_ok=True)

    print(f"[archive] 场景: {scenario_id} ({meta['name']})")
    print(f"[archive] 归档目录: {archive_dir}")

    # 执行仿真
    print(f"[archive] 执行仿真...")
    proc = subprocess.run(
        [str(exe), str(scenario_path)],
        capture_output=True,
        text=True,
        timeout=600,
        cwd=str(root_dir),
        encoding="utf-8",
        errors="replace",
    )

    # 保存 stdout
    with open(archive_dir / "stdout.txt", "w", encoding="utf-8") as f:
        f.write(proc.stdout or "")
        if proc.stderr:
            f.write("\n--- STDERR ---\n")
            f.write(proc.stderr)

    if proc.returncode != 0:
        print(f"[archive] 仿真失败 (exit_code={proc.returncode})")
        err = (proc.stderr or proc.stdout or "").strip()[-200:]
        print(f"  {err}")
        # 仍然保存 manifest 记录失败
        manifest = {
            "status": "failed",
            "exit_code": proc.returncode,
            "error": err,
        }
        with open(archive_dir / "manifest.json", "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
        return False

    # 复制场景文件快照
    shutil.copy2(str(scenario_path), str(archive_dir / "scenario.json"))

    # 复制 CSV 输出
    csv_files = []
    if meta["stats_file"]:
        src_csv = root_dir / meta["stats_file"]
        if src_csv.exists():
            shutil.copy2(str(src_csv), str(archive_dir / "output.csv"))
            csv_files.append("output.csv")
            # 统计行数
            with open(src_csv, "r", encoding="utf-8") as f:
                row_count = sum(1 for _ in f) - 1  # 减去表头
        else:
            row_count = 0
    else:
        row_count = 0

    # 复制 HIL 输出
    hil_files = []
    if meta["hil_node_count"] > 0 and meta["stats_file"]:
        out_dir = root_dir / Path(meta["stats_file"]).parent
        hil_csv = out_dir / f"{scenario_id}_hil_log.csv"
        hil_md = out_dir / f"{scenario_id}_hil_report.md"
        if hil_csv.exists():
            shutil.copy2(str(hil_csv), str(archive_dir / "hil_log.csv"))
            hil_files.append("hil_log.csv")
        if hil_md.exists():
            shutil.copy2(str(hil_md), str(archive_dir / "hil_report.md"))
            hil_files.append("hil_report.md")

    # 构建 manifest
    manifest = {
        "status": "success",
        "timestamp": timestamp,
        "scenario_id": scenario_id,
        "scenario_name": meta["name"],
        "scenario_version": meta["version"],
        "project_tags": meta["project_tags"],
        "description": meta["description"],
        "note": note,
        "node_count": meta["node_count"],
        "hil_node_count": meta["hil_node_count"],
        "csv_rows": row_count,
        "files": ["scenario.json", "stdout.txt"] + csv_files + hil_files,
        "scenario_hash": compute_file_hash(str(scenario_path)),
        "platform": {
            "os": platform.system(),
            "arch": platform.machine(),
            "python": platform.python_version(),
        },
        "exe": str(exe),
    }

    with open(archive_dir / "manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"[archive] 完成: {len(manifest['files'])} 个文件, {row_count} 行数据")
    if hil_files:
        print(f"[archive] HIL 产物: {', '.join(hil_files)}")
    return True


def list_archives(root_dir: Path):
    """列出所有归档实验。"""
    exp_dir = root_dir / EXPERIMENTS_DIR
    if not exp_dir.exists():
        print("[archive] 无归档记录")
        return

    archives = sorted(exp_dir.iterdir())
    if not archives:
        print("[archive] 无归档记录")
        return

    print(f"{'归档名称':<50} {'状态':<6} {'场景':<30} {'CSV行':<8} {'备注'}")
    print("-" * 120)

    for entry in archives:
        if not entry.is_dir():
            continue
        manifest_path = entry / "manifest.json"
        if not manifest_path.exists():
            continue
        with open(manifest_path, "r", encoding="utf-8") as f:
            m = json.load(f)
        status = m.get("status", "?")
        scenario = m.get("scenario_id", "?")
        rows = m.get("csv_rows", 0)
        note = m.get("note", "")
        print(f"{entry.name:<50} {status:<6} {scenario:<30} {rows:<8} {note}")


def replay_archive(archive_path: Path, exe: str, root_dir: Path):
    """从归档中复现实验。"""
    scenario_snapshot = archive_path / "scenario.json"
    if not scenario_snapshot.exists():
        print(f"[replay] 未找到场景快照: {scenario_snapshot}")
        sys.exit(1)

    manifest_path = archive_path / "manifest.json"
    if manifest_path.exists():
        with open(manifest_path, "r", encoding="utf-8") as f:
            m = json.load(f)
        print(f"[replay] 复现归档: {archive_path.name}")
        print(f"[replay] 原始场景: {m.get('scenario_id')} v{m.get('scenario_version')}")
        print(f"[replay] 原始时间: {m.get('timestamp')}")
        if m.get("note"):
            print(f"[replay] 备注: {m['note']}")

    print(f"[replay] 使用冻结场景文件执行...")
    proc = subprocess.run(
        [str(exe), str(scenario_snapshot)],
        text=True,
        timeout=600,
        cwd=str(root_dir),
        encoding="utf-8",
        errors="replace",
    )

    if proc.returncode == 0:
        print("[replay] 复现成功")
    else:
        print(f"[replay] 复现失败 (exit_code={proc.returncode})")
    return proc.returncode


def main():
    parser = argparse.ArgumentParser(description="NS3 Factory 试验归档与复现工具")
    parser.add_argument("scenario", nargs="?", help="场景文件路径")
    parser.add_argument("--note", default="", help="归档备注")
    parser.add_argument("--exe", default=DEFAULT_EXE, help="仿真引擎路径")
    parser.add_argument("--list", action="store_true", help="列出所有归档")
    parser.add_argument("--replay", metavar="ARCHIVE_DIR", help="复现归档实验")
    args = parser.parse_args()

    root_dir = Path(__file__).resolve().parent.parent
    exe_path = root_dir / args.exe

    if args.list:
        list_archives(root_dir)
        return

    if args.replay:
        archive_path = Path(args.replay)
        if not archive_path.is_absolute():
            archive_path = root_dir / archive_path
        if not archive_path.exists():
            print(f"[error] 归档目录不存在: {archive_path}")
            sys.exit(1)
        sys.exit(replay_archive(archive_path, str(exe_path), root_dir))

    if not args.scenario:
        parser.print_help()
        sys.exit(1)

    scenario_path = Path(args.scenario)
    if not scenario_path.is_absolute():
        scenario_path = root_dir / scenario_path

    if not scenario_path.exists():
        print(f"[error] 场景文件不存在: {scenario_path}")
        sys.exit(1)

    if not exe_path.exists():
        print(f"[error] 仿真引擎不存在: {exe_path}")
        sys.exit(1)

    success = run_and_archive(scenario_path, str(exe_path), root_dir, args.note)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
