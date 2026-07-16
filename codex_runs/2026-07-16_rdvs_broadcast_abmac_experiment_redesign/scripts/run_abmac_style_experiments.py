#!/usr/bin/env python3
"""Run the redesigned RDVS-MAC experiment matrix with standard MAC metrics."""

from __future__ import annotations

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable

import numpy as np

from abmac_experiment_core import (
    RUN_ROOT,
    STANDARD_METRICS,
    empirical_costs,
    estimator_schedule,
    evaluate_protocol,
    evaluate_schedule_state,
    link_snapshot,
    load_config,
    load_database,
    method_control_overhead_s,
    order_schedule,
    residual_trace,
    summarize,
    write_csv,
)
from broadcast_scheduler import solve_heuristic

RAW = RUN_ROOT / "data" / "raw"
SUMMARY = RUN_ROOT / "data" / "summary"
SELECTED = SUMMARY / "selected_tail_parameters.json"

_DATABASE = None
_LINK_CACHE: dict[int, Any] = {}


def _worker_context(node_count: int):
    global _DATABASE
    if _DATABASE is None:
        _DATABASE = load_database()
    if node_count not in _LINK_CACHE:
        _LINK_CACHE[node_count] = link_snapshot(_DATABASE, node_count)
    return _LINK_CACHE[node_count]


def _static_worker(job: dict[str, Any]) -> dict[str, Any]:
    config = load_config()
    links = _worker_context(int(job["node_count"]))
    severity = job.get("severity")
    history = residual_trace(
        str(job["condition"]),
        int(config["history_frames"]),
        links,
        int(job["seed"]),
        severity=severity,
    )
    truth = residual_trace(
        str(job["condition"]),
        int(job["frames"]),
        links,
        int(job["seed"]) + 1000003,
        severity=severity,
    )
    row, _ = evaluate_protocol(
        method=str(job["method"]),
        condition=str(job["condition"]),
        node_count=int(job["node_count"]),
        seed=int(job["seed"]),
        frames=int(job["frames"]),
        alpha=float(job["alpha"]),
        links=links,
        history=history,
        truth=truth,
        config=config,
        severity=severity,
    )
    row.update({key: value for key, value in job.items() if key not in row})
    return row


def _interval_ablation_worker(job: dict[str, Any]) -> dict[str, Any]:
    config = load_config()
    links = _worker_context(int(job["node_count"]))
    history = residual_trace(
        str(job["condition"]),
        int(config["history_frames"]),
        links,
        int(job["seed"]),
    )
    truth = residual_trace(
        str(job["condition"]),
        int(job["frames"]),
        links,
        int(job["seed"]) + 1000003,
    )
    costs, _ = empirical_costs(history, links, float(job["alpha"]), config)
    common_order = solve_heuristic(
        costs,
        links.nominal_s,
        candidate_limit=int(config["heuristic_candidate_limit"]),
        max_local_rounds=int(config["heuristic_local_rounds"]),
    ).order
    schedule = estimator_schedule(
        str(job["estimator"]),
        history,
        links,
        float(job["alpha"]),
        config,
        common_order,
    )
    control = method_control_overhead_s("RDVS-MAC", int(job["node_count"]), config)
    row, _ = evaluate_schedule_state(
        label=str(job["estimator"]),
        condition=str(job["condition"]),
        node_count=int(job["node_count"]),
        seed=int(job["seed"]),
        frames=int(job["frames"]),
        alpha=float(job["alpha"]),
        links=links,
        truth=truth,
        schedule=schedule,
        config=config,
        control_overhead_s=control,
    )
    row["estimator"] = str(job["estimator"])
    return row


