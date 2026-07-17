#!/usr/bin/env python3
"""Run the compact, theory-aligned RDVS-MAC evidence matrix."""

from __future__ import annotations

import argparse
import json
import os
from typing import Any

import numpy as np

from abmac_experiment_core import (
    RUN_ROOT,
    STANDARD_METRICS,
    link_snapshot,
    load_config,
    load_database,
    method_control_overhead_s,
    summarize,
    write_csv,
)
from broadcast_schedule_builder import build_schedule
from broadcast_scheduler import solve_exact_held_karp, solve_heuristic
from broadcast_transition_model import transition_cost_matrix
from mechanism_aligned_core import (
    MAIN_METHODS,
    condition_trace,
    evaluate_schedule_static,
)
from run_mechanism_aligned_experiments import run_jobs, select_candidate


RAW = RUN_ROOT / "data" / "raw"
SUMMARY = RUN_ROOT / "data" / "summary"
COMMON_PARAMETERS = {
    "history_frames": 192,
    "minimum_transition_samples": 12,
    "schedule_update_period": 8,
    "fallback_margin_s": 0.0,
}
ADAPTIVE_METHODS = ("Marginal-Guard", "Gaussian-Differential", "RDVS-MAC")
_DATABASE = None
_LINKS: dict[int, Any] = {}


def context(node_count: int):
    global _DATABASE
    if _DATABASE is None:
        _DATABASE = load_database()
    if node_count not in _LINKS:
        _LINKS[node_count] = link_snapshot(_DATABASE, node_count)
    return _LINKS[node_count]


def calibration_jobs(config: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "method": method,
            "condition": str(config["scale_condition"]),
            "node_count": int(config["alpha_node_count"]),
            "seed": int(seed),
            "alpha": float(alpha),
            "parameters": COMMON_PARAMETERS,
            "duration_s": 900.0,
            "candidate_id": f"alpha={float(alpha):.3f}",
            "partition": "calibration",
        }
        for method in ADAPTIVE_METHODS
        for alpha in config["alpha_values"]
        for seed in config["calibration_seeds"]
    ]


