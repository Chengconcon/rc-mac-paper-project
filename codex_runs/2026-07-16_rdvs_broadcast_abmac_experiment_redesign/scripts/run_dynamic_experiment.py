#!/usr/bin/env python3
"""Paired dynamic-history experiment for AB-MAC, frozen RDVS, and online RDVS."""

from __future__ import annotations

import argparse
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import numpy as np

from abmac_experiment_core import (
    RUN_ROOT,
    link_snapshot,
    load_config,
    load_database,
    method_control_overhead_s,
    summarize,
    write_csv,
)
from broadcast_packet_evaluator import evaluate_broadcast_frames
from broadcast_transition_model import (
    formation_geometry,
    generate_named_residuals,
    materialize_directed_links,
    moving_formation_geometry,
)
from broadcast_schedule_builder import build_schedule

RAW = RUN_ROOT / "data" / "raw"
SUMMARY = RUN_ROOT / "data" / "summary"


def _masked_observation(
    residual: np.ndarray, events: list[dict[str, object]], node_count: int
) -> np.ndarray:
    observed = np.full((node_count, node_count), np.nan)
    for event in events:
        if bool(event["residual_observed"]):
            observed[int(event["source_node"]), int(event["rx_id"])] = residual[
                int(event["source_node"]), int(event["rx_id"])
            ]
    return observed


def _dynamic_seed(seed: int) -> list[dict[str, Any]]:
    config = load_config()
    selected = __import__("json").loads(
        (SUMMARY / "selected_tail_parameters.json").read_text(encoding="utf-8")
    )
    alpha = float(selected["RDVS-MAC"])
    node_count = int(config["dynamic_node_count"])
    phase_length = int(config["dynamic_phase_cycles"])
    conditions = list(config["dynamic_phase_conditions"])
    total_frames = phase_length * len(conditions)
    update_period = int(config["schedule_update_period"])
    database = load_database()
    base_geometry = formation_geometry(node_count)

    nominals: list[np.ndarray] = []
    windows: list[np.ndarray] = []
    powers: list[np.ndarray] = []
    nominal = window = power = None
    for frame in range(total_frames):
        if frame % update_period == 0:
            geometry = moving_formation_geometry(base_geometry, frame)
            _, nominal, window, power = materialize_directed_links(database, geometry)
        assert nominal is not None and window is not None and power is not None
        nominals.append(nominal)
        windows.append(window)
        powers.append(power)

    residuals: list[np.ndarray] = []
    labels: list[str] = []
    for phase, condition in enumerate(conditions):
        start = phase * phase_length
        trace = generate_named_residuals(
            condition,
            phase_length,
            nominals[start],
            windows[start],
            seed + 400000 + phase * 1000,
        )
        residuals.extend(trace[index] for index in range(phase_length))
        labels.extend([condition] * phase_length)
    time = np.arange(total_frames, dtype=float)
    link_phase = np.arange(node_count, dtype=float).reshape(node_count, 1)
    for frame in range(total_frames):
        drift = 0.0025 * np.sin(2.0 * np.pi * time[frame] / 53.0 + 0.17 * link_phase)
        residuals[frame] = residuals[frame] + drift
        np.fill_diagonal(residuals[frame], np.nan)

    rows: list[dict[str, Any]] = []
    methods = (
        "AB-MAC scheduling core",
        "RDVS-MAC (frozen history)",
        "RDVS-MAC (online history)",
    )
    for method in methods:
        schedule_method = "AB-MAC scheduling core" if method.startswith("AB-MAC") else "RDVS-MAC"
        online = method == "RDVS-MAC (online history)"
        history = generate_named_residuals(
            "Baseline",
            int(config["history_frames"]),
            nominals[0],
            windows[0],
            seed + 300000,
        )
        schedules = []
        latest = None
        elapsed = 0.0
        last_success: dict[tuple[int, int], float] = {}

        def settle(target: int) -> None:
            nonlocal history, elapsed
            previous = max(0, target - 1)
            following = min(len(schedules) - 1, target + 1)
            indices = (previous, target, following)
            control_method = "AB-MAC scheduling core" if method.startswith("AB-MAC") else "RDVS-MAC"
            control = method_control_overhead_s(control_method, node_count, config)
            metrics, events = evaluate_broadcast_frames(
                method=method,
                starts_by_frame=[schedules[index].starts_s for index in indices],
                cycle_lengths_s=[schedules[index].cycle_length_s for index in indices],
                true_residuals_s=np.asarray([residuals[index] for index in indices]),
                nominal_delays_s=np.asarray([nominals[index] for index in indices]),
                window_extensions_s=np.asarray([windows[index] for index in indices]),
                receive_powers_db=np.asarray([powers[index] for index in indices]),
                regime=[labels[index] for index in indices],
                packet_duration_s=float(config["packet_duration_s"]),
                packet_size_bytes=int(config["packet_size_bytes"]),
                control_overhead_s=control,
                switch_time_s=float(config["switch_time_s"]),
                seed=seed + target * 1009,
                collect_events=True,
                evaluation_indices=[1],
                target_snr_db=float(config["target_snr_db"]),
                apply_residual_power_penalty=False,
            )
            intervals = []
            for event in events:
                if not bool(event["success"]):
                    continue
                pair = (int(event["source_node"]), int(event["rx_id"]))
                reception_time = elapsed + float(event["rx_end_s"])
                if pair in last_success:
                    intervals.append(reception_time - last_success[pair])
                last_success[pair] = reception_time
            cycle = schedules[target].cycle_length_s + control
            rows.append(
                {
                    "method": method,
                    "seed": seed,
                    "cycle_index": target,
                    "phase": target // phase_length + 1,
                    "condition": labels[target],
                    "network_throughput_packets_per_s_per_node": metrics.network_throughput_packets_per_s_per_node,
                    "average_update_interval_s": float(np.mean(intervals)) if intervals else float("nan"),
                    "collision_rate": metrics.collision_rate,
                    "packet_delivery_ratio": metrics.packet_delivery_ratio,
                    "cycle_length_s": cycle,
                    "residual_observation_ratio": metrics.residual_observation_ratio,
                }
            )
            elapsed += cycle
            if online:
                observed = _masked_observation(residuals[target], events, node_count)
                history = np.concatenate((history[1:], observed.reshape(1, node_count, node_count)))

        for frame in range(total_frames):
            if latest is None or frame % update_period == 0:
                latest = build_schedule(
                    schedule_method,
                    history,
                    nominals[frame],
                    windows[frame],
                    alpha,
                    config,
                )
            schedules.append(latest)
            if frame > 0:
                settle(frame - 1)
        settle(total_frames - 1)
    return rows


