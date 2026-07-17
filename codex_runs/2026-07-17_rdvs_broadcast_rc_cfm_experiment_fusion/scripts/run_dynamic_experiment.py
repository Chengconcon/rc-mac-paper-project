#!/usr/bin/env python3
"""Causal online-history supplement with seed-level paired inference."""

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


def _seed_run(seed: int) -> list[dict[str, Any]]:
    config = load_config()
    operating = json.loads((SUMMARY / "selected_operating_points.json").read_text(encoding="utf-8"))
    selected = dict(operating["rdvs_selected"])
    alpha = float(selected.pop("alpha"))
    config.update(selected)
    node_count = int(config["dynamic_node_count"])
    phase_cycles = 30
    phases = (
        "Gaussian Model-Matched",
        "Skewed Late-Multipath",
        "Compound Persistent-NLOS",
        "Gaussian Model-Matched",
    )
    links = link_snapshot(load_database(), node_count)
    traces = [
        condition_trace(name, phase_cycles, links, seed + 500000 + index * 10007)
        for index, name in enumerate(phases)
    ]
    truth = np.concatenate(traces, axis=0)
    labels = [name for name in phases for _ in range(phase_cycles)]
    initial_history = condition_trace(
        "Gaussian Model-Matched",
        int(config["history_frames"]),
        links,
        seed + 400000,
    )
    rows: list[dict[str, Any]] = []
    methods = (
        "AB-MAC scheduling core",
        "RDVS-MAC (frozen)",
        "RDVS-MAC (causal online)",
    )
    for label in methods:
        online = label.endswith("causal online)")
        schedule_method = "AB-MAC scheduling core" if label.startswith("AB-MAC") else "RDVS-MAC"
        history = initial_history.copy()
        schedule = None
        elapsed = 0.0
        latest_generation = {(tx, rx): 0.0 for tx in range(node_count) for rx in range(node_count) if tx != rx}
        control = method_control_overhead_s(schedule_method, node_count, config)
        for cycle_index, residual in enumerate(truth):
            if schedule is None or (online and cycle_index % int(config["schedule_update_period"]) == 0):
                schedule = build_schedule(
                    schedule_method,
                    history,
                    links.nominal_s,
                    links.windows_s,
                    alpha,
                    config,
                    control_overhead_s=control,
                )
            metrics, events = evaluate_broadcast_frames(
                method=label,
                starts_by_frame=[schedule.starts_s],
                cycle_lengths_s=[schedule.cycle_length_s],
                true_residuals_s=residual.reshape(1, node_count, node_count),
                nominal_delays_s=links.nominal_s,
                window_extensions_s=links.windows_s,
                receive_powers_db=links.powers_db,
                regime=labels[cycle_index],
                packet_duration_s=float(config["packet_duration_s"]),
                packet_size_bytes=int(config["packet_size_bytes"]),
                control_overhead_s=control,
                switch_time_s=float(config["switch_time_s"]),
                seed=seed + cycle_index * 1009,
                collect_events=True,
                target_snr_db=float(config["target_snr_db"]),
            )
            cycle_duration = schedule.cycle_length_s + control
            for event in events:
                if bool(event["success"]):
                    latest_generation[(int(event["source_node"]), int(event["rx_id"]))] = elapsed
            cycle_end = elapsed + cycle_duration
            aoi_snapshot = float(np.mean([cycle_end - generation for generation in latest_generation.values()]))
            rows.append({
                "method": label,
                "seed": seed,
                "cycle_index": cycle_index,
                "phase": cycle_index // phase_cycles + 1,
                "condition": labels[cycle_index],
                "elapsed_time_s": elapsed,
                "all_member_throughput_packets_per_s_per_node": metrics.all_member_throughput_packets_per_s_per_node,
                "mean_aoi_at_cycle_end_s": aoi_snapshot,
                "scheduling_conflict_rate": metrics.scheduling_conflict_rate,
                "packet_delivery_ratio": metrics.packet_delivery_ratio,
                "data_frame_length_s": schedule.cycle_length_s,
                "control_overhead_s": control,
                "residual_observation_ratio": metrics.residual_observation_ratio,
            })
            if online:
                observed = masked_observation(residual, events, node_count)
                history = np.concatenate((history[1:], observed.reshape(1, node_count, node_count)))
            elapsed = cycle_end
    return rows


def paired_significance(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    metrics = (
        "all_member_throughput_packets_per_s_per_node",
        "mean_aoi_at_cycle_end_s",
        "scheduling_conflict_rate",
        "packet_delivery_ratio",
    )
    output: list[dict[str, Any]] = []
    for phase in sorted({int(row["phase"]) for row in rows}):
        condition = next(str(row["condition"]) for row in rows if int(row["phase"]) == phase)
        for metric_index, metric in enumerate(metrics):
            differences = []
            for seed in sorted({int(row["seed"]) for row in rows}):
                def phase_mean(method: str) -> float:
                    values = [
                        float(row[metric]) for row in rows
                        if int(row["phase"]) == phase and int(row["seed"]) == seed and row["method"] == method
                    ]
                    return float(np.mean(values))
                differences.append(phase_mean("RDVS-MAC (causal online)") - phase_mean("RDVS-MAC (frozen)"))
            values = np.asarray(differences, dtype=float)
            rng = np.random.default_rng(810000 + phase * 100 + metric_index)
            bootstrap = rng.choice(values, size=(10000, len(values)), replace=True).mean(axis=1)
            low, high = np.quantile(bootstrap, [0.025, 0.975])
            output.append({
                "phase": phase,
                "condition": condition,
                "metric": metric,
                "mean_online_minus_frozen": float(np.mean(values)),
                "ci95_low": float(low),
                "ci95_high": float(high),
                "ci_excludes_zero": bool(low > 0.0 or high < 0.0),
                "inference_unit": "seed",
            })
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 4) - 1)))
    args = parser.parse_args()
    config = load_config()
    rows: list[dict[str, Any]] = []
    seeds = [int(seed) for seed in config["dynamic_seeds"]]
    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        pending = [executor.submit(_seed_run, seed) for seed in seeds]
        for completed, future in enumerate(as_completed(pending), 1):
            rows.extend(future.result())
            print(f"[dynamic] {completed}/{len(seeds)} seeds", flush=True)
    rows.sort(key=lambda row: (row["seed"], row["method"], row["cycle_index"]))
    write_csv(RAW / "supp_dynamic_frames.csv", rows)
    metrics = (
        "all_member_throughput_packets_per_s_per_node",
        "mean_aoi_at_cycle_end_s",
        "scheduling_conflict_rate",
        "packet_delivery_ratio",
        "data_frame_length_s",
        "residual_observation_ratio",
    )
    write_csv(SUMMARY / "supp_dynamic_phase_summary.csv", summarize(rows, ("phase", "condition", "method"), metrics))
    write_csv(SUMMARY / "supp_dynamic_paired_significance.csv", paired_significance(rows))


if __name__ == "__main__":
    main()