def run_calibration(workers: int) -> dict[str, Any]:
    config = load_config()
    rows = run_jobs(calibration_jobs(config), "calibration", workers)
    write_csv(RAW / "final_calibration_runs.csv", rows)
    write_csv(
        SUMMARY / "final_calibration_summary.csv",
        summarize(rows, ("method", "alpha"), STANDARD_METRICS),
    )
    selected: dict[str, Any] = {}
    for method in ADAPTIVE_METHODS:
        subset = [row for row in rows if row["method"] == method]
        candidate, means, feasible = select_candidate(
            subset, "candidate_id", config
        )
        selected[method] = {
            **COMMON_PARAMETERS,
            "alpha": float(candidate.split("=")[1]),
            "feasible": bool(feasible),
            "calibration_means": means,
        }
    result = {
        "selection_rule": {
            "pdr_min": config["reliability_pdr_threshold"],
            "conflict_max": config["reliability_conflict_threshold"],
            "primary": "maximize completed all-member throughput",
            "tie": "within 1% throughput, minimize AoI then overhead",
        },
        "common_history_parameters": COMMON_PARAMETERS,
        "selected": selected,
        "rdvs_selected": selected["RDVS-MAC"],
        "gaussian_selected": selected["Gaussian-Differential"],
        "marginal_selected": selected["Marginal-Guard"],
    }
    (SUMMARY / "selected_operating_points.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    return result


def read_operating() -> dict[str, Any]:
    return json.loads(
        (SUMMARY / "selected_operating_points.json").read_text(encoding="utf-8")
    )


def method_parameters(
    method: str, operating: dict[str, Any]
) -> tuple[float, dict[str, Any]]:
    if method not in ADAPTIVE_METHODS:
        return 0.05, {}
    selected = dict(operating["selected"][method])
    alpha = float(selected.pop("alpha"))
    selected.pop("feasible", None)
    selected.pop("calibration_means", None)
    return alpha, selected


def formal_jobs(
    config: dict[str, Any], operating: dict[str, Any], mode: str
) -> list[dict[str, Any]]:
    jobs: list[dict[str, Any]] = []
    if mode == "scale":
        cases = [
            (str(config["formal_scale_condition"]), int(node_count))
            for node_count in config["scale_node_counts"]
        ]
    else:
        cases = [
            (str(condition), int(config["severity_node_count"]))
            for condition in config["mechanism_conditions"]
        ]
    for condition, node_count in cases:
        for method in MAIN_METHODS:
            alpha, parameters = method_parameters(method, operating)
            for seed in config["evaluation_seeds"]:
                jobs.append(
                    {
                        "method": method,
                        "condition": condition,
                        "node_count": node_count,
                        "seed": int(seed),
                        "alpha": alpha,
                        "parameters": parameters,
                        "candidate_id": "frozen",
                        "partition": "independent evaluation",
                    }
                )
    return jobs


def run_formal_matrix(workers: int) -> None:
    config = load_config()
    operating = read_operating()
    for mode, raw_name, summary_name, keys in (
        ("scale", "network_scale_runs.csv", "network_scale_summary.csv", ("node_count", "method")),
        ("environment", "environment_runs.csv", "environment_summary.csv", ("condition", "method")),
    ):
        rows = run_jobs(formal_jobs(config, operating, mode), mode, workers)
        write_csv(RAW / raw_name, rows)
        write_csv(SUMMARY / summary_name, summarize(rows, keys, STANDARD_METRICS))

    rdvs = operating["selected"]["RDVS-MAC"]
    pareto_jobs = [
        {
            "method": "RDVS-MAC",
            "condition": str(config["scale_condition"]),
            "node_count": int(config["alpha_node_count"]),
            "seed": int(seed),
            "alpha": float(alpha),
            "parameters": COMMON_PARAMETERS,
            "duration_s": 900.0,
            "candidate_id": f"alpha={float(alpha):.3f}",
            "partition": "independent evaluation",
        }
        for alpha in config["alpha_values"]
        for seed in config["evaluation_seeds"]
    ]
    pareto = run_jobs(pareto_jobs, "fig3-rdvs", workers)
    write_csv(RAW / "fig3_calibration_runs.csv", pareto)
    write_csv(
        SUMMARY / "fig3_calibration_summary.csv",
        summarize(pareto, ("method", "alpha"), STANDARD_METRICS),
    )
    assert float(rdvs["alpha"]) in [float(v) for v in config["alpha_values"]]


def ablation_worker(job: dict[str, Any]) -> dict[str, Any]:
    config = load_config()
    config.update(COMMON_PARAMETERS)
    condition = str(job["condition"])
    node_count = int(job["node_count"])
    seed = int(job["seed"])
    alpha = float(job["alpha"])
    variant = str(job["variant"])
    links = context(node_count)
    history = condition_trace(
        condition, int(config["history_frames"]), links, seed + 1100003
    )
    control = method_control_overhead_s("RDVS-MAC", node_count, config)
    fixed_order = tuple(range(node_count))
    adaptive_slot = variant in {"V1", "V3"}
    optimized_order = variant in {"V2", "V3"}
    method = "RDVS-MAC" if adaptive_slot else "AB-MAC scheduling core"
    schedule = build_schedule(
        method,
        history,
        links.nominal_s,
        links.windows_s,
        alpha,
        config,
        optimize_order=optimized_order,
        order_override=None if optimized_order else fixed_order,
        control_overhead_s=control,
    )
    row = evaluate_schedule_static(
        label=variant,
        condition=condition,
        node_count=node_count,
        seed=seed,
        alpha=alpha,
        links=links,
        schedule=schedule,
        base_config=config,
    )
    row.update(
        {
            "variant": variant,
            "adaptive_slot": adaptive_slot,
            "optimized_cyclic_order": optimized_order,
            "partition": "independent factorial ablation",
        }
    )
    return row


def run_ablation(workers: int) -> None:
    config = load_config()
    operating = read_operating()
    alpha = float(operating["selected"]["RDVS-MAC"]["alpha"])
    jobs = [
        {
            "condition": condition,
            "variant": variant,
            "node_count": int(config["ablation_node_count"]),
            "seed": int(seed),
            "alpha": alpha,
        }
        for condition in config["mechanism_conditions"]
        for variant in ("V0", "V1", "V2", "V3")
        for seed in config["evaluation_seeds"]
    ]
    rows = run_jobs(jobs, "fig10-ablation", workers, worker=ablation_worker)
    metrics = (
        "data_frame_length_s",
        "all_member_throughput_packets_per_s_per_node",
        "average_aoi_s",
        "packet_delivery_ratio",
        "scheduling_conflict_rate",
    )
    write_csv(RAW / "fig10_factorial_ablation_runs.csv", rows)
    write_csv(
        SUMMARY / "fig10_factorial_ablation_summary.csv",
        summarize(rows, ("condition", "variant"), metrics),
    )


def run_complexity() -> None:
    config = load_config()
    operating = read_operating()
    selected = operating["selected"]["RDVS-MAC"]
    alpha = float(selected["alpha"])
    database = load_database()
    runtime_rows: list[dict[str, Any]] = []
    for node_count in config["scale_node_counts"]:
        links = link_snapshot(database, int(node_count))
        control = method_control_overhead_s("RDVS-MAC", int(node_count), {**config, **COMMON_PARAMETERS})
        for seed in config["evaluation_seeds"]:
            history = condition_trace("E4", int(COMMON_PARAMETERS["history_frames"]), links, int(seed) + 1100003)
            result = transition_cost_matrix(
                history,
                links.nominal_s,
                links.windows_s,
                float(config["packet_duration_s"]),
                float(config["switch_time_s"]),
                alpha,
                min_samples=int(COMMON_PARAMETERS["minimum_transition_samples"]),
                fallback_margin_s=float(COMMON_PARAMETERS["fallback_margin_s"]),
            )
            heuristic = solve_heuristic(
                result.costs_s,
                links.nominal_s,
                candidate_limit=int(config["heuristic_candidate_limit"]),
                max_local_rounds=int(config["heuristic_local_rounds"]),
                control_overhead_s=control,
            )
            row = {
                "node_count": int(node_count),
                "seed": int(seed),
                "runtime_ms": heuristic.runtime_ms,
                "frame_length_s": heuristic.cycle_length_s,
                "optimality_gap_percent": np.nan,
            }
            if int(node_count) <= 8:
                exact = solve_exact_held_karp(result.costs_s, control)
                row["optimality_gap_percent"] = 100.0 * (
                    heuristic.cycle_length_s - exact.cycle_length_s
                ) / exact.cycle_length_s
            runtime_rows.append(row)
        print(f"[complexity] N={node_count}", flush=True)
    write_csv(RAW / "complexity_runs.csv", runtime_rows)
    write_csv(
        SUMMARY / "complexity_summary.csv",
        summarize(runtime_rows, ("node_count",), ("runtime_ms", "frame_length_s")),
    )
    gap_rows: list[dict[str, Any]] = []
    for node_count in (5, 6, 7, 8):
        links = link_snapshot(database, node_count)
        control = method_control_overhead_s("RDVS-MAC", node_count, {**config, **COMMON_PARAMETERS})
        for seed in config["evaluation_seeds"]:
            history = condition_trace("E4", int(COMMON_PARAMETERS["history_frames"]), links, int(seed) + 1100003)
            costs = transition_cost_matrix(
                history,
                links.nominal_s,
                links.windows_s,
                float(config["packet_duration_s"]),
                float(config["switch_time_s"]),
                alpha,
                min_samples=int(COMMON_PARAMETERS["minimum_transition_samples"]),
                fallback_margin_s=float(COMMON_PARAMETERS["fallback_margin_s"]),
            ).costs_s
            exact = solve_exact_held_karp(costs, control)
            heuristic = solve_heuristic(
                costs,
                links.nominal_s,
                candidate_limit=int(config["heuristic_candidate_limit"]),
                max_local_rounds=int(config["heuristic_local_rounds"]),
                control_overhead_s=control,
            )
            gap_rows.append(
                {
                    "node_count": node_count,
                    "seed": int(seed),
                    "exact_runtime_ms": exact.runtime_ms,
                    "heuristic_runtime_ms": heuristic.runtime_ms,
                    "optimality_gap_percent": 100.0 * (heuristic.cycle_length_s - exact.cycle_length_s) / exact.cycle_length_s,
                }
            )
    write_csv(RAW / "complexity_exact_gap_runs.csv", gap_rows)
    write_csv(
        SUMMARY / "complexity_exact_gap_summary.csv",
        summarize(gap_rows, ("node_count",), ("exact_runtime_ms", "heuristic_runtime_ms", "optimality_gap_percent")),
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--stage",
        choices=("calibrate", "matrix", "ablation", "complexity", "all"),
        default="all",
    )
    parser.add_argument(
        "--workers", type=int, default=max(1, min(8, (os.cpu_count() or 4) - 1))
    )
    args = parser.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    SUMMARY.mkdir(parents=True, exist_ok=True)
    if args.stage in {"calibrate", "all"}:
        run_calibration(args.workers)
    if args.stage in {"matrix", "all"}:
        run_formal_matrix(args.workers)
    if args.stage in {"ablation", "all"}:
        run_ablation(args.workers)
    if args.stage in {"complexity", "all"}:
        run_complexity()


if __name__ == "__main__":
    main()
