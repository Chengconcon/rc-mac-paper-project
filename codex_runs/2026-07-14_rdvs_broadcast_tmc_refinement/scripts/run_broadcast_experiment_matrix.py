#!/usr/bin/env python3
"""Run the matched WOA-Bellhop packet-level broadcast experiment matrix."""

from __future__ import annotations

import csv
import json
import math
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import NormalDist
from typing import Any

import numpy as np

RUN_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RUN_ROOT / "scripts"))

from broadcast_packet_evaluator import (  # noqa: E402
    evaluate_broadcast_frames,
    metrics_dict,
)
from broadcast_scheduler import (  # noqa: E402
    CycleSolution,
    cycle_length,
    fixed_nominal_order,
    solve_exact_held_karp,
    solve_heuristic,
    starts_for_cycle,
)
from broadcast_transition_model import (  # noqa: E402
    BellhopArrivalDatabase,
    actual_transition_violations,
    deterministic_transition_cost_matrix,
    formation_geometry,
    generate_link_residuals,
    materialize_directed_links,
    transition_cost_matrix,
    transition_required_samples,
)


@dataclass(frozen=True)
class ScheduleState:
    method: str
    order: tuple[int, ...]
    starts_s: np.ndarray
    cycle_length_s: float
    edge_allocations_s: tuple[float, ...]
    runtime_ms: float
    residual_centers_s: np.ndarray
    fallback_count: int


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"No rows for {path}")
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def bootstrap_ci(values: list[float], seed: int, resamples: int = 5000) -> tuple[float, float]:
    array = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    means = np.mean(rng.choice(array, (resamples, len(array)), replace=True), axis=1)
    return float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))


def gaussian_transition_costs(
    history: np.ndarray,
    nominal: np.ndarray,
    windows: np.ndarray,
    packet_duration_s: float,
    switch_time_s: float,
    epsilon: float,
) -> tuple[np.ndarray, np.ndarray]:
    samples, centers = transition_required_samples(
        history, nominal, windows, packet_duration_s, switch_time_s
    )
    z_value = NormalDist().inv_cdf(1.0 - epsilon)
    node_count = nominal.shape[0]
    costs = np.full((node_count, node_count), np.inf)
    for left in range(node_count):
        for right in range(node_count):
            if left == right:
                continue
            edge = samples[:, left, right]
            edge = edge[np.isfinite(edge)]
            costs[left, right] = max(
                packet_duration_s + switch_time_s,
                float(np.mean(edge) + z_value * np.std(edge, ddof=1)),
            )
    return costs, centers


def _optimize_cycle(
    costs: np.ndarray,
    nominal: np.ndarray,
    config: dict[str, Any],
) -> CycleSolution:
    if costs.shape[0] <= 10:
        return solve_exact_held_karp(costs)
    return solve_heuristic(
        costs,
        nominal,
        candidate_limit=int(config["heuristic_candidate_limit"]),
        max_local_rounds=int(config["heuristic_local_rounds"]),
    )


def build_schedule(
    method: str,
    history: np.ndarray,
    nominal: np.ndarray,
    windows: np.ndarray,
    epsilon: float,
    config: dict[str, Any],
    *,
    optimize_order: bool | None = None,
    residual_transition: bool | None = None,
) -> ScheduleState:
    started = time.perf_counter()
    node_count = nominal.shape[0]
    fixed = fixed_nominal_order(nominal)
    packet_duration = float(config["packet_duration_s"])
    switch_time = float(config["switch_time_s"])
    centers = np.zeros_like(nominal)
    fallback_count = 0

    if residual_transition is None:
        residual_transition = method in {"Gaussian-Chance", "RDVS-MAC"}
    if optimize_order is None:
        optimize_order = method in {"AB-style Det.", "Gaussian-Chance", "RDVS-MAC"}

    if method == "ALOHA-Broadcast":
        raise ValueError("ALOHA schedules are generated per frame")
    if method == "Fixed-TDMA":
        deterministic = deterministic_transition_cost_matrix(
            nominal, windows, packet_duration, switch_time
        )
        slot = float(np.max(deterministic[np.isfinite(deterministic)]))
        starts = np.zeros(node_count)
        for index, node in enumerate(fixed):
            starts[node] = index * slot
        return ScheduleState(
            method,
            fixed,
            starts,
            node_count * slot,
            tuple(slot for _ in range(node_count)),
            1000.0 * (time.perf_counter() - started),
            centers,
            0,
        )

    if method == "Gaussian-Chance":
        costs, centers = gaussian_transition_costs(
            history, nominal, windows, packet_duration, switch_time, epsilon
        )
    elif residual_transition:
        transition = transition_cost_matrix(
            history, nominal, windows, packet_duration, switch_time, epsilon
        )
        costs = transition.costs_s
        centers = transition.residual_centers_s
        fallback_count = transition.fallback_count
    else:
        costs = deterministic_transition_cost_matrix(
            nominal, windows, packet_duration, switch_time
        )

    if optimize_order:
        solution = _optimize_cycle(costs, nominal, config)
        order = solution.order
    else:
        order = fixed
    starts, allocations, frame = starts_for_cycle(order, costs)
    return ScheduleState(
        method,
        order,
        starts,
        frame,
        allocations,
        1000.0 * (time.perf_counter() - started),
        centers,
        fallback_count,
    )


