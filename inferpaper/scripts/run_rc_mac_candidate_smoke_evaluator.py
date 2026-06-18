#!/usr/bin/env python3
"""Run bounded RC-FTM / RC-PDM candidate evaluator on stage traces."""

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

import rc_mac_candidate_frame_evaluator as cand  # noqa: E402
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
    packet_demand: Path | None,
    window: int,
    tx_duration_s: float,
    q_min_s: float,
    gamma: float,
    rho: float,
    fixed_guard_s: float,
    control_overhead_s: float,
    lambda_update: float,
    lambda_max_delay: float,
    interval_bound_s: float,
    max_candidates: int,
    cycle_stride: int,
    max_eval_cycles: int,
    sampling_policy: str,
    max_event_cycles: int,
    max_background_cycles: int,
    processing_time_s: float,
    infeasible_packet_penalty_s: float,
) -> tuple[list[dict[str, object]], list[dict[str, object]], dict[str, object]]:
    cycles = sched.load_cycle_trace(cycle_trace)
    packet_demands = cand.parse_packet_demand(packet_demand) if packet_demand else None
    eval_cycle_ids = choose_stage_cycle_ids(
        cycles,
        packet_demands,
        window,
        cycle_stride,
        max_eval_cycles,
        sampling_policy,
        max_event_cycles,
        max_background_cycles,
    )
    if not eval_cycle_ids:
        raise ValueError(f"no evaluation cycles selected for {cycle_trace}")

    start = time.perf_counter()
    cycle_rows: list[dict[str, object]] = []
    for cycle_id in eval_cycle_ids:
        for baseline in cand.BASELINES:
            cycle_rows.append(
                cand.evaluate_cycle(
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
                    lambda_update,
                    lambda_max_delay,
                    interval_bound_s,
                    max_candidates,
                    packet_demands,
                    processing_time_s,
                    infeasible_packet_penalty_s,
                )
            )
    runtime_ms = (time.perf_counter() - start) * 1000.0
    summary = cand.aggregate(cycle_rows)
    meta = {
        "cycle_trace": str(cycle_trace),
        "input_cycle_count": len(cycles),
        "evaluated_cycle_count": len(eval_cycle_ids),
        "cycle_metric_rows": len(cycle_rows),
        "runtime_ms": runtime_ms,
        "packet_demand": str(packet_demand) if packet_demand else None,
        "packet_demand_mode": "explicit" if packet_demands is not None else "opportunity_proxy",
        "sampling_policy": sampling_policy,
        "event_cycle_count": len(packet_demands) if packet_demands is not None else 0,
    }
    return cycle_rows, summary, meta


def choose_stage_cycle_ids(
    cycles: dict[int, dict[str, dict[str, object]]],
    packet_demands: dict[int, list[dict[str, object]]] | None,
    window: int,
    cycle_stride: int,
    max_eval_cycles: int,
    sampling_policy: str,
    max_event_cycles: int,
    max_background_cycles: int,
) -> list[int]:
    cycle_ids = sorted(cycles)
    if not cycle_ids:
        return []
    warmup_min = min(cycle_ids) + window
    eligible = [cycle_id for cycle_id in cycle_ids if cycle_id >= warmup_min]
    if sampling_policy == "full":
        return eligible
    if sampling_policy == "stride":
        eval_ids = eligible[:: max(1, cycle_stride)]
        return eval_ids[:max_eval_cycles] if max_eval_cycles > 0 else eval_ids
    if sampling_policy == "event_aware":
        event_ids = {
            cycle_id
            for cycle_id in (packet_demands or {})
            if cycle_id in cycles and cycle_id >= warmup_min
        }
        event_list = evenly_sample(sorted(event_ids), max_event_cycles)
        background = eligible[:: max(1, cycle_stride)]
        if max_background_cycles > 0:
            background = background[:max_background_cycles]
        return sorted(set(event_list) | set(background))
    raise ValueError(f"unsupported sampling policy: {sampling_policy}")


