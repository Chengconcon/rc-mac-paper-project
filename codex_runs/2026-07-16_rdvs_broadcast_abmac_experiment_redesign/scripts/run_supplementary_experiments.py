#!/usr/bin/env python3
"""Run the prespecified supplementary robustness and implementation checks."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

import numpy as np

from abmac_experiment_core import (
    RUN_ROOT,
    STANDARD_METRICS,
    evaluate_protocol,
    link_snapshot,
    load_config,
    load_database,
    method_control_overhead_s,
    residual_trace,
    summarize,
    write_csv,
)
from broadcast_packet_evaluator import evaluate_broadcast_frames, metrics_dict
from broadcast_scheduler import solve_exact_held_karp, solve_heuristic
from run_abmac_style_experiments import _static_worker, _worker_context, run_jobs
from broadcast_schedule_builder import build_schedule

RAW = RUN_ROOT / "data" / "raw"
SUMMARY = RUN_ROOT / "data" / "summary"


def _selected() -> float:
    return float(json.loads((SUMMARY / "selected_tail_parameters.json").read_text())["RDVS-MAC"])


def _phy_worker(job: dict[str, Any]) -> dict[str, Any]:
    config = load_config()
    config["target_snr_db"] = float(config["target_snr_db"]) + float(job["snr_offset_db"])
    config["per_logistic_width_db"] = float(job["per_width_db"])
    links = _worker_context(int(job["node_count"]))
    history = residual_trace("Composite Residual Family", int(config["history_frames"]), links, int(job["seed"]), severity=0.6)
    truth = residual_trace("Composite Residual Family", int(job["frames"]), links, int(job["seed"]) + 1000003, severity=0.6)
    row, _ = evaluate_protocol(
        method=str(job["method"]), condition="Composite Residual Family",
        node_count=int(job["node_count"]), seed=int(job["seed"]), frames=int(job["frames"]),
        alpha=float(job["alpha"]), links=links, history=history, truth=truth,
        config=config, severity=0.6,
    )
    row["snr_offset_db"] = float(job["snr_offset_db"])
    row["per_width_db"] = float(job["per_width_db"])
    return row


def _control_worker(job: dict[str, Any]) -> dict[str, Any]:
    config = load_config()
    period = int(job["control_period"])
    config["schedule_update_period"] = period
    links = _worker_context(int(job["node_count"]))
    history = residual_trace("Composite Residual Family", int(config["history_frames"]), links, int(job["seed"]), severity=0.6)
    truth = residual_trace("Composite Residual Family", int(job["frames"]), links, int(job["seed"]) + 1000003, severity=0.6)
    starts = []
    cycles = []
    schedule = None
    for frame in range(int(job["frames"])):
        if schedule is None or frame % period == 0:
            schedule = build_schedule("RDVS-MAC", history, links.nominal_s, links.windows_s, float(job["alpha"]), config)
            if frame > 0:
                history = np.concatenate((history[1:], truth[frame - 1].reshape(1, *truth[frame - 1].shape)))
        starts.append(schedule.starts_s)
        cycles.append(schedule.cycle_length_s)
    control = method_control_overhead_s("RDVS-MAC", int(job["node_count"]), config)
    metrics, _ = evaluate_broadcast_frames(
        method="RDVS-MAC", starts_by_frame=starts, cycle_lengths_s=cycles,
        true_residuals_s=truth, nominal_delays_s=links.nominal_s,
        window_extensions_s=links.windows_s, receive_powers_db=links.powers_db,
        regime="Composite Residual Family", packet_duration_s=float(config["packet_duration_s"]),
        packet_size_bytes=int(config["packet_size_bytes"]), control_overhead_s=control,
        switch_time_s=float(config["switch_time_s"]), seed=int(job["seed"]),
        target_snr_db=float(config["target_snr_db"]), tail_severity=0.6,
        apply_residual_power_penalty=False,
    )
    return {
        "control_period": period, "seed": int(job["seed"]), "node_count": int(job["node_count"]),
        "control_overhead_s": control, **metrics_dict(metrics),
    }


def _markov(rng: np.random.Generator, frames: int, enter: float, leave: float) -> np.ndarray:
    values = np.zeros(frames, dtype=bool)
    for index in range(1, frames):
        values[index] = rng.random() >= leave if values[index - 1] else rng.random() < enter
    return values


def _late_activation_trace(activation: float, frames: int, links, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    node_count = links.nominal_s.shape[0]
    values = np.full((frames, node_count, node_count), np.nan)
    common = rng.normal(0.0, 0.0035, size=(frames, node_count))
    for tx in range(node_count):
        for rx in range(node_count):
            if tx == rx:
                continue
            state = _markov(rng, frames, activation, 0.28)
            spread = max(float(links.windows_s[tx, rx]), 0.004)
            late = state * rng.lognormal(np.log(max(1.8 * spread, 0.010)), 0.28, size=frames)
            values[:, tx, rx] = common[:, rx] + rng.normal(0.0, 0.002, size=frames) + late
    return values


def _one_factor_worker(job: dict[str, Any]) -> dict[str, Any]:
    config = load_config()
    links = _worker_context(int(job["node_count"]))
    activation = float(job["late_activation"])
    history = _late_activation_trace(activation, int(config["history_frames"]), links, int(job["seed"]))
    truth = _late_activation_trace(activation, int(job["frames"]), links, int(job["seed"]) + 1000003)
    row, _ = evaluate_protocol(
        method=str(job["method"]), condition="Late-Multipath activation",
        node_count=int(job["node_count"]), seed=int(job["seed"]), frames=int(job["frames"]),
        alpha=float(job["alpha"]), links=links, history=history, truth=truth, config=config,
    )
    row["late_activation"] = activation
    return row


def run_runtime(config: dict[str, Any], alpha: float) -> None:
    database = load_database()
    rows = []
    for node_count in config["supplement_runtime_node_counts"]:
        links = link_snapshot(database, int(node_count))
        for seed in config["evaluation_seeds"]:
            history = residual_trace("Composite Residual Family", int(config["history_frames"]), links, int(seed), severity=0.6)
            schedule = build_schedule("RDVS-MAC", history, links.nominal_s, links.windows_s, alpha, config)
            rows.append({
                "node_count": int(node_count), "seed": int(seed), "solver": "Held-Karp" if int(node_count) <= int(config["exact_solver_max_nodes"]) else "bounded directed local search",
                "runtime_ms": schedule.runtime_ms, "frame_length_s": schedule.cycle_length_s,
            })
        print(f"[supp-runtime] N={node_count}", flush=True)
    write_csv(RAW / "supp1_solver_runtime_runs.csv", rows)
    write_csv(SUMMARY / "supp1_solver_runtime_summary.csv", summarize(rows, ("node_count", "solver"), ("runtime_ms", "frame_length_s")))


def run_solver_gap(config: dict[str, Any], alpha: float) -> None:
    database = load_database()
    gap_rows = []
    for node_count in config["supplement_runtime_node_counts"]:
        if int(node_count) > int(config["exact_solver_max_nodes"]):
            continue
        links = link_snapshot(database, int(node_count))
        for seed in config["evaluation_seeds"]:
            history = residual_trace(
                "Composite Residual Family",
                int(config["history_frames"]),
                links,
                int(seed),
                severity=0.6,
            )
            schedule = build_schedule(
                "RDVS-MAC", history, links.nominal_s, links.windows_s, alpha, config
            )
            exact = solve_exact_held_karp(schedule.transition_costs_s)
            heuristic = solve_heuristic(
                schedule.transition_costs_s,
                links.nominal_s,
                candidate_limit=int(config["heuristic_candidate_limit"]),
                max_local_rounds=int(config["heuristic_local_rounds"]),
            )
            gap_rows.append({
                "node_count": int(node_count),
                "seed": int(seed),
                "exact_runtime_ms": exact.runtime_ms,
                "heuristic_runtime_ms": heuristic.runtime_ms,
                "exact_frame_length_s": exact.cycle_length_s,
                "heuristic_frame_length_s": heuristic.cycle_length_s,
                "optimality_gap_percent": 100.0
                * (heuristic.cycle_length_s - exact.cycle_length_s)
                / exact.cycle_length_s,
            })
        print(f"[supp-gap] N={node_count}", flush=True)
    write_csv(RAW / "supp1_solver_gap_runs.csv", gap_rows)
    write_csv(
        SUMMARY / "supp1_solver_gap_summary.csv",
        summarize(
            gap_rows,
            ("node_count",),
            ("exact_runtime_ms", "heuristic_runtime_ms", "optimality_gap_percent"),
        ),
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 4) - 1)))
    args = parser.parse_args()
    config = load_config()
    alpha = _selected()
    run_runtime(config, alpha)
    run_solver_gap(config, alpha)

    large_jobs = [
        {"method": method, "condition": "Composite Residual Family", "severity": 0.6, "node_count": int(n), "seed": int(seed), "frames": 24, "alpha": alpha}
        for n in config["scale_supplement_node_counts"] for method in config["external_methods"] for seed in config["evaluation_seeds"]
    ]
    large = run_jobs(large_jobs, _static_worker, "supp-large-scale", args.workers)
    write_csv(RAW / "supp1_large_scale_runs.csv", large)
    write_csv(SUMMARY / "supp1_large_scale_summary.csv", summarize(large, ("node_count", "method"), STANDARD_METRICS))

    control_jobs = [
        {"control_period": int(period), "node_count": 20, "seed": int(seed), "frames": 36, "alpha": alpha}
        for period in config["supplement_control_periods"] for seed in config["evaluation_seeds"]
    ]
    control = run_jobs(control_jobs, _control_worker, "supp-control", args.workers)
    write_csv(RAW / "supp2_control_period_runs.csv", control)
    write_csv(SUMMARY / "supp2_control_period_summary.csv", summarize(control, ("control_period",), (*STANDARD_METRICS, "control_overhead_s")))

    phy_jobs = [
        {"method": method, "snr_offset_db": float(offset), "per_width_db": float(width), "node_count": 20, "seed": int(seed), "frames": 30, "alpha": alpha}
        for offset in config["supplement_snr_offsets_db"] for width in config["supplement_per_widths_db"]
        for method in ("AB-MAC scheduling core", "RDVS-MAC") for seed in config["evaluation_seeds"]
    ]
    phy = run_jobs(phy_jobs, _phy_worker, "supp-phy", args.workers)
    write_csv(RAW / "supp3_phy_sensitivity_runs.csv", phy)
    write_csv(SUMMARY / "supp3_phy_sensitivity_summary.csv", summarize(phy, ("snr_offset_db", "per_width_db", "method"), STANDARD_METRICS))

    one_factor_jobs = [
        {"method": method, "late_activation": activation, "node_count": 20, "seed": int(seed), "frames": 36, "alpha": alpha}
        for activation in (0.02, 0.05, 0.08, 0.12, 0.16)
        for method in ("AB-MAC scheduling core", "RDVS-MAC") for seed in config["evaluation_seeds"]
    ]
    one_factor = run_jobs(one_factor_jobs, _one_factor_worker, "supp-one-factor", args.workers)
    write_csv(RAW / "supp5_late_activation_runs.csv", one_factor)
    write_csv(SUMMARY / "supp5_late_activation_summary.csv", summarize(one_factor, ("late_activation", "method"), STANDARD_METRICS))


if __name__ == "__main__":
    main()
