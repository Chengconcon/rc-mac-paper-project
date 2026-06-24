#!/usr/bin/env python3
"""Run generated external schedules through the native NS3Factory packet loop."""

from __future__ import annotations

import argparse
import subprocess
import time
from pathlib import Path
from typing import Any

from external_schedule_native_common import DEFAULT_OUTPUT, find_platform_exe, read_csv, relpath, repo_root_from, write_csv, write_json


def event_path_from_stats(stats_file: str, root: Path) -> Path:
    stats = root / stats_file
    return stats.with_name(stats.stem + "_events.json")


def scene_stats_file(scene_file: Path) -> str:
    import json

    data = json.loads(scene_file.read_text(encoding="utf-8-sig"))
    return str(data["output"]["stats_file"])


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--matrix", type=Path, default=DEFAULT_OUTPUT / "external_schedule_matrix")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--platform-exe", default="")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    root = repo_root_from()
    exe = find_platform_exe(args.platform_exe or None)
    manifest_path = args.output / "external_schedule_matrix_manifest.csv"
    rows = read_csv(manifest_path)
    if args.limit:
        rows = rows[: args.limit]
    run_rows: list[dict[str, Any]] = []
    failures = 0
    log_lines = [
        "# Native external schedule execution log",
        "",
        f"- platform_exe: `{exe}`",
        f"- matrix: `{args.matrix}`",
        "",
    ]
    for index, row in enumerate(rows, start=1):
        scene_rel = row["scene_file"]
        scene_path = root / scene_rel
        stats_file = scene_stats_file(scene_path)
        events_path = event_path_from_stats(stats_file, root)
        start = time.perf_counter()
        proc = subprocess.run([str(exe), scene_rel], cwd=root, text=True, capture_output=True)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        ok = proc.returncode == 0 and events_path.exists()
        if not ok:
            failures += 1
        event_count = 0
        if events_path.exists():
            import json

            parsed = json.loads(events_path.read_text(encoding="utf-8-sig"))
            event_count = len(parsed if isinstance(parsed, list) else parsed.get("events", []))
        run_rows.append(
            {
                **row,
                "run_index": index,
                "platform_exe": str(exe),
                "returncode": proc.returncode,
                "elapsed_ms": f"{elapsed_ms:.3f}",
                "stats_file": stats_file,
                "events_file": relpath(events_path, root),
                "events_exists": events_path.exists(),
                "event_count": event_count,
                "stdout_tail": proc.stdout[-1200:].replace("\r", " ").replace("\n", " | "),
                "stderr_tail": proc.stderr[-1200:].replace("\r", " ").replace("\n", " | "),
            }
        )
        log_lines.append(
            f"- {index:03d} {row['scenario_name']} seed={row['seed']} scheduler={row['scheduler_id']} "
            f"returncode={proc.returncode} events={event_count} elapsed_ms={elapsed_ms:.1f}"
        )
    write_csv(args.output / "native_run_manifest.csv", run_rows)
    log_lines.extend(["", f"failures: {failures}", ""])
    (args.output / "native_execution_log.md").write_text("\n".join(log_lines), encoding="utf-8")
    write_json(
        args.output / "reproducibility_manifest.json",
        {
            "platform_exe": str(exe),
            "run_count": len(run_rows),
            "failure_count": failures,
            "matrix_manifest": str(manifest_path),
            "native_run_manifest": str(args.output / "native_run_manifest.csv"),
            "evidence_scope": "native_external_schedule_execution",
        },
    )
    print(f"executed {len(run_rows)} native runs; failures={failures}")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
