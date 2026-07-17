#!/usr/bin/env python3
"""Equal-reliability mechanism ablations for Fig. 5."""

from __future__ import annotations

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import Any

import numpy as np

from abmac_experiment_core import (
    RUN_ROOT,
    link_snapshot,
    load_config,
    load_database,
    summarize,
    write_csv,
)
from broadcast_transition_model import transition_cost_matrix
from mechanism_aligned_core import (
    build_estimator_schedule,
    build_order_schedule,
    condition_trace,
    evaluate_schedule_static,
)


RAW = RUN_ROOT / "data" / "raw"
SUMMARY = RUN_ROOT / "data" / "summary"
OPERATING = SUMMARY / "selected_operating_points.json"

_DATABASE = None
_LINKS: dict[int, Any] = {}


def _context(node_count: int):
    global _DATABASE
    if _DATABASE is None:
        _DATABASE = load_database()
    if node_count not in _LINKS:
        _LINKS[node_count] = link_snapshot(_DATABASE, node_count)
    return _LINKS[node_count]


def _worker(job: dict[str, Any]) -> dict[str, Any]:
    config = load_config()
    parameters = dict(job.get("parameters", {}))
    config.update(parameters)
    node_count = int(job["node_count"])
    seed = int(job["seed"])
    alpha = float(job["alpha"])
    condition = str(job["condition"])
    links = _context(node_count)
    history = condition_trace(
        condition,
        int(config["history_frames"]),
        links,
        seed + 1100003,
    )
    if job["kind"] == "estimator":
        label = str(job["estimator"])
        schedule = build_estimator_schedule(label, history, links, alpha, config)
        asymmetry = float("nan")
    else:
        label = str(job["order_variant"])
        schedule = build_order_schedule(label, history, links, alpha, config)
        costs = transition_cost_matrix(
            history,
            links.nominal_s,
            links.windows_s,
            float(config["packet_duration_s"]),
            float(config["switch_time_s"]),
            alpha,
            min_samples=int(config["minimum_transition_samples"]),
            fallback_margin_s=float(config["fallback_margin_s"]),
        ).costs_s
        mask = np.isfinite(costs) & np.isfinite(costs.T)
        asymmetry = float(np.mean(np.abs(costs[mask] - costs.T[mask])) / np.mean(costs[mask]))
    row = evaluate_schedule_static(
        label=label,
        condition=condition,
        node_count=node_count,
        seed=seed,
        alpha=alpha,
        links=links,
        schedule=schedule,
        base_config=config,
        duration_s=float(job["duration_s"]),
    )
    row.update({
        "panel": str(job["panel"]),
        "candidate_id": str(job.get("candidate_id", "")),
        "partition": str(job["partition"]),
        "estimator": str(job.get("estimator", "")),
        "order_variant": str(job.get("order_variant", "")),
        "transition_cost_asymmetry_index": asymmetry,
    })
    return row