def aloha_schedules(
    node_count: int,
    frame_count: int,
    seed: int,
    packet_duration_s: float,
) -> list[ScheduleState]:
    rng = np.random.default_rng(seed + 4049)
    window = max(2.0 * packet_duration_s, 0.78 * node_count * packet_duration_s)
    schedules = []
    for _ in range(frame_count):
        starts = rng.uniform(0.0, window, size=node_count)
        order = tuple(int(node) for node in np.argsort(starts))
        starts = starts - float(np.min(starts))
        ordered_starts = [float(starts[node]) for node in order]
        edges = [
            ordered_starts[index + 1] - ordered_starts[index]
            for index in range(node_count - 1)
        ]
        cycle = window + packet_duration_s
        edges.append(cycle - ordered_starts[-1] + ordered_starts[0])
        schedules.append(
            ScheduleState(
                "ALOHA-Broadcast", order, starts, cycle, tuple(edges), 0.02,
                np.zeros((node_count, node_count)), 0,
            )
        )
    return schedules


def transition_violation_rate(
    schedules: list[ScheduleState],
    truth: np.ndarray,
    nominal: np.ndarray,
    windows: np.ndarray,
    config: dict[str, Any],
) -> float:
    hits = 0
    total = 0
    grouped = len({(item.order, item.edge_allocations_s) for item in schedules}) == 1
    if grouped:
        schedule = schedules[0]
        values = actual_transition_violations(
            schedule.order,
            schedule.edge_allocations_s,
            truth,
            schedule.residual_centers_s,
            nominal,
            windows,
            float(config["packet_duration_s"]),
            float(config["switch_time_s"]),
        )
        return float(np.mean(values))
    for frame_index, schedule in enumerate(schedules):
        values = actual_transition_violations(
            schedule.order,
            schedule.edge_allocations_s,
            truth[frame_index:frame_index + 1],
            schedule.residual_centers_s,
            nominal,
            windows,
            float(config["packet_duration_s"]),
            float(config["switch_time_s"]),
        )
        hits += int(np.sum(values))
        total += values.size
    return hits / max(total, 1)


def run_case(
    *,
    method: str,
    regime: str,
    node_count: int,
    seed: int,
    frames: int,
    epsilon: float,
    database: BellhopArrivalDatabase,
    config: dict[str, Any],
    optimize_order: bool | None = None,
    residual_transition: bool | None = None,
    collect_events: bool = False,
) -> tuple[dict[str, Any], list[dict[str, object]]]:
    geometry = formation_geometry(node_count)
    _, nominal, windows, powers = materialize_directed_links(database, geometry)
    history = generate_link_residuals(
        regime, int(config["history_frames"]), nominal, windows, seed
    )
    truth = generate_link_residuals(
        regime, frames, nominal, windows, seed + 1000003
    )
    if method == "ALOHA-Broadcast":
        schedules = aloha_schedules(
            node_count, frames, seed, float(config["packet_duration_s"])
        )
    else:
        schedule = build_schedule(
            method,
            history,
            nominal,
            windows,
            epsilon,
            config,
            optimize_order=optimize_order,
            residual_transition=residual_transition,
        )
        schedules = [schedule] * frames
    violation = transition_violation_rate(schedules, truth, nominal, windows, config)
    control = float(config["control_base_s"]) + node_count * float(config["control_per_node_s"])
    metrics, events = evaluate_broadcast_frames(
        method=method,
        starts_by_frame=[item.starts_s for item in schedules],
        cycle_lengths_s=[item.cycle_length_s for item in schedules],
        true_residuals_s=truth,
        nominal_delays_s=nominal,
        window_extensions_s=windows,
        receive_powers_db=powers,
        regime=regime,
        packet_duration_s=float(config["packet_duration_s"]),
        packet_size_bytes=int(config["packet_size_bytes"]),
        control_overhead_s=control,
        seed=seed,
        collect_events=collect_events,
    )
    first = schedules[0]
    row = {
        "method": method,
        "regime": regime,
        "node_count": node_count,
        "seed": seed,
        "frames": frames,
        "epsilon": epsilon,
        "broadcast_transition_violation_rate": violation,
        "scheduler_runtime_ms": float(np.mean([item.runtime_ms for item in schedules])),
        "fallback_count": int(np.max([item.fallback_count for item in schedules])),
        "order": "-".join(map(str, first.order)),
        **metrics_dict(metrics),
    }
    return row, events


