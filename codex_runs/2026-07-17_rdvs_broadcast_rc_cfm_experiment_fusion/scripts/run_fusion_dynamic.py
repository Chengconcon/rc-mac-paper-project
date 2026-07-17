#!/usr/bin/env python3
"""Run a causal E1-E6 broadcast transition experiment for Fig. 14."""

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
    method_control_overhead_s,
    summarize,
    write_csv,
)
from broadcast_packet_evaluator import evaluate_broadcast_frames
from broadcast_schedule_builder import build_schedule, masked_observation
from mechanism_aligned_core import condition_trace


RAW = RUN_ROOT / "data" / "raw"
SUMMARY = RUN_ROOT / "data" / "summary"


def selected_parameters(method: str, operating: dict[str, Any]) -> tuple[float, dict[str, Any]]:
    key = "rdvs_selected" if method == "RDVS-MAC" else "nspp_selected"
    values = dict(operating[key])
    alpha = float(values.pop("alpha"))
    return alpha, values


def seed_run(seed: int) -> list[dict[str, Any]]:
    config = load_config()
    operating = json.loads(
        (SUMMARY / "selected_operating_points.json").read_text(encoding="utf-8")
    )
    node_count = int(config["dynamic_node_count"])
    phase_cycles = int(config["dynamic_phase_cycles"])
    phases = tuple(str(value) for value in config["dynamic_phase_conditions"])
    links = link_snapshot(load_database(), node_count)
    truth = np.concatenate(
        [
            condition_trace(
                condition,
                phase_cycles,
                links,
                seed + 500000 + index * 10007,
            )
            for index, condition in enumerate(phases)
        ],
        axis=0,
    )
    labels = [condition for condition in phases for _ in range(phase_cycles)]
    methods = (
        "Fixed-TDMA",
        "AB-MAC scheduling core",
        "NSPP-style Gaussian scheduler",
        "RDVS-MAC",
    )
    rows: list[dict[str, Any]] = []
    for method in methods:
        if method in {"RDVS-MAC", "NSPP-style Gaussian scheduler"}:
            alpha, parameters = selected_parameters(method, operating)
        else:
            alpha, parameters = 0.05, {}
        local_config = {**config, **parameters}
        adaptive = method in {"RDVS-MAC", "NSPP-style Gaussian scheduler"}
        if adaptive:
            local_config["history_frames"] = int(config["dynamic_history_frames"])
            local_config["schedule_update_period"] = int(
                config["dynamic_schedule_update_period"]
            )
        initial_history = condition_trace(
            "E1", int(local_config["history_frames"]), links, seed + 400000
        )
        history = initial_history.copy()
        schedule = None
        elapsed = 0.0
        latest_generation = {
            (tx, rx): 0.0
            for tx in range(node_count)
            for rx in range(node_count)
            if tx != rx
        }
        control = method_control_overhead_s(method, node_count, local_config)
        for cycle_index, residual in enumerate(truth):
            if schedule is None or (
                adaptive
                and cycle_index % int(local_config["schedule_update_period"]) == 0
            ):
                schedule = build_schedule(
                    method,
                    history,
                    links.nominal_s,
                    links.windows_s,
                    alpha,
                    local_config,
                    control_overhead_s=control,
                )
            metrics, events = evaluate_broadcast_frames(
                method=method,
                starts_by_frame=[schedule.starts_s],
                cycle_lengths_s=[schedule.cycle_length_s],
                true_residuals_s=residual.reshape(1, node_count, node_count),
                nominal_delays_s=links.nominal_s,
                window_extensions_s=links.windows_s,
                receive_powers_db=links.powers_db,
                regime=labels[cycle_index],
                packet_duration_s=float(local_config["packet_duration_s"]),
                packet_size_bytes=int(local_config["packet_size_bytes"]),
                control_overhead_s=control,
                switch_time_s=float(local_config["switch_time_s"]),
                seed=seed + cycle_index * 1009,
                collect_events=True,
                target_snr_db=float(local_config["target_snr_db"]),
            )
            for event in events:
                if bool(event["success"]):
                    latest_generation[
                        (int(event["source_node"]), int(event["rx_id"]))
                    ] = elapsed
            cycle_duration = schedule.cycle_length_s + control
            cycle_end = elapsed + cycle_duration
            mean_aoi = float(
                np.mean(
                    [cycle_end - value for value in latest_generation.values()]
                )
            )
            rows.append(
                {
                    "method": method,
                    "seed": seed,
                    "cycle_index": cycle_index,
                    "phase": cycle_index // phase_cycles + 1,
                    "condition": labels[cycle_index],
                    "elapsed_time_s": elapsed,
                    "interruption_rate": 1.0 - metrics.packet_delivery_ratio,
                    "packet_delivery_ratio": metrics.packet_delivery_ratio,
                    "scheduling_conflict_rate": metrics.scheduling_conflict_rate,
                    "all_member_throughput_packets_per_s_per_node": metrics.all_member_throughput_packets_per_s_per_node,
                    "mean_aoi_at_cycle_end_s": mean_aoi,
                    "data_frame_length_s": schedule.cycle_length_s,
                    "residual_observation_ratio": metrics.residual_observation_ratio,
                    "any_interruption": int(metrics.packet_delivery_ratio < 1.0),
                }
            )
            if adaptive:
                observed = masked_observation(residual, events, node_count)
                history = np.concatenate(
                    (history[1:], observed.reshape(1, node_count, node_count))
                )
            elapsed = cycle_end
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--workers", type=int, default=max(1, min(8, (os.cpu_count() or 4) - 1))
    )
    args = parser.parse_args()
    config = load_config()
    seeds = [int(seed) for seed in config["dynamic_seeds"]]
    rows: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        pending = [executor.submit(seed_run, seed) for seed in seeds]
        for completed, future in enumerate(as_completed(pending), 1):
            rows.extend(future.result())
            print(f"[dynamic] {completed}/{len(seeds)} seeds", flush=True)
    rows.sort(key=lambda row: (row["seed"], row["method"], row["cycle_index"]))
    write_csv(RAW / "fig14_dynamic_frames.csv", rows)
    metrics = (
        "interruption_rate",
        "packet_delivery_ratio",
        "scheduling_conflict_rate",
        "all_member_throughput_packets_per_s_per_node",
        "mean_aoi_at_cycle_end_s",
        "data_frame_length_s",
        "residual_observation_ratio",
    )
    write_csv(
        SUMMARY / "fig14_dynamic_phase_summary.csv",
        summarize(rows, ("phase", "condition", "method"), metrics),
    )


if __name__ == "__main__":
    main()
