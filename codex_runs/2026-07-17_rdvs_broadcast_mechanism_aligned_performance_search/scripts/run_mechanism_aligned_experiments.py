#!/usr/bin/env python3
"""Calibrate, freeze, and independently evaluate RDVS-MAC experiments."""

from __future__ import annotations

import argparse
import csv
import json
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable

import numpy as np

from abmac_experiment_core import (
    RUN_ROOT,
    STANDARD_METRICS,
    link_snapshot,
    load_config,
    load_database,
    summarize,
    write_csv,
)
from mechanism_aligned_core import MAIN_METHODS, condition_trace, evaluate_static_protocol
from mechanism_diagnostics import diagnose_trace, mechanism_gate


RAW = RUN_ROOT / "data" / "raw"
SUMMARY = RUN_ROOT / "data" / "summary"
REPORTS = RUN_ROOT / "reports"
OPERATING = SUMMARY / "selected_operating_points.json"
FROZEN = SUMMARY / "frozen_scenarios.json"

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
    links = _context(int(job["node_count"]))
    row, _ = evaluate_static_protocol(
        method=str(job["method"]),
        condition=str(job["condition"]),
        node_count=int(job["node_count"]),
        seed=int(job["seed"]),
        alpha=float(job.get("alpha", 0.05)),
        links=links,
        base_config=config,
        parameters=dict(job.get("parameters", {})),
        duration_s=float(job.get("duration_s", config["evaluation_duration_s"])),
    )
    for key, value in job.items():
        if key not in {"parameters"} and key not in row:
            row[key] = value
    row["candidate_id"] = str(job.get("candidate_id", ""))
    row["partition"] = str(job.get("partition", ""))
    return row


