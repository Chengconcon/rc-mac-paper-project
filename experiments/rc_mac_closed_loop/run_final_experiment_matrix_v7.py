#!/usr/bin/env python3
"""Run the final v7 native experiment matrix and sensitivity sweeps."""

from __future__ import annotations

import argparse
import collections
import csv
import subprocess
import sys
from pathlib import Path
from typing import Any

from external_schedule_native_common import as_float, read_csv, repo_root_from, write_csv


MAIN_METHODS = [
    "nominal",
    "fixed_guard",
    "channel_quality_route_only",
    "channel_quality_route_plus_prop_slot",
    "tail_only",
    "covariance_only",
    "rand_drr_rafo",
    "full_drr_rafo",
]
ADD_METHODS = ["channel_quality_route_plus_prop_slot", "rand_drr_rafo"]
RESIDUAL_METHODS = [
    "nominal",
    "channel_quality_route_only",
    "channel_quality_route_plus_prop_slot",
    "tail_only",
    "fixed_guard",
    "full_drr_rafo",
]
TRAFFIC_METHODS = [
    "nominal",
    "fixed_guard",
    "channel_quality_route_only",
    "channel_quality_route_plus_prop_slot",
    "tail_only",
    "full_drr_rafo",
]
RUN_DIR = Path("codex_runs") / "2026-06-18_final_experiment_design_v7"


def run(cmd: list[str], root: Path) -> None:
    print("+ " + " ".join(str(part) for part in cmd))
    subprocess.run(cmd, cwd=root, check=True)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def read_table(path: Path) -> list[dict[str, str]]:
    return read_csv(path) if path.exists() else []