def ucb95(values: list[float]) -> float:
    array = np.asarray(values, dtype=float)
    if len(array) < 2:
        return float(array[0])
    return float(np.mean(array) + 1.96 * np.std(array, ddof=1) / math.sqrt(len(array)))


def run_calibration(
    database: BellhopArrivalDatabase,
    config: dict[str, Any],
) -> tuple[float, list[dict[str, Any]], list[dict[str, Any]]]:
    rows = []
    node_count = int(config["environment_node_count"])
    for epsilon in config["epsilon_values"]:
        for regime in config["regimes"]:
            for seed in config["core_seeds"]:
                row, _ = run_case(
                    method="RDVS-MAC", regime=regime, node_count=node_count,
                    seed=seed, frames=int(config["calibration_test_frames"]),
                    epsilon=float(epsilon), database=database, config=config,
                )
                rows.append(row)
        print(f"[calibration] epsilon={epsilon}", flush=True)
    summary = []
    for epsilon in config["epsilon_values"]:
        subset = [row for row in rows if row["epsilon"] == epsilon]
        case_ucbs = {}
        for regime in config["regimes"]:
            values = [
                float(row["broadcast_transition_violation_rate"])
                for row in subset if row["regime"] == regime
            ]
            case_ucbs[regime] = ucb95(values)
        summary.append(
            {
                "epsilon": epsilon,
                "mean_cycle_length_s": float(np.mean([float(row["cycle_length_s"]) for row in subset])),
                "mean_receiver_overlap_rate": float(np.mean([float(row["receiver_overlap_rate"]) for row in subset])),
                "mean_transition_violation_rate": float(np.mean([float(row["broadcast_transition_violation_rate"]) for row in subset])),
                "worst_case_transition_violation_ucb95": max(case_ucbs.values()),
                **{f"{key}_transition_ucb95": value for key, value in case_ucbs.items()},
            }
        )
    requirement = float(config["transition_risk_requirement"])
    feasible = [
        row for row in summary
        if float(row["worst_case_transition_violation_ucb95"]) <= requirement
    ]
    if not feasible:
        raise RuntimeError("No epsilon satisfies the preregistered transition risk requirement")
    selected = min(feasible, key=lambda row: float(row["mean_cycle_length_s"]))
    return float(selected["epsilon"]), rows, summary