def _order_ablation_worker(job: dict[str, Any]) -> dict[str, Any]:
    config = load_config()
    links = _worker_context(int(job["node_count"]))
    history = residual_trace(
        str(job["condition"]),
        int(config["history_frames"]),
        links,
        int(job["seed"]),
    )
    truth = residual_trace(
        str(job["condition"]),
        int(job["frames"]),
        links,
        int(job["seed"]) + 1000003,
    )
    schedule = order_schedule(
        str(job["order_variant"]),
        history,
        links,
        float(job["alpha"]),
        int(job["seed"]) + 9001,
        config,
    )
    control = method_control_overhead_s("RDVS-MAC", int(job["node_count"]), config)
    row, _ = evaluate_schedule_state(
        label=str(job["order_variant"]),
        condition=str(job["condition"]),
        node_count=int(job["node_count"]),
        seed=int(job["seed"]),
        frames=int(job["frames"]),
        alpha=float(job["alpha"]),
        links=links,
        truth=truth,
        schedule=schedule,
        config=config,
        control_overhead_s=control,
    )
    row["order_variant"] = str(job["order_variant"])
    return row


def run_jobs(
    jobs: list[dict[str, Any]],
    worker: Callable[[dict[str, Any]], dict[str, Any]],
    label: str,
    workers: int,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(worker, job): job for job in jobs}
        completed = 0
        for future in as_completed(futures):
            rows.append(future.result())
            completed += 1
            if completed == len(jobs) or completed % max(1, len(jobs) // 10) == 0:
                print(f"[{label}] {completed}/{len(jobs)}", flush=True)
    return sorted(
        rows,
        key=lambda row: (
            str(row.get("condition", "")),
            float(row.get("severity_eta") or -1),
            int(row.get("node_count", 0)),
            str(row.get("method", "")),
            float(row.get("alpha", 0.0)),
            int(row.get("seed", 0)),
        ),
    )


def choose_alpha(rows: list[dict[str, Any]]) -> dict[str, float]:
    selected: dict[str, float] = {}
    for method in sorted({str(row["method"]) for row in rows}):
        means: dict[float, tuple[float, float]] = {}
        for alpha in sorted({float(row["alpha"]) for row in rows if row["method"] == method}):
            subset = [row for row in rows if row["method"] == method and float(row["alpha"]) == alpha]
            means[alpha] = (
                float(np.mean([float(row["average_update_interval_s"]) for row in subset])),
                float(np.mean([float(row["collision_rate"]) for row in subset])),
            )
        best_interval = min(value[0] for value in means.values())
        candidates = [
            (alpha, value)
            for alpha, value in means.items()
            if value[0] <= 1.01 * best_interval
        ]
        selected[method] = min(candidates, key=lambda item: (item[1][1], item[1][0], item[0]))[0]
    return selected


def run_alpha(config: dict[str, Any], workers: int) -> dict[str, float]:
    jobs = [
        {
            "method": method,
            "condition": "Composite Residual Family",
            "severity": float(config["alpha_severity"]),
            "node_count": int(config["alpha_node_count"]),
            "seed": int(seed),
            "frames": int(config["alpha_frames"]),
            "alpha": float(alpha),
            "partition": "calibration",
        }
        for method in ("Gaussian-Differential", "RDVS-MAC")
        for alpha in config["alpha_values"]
        for seed in config["calibration_seeds"]
    ]
    rows = run_jobs(jobs, _static_worker, "alpha-calibration", workers)
    write_csv(RAW / "exp1_alpha_calibration_runs.csv", rows)
    summary = summarize(rows, ("method", "alpha"), STANDARD_METRICS)
    write_csv(SUMMARY / "exp1_alpha_calibration_summary.csv", summary)
    selected = choose_alpha(rows)
    SELECTED.parent.mkdir(parents=True, exist_ok=True)
    SELECTED.write_text(json.dumps(selected, indent=2) + "\n", encoding="utf-8")
    evaluation_jobs = [
        {
            "method": method,
            "condition": "Composite Residual Family",
            "severity": float(config["alpha_severity"]),
            "node_count": int(config["alpha_node_count"]),
            "seed": int(seed),
            "frames": int(config["alpha_frames"]),
            "alpha": float(alpha),
            "partition": "held-out evaluation",
        }
        for method, alpha in selected.items()
        for seed in config["evaluation_seeds"]
    ]
    evaluation = run_jobs(evaluation_jobs, _static_worker, "alpha-evaluation", workers)
    write_csv(RAW / "exp1_alpha_heldout_runs.csv", evaluation)
    write_csv(
        SUMMARY / "exp1_alpha_heldout_summary.csv",
        summarize(evaluation, ("method", "alpha"), STANDARD_METRICS),
    )
    print(f"[alpha-selected] {selected}", flush=True)
    return selected


def read_selected() -> dict[str, float]:
    if not SELECTED.exists():
        raise FileNotFoundError("Run the alpha stage before dependent experiments")
    return {key: float(value) for key, value in json.loads(SELECTED.read_text()).items()}


def run_scale(config: dict[str, Any], selected: dict[str, float], workers: int) -> None:
    jobs = [
        {
            "method": method,
            "condition": "Composite Residual Family",
            "severity": float(config["scale_severity"]),
            "node_count": int(node_count),
            "seed": int(seed),
            "frames": int(config["scale_frames"]),
            "alpha": float(selected["RDVS-MAC"]),
        }
        for node_count in config["scale_node_counts"]
        for method in config["external_methods"]
        for seed in config["evaluation_seeds"]
    ]
    rows = run_jobs(jobs, _static_worker, "scale", workers)
    write_csv(RAW / "exp2_scale_runs.csv", rows)
    write_csv(SUMMARY / "exp2_scale_summary.csv", summarize(rows, ("node_count", "method"), STANDARD_METRICS))


def run_severity(config: dict[str, Any], selected: dict[str, float], workers: int) -> None:
    jobs = [
        {
            "method": method,
            "condition": "Composite Residual Family",
            "severity": float(severity),
            "node_count": int(config["severity_node_count"]),
            "seed": int(seed),
            "frames": int(config["severity_frames"]),
            "alpha": float(selected["RDVS-MAC"]),
        }
        for severity in config["severity_values"]
        for method in config["external_methods"]
        for seed in config["evaluation_seeds"]
    ]
    rows = run_jobs(jobs, _static_worker, "severity", workers)
    write_csv(RAW / "exp3_severity_runs.csv", rows)
    write_csv(SUMMARY / "exp3_severity_summary.csv", summarize(rows, ("severity_eta", "method"), STANDARD_METRICS))


def run_ablation(config: dict[str, Any], selected: dict[str, float], workers: int) -> None:
    base = {
        "node_count": int(config["ablation_node_count"]),
        "frames": int(config["ablation_frames"]),
        "alpha": float(selected["RDVS-MAC"]),
    }
    interval_jobs = [
        {**base, "condition": condition, "estimator": estimator, "seed": int(seed)}
        for condition in config["mechanism_conditions"]
        for estimator in config["interval_estimators"]
        for seed in config["evaluation_seeds"]
    ]
    interval = run_jobs(interval_jobs, _interval_ablation_worker, "interval-ablation", workers)
    write_csv(RAW / "exp4a_interval_ablation_runs.csv", interval)
    write_csv(
        SUMMARY / "exp4a_interval_ablation_summary.csv",
        summarize(interval, ("condition", "estimator"), (*STANDARD_METRICS, "data_frame_length_s")),
    )
    order_jobs = [
        {**base, "condition": condition, "order_variant": variant, "seed": int(seed)}
        for condition in config["mechanism_conditions"]
        for variant in config["order_variants"]
        for seed in config["evaluation_seeds"]
    ]
    order = run_jobs(order_jobs, _order_ablation_worker, "order-ablation", workers)
    write_csv(RAW / "exp4b_order_ablation_runs.csv", order)
    write_csv(
        SUMMARY / "exp4b_order_ablation_summary.csv",
        summarize(order, ("condition", "order_variant"), (*STANDARD_METRICS, "data_frame_length_s")),
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=("alpha", "scale", "severity", "ablation", "all"), default="all")
    parser.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 4) - 1)))
    args = parser.parse_args()
    config = load_config()
    RAW.mkdir(parents=True, exist_ok=True)
    SUMMARY.mkdir(parents=True, exist_ok=True)
    selected = run_alpha(config, args.workers) if args.stage in {"alpha", "all"} else read_selected()
    if args.stage in {"scale", "all"}:
        run_scale(config, selected, args.workers)
    if args.stage in {"severity", "all"}:
        run_severity(config, selected, args.workers)
    if args.stage in {"ablation", "all"}:
        run_ablation(config, selected, args.workers)


if __name__ == "__main__":
    main()