def paired_significance(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    metrics = (
        "average_update_interval_s",
        "collision_rate",
        "packet_delivery_ratio",
    )
    phases = sorted({int(row["phase"]) for row in rows})
    seeds = sorted({int(row["seed"]) for row in rows})
    output = []
    for phase in phases:
        condition = next(str(row["condition"]) for row in rows if int(row["phase"]) == phase)
        for metric_index, metric in enumerate(metrics):
            differences = []
            for seed in seeds:
                def mean(method: str) -> float:
                    values = np.asarray([
                        float(row[metric])
                        for row in rows
                        if int(row["phase"]) == phase and int(row["seed"]) == seed and row["method"] == method
                    ])
                    return float(np.nanmean(values))
                differences.append(mean("RDVS-MAC (online history)") - mean("RDVS-MAC (frozen history)"))
            values = np.asarray(differences)
            rng = np.random.default_rng(730000 + phase * 100 + metric_index)
            boot = rng.choice(values, size=(10000, len(values)), replace=True).mean(axis=1)
            low, high = np.quantile(boot, [0.025, 0.975])
            output.append(
                {
                    "phase": phase,
                    "condition": condition,
                    "metric": metric,
                    "mean_online_minus_frozen": float(np.mean(values)),
                    "ci95_low": float(low),
                    "ci95_high": float(high),
                    "ci_excludes_zero": bool(low > 0.0 or high < 0.0),
                }
            )
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 4) - 1)))
    args = parser.parse_args()
    config = load_config()
    seeds = [int(seed) for seed in config["dynamic_seeds"]]
    rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(_dynamic_seed, seed): seed for seed in seeds}
        for completed, future in enumerate(as_completed(futures), start=1):
            rows.extend(future.result())
            print(f"[dynamic] {completed}/{len(seeds)} seeds", flush=True)
    rows.sort(key=lambda row: (row["seed"], row["method"], row["cycle_index"]))
    write_csv(RAW / "exp5_dynamic_frames.csv", rows)
    write_csv(
        SUMMARY / "exp5_dynamic_phase_summary.csv",
        summarize(
            rows,
            ("phase", "condition", "method"),
            ("network_throughput_packets_per_s_per_node", "average_update_interval_s", "collision_rate", "packet_delivery_ratio", "cycle_length_s"),
        ),
    )
    write_csv(SUMMARY / "exp5_dynamic_paired_significance.csv", paired_significance(rows))


if __name__ == "__main__":
    main()