def run_scale_and_environment(
    database: BellhopArrivalDatabase,
    config: dict[str, Any],
    epsilon: float,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    scale = []
    for node_count in config["scale_node_counts"]:
        for regime in config["regimes"]:
            for seed in config["core_seeds"]:
                for method in config["methods"]:
                    row, _ = run_case(
                        method=method, regime=regime, node_count=node_count,
                        seed=seed, frames=int(config["scale_test_frames"]),
                        epsilon=epsilon, database=database, config=config,
                    )
                    scale.append(row)
        print(f"[scale] N={node_count}", flush=True)
    environment = []
    node_count = int(config["environment_node_count"])
    for regime in config["regimes"]:
        for seed in config["core_seeds"]:
            for method in config["methods"]:
                row, _ = run_case(
                    method=method, regime=regime, node_count=node_count,
                    seed=seed, frames=int(config["environment_test_frames"]),
                    epsilon=epsilon, database=database, config=config,
                )
                environment.append(row)
        print(f"[environment] {regime}", flush=True)
    return scale, environment


def run_ablation(
    database: BellhopArrivalDatabase,
    config: dict[str, Any],
    epsilon: float,
) -> list[dict[str, Any]]:
    variants = {
        "V0 deterministic + fixed": ("AB-style Det.", False, False),
        "V1 residual + fixed": ("RDVS-MAC", False, True),
        "V2 deterministic + optimized": ("AB-style Det.", True, False),
        "V3 residual + optimized": ("RDVS-MAC", True, True),
    }
    rows = []
    for regime in ("E2", "E4", "E6"):
        for seed in config["core_seeds"]:
            for variant, (method, optimize, residual) in variants.items():
                row, _ = run_case(
                    method=method, regime=regime,
                    node_count=int(config["environment_node_count"]), seed=seed,
                    frames=int(config["ablation_test_frames"]), epsilon=epsilon,
                    database=database, config=config, optimize_order=optimize,
                    residual_transition=residual,
                )
                row["variant"] = variant
                rows.append(row)
        print(f"[ablation] {regime}", flush=True)
    return rows


def run_dynamic(
    database: BellhopArrivalDatabase,
    config: dict[str, Any],
    epsilon: float,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    node_count = int(config["environment_node_count"])
    frames_per = int(config["dynamic_frames_per_regime"])
    geometry = formation_geometry(node_count)
    _, nominal, windows, powers = materialize_directed_links(database, geometry)
    control = float(config["control_base_s"]) + node_count * float(config["control_per_node_s"])
    frame_rows: list[dict[str, Any]] = []
    burst_rows: list[dict[str, Any]] = []
    for seed in config["core_seeds"]:
        warm_history = generate_link_residuals(
            "E1", int(config["history_frames"]), nominal, windows, seed + 300000
        )
        truth_parts = [
            generate_link_residuals(regime, frames_per, nominal, windows, seed + 400000 + index * 1000)
            for index, regime in enumerate(config["regimes"])
        ]
        truth = np.concatenate(truth_parts, axis=0)
        for method in config["methods"]:
            history = warm_history.copy()
            ages = np.zeros((node_count, node_count), dtype=float)
            failure_begins: dict[tuple[int, int], float] = {}
            elapsed = 0.0
            for frame_index, residual in enumerate(truth):
                regime_index = frame_index // frames_per
                regime = config["regimes"][regime_index]
                if method == "ALOHA-Broadcast":
                    schedule = aloha_schedules(
                        node_count, 1, seed + frame_index,
                        float(config["packet_duration_s"]),
                    )[0]
                else:
                    schedule = build_schedule(
                        method, history, nominal, windows, epsilon, config
                    )
                metrics, events = evaluate_broadcast_frames(
                    method=method,
                    starts_by_frame=[schedule.starts_s],
                    cycle_lengths_s=[schedule.cycle_length_s],
                    true_residuals_s=residual.reshape(1, node_count, node_count),
                    nominal_delays_s=nominal,
                    window_extensions_s=windows,
                    receive_powers_db=powers,
                    regime=regime,
                    packet_duration_s=float(config["packet_duration_s"]),
                    packet_size_bytes=int(config["packet_size_bytes"]),
                    control_overhead_s=control,
                    seed=seed,
                    collect_events=True,
                )
                cycle = schedule.cycle_length_s + control
                success_map = {(int(row["tx_id"]), int(row["rx_id"])): bool(row["success"]) for row in events}
                for tx in range(node_count):
                    for rx in range(node_count):
                        if tx == rx:
                            continue
                        key = (tx, rx)
                        if success_map[key]:
                            if key in failure_begins:
                                burst_rows.append(
                                    {"method": method, "seed": seed, "duration_s": elapsed - failure_begins.pop(key)}
                                )
                            ages[tx, rx] = float(
                                next(row["end_to_end_delay_s"] for row in events if row["tx_id"] == tx and row["rx_id"] == rx)
                            )
                        else:
                            failure_begins.setdefault(key, elapsed)
                            ages[tx, rx] += cycle
                frame_rows.append(
                    {
                        "method": method,
                        "seed": seed,
                        "frame_index": frame_index,
                        "regime": regime,
                        "cycle_length_s": cycle,
                        "rolling_input_failure_rate": 1.0 - metrics.broadcast_reception_ratio,
                        "mean_state_age_s": float(np.sum(ages) / (node_count * (node_count - 1))),
                    }
                )
                elapsed += cycle
                history = np.concatenate((history[1:], residual.reshape(1, node_count, node_count)), axis=0)
            for key, begin in failure_begins.items():
                burst_rows.append(
                    {"method": method, "seed": seed, "duration_s": elapsed - begin, "right_censored": 1}
                )
        print(f"[dynamic] seed={seed}", flush=True)
    return frame_rows, burst_rows


def summarize_rows(
    rows: list[dict[str, Any]],
    group_keys: tuple[str, ...],
    metrics: tuple[str, ...],
) -> list[dict[str, Any]]:
    groups = sorted({tuple(row[key] for key in group_keys) for row in rows})
    output = []
    for group_index, group in enumerate(groups):
        subset = [row for row in rows if tuple(row[key] for key in group_keys) == group]
        item = dict(zip(group_keys, group))
        item["sample_count"] = len(subset)
        for metric_index, metric in enumerate(metrics):
            values = [float(row[metric]) for row in subset]
            low, high = bootstrap_ci(values, 18000 + group_index * 37 + metric_index)
            item[f"mean_{metric}"] = float(np.mean(values))
            item[f"ci95_low_{metric}"] = low
            item[f"ci95_high_{metric}"] = high
        output.append(item)
    return output


def main() -> None:
    config = json.loads((RUN_ROOT / "configs" / "broadcast_experiment.json").read_text(encoding="utf-8"))
    database = BellhopArrivalDatabase(
        RUN_ROOT / "source_inputs" / "bellhop" / "woa23_april_18n150e_native_arrivals.json"
    )
    epsilon, calibration, calibration_summary = run_calibration(database, config)
    write_csv(RUN_ROOT / "data" / "fig3_calibration_runs.csv", calibration)
    write_csv(RUN_ROOT / "data" / "fig3_calibration_summary.csv", calibration_summary)
    (RUN_ROOT / "data" / "selected_epsilon.json").write_text(
        json.dumps({"epsilon_star": epsilon, "selection_rule": "minimum mean cycle among worst-case transition UCB95 <= requirement", "requirement": config["transition_risk_requirement"]}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"[selected] epsilon={epsilon}", flush=True)

    scale, environment = run_scale_and_environment(database, config, epsilon)
    write_csv(RUN_ROOT / "data" / "fig4_scale_runs.csv", scale)
    write_csv(RUN_ROOT / "data" / "fig5_environment_runs.csv", environment)
    metric_names = (
        "cycle_length_s", "receiver_overlap_rate", "broadcast_reception_ratio",
        "reliable_broadcast_throughput_bps", "scheduler_runtime_ms",
        "broadcast_transition_violation_rate",
    )
    scale_seed_average = []
    for node_count in config["scale_node_counts"]:
        for method in config["methods"]:
            for seed in config["core_seeds"]:
                subset = [row for row in scale if row["node_count"] == node_count and row["method"] == method and row["seed"] == seed]
                scale_seed_average.append(
                    {"node_count": node_count, "method": method, "seed": seed, **{metric: float(np.mean([float(row[metric]) for row in subset])) for metric in metric_names}}
                )
    scale_summary = summarize_rows(scale_seed_average, ("node_count", "method"), metric_names)
    environment_summary = summarize_rows(environment, ("regime", "method"), metric_names)
    write_csv(RUN_ROOT / "data" / "fig4_scale_summary.csv", scale_summary)
    write_csv(RUN_ROOT / "data" / "fig5_environment_summary.csv", environment_summary)

    ablation = run_ablation(database, config, epsilon)
    ablation_summary = summarize_rows(ablation, ("regime", "variant"), metric_names[:-1])
    write_csv(RUN_ROOT / "data" / "fig6_ablation_runs.csv", ablation)
    write_csv(RUN_ROOT / "data" / "fig6_ablation_summary.csv", ablation_summary)

    dynamic, bursts = run_dynamic(database, config, epsilon)
    write_csv(RUN_ROOT / "data" / "fig8_dynamic_frames.csv", dynamic)
    write_csv(RUN_ROOT / "data" / "fig8_failure_bursts.csv", bursts)

    manifest = {
        "model": "RC-BFM",
        "protocol": "RDVS-MAC",
        "epsilon_star": epsilon,
        "methods": config["methods"],
        "regimes": config["regimes"],
        "core_seed_count": len(config["core_seeds"]),
        "packet_event_semantics": "N(N-1) intended receptions per cycle",
        "legacy_collection_values_reused": False,
    }
    (RUN_ROOT / "experiment_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()

