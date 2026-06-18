#!/usr/bin/env python3
"""Run NS3 Factory replay and RC-MAC trace adaptation for one experiment stage."""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_NS3_ROOT = Path("D:/Desktop/NS3_Factory")
DEFAULT_EXE = DEFAULT_NS3_ROOT / "build-vs" / "bin" / "Release" / "ns3_factory_demo.exe"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def line_count(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open("r", encoding="utf-8", errors="replace") as f:
        return sum(1 for _ in f)


def rel_for_cwd(path: Path, cwd: Path) -> str:
    try:
        return str(path.resolve().relative_to(cwd.resolve()))
    except ValueError:
        return str(path)


def run_replay(
    exe: Path,
    ns3_root: Path,
    scenario_path: Path,
    stats_path: Path,
    reuse_existing: bool,
) -> tuple[int, float, str, str]:
    if reuse_existing and stats_path.exists():
        return 0, 0.0, "reused existing stats file", ""
    start = time.perf_counter()
    proc = subprocess.run(
        [str(exe), rel_for_cwd(scenario_path, ns3_root)],
        cwd=ns3_root,
        text=True,
        capture_output=True,
    )
    elapsed = time.perf_counter() - start
    return proc.returncode, elapsed, proc.stdout[-4000:], proc.stderr[-4000:]


def run_adapter(raw_csv: Path, output_dir: Path, cycle_duration_s: float) -> tuple[int, float, str, str]:
    start = time.perf_counter()
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT_DIR / "rc_mac_trace_adapter.py"),
            "--input",
            str(raw_csv),
            "--output-dir",
            str(output_dir),
            "--cycle-duration-s",
            str(cycle_duration_s),
        ],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    elapsed = time.perf_counter() - start
    return proc.returncode, elapsed, proc.stdout[-4000:], proc.stderr[-4000:]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run RC-MAC stage replay and adapter batch.")
    parser.add_argument("--scenario-index", required=True, type=Path)
    parser.add_argument("--stage-label", default="validation")
    parser.add_argument("--ns3-root", type=Path, default=DEFAULT_NS3_ROOT)
    parser.add_argument("--exe", type=Path, default=DEFAULT_EXE)
    parser.add_argument("--output-dir", type=Path, default=Path("experiment_validation_outputs"))
    parser.add_argument("--run-summary-name", default="")
    parser.add_argument("--adapter-summary-name", default="")
    parser.add_argument("--cycle-duration-s", type=float, default=1.0)
    parser.add_argument("--max-scenarios", type=int, default=0)
    parser.add_argument("--reuse-existing", action="store_true")
    args = parser.parse_args()

    rows = read_csv(args.scenario_index)
    if args.max_scenarios > 0:
        rows = rows[: args.max_scenarios]
    if not rows:
        raise SystemExit("scenario index contains no rows")

    stage_slug = args.stage_label.strip().lower().replace(" ", "_")
    run_summary_name = args.run_summary_name or f"{stage_slug}_run_summary.csv"
    adapter_summary_name = args.adapter_summary_name or f"{stage_slug}_adapter_summary.csv"
    args.output_dir.mkdir(parents=True, exist_ok=True)

    run_rows: list[dict[str, object]] = []
    adapter_rows: list[dict[str, object]] = []
    failures: list[str] = []
    total_start = time.perf_counter()

    for index, row in enumerate(rows, start=1):
        scenario_id = row["scenario_id"]
        scenario_file = Path(row.get("executable_scenario_file") or row["scenario_file"])
        stats_file = row["stats_file"]
        stats_path = args.ns3_root / stats_file
        stats_path.parent.mkdir(parents=True, exist_ok=True)

        rc, elapsed, stdout_tail, stderr_tail = run_replay(
            args.exe,
            args.ns3_root,
            scenario_file,
            stats_path,
            args.reuse_existing,
        )
        stats_exists = stats_path.exists()
        stats_lines = line_count(stats_path)
        run_rows.append(
            {
                "scenario_id": scenario_id,
                "case_id": row["case_id"],
                "seed": row["seed"],
                "index": index,
                "returncode": rc,
                "elapsed_s": f"{elapsed:.3f}",
                "scenario_file": str(scenario_file),
                "stats_file": stats_file,
                "stats_path": str(stats_path),
                "stats_exists": stats_exists,
                "stats_line_count": stats_lines,
                "stdout_tail": stdout_tail.replace("\r", " ").replace("\n", " | "),
                "stderr_tail": stderr_tail.replace("\r", " ").replace("\n", " | "),
            }
        )
        if rc != 0 or not stats_exists:
            failures.append(f"{scenario_id}: replay returncode={rc}, stats_exists={stats_exists}")
            print(f"{scenario_id} replay failed returncode={rc}")
            continue

        out_dir = args.output_dir / scenario_id
        arc, adapter_elapsed, adapter_stdout, adapter_stderr = run_adapter(stats_path, out_dir, args.cycle_duration_s)
        cycle_trace = out_dir / "pilot_rc_mac_cycle_trace.csv"
        pilot_summary = out_dir / "pilot_summary.json"
        adapter_rows.append(
            {
                "scenario_id": scenario_id,
                "case_id": row["case_id"],
                "seed": row["seed"],
                "returncode": arc,
                "elapsed_s": f"{adapter_elapsed:.3f}",
                "input_csv": str(stats_path),
                "output_dir": str(out_dir),
                "cycle_trace_exists": cycle_trace.exists(),
                "pilot_summary_exists": pilot_summary.exists(),
                "cycle_trace_lines": line_count(cycle_trace),
                "adapter_stdout_tail": adapter_stdout.replace("\r", " ").replace("\n", " | "),
                "adapter_stderr_tail": adapter_stderr.replace("\r", " ").replace("\n", " | "),
            }
        )
        if arc != 0 or not cycle_trace.exists():
            failures.append(f"{scenario_id}: adapter returncode={arc}, cycle_trace_exists={cycle_trace.exists()}")
            print(f"{scenario_id} adapter failed returncode={arc}")
            continue
        print(f"{scenario_id} replay+adapted stats_lines={stats_lines} adapter_lines={line_count(cycle_trace)}")

    write_csv(args.output_dir / run_summary_name, run_rows)
    write_csv(args.output_dir / adapter_summary_name, adapter_rows)
    meta = {
        "stage_label": args.stage_label,
        "scenario_index": str(args.scenario_index),
        "output_dir": str(args.output_dir),
        "run_summary": str(args.output_dir / run_summary_name),
        "adapter_summary": str(args.output_dir / adapter_summary_name),
        "scenario_count": len(rows),
        "replay_success_count": sum(1 for row in run_rows if int(row["returncode"]) == 0 and row["stats_exists"]),
        "adapter_success_count": sum(
            1 for row in adapter_rows if int(row["returncode"]) == 0 and row["cycle_trace_exists"]
        ),
        "failure_count": len(failures),
        "failures": failures,
        "runtime_ms_total": (time.perf_counter() - total_start) * 1000.0,
    }
    with (args.output_dir / f"{stage_slug}_replay_adapter_summary.json").open("w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
