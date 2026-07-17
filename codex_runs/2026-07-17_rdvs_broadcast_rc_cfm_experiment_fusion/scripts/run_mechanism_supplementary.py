#!/usr/bin/env python3
"""Supplementary severity, scale, PHY, control, runtime, and random-order checks."""

from __future__ import annotations

import argparse
import json
import os
from typing import Any

from abmac_experiment_core import (
    RUN_ROOT,
    link_snapshot,
    load_config,
    load_database,
    summarize,
    write_csv,
)
from mechanism_aligned_core import MAIN_METHODS, build_protocol_schedule, condition_trace
from run_mechanism_ablation import _worker as ablation_worker
from run_mechanism_aligned_experiments import (
    _method_parameters,
    _worker,
    run_jobs,
)


RAW = RUN_ROOT / "data" / "raw"
SUMMARY = RUN_ROOT / "data" / "summary"

SUPP_METRICS = (
    "all_member_throughput_packets_per_s_per_node",
    "average_aoi_s",
    "scheduling_conflict_rate",
    "packet_delivery_ratio",
    "receiver_copy_throughput_packets_per_s_per_node",
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 4) - 1)))
    args = parser.parse_args()
    config = load_config()
    operating = json.loads((SUMMARY / "selected_operating_points.json").read_text(encoding="utf-8"))
    seeds = [int(seed) for seed in config["evaluation_seeds"]]

    severity_jobs: list[dict[str, Any]] = []
    for severity in config["severity_values"]:
        for method in MAIN_METHODS:
            alpha, parameters = _method_parameters(method, operating, config)
            for seed in seeds:
                severity_jobs.append({
                    "method": method,
                    "condition": f"Severity-{float(severity):.1f}",
                    "severity_eta": float(severity),
                    "node_count": int(config["severity_node_count"]),
                    "seed": seed,
                    "alpha": alpha,
                    "parameters": parameters,
                    "candidate_id": "frozen",
                    "partition": "independent supplementary evaluation",
                })
    severity = run_jobs(severity_jobs, "supp-severity", args.workers)
    write_csv(RAW / "supp_severity_runs.csv", severity)
    write_csv(SUMMARY / "supp_severity_summary.csv", summarize(severity, ("severity_eta", "method"), SUPP_METRICS))

    large_jobs: list[dict[str, Any]] = []
    for node_count in config["scale_supplement_node_counts"]:
        for method in MAIN_METHODS:
            alpha, parameters = _method_parameters(method, operating, config)
            for seed in seeds[:5]:
                large_jobs.append({
                    "method": method,
                    "condition": "Composite Representative",
                    "node_count": int(node_count),
                    "seed": seed,
                    "alpha": alpha,
                    "parameters": parameters,
                    "duration_s": 900.0,
                    "candidate_id": "frozen",
                    "partition": "independent supplementary evaluation",
                })
    large = run_jobs(large_jobs, "supp-large-scale", args.workers)
    write_csv(RAW / "supp_large_scale_runs.csv", large)
    write_csv(SUMMARY / "supp_large_scale_summary.csv", summarize(large, ("node_count", "method"), SUPP_METRICS))

    control_jobs = []
    rdvs_alpha, rdvs_parameters = _method_parameters("RDVS-MAC", operating, config)
    for period in config["supplement_control_periods"]:
        for seed in seeds:
            control_jobs.append({
                "method": "RDVS-MAC",
                "condition": "Composite Representative",
                "node_count": int(config["severity_node_count"]),
                "seed": seed,
                "alpha": rdvs_alpha,
                "parameters": {**rdvs_parameters, "schedule_update_period": int(period)},
                "control_period": int(period),
                "duration_s": 900.0,
                "candidate_id": "control-period",
                "partition": "independent supplementary evaluation",
            })
    control = run_jobs(control_jobs, "supp-control", args.workers)
    write_csv(RAW / "supp_control_period_runs.csv", control)
    write_csv(SUMMARY / "supp_control_period_summary.csv", summarize(control, ("control_period",), (*SUPP_METRICS, "control_overhead_s")))

    phy_jobs = []
    for offset in config["supplement_snr_offsets_db"]:
        for width in config["supplement_per_widths_db"]:
            for method in ("NSPP-style Gaussian scheduler", "RDVS-MAC"):
                alpha, parameters = _method_parameters(method, operating, config)
                parameters = {
                    **parameters,
                    "target_snr_db": float(config["target_snr_db"]) + float(offset),
                    "per_logistic_width_db": float(width),
                }
                for seed in seeds:
                    phy_jobs.append({
                        "method": method,
                        "condition": "Composite Representative",
                        "node_count": int(config["severity_node_count"]),
                        "seed": seed,
                        "alpha": alpha,
                        "parameters": parameters,
                        "snr_offset_db": float(offset),
                        "per_width_db": float(width),
                        "duration_s": 900.0,
                        "candidate_id": "phy-sensitivity",
                        "partition": "independent supplementary evaluation",
                    })
    phy = run_jobs(phy_jobs, "supp-phy", args.workers)
    write_csv(RAW / "supp_phy_runs.csv", phy)
    write_csv(SUMMARY / "supp_phy_summary.csv", summarize(phy, ("snr_offset_db", "per_width_db", "method"), SUPP_METRICS))

    random_jobs = []
    order_parameters = {key: value for key, value in operating["rdvs_selected"].items() if key != "alpha"}
    for level in ("Low", "Medium", "High"):
        for seed in seeds:
            random_jobs.append({
                "kind": "order",
                "panel": "supp-random",
                "order_variant": "Random",
                "condition": f"Order-Asymmetry-{level}",
                "node_count": int(config["ablation_node_count"]),
                "seed": seed,
                "alpha": rdvs_alpha,
                "parameters": order_parameters,
                "candidate_id": "random",
                "partition": "independent supplementary evaluation",
                "duration_s": 900.0,
            })
    random_rows = run_jobs(random_jobs, "supp-random-order", args.workers, worker=ablation_worker)
    write_csv(RAW / "supp_random_order_runs.csv", random_rows)
    write_csv(SUMMARY / "supp_random_order_summary.csv", summarize(random_rows, ("condition", "method"), ("data_frame_length_s", *SUPP_METRICS)))

    database = load_database()
    runtime_rows = []
    for node_count in config["supplement_runtime_node_counts"]:
        links = link_snapshot(database, int(node_count))
        for seed in seeds:
            history = condition_trace(
                "Composite Representative",
                int(rdvs_parameters["history_frames"]),
                links,
                seed + 1100003,
            )
            schedule = build_protocol_schedule(
                "RDVS-MAC", history, links, rdvs_alpha, {**config, **rdvs_parameters}
            )
            runtime_rows.append({
                "node_count": int(node_count),
                "seed": seed,
                "solver": "Held-Karp" if int(node_count) <= int(config["exact_solver_max_nodes"]) else "bounded directed local search",
                "runtime_ms": schedule.runtime_ms,
                "data_frame_length_s": schedule.cycle_length_s,
            })
        print(f"[supp-runtime] N={node_count}", flush=True)
    write_csv(RAW / "supp_runtime_runs.csv", runtime_rows)
    write_csv(SUMMARY / "supp_runtime_summary.csv", summarize(runtime_rows, ("node_count", "solver"), ("runtime_ms", "data_frame_length_s")))


if __name__ == "__main__":
    main()