def run_jobs(
    jobs: list[dict[str, Any]],
    label: str,
    workers: int,
    worker: Callable[[dict[str, Any]], dict[str, Any]] = _worker,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=workers) as executor:
        pending = {executor.submit(worker, job): job for job in jobs}
        checkpoint = max(1, len(jobs) // 10)
        for completed, future in enumerate(as_completed(pending), 1):
            rows.append(future.result())
            if completed % checkpoint == 0 or completed == len(jobs):
                print(f"[{label}] {completed}/{len(jobs)}", flush=True)
    return sorted(
        rows,
        key=lambda row: (
            str(row.get("condition", "")),
            int(row.get("node_count", 0)),
            str(row.get("method", "")),
            str(row.get("candidate_id", "")),
            float(row.get("alpha", 0.0)),
            int(row.get("seed", 0)),
        ),
    )


def _means(rows: list[dict[str, Any]]) -> dict[str, float]:
    keys = (
        "all_member_throughput_packets_per_s_per_node",
        "average_aoi_s",
        "scheduling_conflict_rate",
        "packet_delivery_ratio",
        "control_overhead_s",
    )
    return {key: float(np.mean([float(row[key]) for row in rows])) for key in keys}


def _constraint_violation(values: dict[str, float], config: dict[str, Any]) -> float:
    pdr_gap = max(0.0, float(config["reliability_pdr_threshold"]) - values["packet_delivery_ratio"])
    conflict_gap = max(0.0, values["scheduling_conflict_rate"] - float(config["reliability_conflict_threshold"]))
    return pdr_gap + conflict_gap


def select_candidate(
    rows: list[dict[str, Any]],
    candidate_key: str,
    config: dict[str, Any],
) -> tuple[str, dict[str, float], bool]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        groups.setdefault(str(row[candidate_key]), []).append(row)
    records = {candidate: _means(members) for candidate, members in groups.items()}
    feasible = [
        candidate
        for candidate, values in records.items()
        if _constraint_violation(values, config) <= 1e-12
    ]
    if feasible:
        best_throughput = max(records[candidate]["all_member_throughput_packets_per_s_per_node"] for candidate in feasible)
        tied = [
            candidate
            for candidate in feasible
            if records[candidate]["all_member_throughput_packets_per_s_per_node"] >= 0.99 * best_throughput
        ]
        selected = min(
            tied,
            key=lambda candidate: (
                records[candidate]["average_aoi_s"],
                records[candidate]["control_overhead_s"],
                candidate,
            ),
        )
        return selected, records[selected], True
    selected = min(
        records,
        key=lambda candidate: (
            _constraint_violation(records[candidate], config),
            -records[candidate]["all_member_throughput_packets_per_s_per_node"],
            records[candidate]["average_aoi_s"],
        ),
    )
    return selected, records[selected], False


def _alpha_jobs(
    config: dict[str, Any],
    seeds: list[int],
    methods: tuple[str, ...],
    partition: str,
) -> list[dict[str, Any]]:
    return [
        {
            "method": method,
            "condition": "Composite Representative",
            "node_count": int(config["alpha_node_count"]),
            "seed": int(seed),
            "alpha": float(alpha),
            "candidate_id": f"alpha={float(alpha):.3f}",
            "partition": partition,
            "duration_s": 900.0,
            "parameters": {
                "history_frames": 192,
                "minimum_transition_samples": 24,
                "schedule_update_period": 4,
                "fallback_margin_s": 0.010,
            },
        }
        for method in methods
        for alpha in config["alpha_values"]
        for seed in seeds
    ]


def run_calibration(config: dict[str, Any], workers: int) -> dict[str, Any]:
    calibration_seeds = [int(seed) for seed in config["calibration_seeds"]]
    methods = ("NSPP-style Gaussian scheduler", "RDVS-MAC")
    alpha_rows = run_jobs(
        _alpha_jobs(config, calibration_seeds, methods, "calibration"),
        "stage-a-alpha",
        workers,
    )
    write_csv(RAW / "calibration_alpha_runs.csv", alpha_rows)
    write_csv(
        SUMMARY / "calibration_alpha_summary.csv",
        summarize(alpha_rows, ("method", "alpha"), STANDARD_METRICS),
    )
    operating: dict[str, Any] = {"stage_a": {}, "selection_rule": {
        "pdr_min": config["reliability_pdr_threshold"],
        "conflict_max": config["reliability_conflict_threshold"],
        "primary": "maximize all-member throughput",
        "tie": "within 1% throughput, minimize AoI then overhead",
    }}
    for method in methods:
        subset = [row for row in alpha_rows if row["method"] == method]
        candidate, values, feasible = select_candidate(subset, "candidate_id", config)
        alpha = float(candidate.split("=")[1])
        operating["stage_a"][method] = {
            "alpha": alpha,
            "feasible": feasible,
            "calibration_means": values,
        }

    aloha_jobs = [
        {
            "method": "Aloha",
            "condition": "Composite Representative",
            "node_count": int(config["alpha_node_count"]),
            "seed": seed,
            "alpha": 0.05,
            "candidate_id": f"backoff={float(backoff):.1f}",
            "partition": "calibration",
            "duration_s": 900.0,
            "parameters": {"aloha_backoff_window_s": float(backoff)},
        }
        for backoff in config["aloha_backoff_candidates_s"]
        for seed in calibration_seeds
    ]
    aloha_rows = run_jobs(aloha_jobs, "aloha-backoff", workers)
    write_csv(RAW / "calibration_aloha_backoff_runs.csv", aloha_rows)
    write_csv(
        SUMMARY / "calibration_aloha_backoff_summary.csv",
        summarize(aloha_rows, ("candidate_id",), STANDARD_METRICS),
    )
    aloha_candidate, aloha_values, _ = select_candidate(
        aloha_rows, "candidate_id", {**config, "reliability_pdr_threshold": 0.0, "reliability_conflict_threshold": 1.0}
    )
    operating["aloha"] = {
        "backoff_window_s": float(aloha_candidate.split("=")[1]),
        "calibration_means": aloha_values,
    }

    base_alpha = float(operating["stage_a"]["RDVS-MAC"]["alpha"])
    current = {
        "history_frames": 192,
        "minimum_transition_samples": 24,
        "schedule_update_period": 4,
        "fallback_margin_s": 0.010,
        "alpha": base_alpha,
    }
    coordinate_sets = (
        ("history_frames", config["history_frame_candidates"]),
        ("minimum_transition_samples", config["minimum_sample_candidates"]),
        ("schedule_update_period", config["schedule_update_period_candidates"]),
        ("fallback_margin_s", config["fallback_margin_candidates_s"]),
    )
    local_rows: list[dict[str, Any]] = []
    stage_records: list[dict[str, Any]] = []
    short_seeds = calibration_seeds[:5]
    for stage_index, (parameter, values) in enumerate(coordinate_sets, 1):
        jobs: list[dict[str, Any]] = []
        for value in values:
            trial = dict(current)
            trial[parameter] = value
            candidate_id = f"S{stage_index}:{parameter}={value}"
            for seed in short_seeds:
                jobs.append({
                    "method": "RDVS-MAC",
                    "condition": "Composite Representative",
                    "node_count": int(config["alpha_node_count"]),
                    "seed": seed,
                    "alpha": float(trial["alpha"]),
                    "candidate_id": candidate_id,
                    "partition": "calibration-coordinate",
                    "duration_s": 900.0,
                    "parameters": {key: value for key, value in trial.items() if key != "alpha"},
                })
        stage_rows = run_jobs(jobs, f"stage-b-{parameter}", workers)
        local_rows.extend(stage_rows)
        candidate, values_mean, feasible = select_candidate(stage_rows, "candidate_id", config)
        selected_value = candidate.split("=", 1)[1]
        if parameter in {"history_frames", "minimum_transition_samples", "schedule_update_period"}:
            current[parameter] = int(float(selected_value))
        else:
            current[parameter] = float(selected_value)
        stage_records.append({
            "stage": stage_index,
            "parameter": parameter,
            "selected": current[parameter],
            "feasible": feasible,
            "means": values_mean,
        })

    alpha_values = [float(value) for value in config["alpha_values"]]
    center_index = min(range(len(alpha_values)), key=lambda index: abs(alpha_values[index] - current["alpha"]))
    local_alphas = alpha_values[max(0, center_index - 2): min(len(alpha_values), center_index + 3)]
    alpha_local_jobs = []
    for alpha in local_alphas:
        trial = dict(current)
        trial["alpha"] = alpha
        for seed in calibration_seeds:
            alpha_local_jobs.append({
                "method": "RDVS-MAC",
                "condition": "Composite Representative",
                "node_count": int(config["alpha_node_count"]),
                "seed": seed,
                "alpha": alpha,
                "candidate_id": f"S5:alpha={alpha:.3f}",
                "partition": "calibration-final",
                "duration_s": 900.0,
                "parameters": {key: value for key, value in current.items() if key != "alpha"},
            })
    final_rows = run_jobs(alpha_local_jobs, "stage-b-alpha", workers)
    local_rows.extend(final_rows)
    candidate, means, feasible = select_candidate(final_rows, "candidate_id", config)
    current["alpha"] = float(candidate.split("=")[1])
    stage_records.append({"stage": 5, "parameter": "alpha", "selected": current["alpha"], "feasible": feasible, "means": means})
    operating["rdvs_selected"] = current
    operating["stage_b_records"] = stage_records
    write_csv(RAW / "calibration_local_search_runs.csv", local_rows)
    OPERATING.write_text(json.dumps(operating, indent=2) + "\n", encoding="utf-8")
    return operating


def run_scenario_freeze(config: dict[str, Any]) -> dict[str, Any]:
    links = link_snapshot(load_database(), int(config["severity_node_count"]))
    rows: list[dict[str, Any]] = []
    for condition in config["mechanism_conditions"]:
        for seed in config["calibration_seeds"]:
            trace = condition_trace(condition, 384, links, int(seed) + 3300001)
            record = diagnose_trace(
                condition,
                trace,
                links.nominal_s,
                links.windows_s,
                float(config["packet_duration_s"]),
                float(config["switch_time_s"]),
            )
            record["seed"] = int(seed)
            passed, failures = mechanism_gate(record)
            record["gate_pass"] = passed
            record["gate_failures"] = "; ".join(failures)
            rows.append(record)
    write_csv(RAW / "scenario_diagnostics_runs.csv", rows)
    metrics = [key for key in rows[0] if key not in {"condition", "seed", "gate_pass", "gate_failures", "samples"}]
    summary = summarize(rows, ("condition",), metrics)
    write_csv(SUMMARY / "scenario_diagnostics_summary.csv", summary)
    frozen = {
        "conditions": list(config["mechanism_conditions"]),
        "all_seed_gates_pass": {
            condition: all(bool(row["gate_pass"]) for row in rows if row["condition"] == condition)
            for condition in config["mechanism_conditions"]
        },
        "diagnostic_file": "data/summary/scenario_diagnostics_summary.csv",
        "truth_factors_held_fixed": [
            "WOA-Bellhop directed geometry and powers",
            "packet size and data rate",
            "target SNR and PER model",
            "traffic generation process",
        ],
    }
    FROZEN.write_text(json.dumps(frozen, indent=2) + "\n", encoding="utf-8")
    return frozen


def read_operating() -> dict[str, Any]:
    return json.loads(OPERATING.read_text(encoding="utf-8"))


def run_nspp_retune(config: dict[str, Any], workers: int) -> dict[str, Any]:
    """Give the Gaussian baseline the same local-search budget as RDVS."""

    operating = read_operating()
    seeds = [int(seed) for seed in config["calibration_seeds"]]
    current: dict[str, Any] = {
        "history_frames": 192,
        "minimum_transition_samples": 24,
        "schedule_update_period": 4,
        "fallback_margin_s": 0.010,
        "alpha": float(operating["stage_a"]["NSPP-style Gaussian scheduler"]["alpha"]),
    }
    coordinate_sets = (
        ("history_frames", config["history_frame_candidates"]),
        ("minimum_transition_samples", config["minimum_sample_candidates"]),
        ("schedule_update_period", config["schedule_update_period_candidates"]),
        ("fallback_margin_s", config["fallback_margin_candidates_s"]),
    )
    rows: list[dict[str, Any]] = []
    records: list[dict[str, Any]] = []
    for stage_index, (parameter, values) in enumerate(coordinate_sets, 1):
        jobs = []
        for value in values:
            trial = dict(current)
            trial[parameter] = value
            candidate_id = f"N{stage_index}:{parameter}={value}"
            for seed in seeds[:5]:
                jobs.append({
                    "method": "NSPP-style Gaussian scheduler",
                    "condition": "Composite Representative",
                    "node_count": int(config["alpha_node_count"]),
                    "seed": seed,
                    "alpha": float(trial["alpha"]),
                    "candidate_id": candidate_id,
                    "partition": "calibration-coordinate",
                    "duration_s": 900.0,
                    "parameters": {key: value for key, value in trial.items() if key != "alpha"},
                })
        stage_rows = run_jobs(jobs, f"nspp-{parameter}", workers)
        rows.extend(stage_rows)
        candidate, means, feasible = select_candidate(stage_rows, "candidate_id", config)
        selected_value = candidate.split("=", 1)[1]
        current[parameter] = (
            int(float(selected_value))
            if parameter in {"history_frames", "minimum_transition_samples", "schedule_update_period"}
            else float(selected_value)
        )
        records.append({"stage": stage_index, "parameter": parameter, "selected": current[parameter], "feasible": feasible, "means": means})
    alpha_values = [float(value) for value in config["alpha_values"]]
    center = min(range(len(alpha_values)), key=lambda index: abs(alpha_values[index] - current["alpha"]))
    local_alphas = alpha_values[max(0, center - 2): min(len(alpha_values), center + 3)]
    final_jobs = []
    for alpha in local_alphas:
        for seed in seeds:
            final_jobs.append({
                "method": "NSPP-style Gaussian scheduler",
                "condition": "Composite Representative",
                "node_count": int(config["alpha_node_count"]),
                "seed": seed,
                "alpha": alpha,
                "candidate_id": f"N5:alpha={alpha:.3f}",
                "partition": "calibration-final",
                "duration_s": 900.0,
                "parameters": {key: value for key, value in current.items() if key != "alpha"},
            })
    final_rows = run_jobs(final_jobs, "nspp-alpha", workers)
    rows.extend(final_rows)
    candidate, means, feasible = select_candidate(final_rows, "candidate_id", config)
    current["alpha"] = float(candidate.split("=")[1])
    records.append({"stage": 5, "parameter": "alpha", "selected": current["alpha"], "feasible": feasible, "means": means})
    operating["nspp_selected"] = current
    operating["nspp_stage_b_records"] = records
    write_csv(RAW / "calibration_nspp_local_search_runs.csv", rows)
    OPERATING.write_text(json.dumps(operating, indent=2) + "\n", encoding="utf-8")
    return operating


def refine_boundary_alphas(config: dict[str, Any], workers: int) -> dict[str, Any]:
    """Resolve the reliability boundary more finely without evaluation seeds."""

    operating = read_operating()
    seeds = [int(seed) for seed in config["calibration_seeds"]]
    grids = {
        "RDVS-MAC": [0.030, 0.035, 0.040, 0.045, 0.050, 0.055, 0.060],
        "NSPP-style Gaussian scheduler": [0.100, 0.110, 0.120, 0.130, 0.140, 0.150],
    }
    rows: list[dict[str, Any]] = []
    for method, alphas in grids.items():
        key = "rdvs_selected" if method == "RDVS-MAC" else "nspp_selected"
        parameters = dict(operating[key])
        parameters.pop("alpha", None)
        jobs = [
            {
                "method": method,
                "condition": "Composite Representative",
                "node_count": int(config["alpha_node_count"]),
                "seed": seed,
                "alpha": alpha,
                "candidate_id": f"fine-alpha={alpha:.3f}",
                "partition": "calibration-boundary-refinement",
                "duration_s": 900.0,
                "parameters": parameters,
            }
            for alpha in alphas for seed in seeds
        ]
        method_rows = run_jobs(jobs, f"fine-alpha-{method}", workers)
        rows.extend(method_rows)
        candidate, means, feasible = select_candidate(method_rows, "candidate_id", config)
        selected = float(candidate.split("=")[1])
        operating[key]["alpha"] = selected
        operating.setdefault("boundary_refinement", {})[method] = {
            "alpha": selected,
            "feasible": feasible,
            "calibration_means": means,
            "candidate_grid": alphas,
        }
    write_csv(RAW / "calibration_boundary_alpha_runs.csv", rows)
    OPERATING.write_text(json.dumps(operating, indent=2) + "\n", encoding="utf-8")
    return operating


def _method_parameters(method: str, operating: dict[str, Any], config: dict[str, Any]) -> tuple[float, dict[str, Any]]:
    if method == "RDVS-MAC":
        selected = dict(operating["rdvs_selected"])
        alpha = float(selected.pop("alpha"))
        return alpha, selected
    if method == "NSPP-style Gaussian scheduler":
        selected = dict(operating.get("nspp_selected", {
            "alpha": operating["stage_a"][method]["alpha"],
            "history_frames": 192,
            "minimum_transition_samples": 24,
            "schedule_update_period": 4,
            "fallback_margin_s": 0.010,
        }))
        alpha = float(selected.pop("alpha"))
        return alpha, selected
    if method == "Aloha":
        return 0.05, {"aloha_backoff_window_s": float(operating["aloha"]["backoff_window_s"])}
    return 0.05, {}


def run_independent_evaluation(config: dict[str, Any], operating: dict[str, Any], workers: int) -> None:
    evaluation_seeds = [int(seed) for seed in config["evaluation_seeds"]]
    scale_jobs: list[dict[str, Any]] = []
    for node_count in config["scale_node_counts"]:
        for method in MAIN_METHODS:
            alpha, parameters = _method_parameters(method, operating, config)
            for seed in evaluation_seeds:
                scale_jobs.append({
                    "method": method,
                    "condition": "Composite Representative",
                    "node_count": int(node_count),
                    "seed": seed,
                    "alpha": alpha,
                    "parameters": parameters,
                    "candidate_id": "frozen",
                    "partition": "independent evaluation",
                })
    scale = run_jobs(scale_jobs, "fig3-scale", workers)
    write_csv(RAW / "fig3_scale_runs.csv", scale)
    write_csv(SUMMARY / "fig3_scale_summary.csv", summarize(scale, ("node_count", "method"), STANDARD_METRICS))

    mechanism_methods = (
        "Fixed-TDMA",
        "AST-TDMA scheduling core",
        "AB-MAC scheduling core",
        "NSPP-style Gaussian scheduler",
        "RDVS-MAC",
    )
    mechanism_jobs: list[dict[str, Any]] = []
    for condition in config["mechanism_conditions"]:
        for method in mechanism_methods:
            alpha, parameters = _method_parameters(method, operating, config)
            for seed in evaluation_seeds:
                mechanism_jobs.append({
                    "method": method,
                    "condition": condition,
                    "node_count": int(config["severity_node_count"]),
                    "seed": seed,
                    "alpha": alpha,
                    "parameters": parameters,
                    "candidate_id": "frozen",
                    "partition": "independent evaluation",
                })
    mechanism = run_jobs(mechanism_jobs, "fig4-mechanisms", workers)
    write_csv(RAW / "fig4_mechanism_runs.csv", mechanism)
    write_csv(SUMMARY / "fig4_mechanism_summary.csv", summarize(mechanism, ("condition", "method"), STANDARD_METRICS))

    pareto_jobs = _alpha_jobs(config, evaluation_seeds, ("NSPP-style Gaussian scheduler", "RDVS-MAC"), "independent evaluation")
    pareto = run_jobs(pareto_jobs, "fig2-pareto", workers)
    write_csv(RAW / "fig2_pareto_runs.csv", pareto)
    write_csv(SUMMARY / "fig2_pareto_summary.csv", summarize(pareto, ("method", "alpha"), STANDARD_METRICS))

    load_jobs: list[dict[str, Any]] = []
    for load, period in config["traffic_load_periods_s"].items():
        for method in MAIN_METHODS:
            alpha, parameters = _method_parameters(method, operating, config)
            parameters = {**parameters, "traffic_generation_period_s": float(period), "aloha_attempt_period_s": float(period)}
            if method == "Aloha":
                parameters["aloha_backoff_window_s"] = min(float(operating["aloha"]["backoff_window_s"]), float(period) - float(config["packet_duration_s"]) - 0.01)
            for seed in evaluation_seeds:
                load_jobs.append({
                    "method": method,
                    "condition": "Composite Representative",
                    "node_count": int(config["severity_node_count"]),
                    "seed": seed,
                    "alpha": alpha,
                    "parameters": parameters,
                    "traffic_load": load,
                    "candidate_id": "frozen",
                    "partition": "independent supplementary evaluation",
                })
    loads = run_jobs(load_jobs, "supp-load", workers)
    write_csv(RAW / "supp_traffic_load_runs.csv", loads)
    write_csv(SUMMARY / "supp_traffic_load_summary.csv", summarize(loads, ("traffic_load", "method"), STANDARD_METRICS))


def _read_csv(path: Path) -> list[dict[str, Any]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def refresh_nspp_evaluation(config: dict[str, Any], operating: dict[str, Any], workers: int) -> None:
    """Refresh adaptive-scheduler rows after equal-budget local calibration."""

    seeds = [int(seed) for seed in config["evaluation_seeds"]]
    adaptive_methods = ("NSPP-style Gaussian scheduler", "RDVS-MAC")
    specifications = [
        (
            RAW / "fig3_scale_runs.csv",
            SUMMARY / "fig3_scale_summary.csv",
            ("node_count", "method"),
            [
                {
                    "method": method,
                    "condition": "Composite Representative",
                    "node_count": int(node_count),
                    "seed": seed,
                    "alpha": _method_parameters(method, operating, config)[0],
                    "parameters": _method_parameters(method, operating, config)[1],
                    "candidate_id": "frozen",
                    "partition": "independent evaluation",
                }
                for node_count in config["scale_node_counts"] for method in adaptive_methods for seed in seeds
            ],
        ),
        (
            RAW / "fig4_mechanism_runs.csv",
            SUMMARY / "fig4_mechanism_summary.csv",
            ("condition", "method"),
            [
                {
                    "method": method,
                    "condition": condition,
                    "node_count": int(config["severity_node_count"]),
                    "seed": seed,
                    "alpha": _method_parameters(method, operating, config)[0],
                    "parameters": _method_parameters(method, operating, config)[1],
                    "candidate_id": "frozen",
                    "partition": "independent evaluation",
                }
                for condition in config["mechanism_conditions"] for method in adaptive_methods for seed in seeds
            ],
        ),
    ]
    for raw_path, summary_path, keys, jobs in specifications:
        refreshed = run_jobs(jobs, f"refresh-{raw_path.stem}", workers)
        retained = [row for row in _read_csv(raw_path) if row["method"] not in adaptive_methods]
        merged = retained + refreshed
        write_csv(raw_path, merged)
        write_csv(summary_path, summarize(merged, keys, STANDARD_METRICS))

    load_jobs = []
    for load, period in config["traffic_load_periods_s"].items():
        for method in adaptive_methods:
            alpha, parameters = _method_parameters(method, operating, config)
            trial = {**parameters, "traffic_generation_period_s": float(period), "aloha_attempt_period_s": float(period)}
            for seed in seeds:
                load_jobs.append({
                "method": method,
                "condition": "Composite Representative",
                "node_count": int(config["severity_node_count"]),
                "seed": seed,
                "alpha": alpha,
                "parameters": trial,
                    "traffic_load": load,
                    "candidate_id": "frozen",
                    "partition": "independent supplementary evaluation",
                })
    refreshed = run_jobs(load_jobs, "refresh-supp-load", workers)
    load_path = RAW / "supp_traffic_load_runs.csv"
    retained = [row for row in _read_csv(load_path) if row["method"] not in adaptive_methods]
    merged = retained + refreshed
    write_csv(load_path, merged)
    write_csv(SUMMARY / "supp_traffic_load_summary.csv", summarize(merged, ("traffic_load", "method"), STANDARD_METRICS))


def run_selected_pareto_points(config: dict[str, Any], operating: dict[str, Any], workers: int) -> None:
    jobs = []
    for method in ("NSPP-style Gaussian scheduler", "RDVS-MAC"):
        alpha, parameters = _method_parameters(method, operating, config)
        for seed in config["evaluation_seeds"]:
            jobs.append({
                "method": method,
                "condition": "Composite Representative",
                "node_count": int(config["alpha_node_count"]),
                "seed": int(seed),
                "alpha": alpha,
                "parameters": parameters,
                "candidate_id": "selected-operating-point",
                "partition": "independent evaluation",
                "duration_s": 900.0,
            })
    rows = run_jobs(jobs, "fig2-selected", workers)
    write_csv(RAW / "fig2_selected_operating_runs.csv", rows)
    write_csv(SUMMARY / "fig2_selected_operating_summary.csv", summarize(rows, ("method", "alpha"), STANDARD_METRICS))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=("calibrate", "retune-nspp", "refine-alpha", "refresh-nspp", "pareto-selected", "freeze", "evaluate", "all"), default="all")
    parser.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 4) - 1)))
    args = parser.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    SUMMARY.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    config = load_config()
    operating = (
        run_calibration(config, args.workers)
        if args.stage in {"calibrate", "all"}
        else (read_operating() if args.stage in {"retune-nspp", "refine-alpha", "refresh-nspp", "pareto-selected", "evaluate"} else {})
    )
    if args.stage in {"retune-nspp", "all"}:
        operating = run_nspp_retune(config, args.workers)
    if args.stage in {"refine-alpha", "all"}:
        operating = refine_boundary_alphas(config, args.workers)
    if args.stage in {"freeze", "all"}:
        frozen = run_scenario_freeze(config)
        if not all(frozen["all_seed_gates_pass"].values()):
            raise RuntimeError(f"Scenario gate failed: {frozen['all_seed_gates_pass']}")
    if args.stage in {"evaluate", "all"}:
        run_independent_evaluation(config, operating, args.workers)
    if args.stage == "refresh-nspp":
        refresh_nspp_evaluation(config, operating, args.workers)
    if args.stage in {"pareto-selected", "all"}:
        run_selected_pareto_points(config, operating, args.workers)


if __name__ == "__main__":
    main()