def run_jobs(jobs: list[dict[str, Any]], label: str, workers: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=workers) as executor:
        pending = [executor.submit(_worker, job) for job in jobs]
        checkpoint = max(1, len(jobs) // 10)
        for completed, future in enumerate(as_completed(pending), 1):
            rows.append(future.result())
            if completed % checkpoint == 0 or completed == len(jobs):
                print(f"[{label}] {completed}/{len(jobs)}", flush=True)
    return rows


def select_equal_reliability(rows: list[dict[str, Any]], config: dict[str, Any]) -> dict[tuple[str, str], float]:
    selected: dict[tuple[str, str], float] = {}
    groups = {(str(row["condition"]), str(row["method"])) for row in rows}
    for condition, method in groups:
        records: list[tuple[float, dict[str, float]]] = []
        for alpha in sorted({float(row["alpha"]) for row in rows if row["condition"] == condition and row["method"] == method}):
            subset = [row for row in rows if row["condition"] == condition and row["method"] == method and float(row["alpha"]) == alpha]
            records.append((alpha, {
                "frame": float(np.mean([float(row["data_frame_length_s"]) for row in subset])),
                "aoi": float(np.mean([float(row["average_aoi_s"]) for row in subset])),
                "pdr": float(np.mean([float(row["packet_delivery_ratio"]) for row in subset])),
                "conflict": float(np.mean([float(row["scheduling_conflict_rate"]) for row in subset])),
            }))
        feasible = [item for item in records if item[1]["pdr"] >= float(config["reliability_pdr_threshold"]) and item[1]["conflict"] <= float(config["reliability_conflict_threshold"])]
        pool = feasible or records
        if feasible:
            choice = min(pool, key=lambda item: (item[1]["frame"], item[1]["aoi"], item[0]))
        else:
            choice = min(pool, key=lambda item: (max(0.0, float(config["reliability_pdr_threshold"]) - item[1]["pdr"]) + max(0.0, item[1]["conflict"] - float(config["reliability_conflict_threshold"])), item[1]["frame"]))
        selected[(condition, method)] = choice[0]
    return selected


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 4) - 1)))
    args = parser.parse_args()
    config = load_config()
    operating = json.loads(OPERATING.read_text(encoding="utf-8"))
    node_count = int(config["ablation_node_count"])
    calibration_seeds = [int(seed) for seed in config["calibration_seeds"]]
    evaluation_seeds = [int(seed) for seed in config["evaluation_seeds"]]
    alpha_values = [float(value) for value in config["alpha_values"]]
    parameters = {
        "history_frames": 192,
        "minimum_transition_samples": 24,
        "schedule_update_period": 8,
        "fallback_margin_s": 0.0,
    }

    calibration_jobs: list[dict[str, Any]] = []
    panel_a_estimators = ("Marginal", "Gaussian differential", "Empirical differential")
    for estimator in panel_a_estimators:
        for alpha in alpha_values:
            for seed in calibration_seeds:
                calibration_jobs.append({
                    "kind": "estimator", "panel": "a", "estimator": estimator,
                    "condition": "Common-Mode Dominant", "node_count": node_count,
                    "seed": seed, "alpha": alpha, "parameters": parameters,
                    "candidate_id": f"alpha={alpha:.3f}", "partition": "calibration",
                    "duration_s": 600.0,
                })
    panel_b_estimators = ("Gaussian differential", "Empirical differential")
    panel_b_conditions = (
        "Gaussian Model-Matched",
        "Skewed Late-Multipath",
        "Compound Persistent-NLOS",
    )
    for condition in panel_b_conditions:
        for estimator in panel_b_estimators:
            for alpha in alpha_values:
                for seed in calibration_seeds:
                    calibration_jobs.append({
                        "kind": "estimator", "panel": "b", "estimator": estimator,
                        "condition": condition, "node_count": node_count,
                        "seed": seed, "alpha": alpha, "parameters": parameters,
                        "candidate_id": f"alpha={alpha:.3f}", "partition": "calibration",
                        "duration_s": 600.0,
                    })
    calibration = run_jobs(calibration_jobs, "fig5-calibration", args.workers)
    write_csv(RAW / "fig5_ablation_calibration_runs.csv", calibration)
    selected = select_equal_reliability(calibration, config)

    evaluation_jobs: list[dict[str, Any]] = []
    for (condition, estimator), alpha in selected.items():
        panel = "a" if condition == "Common-Mode Dominant" else "b"
        for seed in evaluation_seeds:
            evaluation_jobs.append({
                "kind": "estimator", "panel": panel, "estimator": estimator,
                "condition": condition, "node_count": node_count, "seed": seed,
                "alpha": alpha, "parameters": parameters, "candidate_id": "selected",
                "partition": "independent evaluation", "duration_s": float(config["evaluation_duration_s"]),
            })

    order_alpha = float(operating["rdvs_selected"]["alpha"])
    order_parameters = {key: value for key, value in operating["rdvs_selected"].items() if key != "alpha"}
    for level in ("Low", "Medium", "High"):
        for variant in ("Fixed-ID", "Geometry", "Residual-aware"):
            for seed in evaluation_seeds:
                evaluation_jobs.append({
                    "kind": "order", "panel": "c", "order_variant": variant,
                    "condition": f"Order-Asymmetry-{level}", "node_count": node_count,
                    "seed": seed, "alpha": order_alpha, "parameters": order_parameters,
                    "candidate_id": "frozen", "partition": "independent evaluation",
                    "duration_s": float(config["evaluation_duration_s"]),
                })
    evaluation = run_jobs(evaluation_jobs, "fig5-evaluation", args.workers)
    write_csv(RAW / "fig5_ablation_runs.csv", evaluation)
    metrics = (
        "data_frame_length_s",
        "all_member_throughput_packets_per_s_per_node",
        "average_aoi_s",
        "scheduling_conflict_rate",
        "packet_delivery_ratio",
        "transition_cost_asymmetry_index",
    )
    write_csv(SUMMARY / "fig5_ablation_summary.csv", summarize(evaluation, ("panel", "condition", "method"), metrics))
    payload = {
        "selection_constraint": {"pdr_min": config["reliability_pdr_threshold"], "conflict_max": config["reliability_conflict_threshold"]},
        "selected_alphas": [
            {"condition": condition, "method": method, "alpha": alpha}
            for (condition, method), alpha in sorted(selected.items())
        ],
        "order_alpha": order_alpha,
    }
    (SUMMARY / "fig5_selected_points.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
