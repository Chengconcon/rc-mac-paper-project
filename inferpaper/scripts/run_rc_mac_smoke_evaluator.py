#!/usr/bin/env python3
"""Run the pilot RC-MAC evaluator across generated smoke traces.

This wrapper is intentionally summary-only. It reuses the pilot evaluator to
validate end-to-end execution, but avoids writing large per-slot guard traces for
every smoke seed.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import rc_mac_pilot_scheduler as sched  # noqa: E402


DEFAULT_ADAPTER_SUMMARY = Path("experiment_smoke_outputs/smoke_adapter_summary.csv")
DEFAULT_OUTPUT_DIR = Path("experiment_smoke_outputs")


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


def run_one(
    cycle_trace: Path,
    window: int,
    tx_duration_s: float,
    q_min_s: float,
    gamma: float,
    rho: float,
    fixed_guard_s: float,
    control_overhead_s: float,
) -> tuple[list[dict[str, object]], dict[str, object]]:
    cycles = sched.load_cycle_trace(cycle_trace)
    cycle_ids = sorted(cycles)
    if not cycle_ids:
        raise ValueError(f"empty cycle trace: {cycle_trace}")
    eval_cycle_ids = [c for c in cycle_ids if c >= min(cycle_ids) + window]

    start = time.perf_counter()
    cycle_metrics: list[dict[str, object]] = []
    for cycle_id in eval_cycle_ids:
        for baseline in sched.BASELINES:
            metric, _schedule_rows, _guard_rows = sched.evaluate_cycle(
                cycles,
                cycle_id,
                baseline,
                window,
                tx_duration_s,
                q_min_s,
                gamma,
                rho,
                fixed_guard_s,
                control_overhead_s,
                emit_traces=False,
            )
            cycle_metrics.append(metric)
    runtime_ms = (time.perf_counter() - start) * 1000.0
    summary = sched.aggregate_metrics(cycle_metrics)
    meta = {
        "cycle_trace": str(cycle_trace),
        "input_cycle_count": len(cycle_ids),
        "evaluated_cycle_count": len(eval_cycle_ids),
        "cycle_metric_rows": len(cycle_metrics),
        "runtime_ms": runtime_ms,
    }
    return summary, meta


def main() -> int:
    parser = argparse.ArgumentParser(description="Run smoke evaluator wrapper.")
    parser.add_argument("--adapter-summary", type=Path, default=DEFAULT_ADAPTER_SUMMARY)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--window", type=int, default=5)
    parser.add_argument("--tx-duration-s", type=float, default=0.3)
    parser.add_argument("--q-min-s", type=float, default=0.002)
    parser.add_argument("--gamma", type=float, default=1.2)
    parser.add_argument("--rho", type=float, default=1.0)
    parser.add_argument("--fixed-guard-s", type=float, default=0.02)
    parser.add_argument("--control-overhead-s", type=float, default=1.0)
    parser.add_argument("--max-scenarios", type=int, default=0)
    args = parser.parse_args()

    adapter_rows = read_csv(args.adapter_summary)
    if args.max_scenarios > 0:
        adapter_rows = adapter_rows[: args.max_scenarios]
    if not adapter_rows:
        raise SystemExit("adapter summary contains no rows")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    combined_rows: list[dict[str, object]] = []
    scenario_meta: list[dict[str, object]] = []
    total_start = time.perf_counter()

    for index, row in enumerate(adapter_rows, start=1):
        scenario_id = row["scenario_id"]
        out_dir = Path(row["output_dir"])
        cycle_trace = out_dir / "pilot_rc_mac_cycle_trace.csv"
        if not cycle_trace.exists():
            raise FileNotFoundError(cycle_trace)

        summary, meta = run_one(
            cycle_trace,
            args.window,
            args.tx_duration_s,
            args.q_min_s,
            args.gamma,
            args.rho,
            args.fixed_guard_s,
            args.control_overhead_s,
        )
        meta.update(
            {
                "scenario_id": scenario_id,
                "case_id": row["case_id"],
                "seed": row["seed"],
                "index": index,
            }
        )
        scenario_meta.append(meta)
        per_scenario_summary = out_dir / "smoke_evaluator_summary_metrics.csv"
        write_csv(per_scenario_summary, summary)
        with (out_dir / "smoke_evaluator_eval_summary.json").open("w", encoding="utf-8") as f:
            json.dump({"meta": meta, "summary": summary}, f, ensure_ascii=False, indent=2)

        for record in summary:
            combined = {
                "scenario_id": scenario_id,
                "case_id": row["case_id"],
                "seed": row["seed"],
                "input_cycle_count": meta["input_cycle_count"],
                "evaluated_cycle_count": meta["evaluated_cycle_count"],
                "scenario_runtime_ms": meta["runtime_ms"],
                "window": args.window,
                "tx_duration_s": args.tx_duration_s,
                "q_min_s": args.q_min_s,
                "gamma": args.gamma,
                "rho": args.rho,
                "fixed_guard_s": args.fixed_guard_s,
                "control_overhead_s": args.control_overhead_s,
                **record,
            }
            combined_rows.append(combined)
        print(f"{scenario_id} evaluated {len(summary)} baselines in {meta['runtime_ms']:.1f} ms")

    combined_csv = args.output_dir / "smoke_evaluator_summary.csv"
    write_csv(combined_csv, combined_rows)
    run_meta = {
        "adapter_summary": str(args.adapter_summary),
        "output_dir": str(args.output_dir),
        "scenario_count": len(adapter_rows),
        "combined_row_count": len(combined_rows),
        "window": args.window,
        "tx_duration_s": args.tx_duration_s,
        "q_min_s": args.q_min_s,
        "gamma": args.gamma,
        "rho": args.rho,
        "fixed_guard_s": args.fixed_guard_s,
        "control_overhead_s": args.control_overhead_s,
        "runtime_ms_total": (time.perf_counter() - total_start) * 1000.0,
        "baselines": sched.BASELINES,
        "scenario_meta": scenario_meta,
        "note": "Smoke wrapper uses the pilot evaluator; not final RC-FTM/RC-PDM evidence.",
    }
    with (args.output_dir / "smoke_evaluator_summary.json").open("w", encoding="utf-8") as f:
        json.dump(run_meta, f, ensure_ascii=False, indent=2)
    print(json.dumps(run_meta, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