def evenly_sample(items: list[int], limit: int) -> list[int]:
    if limit <= 0 or len(items) <= limit:
        return items
    if limit == 1:
        return [items[0]]
    selected: list[int] = []
    last = len(items) - 1
    for i in range(limit):
        idx = round(i * last / (limit - 1))
        selected.append(items[idx])
    return sorted(set(selected))


def main() -> int:
    parser = argparse.ArgumentParser(description="Run candidate stage evaluator wrapper.")
    parser.add_argument("--adapter-summary", type=Path, default=DEFAULT_ADAPTER_SUMMARY)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--stage-label", default="smoke")
    parser.add_argument("--combined-summary-name", default="")
    parser.add_argument("--combined-cycle-name", default="")
    parser.add_argument("--run-meta-name", default="")
    parser.add_argument("--window", type=int, default=5)
    parser.add_argument("--tx-duration-s", type=float, default=0.3)
    parser.add_argument("--q-min-s", type=float, default=0.002)
    parser.add_argument("--gamma", type=float, default=1.2)
    parser.add_argument("--rho", type=float, default=1.0)
    parser.add_argument("--fixed-guard-s", type=float, default=0.02)
    parser.add_argument("--control-overhead-s", type=float, default=1.0)
    parser.add_argument("--lambda-update", type=float, default=1.0)
    parser.add_argument("--lambda-max-delay", type=float, default=0.1)
    parser.add_argument("--interval-bound-s", type=float, default=0.0)
    parser.add_argument("--max-candidates", type=int, default=6)
    parser.add_argument("--cycle-stride", type=int, default=20)
    parser.add_argument("--max-eval-cycles", type=int, default=30)
    parser.add_argument("--sampling-policy", choices=["stride", "full", "event_aware"], default="stride")
    parser.add_argument("--max-event-cycles", type=int, default=0)
    parser.add_argument("--max-background-cycles", type=int, default=30)
    parser.add_argument("--max-scenarios", type=int, default=0)
    parser.add_argument("--packet-demand-name", default="packet_demand.csv")
    parser.add_argument("--disable-packet-demand", action="store_true")
    parser.add_argument("--processing-time-s", type=float, default=0.0)
    parser.add_argument("--infeasible-packet-penalty-s", type=float, default=1000.0)
    args = parser.parse_args()
    stage_slug = args.stage_label.strip().lower().replace(" ", "_")
    combined_summary_name = args.combined_summary_name or f"candidate_{stage_slug}_evaluator_summary.csv"
    combined_cycle_name = args.combined_cycle_name or f"candidate_{stage_slug}_cycle_metrics.csv"
    run_meta_name = args.run_meta_name or f"candidate_{stage_slug}_evaluator_summary.json"

    adapter_rows = read_csv(args.adapter_summary)
    if args.max_scenarios > 0:
        adapter_rows = adapter_rows[: args.max_scenarios]
    if not adapter_rows:
        raise SystemExit("adapter summary contains no rows")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    combined_rows: list[dict[str, object]] = []
    combined_cycle_rows: list[dict[str, object]] = []
    scenario_meta: list[dict[str, object]] = []
    total_start = time.perf_counter()

    for index, row in enumerate(adapter_rows, start=1):
        scenario_id = row["scenario_id"]
        out_dir = Path(row["output_dir"])
        cycle_trace = out_dir / "pilot_rc_mac_cycle_trace.csv"
        packet_demand = None
        if not args.disable_packet_demand:
            candidate_demand = out_dir / args.packet_demand_name
            if candidate_demand.exists():
                packet_demand = candidate_demand
        cycle_rows, summary, meta = run_one(
            cycle_trace,
            packet_demand,
            args.window,
            args.tx_duration_s,
            args.q_min_s,
            args.gamma,
            args.rho,
            args.fixed_guard_s,
            args.control_overhead_s,
            args.lambda_update,
            args.lambda_max_delay,
            args.interval_bound_s,
            args.max_candidates,
            args.cycle_stride,
            args.max_eval_cycles,
            args.sampling_policy,
            args.max_event_cycles,
            args.max_background_cycles,
            args.processing_time_s,
            args.infeasible_packet_penalty_s,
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
        scenario_out = out_dir / "candidate_frame_eval"
        scenario_out.mkdir(parents=True, exist_ok=True)
        write_csv(scenario_out / "candidate_frame_cycle_metrics.csv", cycle_rows)
        write_csv(scenario_out / "candidate_frame_summary_metrics.csv", summary)
        with (scenario_out / "candidate_frame_eval_summary.json").open("w", encoding="utf-8") as f:
            json.dump({"meta": meta, "summary": summary}, f, ensure_ascii=False, indent=2)

        for cycle_row in cycle_rows:
            combined_cycle_rows.append(
                {
                    "scenario_id": scenario_id,
                    "case_id": row["case_id"],
                    "seed": row["seed"],
                    **cycle_row,
                }
            )
        for record in summary:
            combined_rows.append(
                {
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
                    "lambda_update": args.lambda_update,
                    "lambda_max_delay": args.lambda_max_delay,
                    "max_candidates": args.max_candidates,
                    "cycle_stride": args.cycle_stride,
                    "max_eval_cycles": args.max_eval_cycles,
                    "sampling_policy": args.sampling_policy,
                    "max_event_cycles": args.max_event_cycles,
                    "max_background_cycles": args.max_background_cycles,
                    "packet_demand": meta["packet_demand"],
                    "packet_demand_mode": meta["packet_demand_mode"],
                    "processing_time_s": args.processing_time_s,
                    "infeasible_packet_penalty_s": args.infeasible_packet_penalty_s,
                    **record,
                }
            )
        print(
            f"{scenario_id} candidate-evaluated {len(summary)} baselines "
            f"over {meta['evaluated_cycle_count']} cycles in {meta['runtime_ms']:.1f} ms"
        )

    write_csv(args.output_dir / combined_summary_name, combined_rows)
    write_csv(args.output_dir / combined_cycle_name, combined_cycle_rows)
    explicit_demand_count = sum(1 for item in scenario_meta if item.get("packet_demand_mode") == "explicit")
    run_meta = {
        "adapter_summary": str(args.adapter_summary),
        "output_dir": str(args.output_dir),
        "stage_label": args.stage_label,
        "scenario_count": len(adapter_rows),
        "combined_row_count": len(combined_rows),
        "combined_cycle_row_count": len(combined_cycle_rows),
        "combined_summary_name": combined_summary_name,
        "combined_cycle_name": combined_cycle_name,
        "window": args.window,
        "tx_duration_s": args.tx_duration_s,
        "q_min_s": args.q_min_s,
        "gamma": args.gamma,
        "rho": args.rho,
        "fixed_guard_s": args.fixed_guard_s,
        "control_overhead_s": args.control_overhead_s,
        "lambda_update": args.lambda_update,
        "lambda_max_delay": args.lambda_max_delay,
        "interval_bound_s": args.interval_bound_s,
        "max_candidates": args.max_candidates,
        "cycle_stride": args.cycle_stride,
        "max_eval_cycles": args.max_eval_cycles,
        "sampling_policy": args.sampling_policy,
        "max_event_cycles": args.max_event_cycles,
        "max_background_cycles": args.max_background_cycles,
        "packet_demand_name": args.packet_demand_name,
        "disable_packet_demand": args.disable_packet_demand,
        "processing_time_s": args.processing_time_s,
        "infeasible_packet_penalty_s": args.infeasible_packet_penalty_s,
        "runtime_ms_total": (time.perf_counter() - total_start) * 1000.0,
        "baselines": cand.BASELINES,
        "scenario_meta": scenario_meta,
        "explicit_packet_demand_scenario_count": explicit_demand_count,
        "note": (
            f"Bounded candidate-frame {args.stage_label} evaluation using explicit packet-demand route chains."
            if explicit_demand_count
            else f"Bounded candidate-frame {args.stage_label} evaluation using one-packet-per-opportunity fallback demand."
        ),
    }
    with (args.output_dir / run_meta_name).open("w", encoding="utf-8") as f:
        json.dump(run_meta, f, ensure_ascii=False, indent=2)
    print(json.dumps(run_meta, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