def group(rows: list[dict[str, Any]], keys: list[str]) -> dict[tuple[str, ...], list[dict[str, Any]]]:
    result: dict[tuple[str, ...], list[dict[str, Any]]] = collections.defaultdict(list)
    for row in rows:
        result[tuple(str(row.get(key, "")) for key in keys)].append(row)
    return result


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def summarize(rows: list[dict[str, Any]], keys: list[str], metrics: list[str]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for key, grouped in sorted(group(rows, keys).items()):
        record: dict[str, Any] = {keys[i]: key[i] for i in range(len(keys))}
        for metric in metrics:
            record[metric] = mean([as_float(row.get(metric), 0.0) for row in grouped])
        record["number_of_runs"] = len(grouped)
        out.append(record)
    return out


def execute_native_matrix(
    root: Path,
    output: Path,
    scheduler_ids: list[str],
    scenario_ids: list[str],
    seeds: int = 5,
    residual_risk_scale: float | None = None,
    workloads_per_frame: int = 0,
) -> None:
    generate_cmd = [
        sys.executable,
        "experiments/rc_mac_closed_loop/generate_external_schedule_matrix.py",
        "--output",
        str(output),
        "--tier",
        "tier2",
        "--seeds",
        str(seeds),
        "--scenario-ids",
        ",".join(scenario_ids),
        "--scheduler-ids",
        ",".join(scheduler_ids),
    ]
    if residual_risk_scale is not None:
        generate_cmd.extend(["--residual-risk-scale", str(residual_risk_scale)])
    if workloads_per_frame:
        generate_cmd.extend(["--workloads-per-frame", str(workloads_per_frame)])
    run(generate_cmd, root)
    run(
        [
            sys.executable,
            "experiments/rc_mac_closed_loop/run_external_schedule_native_eval.py",
            "--output",
            str(output),
            "--matrix",
            str(output / "external_schedule_matrix"),
        ],
        root,
    )
    run([sys.executable, "experiments/rc_mac_closed_loop/extract_external_schedule_native_events.py", "--output", str(output)], root)
    run([sys.executable, "experiments/rc_mac_closed_loop/build_external_schedule_native_packet_matrix.py", "--output", str(output)], root)
    run(
        [
            sys.executable,
            "experiments/rc_mac_closed_loop/build_original_packet_outcome_matrix.py",
            "--output",
            str(output),
        ],
        root,
    )


def filter_methods(rows: list[dict[str, str]], methods: list[str]) -> list[dict[str, str]]:
    allowed = set(methods)
    return [row for row in rows if row.get("scheduler_id") in allowed]


def combine_main_matrix(root: Path, base_run: Path, output: Path) -> None:
    main = output / "main_matrix"
    base_tables = base_run / "tables"
    base_events = filter_methods(read_table(base_tables / "native_packet_event_log_normalized_with_channel_quality_baseline.csv"), MAIN_METHODS)
    new_events = filter_methods(read_table(main / "tables" / "native_packet_event_log_normalized.csv"), ADD_METHODS)
    final_events = base_events + new_events
    write_csv(main / "native_packet_event_log_normalized_final.csv", final_events)

    base_hop = filter_methods(read_table(base_tables / "native_packet_outcome_matrix_with_channel_quality_baseline.csv"), MAIN_METHODS)
    new_hop = filter_methods(read_table(main / "tables" / "native_packet_outcome_matrix.csv"), ADD_METHODS)
    final_hop = base_hop + new_hop
    write_csv(main / "native_packet_outcome_matrix_final.csv", final_hop)

    manifest_rows = []
    for row in final_hop:
        manifest_rows.append(
            {
                "scenario_name": row["scenario_name"],
                "seed": row["seed"],
                "scheduler_id": row["scheduler_id"],
                "source": "new_native_v7" if row["scheduler_id"] in ADD_METHODS else "reused_native_v6",
                "native_execution": "yes",
            }
        )
    write_csv(main / "main_matrix_run_manifest.csv", manifest_rows)

    run(
        [
            sys.executable,
            "experiments/rc_mac_closed_loop/build_original_packet_outcome_matrix.py",
            "--output",
            str(main),
            "--event-log",
            str(main / "native_packet_event_log_normalized_final.csv"),
            "--hop-matrix",
            str(main / "native_packet_outcome_matrix_final.csv"),
            "--output-dir",
            str(main),
            "--suffix",
            "_final",
        ],
        root,
    )
    original = read_table(main / "native_original_packet_outcome_matrix_final.csv")
    scheduler_summary = read_table(main / "native_original_packet_outcome_summary_by_scheduler_final.csv")
    scenario_summary = read_table(main / "native_original_packet_outcome_summary_by_scenario_final.csv")
    write_csv(main / "native_original_packet_summary_by_scheduler_final.csv", scheduler_summary)
    write_csv(main / "native_original_packet_summary_by_scenario_final.csv", scenario_summary)
    write_csv(
        main / "native_guard_frame_tradeoff_summary_final.csv",
        summarize(
            original,
            ["scheduler_id"],
            ["original_packet_delivery_ratio", "guard_overhead_mean", "frame_length_mean", "goodput_bps"],
        ),
    )
    write_csv(main / "native_runtime_summary_final.csv", summarize(original, ["scheduler_id"], ["runtime_mean_ms"]))
    write_csv(
        main / "native_drop_reason_summary_final.csv",
        summarize(
            original,
            ["scheduler_id"],
            [
                "route_failed_original_packets",
                "channel_failed_original_packets",
                "timeout_failed_original_packets",
                "unknown_failed_original_packets",
                "missing_rx_original_packets",
            ],
        ),
    )


def run_residual_sweep(root: Path, output: Path) -> None:
    sweep = output / "sensitivity_residual_risk"
    all_rows: list[dict[str, Any]] = []
    for scale in [0.0, 0.5, 1.0, 1.5, 2.0]:
        run_dir = sweep / f"risk_{str(scale).replace('.', '_')}"
        execute_native_matrix(
            root,
            run_dir,
            RESIDUAL_METHODS,
            ["compound_mismatch"],
            seeds=5,
            residual_risk_scale=scale,
        )
        for row in read_table(run_dir / "tables" / "native_original_packet_outcome_matrix.csv"):
            item = dict(row)
            item["residual_risk_scale"] = scale
            all_rows.append(item)
    write_csv(sweep / "residual_risk_sweep_matrix.csv", all_rows)
    summary = summarize(
        all_rows,
        ["residual_risk_scale", "scheduler_id"],
        [
            "original_packet_delivery_ratio",
            "route_failed_original_packets",
            "guard_overhead_mean",
            "frame_length_mean",
            "goodput_bps",
            "runtime_mean_ms",
        ],
    )
    write_csv(sweep / "residual_risk_sweep_summary.csv", summary)
    write_text(
        sweep / "residual_risk_sweep_report.md",
        "# Residual-Risk Intensity Sweep Report\n\n"
        "Scenario: `compound_mismatch`.\n\n"
        "The sweep varies residual-risk intensity over `0.0, 0.5, 1.0, 1.5, 2.0` and executes all rows through the native external-schedule packet interface.\n\n"
        f"matrix_rows = {len(all_rows)}\n"
        f"summary_rows = {len(summary)}\n"
        "residual_sweep_status = complete\n",
    )


def run_traffic_sweep(root: Path, output: Path) -> None:
    sweep = output / "sensitivity_traffic_load"
    all_rows: list[dict[str, Any]] = []
    for load in [6, 12, 18, 24]:
        run_dir = sweep / f"load_{load:02d}"
        execute_native_matrix(
            root,
            run_dir,
            TRAFFIC_METHODS,
            ["compound_mismatch"],
            seeds=5,
            workloads_per_frame=load,
        )
        for row in read_table(run_dir / "tables" / "native_original_packet_outcome_matrix.csv"):
            item = dict(row)
            item["offered_original_packets_per_frame"] = load
            all_rows.append(item)
    write_csv(sweep / "traffic_load_sweep_matrix.csv", all_rows)
    summary = summarize(
        all_rows,
        ["offered_original_packets_per_frame", "scheduler_id"],
        [
            "original_packet_delivery_ratio",
            "frame_length_mean",
            "goodput_bps",
            "guard_overhead_mean",
            "runtime_mean_ms",
        ],
    )
    write_csv(sweep / "traffic_load_sweep_summary.csv", summary)
    write_text(
        sweep / "traffic_load_sweep_report.md",
        "# Traffic-Load Sweep Report\n\n"
        "Scenario: `compound_mismatch`.\n\n"
        "The sweep varies offered original packets per frame over `6, 12, 18, 24` and executes all rows through the native external-schedule packet interface.\n\n"
        f"matrix_rows = {len(all_rows)}\n"
        f"summary_rows = {len(summary)}\n"
        "traffic_sweep_status = complete\n",
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-run", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=RUN_DIR)
    parser.add_argument("--add-methods", default=",".join(ADD_METHODS))
    parser.add_argument("--skip-sensitivity", action="store_true")
    args = parser.parse_args()

    root = repo_root_from()
    output = args.output
    output.mkdir(parents=True, exist_ok=True)
    add_methods = [item.strip() for item in args.add_methods.split(",") if item.strip()]

    execute_native_matrix(root, output / "main_matrix", add_methods, ["aligned_benign", "seasonal_mismatch", "spatial_mismatch", "compound_mismatch", "heavy_tail_stress"], seeds=5)
    combine_main_matrix(root, args.base_run, output)
    if not args.skip_sensitivity:
        run_residual_sweep(root, output)
        run_traffic_sweep(root, output)

    write_text(
        output / "main_matrix_execution_report.md",
        "# Main Matrix Execution Report\n\n"
        "The final main matrix contains five scenarios, eight methods, and five seeds. Existing native v6 rows were reused for the six completed methods, and native v7 execution was run for LQ-PS and Rand-RAFO.\n\n"
        "new_native_v7_runs = 50\n"
        "reused_native_v6_runs = 150\n"
        "main_matrix_status = complete\n",
    )
    print(f"v7 experiment execution complete under {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
