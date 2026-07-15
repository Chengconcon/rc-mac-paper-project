#!/usr/bin/env python3
"""Run the refined matched broadcast experiment matrix for the TMC draft."""

from __future__ import annotations

import csv
import json
import math
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from statistics import NormalDist
from typing import Any, Iterable

import numpy as np

RUN_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RUN_ROOT / "scripts"))

from broadcast_packet_evaluator import (  # noqa: E402
    _target_overlap_incidence,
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
    TransitionCostResult,
    all_directed_transition_violations,
    actual_transition_violations,
    deterministic_transition_cost_matrix,
    formation_geometry,
    generate_compound_tail_residuals,
    generate_link_residuals,
    marginal_transition_cost_matrix,
    materialize_directed_links,
    moving_formation_geometry,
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
    minimum_sample_count: int
    transition_costs_s: np.ndarray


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


def bootstrap_ci(
    values: Iterable[float], seed: int, resamples: int = 5000
) -> tuple[float, float]:
    array = np.asarray(tuple(values), dtype=float)
    rng = np.random.default_rng(seed)
    means = np.mean(rng.choice(array, (resamples, len(array)), replace=True), axis=1)
    return float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))


def seed_block_ucb95(
    values: Iterable[float], seed: int, resamples: int = 10000
) -> float:
    array = np.asarray(tuple(values), dtype=float)
    if array.size == 0:
        raise ValueError("At least one independent realization is required")
    if array.size == 1:
        return float(array[0])
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, array.size, size=(resamples, array.size))
    bootstrap_means = np.mean(array[indices], axis=1)
    return float(np.quantile(bootstrap_means, 0.95))


def max_statistic_block_ucb95(
    block_values: np.ndarray,
    seed: int,
    resamples: int = 10000,
) -> float:
    """One-sided simultaneous UCB for the largest column mean.

    Rows are independent propagation realizations and columns are the complete
    condition-edge statistics retained within each realization. Resampling rows
    preserves their cross-condition and cross-edge dependence.
    """

    values = np.asarray(block_values, dtype=float)
    if values.ndim != 2 or values.shape[0] == 0 or values.shape[1] == 0:
        raise ValueError("block_values must be a nonempty two-dimensional array")
    if not np.all(np.isfinite(values)):
        raise ValueError("block_values must be finite")
    observed_max = float(np.max(np.mean(values, axis=0)))
    if values.shape[0] == 1:
        return observed_max

    rng = np.random.default_rng(seed)
    indices = rng.integers(0, values.shape[0], size=(resamples, values.shape[0]))
    counts = np.zeros((resamples, values.shape[0]), dtype=np.int16)
    rows = np.repeat(np.arange(resamples), values.shape[0])
    np.add.at(counts, (rows, indices.ravel()), 1)
    bootstrap_means = counts @ values / values.shape[0]
    bootstrap_maxima = np.max(bootstrap_means, axis=1)
    return max(observed_max, float(np.quantile(bootstrap_maxima, 0.95)))


def control_overhead_s(node_count: int, config: dict[str, Any]) -> float:
    bits = 8.0 * (
        float(config["control_header_bytes"])
        + node_count * float(config["schedule_item_bytes"])
        + node_count
        * (node_count - 1)
        * float(config["residual_report_bytes"])
        / float(config["schedule_update_period"])
    )
    return bits / float(config["control_rate_bps"])


def _fallback_value(
    samples: np.ndarray,
    packet_duration_s: float,
    switch_time_s: float,
    alpha: float,
    margin_s: float,
) -> float:
    finite = samples[np.isfinite(samples)]
    if finite.size:
        return float(np.quantile(finite, 1.0 - alpha) + margin_s)
    return packet_duration_s + switch_time_s + margin_s


def gaussian_transition_costs(
    history: np.ndarray,
    nominal: np.ndarray,
    windows: np.ndarray,
    packet_duration_s: float,
    switch_time_s: float,
    alpha: float,
    min_samples: int,
    fallback_margin_s: float,
) -> TransitionCostResult:
    samples, centers = transition_required_samples(
        history, nominal, windows, packet_duration_s, switch_time_s
    )
    z_value = NormalDist().inv_cdf(1.0 - alpha)
    node_count = nominal.shape[0]
    costs = np.full((node_count, node_count), np.inf)
    counts = np.zeros((node_count, node_count), dtype=int)
    fallback = _fallback_value(
        samples, packet_duration_s, switch_time_s, alpha, fallback_margin_s
    )
    deterministic = deterministic_transition_cost_matrix(
        nominal, windows, packet_duration_s, switch_time_s
    )
    fallback_count = 0
    for left in range(node_count):
        for right in range(node_count):
            if left == right:
                continue
            edge = samples[:, left, right]
            edge = edge[np.isfinite(edge)]
            counts[left, right] = edge.size
            if edge.size < min_samples:
                costs[left, right] = max(deterministic[left, right], fallback)
                fallback_count += 1
            else:
                costs[left, right] = max(
                    packet_duration_s + switch_time_s,
                    float(np.mean(edge) + z_value * np.std(edge, ddof=1)),
                )
    return TransitionCostResult(costs, centers, counts, fallback_count)


def _optimize_cycle(
    costs: np.ndarray,
    nominal: np.ndarray,
    config: dict[str, Any],
) -> CycleSolution:
    if costs.shape[0] <= int(config["exact_solver_max_nodes"]):
        return solve_exact_held_karp(costs)
    return solve_heuristic(
        costs,
        nominal,
        candidate_limit=int(config["heuristic_candidate_limit"]),
        max_local_rounds=int(config["heuristic_local_rounds"]),
    )


def _minimum_off_diagonal(values: np.ndarray) -> int:
    finite = values[np.isfinite(values)]
    return int(np.min(finite)) if finite.size else 0


def build_schedule(
    method: str,
    history: np.ndarray,
    nominal: np.ndarray,
    windows: np.ndarray,
    alpha: float,
    config: dict[str, Any],
    *,
    optimize_order: bool | None = None,
    order_override: tuple[int, ...] | None = None,
) -> ScheduleState:
    started = time.perf_counter()
    node_count = nominal.shape[0]
    fixed = fixed_nominal_order(nominal)
    packet_duration = float(config["packet_duration_s"])
    switch_time = float(config["switch_time_s"])
    min_samples = int(config["minimum_transition_samples"])
    margin = float(config["fallback_margin_s"])
    centers = np.zeros_like(nominal)
    fallback_count = 0
    minimum_sample_count = history.shape[0]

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
            history.shape[0],
            np.where(np.eye(node_count, dtype=bool), np.inf, slot),
        )

    if method == "AB-MAC (adapted)":
        costs = deterministic_transition_cost_matrix(
            nominal, windows, packet_duration, switch_time
        )
    elif method == "Marginal-Guard":
        result = marginal_transition_cost_matrix(
            history,
            nominal,
            windows,
            packet_duration,
            switch_time,
            alpha,
            min_samples=min_samples,
            fallback_margin_s=margin,
        )
        costs = result.costs_s
        centers = result.residual_centers_s
        fallback_count = result.fallback_count
        minimum_sample_count = _minimum_off_diagonal(result.sample_counts)
    elif method == "Gaussian-Differential":
        result = gaussian_transition_costs(
            history,
            nominal,
            windows,
            packet_duration,
            switch_time,
            alpha,
            min_samples,
            margin,
        )
        costs = result.costs_s
        centers = result.residual_centers_s
        fallback_count = result.fallback_count
        minimum_sample_count = _minimum_off_diagonal(result.sample_counts)
    elif method == "RDVS-MAC":
        result = transition_cost_matrix(
            history,
            nominal,
            windows,
            packet_duration,
            switch_time,
            alpha,
            min_samples=min_samples,
            fallback_margin_s=margin,
        )
        costs = result.costs_s
        centers = result.residual_centers_s
        fallback_count = result.fallback_count
        minimum_sample_count = _minimum_off_diagonal(result.sample_counts)
    else:
        raise ValueError(f"Unknown scheduled method: {method}")

    if order_override is not None:
        order = tuple(order_override)
    else:
        if optimize_order is None:
            optimize_order = True
        order = _optimize_cycle(costs, nominal, config).order if optimize_order else fixed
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
        minimum_sample_count,
        np.asarray(costs, dtype=float),
    )


def transition_violation_rate(
    schedule: ScheduleState,
    truth: np.ndarray,
    nominal: np.ndarray,
    windows: np.ndarray,
    config: dict[str, Any],
) -> float:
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


def scheduled_transition_violation_rates(
    schedule: ScheduleState,
    truth: np.ndarray,
    nominal: np.ndarray,
    windows: np.ndarray,
    config: dict[str, Any],
) -> np.ndarray:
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
    return np.mean(values, axis=0)


def all_directed_transition_violation_rates(
    schedule: ScheduleState,
    truth: np.ndarray,
    nominal: np.ndarray,
    windows: np.ndarray,
    config: dict[str, Any],
) -> np.ndarray:
    values = all_directed_transition_violations(
        schedule.transition_costs_s,
        truth,
        schedule.residual_centers_s,
        nominal,
        windows,
        float(config["packet_duration_s"]),
        float(config["switch_time_s"]),
    )
    return np.mean(values, axis=0)


def timing_overlap_rate(
    schedule: ScheduleState,
    truth: np.ndarray,
    nominal: np.ndarray,
    windows: np.ndarray,
    config: dict[str, Any],
) -> float:
    frame_count = truth.shape[0]
    starts = [schedule.starts_s] * frame_count
    cycles = [
        schedule.cycle_length_s + control_overhead_s(truth.shape[1], config)
    ] * frame_count
    nominal_frames = np.repeat(nominal.reshape(1, *nominal.shape), frame_count, axis=0)
    window_frames = np.repeat(windows.reshape(1, *windows.shape), frame_count, axis=0)
    return float(
        np.mean(
            [
                _target_overlap_incidence(
                    starts_by_frame=starts,
                    cycle_lengths_s=cycles,
                    residuals_s=truth,
                    nominal_delays_s=nominal_frames,
                    window_extensions_s=window_frames,
                    packet_duration_s=float(config["packet_duration_s"]),
                    frame_index=index,
                )
                for index in range(frame_count)
            ]
        )
    )


def run_case(
    *,
    method: str,
    regime: str,
    node_count: int,
    seed: int,
    frames: int,
    alpha: float,
    database: BellhopArrivalDatabase,
    config: dict[str, Any],
    optimize_order: bool | None = None,
    include_directed_rates: bool = False,
) -> dict[str, Any]:
    geometry = formation_geometry(node_count)
    _, nominal, windows, powers = materialize_directed_links(database, geometry)
    history = generate_link_residuals(
        regime, int(config["history_frames"]), nominal, windows, seed
    )
    truth = generate_link_residuals(
        regime, frames, nominal, windows, seed + 1000003
    )
    schedule = build_schedule(
        method,
        history,
        nominal,
        windows,
        alpha,
        config,
        optimize_order=optimize_order,
    )
    control = control_overhead_s(node_count, config)
    metrics, _ = evaluate_broadcast_frames(
        method=method,
        starts_by_frame=[schedule.starts_s] * frames,
        cycle_lengths_s=[schedule.cycle_length_s] * frames,
        true_residuals_s=truth,
        nominal_delays_s=nominal,
        window_extensions_s=windows,
        receive_powers_db=powers,
        regime=regime,
        packet_duration_s=float(config["packet_duration_s"]),
        packet_size_bytes=int(config["packet_size_bytes"]),
        control_overhead_s=control,
        switch_time_s=float(config["switch_time_s"]),
        seed=seed,
    )
    row = {
        "method": method,
        "regime": regime,
        "node_count": node_count,
        "seed": seed,
        "frames": frames,
        "alpha": alpha,
        "broadcast_transition_violation_rate": transition_violation_rate(
            schedule, truth, nominal, windows, config
        ),
        "scheduler_runtime_ms": schedule.runtime_ms,
        "fallback_count": schedule.fallback_count,
        "fallback_rate": schedule.fallback_count / (node_count * (node_count - 1)),
        "minimum_transition_sample_count": schedule.minimum_sample_count,
        "control_overhead_s": control,
        "control_overhead_ratio": control / (schedule.cycle_length_s + control),
        "order": "-".join(map(str, schedule.order)),
        **metrics_dict(metrics),
    }
    if include_directed_rates:
        row["_directed_transition_violation_rates"] = (
            all_directed_transition_violation_rates(
                schedule, truth, nominal, windows, config
            )
        )
        row["_scheduled_transition_violation_rates"] = (
            scheduled_transition_violation_rates(
                schedule, truth, nominal, windows, config
            )
        )
        row["_scheduled_transition_edges"] = tuple(
            (schedule.order[index], schedule.order[(index + 1) % node_count])
            for index in range(node_count)
        )
    return row


def run_calibration(
    database: BellhopArrivalDatabase,
    config: dict[str, Any],
) -> tuple[
    dict[str, float],
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    rows: list[dict[str, Any]] = []
    edge_rows: list[dict[str, Any]] = []
    scheduled_edge_rows: list[dict[str, Any]] = []
    node_count = int(config["environment_node_count"])
    methods = ("Gaussian-Differential", "RDVS-MAC")
    for method_index, method in enumerate(methods):
        for alpha in config["tail_parameter_values"]:
            for regime in config["calibration_regimes"]:
                for seed in config["calibration_seeds"]:
                    geometry = formation_geometry(node_count)
                    _, nominal, windows, _ = materialize_directed_links(database, geometry)
                    history = generate_link_residuals(
                        regime, int(config["history_frames"]), nominal, windows, seed
                    )
                    truth = generate_link_residuals(
                        regime,
                        int(config["calibration_test_frames"]),
                        nominal,
                        windows,
                        seed + 1000003,
                    )
                    schedule = build_schedule(
                        method,
                        history,
                        nominal,
                        windows,
                        float(alpha),
                        config,
                    )
                    directed_rates = all_directed_transition_violation_rates(
                        schedule, truth, nominal, windows, config
                    )
                    scheduled_rates = scheduled_transition_violation_rates(
                        schedule, truth, nominal, windows, config
                    )
                    rows.append(
                        {
                            "method": method,
                            "alpha": alpha,
                            "regime": regime,
                            "seed": seed,
                            "cycle_length_s": schedule.cycle_length_s
                            + control_overhead_s(node_count, config),
                            "receiver_overlap_rate": timing_overlap_rate(
                                schedule, truth, nominal, windows, config
                            ),
                            "mean_all_directed_transition_violation_rate": float(
                                np.mean(directed_rates[~np.eye(node_count, dtype=bool)])
                            ),
                        }
                    )
                    for left in range(node_count):
                        for right in range(node_count):
                            if left != right:
                                edge_rows.append(
                                    {
                                        "method": method,
                                        "alpha": alpha,
                                        "regime": regime,
                                        "seed": seed,
                                        "left": left,
                                        "right": right,
                                        "directed_transition_violation_rate": float(
                                            directed_rates[left, right]
                                        ),
                                    }
                                )
                    for edge_position, left in enumerate(schedule.order):
                        right = schedule.order[(edge_position + 1) % node_count]
                        scheduled_edge_rows.append(
                            {
                                "method": method,
                                "alpha": alpha,
                                "regime": regime,
                                "seed": seed,
                                "edge_position": edge_position,
                                "left": left,
                                "right": right,
                                "scheduled_transition_violation_rate": float(
                                    scheduled_rates[edge_position]
                                ),
                            }
                        )
            print(f"[calibration] {method} alpha={alpha}", flush=True)
    summary: list[dict[str, Any]] = []
    selected: dict[str, float] = {}
    calibration_target = float(config["calibration_transition_target"])
    resamples = int(config["bootstrap_resamples"])
    for method_index, method in enumerate(methods):
        candidates = []
        for alpha_index, alpha in enumerate(config["tail_parameter_values"]):
            subset = [
                row
                for row in rows
                if row["method"] == method and row["alpha"] == alpha
            ]
            seeds = list(config["calibration_seeds"])
            all_columns = [
                (regime, left, right)
                for regime in config["calibration_regimes"]
                for left in range(node_count)
                for right in range(node_count)
                if left != right
            ]
            all_lookup = {
                (row["seed"], row["regime"], row["left"], row["right"]): row[
                    "directed_transition_violation_rate"
                ]
                for row in edge_rows
                if row["method"] == method and row["alpha"] == alpha
            }
            all_matrix = np.asarray(
                [
                    [all_lookup[(seed, regime, left, right)] for regime, left, right in all_columns]
                    for seed in seeds
                ],
                dtype=float,
            )
            scheduled_columns = [
                (regime, position)
                for regime in config["calibration_regimes"]
                for position in range(node_count)
            ]
            scheduled_lookup = {
                (row["seed"], row["regime"], row["edge_position"]): row[
                    "scheduled_transition_violation_rate"
                ]
                for row in scheduled_edge_rows
                if row["method"] == method and row["alpha"] == alpha
            }
            scheduled_matrix = np.asarray(
                [
                    [scheduled_lookup[(seed, regime, position)] for regime, position in scheduled_columns]
                    for seed in seeds
                ],
                dtype=float,
            )
            bootstrap_seed = 310000 + method_index * 100000 + alpha_index * 5000
            all_edge_ucb = max_statistic_block_ucb95(
                all_matrix, bootstrap_seed, resamples
            )
            scheduled_edge_ucb = max_statistic_block_ucb95(
                scheduled_matrix, bootstrap_seed + 1701, resamples
            )
            observed_all_means = np.mean(all_matrix, axis=0)
            worst_column = all_columns[int(np.argmax(observed_all_means))]
            item = {
                "method": method,
                "alpha": alpha,
                "mean_cycle_length_s": float(
                    np.mean([row["cycle_length_s"] for row in subset])
                ),
                "mean_receiver_overlap_rate": float(
                    np.mean([row["receiver_overlap_rate"] for row in subset])
                ),
                "mean_all_directed_transition_violation_rate": float(
                    np.mean(
                        [
                            row["mean_all_directed_transition_violation_rate"]
                            for row in subset
                        ]
                    )
                ),
                "all_edge_max_sample_mean": float(np.max(observed_all_means)),
                "all_edge_max_statistic_ucb95": all_edge_ucb,
                "scheduled_edge_max_sample_mean": float(
                    np.max(np.mean(scheduled_matrix, axis=0))
                ),
                "scheduled_edge_max_statistic_ucb95": scheduled_edge_ucb,
                "worst_regime": worst_column[0],
                "worst_left": worst_column[1],
                "worst_right": worst_column[2],
            }
            summary.append(item)
            if item["all_edge_max_statistic_ucb95"] <= calibration_target:
                candidates.append(item)
        if not candidates:
            raise RuntimeError(
                f"No tail parameter meets the calibration target for {method}"
            )
        selected[method] = float(
            min(candidates, key=lambda item: item["mean_cycle_length_s"])["alpha"]
        )
    return selected, rows, edge_rows, scheduled_edge_rows, summary


def summarize_rows(
    rows: list[dict[str, Any]],
    group_keys: tuple[str, ...],
    metrics: tuple[str, ...],
) -> list[dict[str, Any]]:
    groups = sorted({tuple(row[key] for key in group_keys) for row in rows})
    output = []
    for group_index, group in enumerate(groups):
        subset = [
            row
            for row in rows
            if tuple(row[key] for key in group_keys) == group
        ]
        item = dict(zip(group_keys, group))
        item["sample_count"] = len(subset)
        for metric_index, metric in enumerate(metrics):
            values = [float(row[metric]) for row in subset]
            low, high = bootstrap_ci(
                values, 22000 + group_index * 37 + metric_index
            )
            item[f"mean_{metric}"] = float(np.mean(values))
            item[f"ci95_low_{metric}"] = low
            item[f"ci95_high_{metric}"] = high
        output.append(item)
    return output


def summarize_transition_statistics(
    edge_rows: list[dict[str, Any]],
    scheduled_edge_rows: list[dict[str, Any]],
    config: dict[str, Any],
) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    methods = list(dict.fromkeys(row["method"] for row in edge_rows))
    regimes = list(dict.fromkeys(row["regime"] for row in edge_rows))
    node_count = int(config["environment_node_count"])
    for method_index, method in enumerate(methods):
        for regime_index, regime in enumerate(regimes):
            seeds = sorted(
                {
                    row["seed"]
                    for row in edge_rows
                    if row["method"] == method and row["regime"] == regime
                }
            )
            all_columns = [
                (left, right)
                for left in range(node_count)
                for right in range(node_count)
                if left != right
            ]
            all_lookup = {
                (row["seed"], row["left"], row["right"]): row[
                    "directed_transition_violation_rate"
                ]
                for row in edge_rows
                if row["method"] == method and row["regime"] == regime
            }
            all_matrix = np.asarray(
                [
                    [all_lookup[(seed, left, right)] for left, right in all_columns]
                    for seed in seeds
                ],
                dtype=float,
            )
            scheduled_lookup = {
                (row["seed"], row["edge_position"]): row[
                    "scheduled_transition_violation_rate"
                ]
                for row in scheduled_edge_rows
                if row["method"] == method and row["regime"] == regime
            }
            scheduled_matrix = np.asarray(
                [
                    [scheduled_lookup[(seed, position)] for position in range(node_count)]
                    for seed in seeds
                ],
                dtype=float,
            )
            observed_all = np.mean(all_matrix, axis=0)
            worst_edge = all_columns[int(np.argmax(observed_all))]
            bootstrap_seed = 910000 + method_index * 10000 + regime_index * 1000
            output.append(
                {
                    "regime": regime,
                    "method": method,
                    "all_edge_max_sample_mean": float(np.max(observed_all)),
                    "all_edge_max_statistic_ucb95": max_statistic_block_ucb95(
                        all_matrix,
                        bootstrap_seed,
                        int(config["bootstrap_resamples"]),
                    ),
                    "scheduled_edge_max_sample_mean": float(
                        np.max(np.mean(scheduled_matrix, axis=0))
                    ),
                    "scheduled_edge_max_statistic_ucb95": max_statistic_block_ucb95(
                        scheduled_matrix,
                        bootstrap_seed + 307,
                        int(config["bootstrap_resamples"]),
                    ),
                    "worst_left": worst_edge[0],
                    "worst_right": worst_edge[1],
                }
            )
    return output


CORE_METRICS = (
    "cycle_length_s",
    "receiver_overlap_rate",
    "packet_delivery_ratio",
    "all_destination_broadcast_success_ratio",
    "aggregate_delivered_reception_goodput_bps",
    "scheduling_induced_packet_loss_rate",
    "p95_reception_delay_s",
    "scheduler_runtime_ms",
    "broadcast_transition_violation_rate",
    "residual_observation_ratio",
    "fallback_rate",
    "control_overhead_ratio",
)


def run_full_comparison(
    database: BellhopArrivalDatabase,
    config: dict[str, Any],
    alphas: dict[str, float],
) -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    rows = []
    edge_rows: list[dict[str, Any]] = []
    scheduled_edge_rows: list[dict[str, Any]] = []
    node_count = int(config["environment_node_count"])
    for regime in config["regimes"]:
        for seed in config["evaluation_seeds"]:
            for method in config["methods"]:
                alpha = (
                    alphas["Gaussian-Differential"]
                    if method == "Gaussian-Differential"
                    else alphas["RDVS-MAC"]
                )
                row = run_case(
                        method=method,
                        regime=regime,
                        node_count=node_count,
                        seed=seed,
                        frames=int(config["environment_test_frames"]),
                        alpha=alpha,
                        database=database,
                        config=config,
                        include_directed_rates=True,
                    )
                directed_rates = row.pop("_directed_transition_violation_rates")
                scheduled_rates = row.pop("_scheduled_transition_violation_rates")
                scheduled_edges = row.pop("_scheduled_transition_edges")
                rows.append(row)
                for left in range(node_count):
                    for right in range(node_count):
                        if left != right:
                            edge_rows.append(
                                {
                                    "regime": regime,
                                    "method": method,
                                    "seed": seed,
                                    "left": left,
                                    "right": right,
                                    "directed_transition_violation_rate": float(
                                        directed_rates[left, right]
                                    ),
                                }
                            )
                for edge_position, ((left, right), rate) in enumerate(
                    zip(scheduled_edges, scheduled_rates)
                ):
                    scheduled_edge_rows.append(
                        {
                            "regime": regime,
                            "method": method,
                            "seed": seed,
                            "edge_position": edge_position,
                            "left": left,
                            "right": right,
                            "scheduled_transition_violation_rate": float(rate),
                        }
                    )
        print(f"[environment] {regime}", flush=True)
    return rows, edge_rows, scheduled_edge_rows


def run_common_mode_scan(
    config: dict[str, Any], alphas: dict[str, float]
) -> list[dict[str, Any]]:
    """Isolate the stochastic common-receiver margin from complete cycles."""

    rows: list[dict[str, Any]] = []
    node_count = int(config["environment_node_count"])
    frames = int(config["history_frames"])
    sigma = 0.008
    for ratio in config["common_mode_ratios"]:
        ratio = float(ratio)
        for seed in config["evaluation_seeds"]:
            rng = np.random.default_rng(int(seed) + int(1000 * ratio) + 510000)
            common = rng.normal(0.0, sigma, size=(frames, node_count))
            independent = rng.normal(
                0.0, sigma, size=(frames, node_count, node_count)
            )
            history = np.full_like(independent, np.nan)
            for tx in range(node_count):
                for rx in range(node_count):
                    if tx != rx:
                        history[:, tx, rx] = (
                            math.sqrt(ratio) * common[:, rx]
                            + math.sqrt(1.0 - ratio) * independent[:, tx, rx]
                        )
            centers = np.zeros((node_count, node_count), dtype=float)
            for tx in range(node_count):
                for rx in range(node_count):
                    if tx != rx:
                        centers[tx, rx] = float(np.median(history[:, tx, rx]))
            centered = history - centers.reshape(1, node_count, node_count)
            method_margins = {
                "Marginal-Guard": [],
                "Gaussian-Differential": [],
                "RDVS-MAC": [],
            }
            for left in range(node_count):
                for right in range(node_count):
                    if left == right:
                        continue
                    for receiver in range(node_count):
                        if receiver in (left, right):
                            continue
                        left_values = centered[:, left, receiver]
                        right_values = centered[:, right, receiver]
                        difference = left_values - right_values
                        marginal_alpha = float(alphas["RDVS-MAC"]) / 2.0
                        method_margins["Marginal-Guard"].append(
                            float(np.quantile(left_values, 1.0 - marginal_alpha))
                            + float(np.quantile(-right_values, 1.0 - marginal_alpha))
                        )
                        gaussian_alpha = float(alphas["Gaussian-Differential"])
                        method_margins["Gaussian-Differential"].append(
                            float(np.mean(difference))
                            + NormalDist().inv_cdf(1.0 - gaussian_alpha)
                            * float(np.std(difference, ddof=1))
                        )
                        method_margins["RDVS-MAC"].append(
                            float(
                                np.quantile(
                                    difference, 1.0 - float(alphas["RDVS-MAC"])
                                )
                            )
                        )
            for method, margins in method_margins.items():
                rows.append(
                    {
                        "common_mode_ratio": ratio,
                        "seed": int(seed),
                        "method": method,
                        "mean_common_receiver_margin_s": float(
                            np.mean(np.maximum(margins, 0.0))
                        ),
                    }
                )
    return rows


def _run_compound_tail_case(
    *,
    method: str,
    severity: float,
    seed: int,
    alpha: float,
    frames: int,
    database: BellhopArrivalDatabase,
    config: dict[str, Any],
    evaluate_packets: bool,
) -> dict[str, Any]:
    node_count = int(config["environment_node_count"])
    geometry = formation_geometry(node_count)
    _, nominal, windows, powers = materialize_directed_links(database, geometry)
    history = generate_compound_tail_residuals(
        severity,
        int(config["history_frames"]),
        nominal,
        windows,
        int(seed) + 610000,
    )
    truth = generate_compound_tail_residuals(
        severity,
        frames,
        nominal,
        windows,
        int(seed) + 1610000,
    )
    schedule = build_schedule(
        method, history, nominal, windows, alpha, config
    )
    row: dict[str, Any] = {
        "tail_severity": severity,
        "method": method,
        "seed": int(seed),
        "alpha": alpha,
        "cycle_length_s": schedule.cycle_length_s
        + control_overhead_s(node_count, config),
        "broadcast_transition_violation_rate": transition_violation_rate(
            schedule, truth, nominal, windows, config
        ),
        "scheduled_edge_max_transition_violation_rate": float(
            np.max(
                scheduled_transition_violation_rates(
                    schedule, truth, nominal, windows, config
                )
            )
        ),
    }
    row["_directed_transition_violation_rates"] = (
        all_directed_transition_violation_rates(
            schedule, truth, nominal, windows, config
        )
    )
    if evaluate_packets:
        metrics, _ = evaluate_broadcast_frames(
            method=method,
            starts_by_frame=[schedule.starts_s] * frames,
            cycle_lengths_s=[schedule.cycle_length_s] * frames,
            true_residuals_s=truth,
            nominal_delays_s=nominal,
            window_extensions_s=windows,
            receive_powers_db=powers,
            regime="E3",
            packet_duration_s=float(config["packet_duration_s"]),
            packet_size_bytes=int(config["packet_size_bytes"]),
            control_overhead_s=control_overhead_s(node_count, config),
            switch_time_s=float(config["switch_time_s"]),
            seed=int(seed),
            target_snr_db=15.5 - 5.0 * severity,
            tail_severity=severity,
        )
        row.update(metrics_dict(metrics))
    return row


def run_tail_severity_scan(
    database: BellhopArrivalDatabase, config: dict[str, Any]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    methods = ("Gaussian-Differential", "RDVS-MAC")
    calibration_rows: list[dict[str, Any]] = []
    selections: list[dict[str, Any]] = []
    evaluation_rows: list[dict[str, Any]] = []
    calibration_target = float(config["calibration_transition_target"])
    frames = int(config["tail_scan_frames"])
    for severity_value in config["tail_severity_values"]:
        severity = float(severity_value)
        selected: dict[str, float] = {}
        for method_index, method in enumerate(methods):
            candidates: list[dict[str, Any]] = []
            for alpha_index, alpha_value in enumerate(config["tail_parameter_values"]):
                alpha = float(alpha_value)
                subset = []
                directed_by_seed: list[np.ndarray] = []
                for seed in config["calibration_seeds"]:
                    row = _run_compound_tail_case(
                        method=method,
                        severity=severity,
                        seed=int(seed),
                        alpha=alpha,
                        frames=frames,
                        database=database,
                        config=config,
                        evaluate_packets=False,
                    )
                    directed_by_seed.append(
                        row.pop("_directed_transition_violation_rates")
                    )
                    calibration_rows.append(row)
                    subset.append(row)
                node_count = int(config["environment_node_count"])
                all_columns = [
                    (left, right)
                    for left in range(node_count)
                    for right in range(node_count)
                    if left != right
                ]
                all_matrix = np.asarray(
                    [
                        [values[left, right] for left, right in all_columns]
                        for values in directed_by_seed
                    ],
                    dtype=float,
                )
                observed_means = np.mean(all_matrix, axis=0)
                worst_edge = all_columns[int(np.argmax(observed_means))]
                worst_ucb = max_statistic_block_ucb95(
                    all_matrix,
                    710000
                    + method_index * 100000
                    + int(round(100 * severity)) * 5000
                    + alpha_index * 200,
                    int(config["bootstrap_resamples"]),
                )
                item = {
                    "tail_severity": severity,
                    "method": method,
                    "alpha": alpha,
                    "mean_cycle_length_s": float(
                        np.mean([row["cycle_length_s"] for row in subset])
                    ),
                    "all_edge_max_sample_mean": float(np.max(observed_means)),
                    "all_edge_max_statistic_ucb95": worst_ucb,
                    "worst_left": worst_edge[0],
                    "worst_right": worst_edge[1],
                }
                if item["all_edge_max_statistic_ucb95"] <= calibration_target:
                    candidates.append(item)
            if not candidates:
                raise RuntimeError(
                    f"No tail parameter meets the calibration target for {method} "
                    f"at severity={severity}"
                )
            winner = min(candidates, key=lambda item: item["mean_cycle_length_s"])
            selected[method] = float(winner["alpha"])
            selections.append(winner)
        for method in methods:
            for seed in config["evaluation_seeds"]:
                row = _run_compound_tail_case(
                        method=method,
                        severity=severity,
                        seed=int(seed),
                        alpha=selected[method],
                        frames=frames,
                        database=database,
                        config=config,
                        evaluate_packets=True,
                    )
                row.pop("_directed_transition_violation_rates")
                evaluation_rows.append(row)
        print(f"[tail-scan] severity={severity}", flush=True)
    return calibration_rows, selections, evaluation_rows


def run_scale(
    database: BellhopArrivalDatabase,
    config: dict[str, Any],
    alphas: dict[str, float],
) -> list[dict[str, Any]]:
    rows = []
    for node_count in config["scale_node_counts"]:
        for seed in config["evaluation_seeds"]:
            for method in config["scale_methods"]:
                alpha = (
                    alphas["Gaussian-Differential"]
                    if method == "Gaussian-Differential"
                    else alphas["RDVS-MAC"]
                )
                rows.append(
                    run_case(
                        method=method,
                        regime=str(config["scale_regime"]),
                        node_count=int(node_count),
                        seed=int(seed),
                        frames=int(config["scale_test_frames"]),
                        alpha=alpha,
                        database=database,
                        config=config,
                    )
                )
        print(f"[scale] N={node_count}", flush=True)
    return rows


def run_solver_gap(
    database: BellhopArrivalDatabase,
    config: dict[str, Any],
    alpha: float,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for node_count in config["scale_node_counts"]:
        node_count = int(node_count)
        if node_count > int(config["exact_solver_max_nodes"]):
            continue
        geometry = formation_geometry(node_count)
        _, nominal, windows, _ = materialize_directed_links(database, geometry)
        for seed in config["evaluation_seeds"]:
            history = generate_link_residuals(
                str(config["scale_regime"]),
                int(config["history_frames"]),
                nominal,
                windows,
                int(seed),
            )
            costs = transition_cost_matrix(
                history,
                nominal,
                windows,
                float(config["packet_duration_s"]),
                float(config["switch_time_s"]),
                alpha,
                min_samples=int(config["minimum_transition_samples"]),
                fallback_margin_s=float(config["fallback_margin_s"]),
            ).costs_s
            exact = solve_exact_held_karp(costs)
            heuristic = solve_heuristic(
                costs,
                nominal,
                candidate_limit=int(config["heuristic_candidate_limit"]),
                max_local_rounds=int(config["heuristic_local_rounds"]),
            )
            rows.append(
                {
                    "node_count": node_count,
                    "seed": int(seed),
                    "exact_cycle_s": exact.cycle_length_s,
                    "heuristic_cycle_s": heuristic.cycle_length_s,
                    "optimality_gap_percent": 100.0
                    * (heuristic.cycle_length_s - exact.cycle_length_s)
                    / exact.cycle_length_s,
                }
            )
    return rows


def run_joint_ablation(
    database: BellhopArrivalDatabase,
    config: dict[str, Any],
    alpha: float,
) -> tuple[
    list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]
]:
    metric_rows: list[dict[str, Any]] = []
    order_rows: list[dict[str, Any]] = []
    asymmetry_rows: list[dict[str, Any]] = []
    node_count = int(config["environment_node_count"])
    for regime in config["ablation_regimes"]:
        for seed in config["evaluation_seeds"]:
            geometry = formation_geometry(node_count)
            _, nominal, windows, _ = materialize_directed_links(database, geometry)
            history = generate_link_residuals(
                regime, int(config["history_frames"]), nominal, windows, seed
            )
            deterministic_costs = deterministic_transition_cost_matrix(
                nominal,
                windows,
                float(config["packet_duration_s"]),
                float(config["switch_time_s"]),
            )
            gaussian = gaussian_transition_costs(
                history,
                nominal,
                windows,
                float(config["packet_duration_s"]),
                float(config["switch_time_s"]),
                float(config["selected_gaussian_alpha"]),
                int(config["minimum_transition_samples"]),
                float(config["fallback_margin_s"]),
            )
            empirical = transition_cost_matrix(
                history,
                nominal,
                windows,
                float(config["packet_duration_s"]),
                float(config["switch_time_s"]),
                alpha,
                min_samples=int(config["minimum_transition_samples"]),
                fallback_margin_s=float(config["fallback_margin_s"]),
            )
            fixed_order = fixed_nominal_order(nominal)
            det_order = _optimize_cycle(deterministic_costs, nominal, config).order
            gauss_order = _optimize_cycle(gaussian.costs_s, nominal, config).order
            emp_order = _optimize_cycle(empirical.costs_s, nominal, config).order
            upper = np.triu_indices(node_count, 1)
            forward = empirical.costs_s[upper]
            reverse = empirical.costs_s[(upper[1], upper[0])]
            asymmetry_rows.append(
                {
                    "regime": regime,
                    "seed": seed,
                    "asymmetric_cost_index": float(
                        np.sum(np.abs(forward - reverse))
                        / np.sum(forward + reverse)
                    ),
                    "deterministic_order_empirical_cycle_s": cycle_length(
                        det_order, empirical.costs_s
                    ),
                    "optimized_empirical_cycle_s": cycle_length(
                        emp_order, empirical.costs_s
                    ),
                    "residual_order_gain_fraction": float(
                        1.0
                        - cycle_length(emp_order, empirical.costs_s)
                        / cycle_length(det_order, empirical.costs_s)
                    ),
                }
            )
            cross_orders = {
                "fixed nominal": fixed_order,
                "deterministic optimal": det_order,
                "Gaussian optimal": gauss_order,
                "empirical optimal": emp_order,
            }
            for order_name, order in cross_orders.items():
                order_rows.append(
                    {
                        "regime": regime,
                        "seed": seed,
                        "order_type": order_name,
                        "deterministic_reevaluated_cycle_s": cycle_length(
                            order, deterministic_costs
                        ),
                        "empirical_reevaluated_cycle_s": cycle_length(
                            order, empirical.costs_s
                        ),
                        "order": "-".join(map(str, order)),
                    }
                )
            variants = {
                "V0 deterministic + fixed": ("AB-MAC (adapted)", False),
                "V1 empirical slot + fixed": ("RDVS-MAC", False),
                "V2 deterministic + optimized": ("AB-MAC (adapted)", True),
                "V3 empirical + optimized": ("RDVS-MAC", True),
            }
            for variant, (method, optimize) in variants.items():
                row = run_case(
                    method=method,
                    regime=regime,
                    node_count=node_count,
                    seed=seed,
                    frames=int(config["ablation_test_frames"]),
                    alpha=alpha,
                    database=database,
                    config=config,
                    optimize_order=optimize,
                )
                row["variant"] = variant
                metric_rows.append(row)
        print(f"[ablation] {regime}", flush=True)
    return metric_rows, order_rows, asymmetry_rows


def _masked_observation(
    residual: np.ndarray,
    events: list[dict[str, object]],
    node_count: int,
) -> np.ndarray:
    observed = np.full((node_count, node_count), np.nan)
    for event in events:
        if bool(event["residual_observed"]):
            tx = int(event["source_node"])
            rx = int(event["rx_id"])
            observed[tx, rx] = residual[tx, rx]
    return observed


def _evaluate_pending_dynamic(
    *,
    target_index: int,
    schedules: list[ScheduleState],
    residuals: list[np.ndarray],
    nominals: list[np.ndarray],
    windows: list[np.ndarray],
    powers: list[np.ndarray],
    regimes: list[str],
    method: str,
    config: dict[str, Any],
    seed: int,
) -> tuple[Any, list[dict[str, object]]]:
    final = len(schedules) - 1
    previous = max(0, target_index - 1)
    following = min(final, target_index + 1)
    indices = [previous, target_index, following]
    return evaluate_broadcast_frames(
        method=method,
        starts_by_frame=[schedules[index].starts_s for index in indices],
        cycle_lengths_s=[schedules[index].cycle_length_s for index in indices],
        true_residuals_s=np.asarray([residuals[index] for index in indices]),
        nominal_delays_s=np.asarray([nominals[index] for index in indices]),
        window_extensions_s=np.asarray([windows[index] for index in indices]),
        receive_powers_db=np.asarray([powers[index] for index in indices]),
        regime=[regimes[index] for index in indices],
        packet_duration_s=float(config["packet_duration_s"]),
        packet_size_bytes=int(config["packet_size_bytes"]),
        control_overhead_s=control_overhead_s(
            int(config["dynamic_node_count"]), config
        ),
        switch_time_s=float(config["switch_time_s"]),
        seed=seed + target_index * 1009,
        collect_events=True,
        evaluation_indices=[1],
    )


def run_dynamic(
    database: BellhopArrivalDatabase,
    config: dict[str, Any],
    alphas: dict[str, float],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    node_count = int(config["dynamic_node_count"])
    phase_length = int(config["dynamic_phase_cycles"])
    phase_regimes = list(config["dynamic_phase_regimes"])
    total_frames = phase_length * len(phase_regimes)
    base_geometry = formation_geometry(node_count)
    nominals: list[np.ndarray] = []
    windows: list[np.ndarray] = []
    powers: list[np.ndarray] = []
    geometry_rows: list[dict[str, Any]] = []
    nominal = window = power = None
    update_period = int(config["geometry_update_period"])
    for frame_index in range(total_frames):
        if frame_index % update_period == 0:
            geometry = moving_formation_geometry(base_geometry, frame_index)
            _, nominal, window, power = materialize_directed_links(database, geometry)
        assert nominal is not None and window is not None and power is not None
        nominals.append(nominal)
        windows.append(window)
        powers.append(power)
        if frame_index % update_period == 0:
            for node in range(node_count):
                geometry_rows.append(
                    {
                        "frame_index": frame_index,
                        "node": node,
                        "x_m": geometry[node, 0],
                        "y_m": geometry[node, 1],
                        "depth_m": geometry[node, 2],
                    }
                )

    frame_rows: list[dict[str, Any]] = []
    for seed in config["dynamic_seeds"]:
        residuals: list[np.ndarray] = []
        regimes: list[str] = []
        for phase_index, regime in enumerate(phase_regimes):
            start = phase_index * phase_length
            part = generate_link_residuals(
                regime,
                phase_length,
                nominals[start],
                windows[start],
                seed + 400000 + phase_index * 1000,
            )
            residuals.extend([part[index] for index in range(phase_length)])
            regimes.extend([regime] * phase_length)
        for method in config["dynamic_methods"]:
            alpha = (
                alphas["Gaussian-Differential"]
                if method == "Gaussian-Differential"
                else alphas["RDVS-MAC"]
            )
            schedule_method = (
                "RDVS-MAC"
                if method == "RDVS-MAC (frozen history)"
                else method
            )
            update_history = method != "RDVS-MAC (frozen history)"
            history = generate_link_residuals(
                "E1",
                int(config["history_frames"]),
                nominals[0],
                windows[0],
                seed + 300000,
            )
            schedules: list[ScheduleState] = []
            ages = np.zeros((node_count, node_count), dtype=float)
            for frame_index in range(total_frames):
                schedule = build_schedule(
                    schedule_method,
                    history,
                    nominals[frame_index],
                    windows[frame_index],
                    alpha,
                    config,
                )
                schedules.append(schedule)
                if frame_index == 0:
                    continue
                target = frame_index - 1
                metrics, events = _evaluate_pending_dynamic(
                    target_index=target,
                    schedules=schedules,
                    residuals=residuals,
                    nominals=nominals,
                    windows=windows,
                    powers=powers,
                    regimes=regimes,
                    method=method,
                    config=config,
                    seed=seed,
                )
                cycle = schedules[target].cycle_length_s + control_overhead_s(
                    node_count, config
                )
                event_map = {
                    (int(event["source_node"]), int(event["rx_id"])): event
                    for event in events
                }
                for tx in range(node_count):
                    for rx in range(node_count):
                        if tx == rx:
                            continue
                        event = event_map[(tx, rx)]
                        if bool(event["success"]):
                            ages[tx, rx] = float(event["end_to_end_delay_s"])
                        else:
                            ages[tx, rx] += cycle
                frame_rows.append(
                    {
                        "method": method,
                        "seed": seed,
                        "frame_index": target,
                        "phase": target // phase_length + 1,
                        "regime": regimes[target],
                        "packet_delivery_ratio": metrics.packet_delivery_ratio,
                        "scheduling_induced_packet_loss_rate": (
                            metrics.scheduling_induced_packet_loss_rate
                        ),
                        "mean_state_information_age_s": float(
                            np.nansum(ages) / (node_count * (node_count - 1))
                        ),
                        "fallback_rate": schedules[target].fallback_count
                        / (node_count * (node_count - 1)),
                        "residual_observation_ratio": metrics.residual_observation_ratio,
                        "cycle_length_s": cycle,
                    }
                )
                observed = _masked_observation(
                    residuals[target], events, node_count
                )
                if update_history:
                    history = np.concatenate(
                        (
                            history[1:],
                            observed.reshape(1, node_count, node_count),
                        )
                    )

            target = total_frames - 1
            metrics, events = _evaluate_pending_dynamic(
                target_index=target,
                schedules=schedules,
                residuals=residuals,
                nominals=nominals,
                windows=windows,
                powers=powers,
                regimes=regimes,
                method=method,
                config=config,
                seed=seed,
            )
            cycle = schedules[target].cycle_length_s + control_overhead_s(
                node_count, config
            )
            event_map = {
                (int(event["source_node"]), int(event["rx_id"])): event
                for event in events
            }
            for tx in range(node_count):
                for rx in range(node_count):
                    if tx == rx:
                        continue
                    event = event_map[(tx, rx)]
                    if bool(event["success"]):
                        ages[tx, rx] = float(event["end_to_end_delay_s"])
                    else:
                        ages[tx, rx] += cycle
            frame_rows.append(
                {
                    "method": method,
                    "seed": seed,
                    "frame_index": target,
                    "phase": len(phase_regimes),
                    "regime": regimes[target],
                    "packet_delivery_ratio": metrics.packet_delivery_ratio,
                    "scheduling_induced_packet_loss_rate": (
                        metrics.scheduling_induced_packet_loss_rate
                    ),
                    "mean_state_information_age_s": float(
                        np.nansum(ages) / (node_count * (node_count - 1))
                    ),
                    "fallback_rate": schedules[target].fallback_count
                    / (node_count * (node_count - 1)),
                    "residual_observation_ratio": metrics.residual_observation_ratio,
                    "cycle_length_s": cycle,
                }
            )
        print(f"[dynamic] seed={seed}", flush=True)
    return frame_rows, geometry_rows


def write_scale_dynamic_outputs(
    database: BellhopArrivalDatabase,
    config: dict[str, Any],
    selected: dict[str, float],
) -> None:
    scale = run_scale(database, config, selected)
    write_csv(RUN_ROOT / "data" / "fig7_scale_runs.csv", scale)
    write_csv(
        RUN_ROOT / "data" / "fig7_scale_summary.csv",
        summarize_rows(scale, ("node_count", "method"), CORE_METRICS),
    )
    write_csv(
        RUN_ROOT / "data" / "fig7_solver_gap.csv",
        run_solver_gap(database, config, selected["RDVS-MAC"]),
    )

    dynamic, geometry = run_dynamic(database, config, selected)
    write_csv(RUN_ROOT / "data" / "fig8_dynamic_frames.csv", dynamic)
    write_csv(RUN_ROOT / "data" / "fig8_moving_geometry.csv", geometry)


def write_experiment_manifest(
    config: dict[str, Any], selected: dict[str, float]
) -> None:
    manifest = {
        "model": "residual-differential broadcast transition model",
        "protocol": "RDVS-MAC",
        "calibration_transition_target": config[
            "calibration_transition_target"
        ],
        "selected_tail_parameters_alpha": selected,
        "methods": config["methods"],
        "regimes": config["regimes"],
        "calibration_seed_count": len(config["calibration_seeds"]),
        "evaluation_seed_count": len(config["evaluation_seeds"]),
        "dynamic_seed_count": len(config["dynamic_seeds"]),
        "packet_event_semantics": "continuous-cycle N(N-1) target receptions",
        "residual_history_semantics": (
            "successful reception or detectable preamble only"
        ),
        "control_timeline_semantics": (
            "cycle start separation equals frame plus control time"
        ),
        "seed_sets_are_disjoint": not (
            set(config["calibration_seeds"]) & set(config["evaluation_seeds"])
            or set(config["calibration_seeds"]) & set(config["dynamic_seeds"])
            or set(config["evaluation_seeds"]) & set(config["dynamic_seeds"])
        ),
        "legacy_collection_values_reused": False,
    }
    (RUN_ROOT / "experiment_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )


def main() -> None:
    config_path = RUN_ROOT / "configs" / "broadcast_experiment.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    database = BellhopArrivalDatabase(
        RUN_ROOT
        / "source_inputs"
        / "bellhop"
        / "woa23_april_18n150e_native_arrivals.json"
    )
    if "--resume-scale-dynamic" in sys.argv:
        selected = json.loads(
            (RUN_ROOT / "data" / "selected_tail_parameters.json").read_text(
                encoding="utf-8"
            )
        )
        write_scale_dynamic_outputs(database, config, selected)
        write_experiment_manifest(config, selected)
        return
    (
        selected,
        calibration,
        calibration_edges,
        calibration_scheduled_edges,
        calibration_summary,
    ) = run_calibration(database, config)
    config["selected_gaussian_alpha"] = selected["Gaussian-Differential"]
    config["selected_empirical_alpha"] = selected["RDVS-MAC"]
    config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    write_csv(RUN_ROOT / "data" / "fig3_calibration_runs.csv", calibration)
    write_csv(
        RUN_ROOT / "data" / "directed_edge_calibration_runs.csv",
        calibration_edges,
    )
    write_csv(
        RUN_ROOT / "data" / "scheduled_edge_calibration_runs.csv",
        calibration_scheduled_edges,
    )
    write_csv(
        RUN_ROOT / "data" / "fig3_calibration_summary.csv", calibration_summary
    )
    (RUN_ROOT / "data" / "selected_tail_parameters.json").write_text(
        json.dumps(selected, indent=2) + "\n", encoding="utf-8"
    )
    print(f"[selected] {selected}", flush=True)

    environment, environment_edges, environment_scheduled_edges = (
        run_full_comparison(database, config, selected)
    )
    environment_summary = summarize_rows(
        environment, ("regime", "method"), CORE_METRICS
    )
    write_csv(RUN_ROOT / "data" / "fig4_environment_runs.csv", environment)
    write_csv(
        RUN_ROOT / "data" / "full_comparison_directed_edge_runs.csv",
        environment_edges,
    )
    write_csv(
        RUN_ROOT / "data" / "full_comparison_scheduled_edge_runs.csv",
        environment_scheduled_edges,
    )
    write_csv(
        RUN_ROOT / "data" / "full_comparison_transition_statistics.csv",
        summarize_transition_statistics(
            environment_edges, environment_scheduled_edges, config
        ),
    )
    write_csv(
        RUN_ROOT / "data" / "fig4_environment_summary.csv", environment_summary
    )
    common_mode = run_common_mode_scan(config, selected)
    write_csv(
        RUN_ROOT / "data" / "fig5_common_mode_runs.csv", common_mode
    )
    write_csv(
        RUN_ROOT / "data" / "fig5_common_mode_summary.csv",
        summarize_rows(
            common_mode,
            ("common_mode_ratio", "method"),
            ("mean_common_receiver_margin_s",),
        ),
    )
    tail_calibration, tail_selection, tail_evaluation = run_tail_severity_scan(
        database, config
    )
    write_csv(
        RUN_ROOT / "data" / "fig5_tail_calibration_runs.csv", tail_calibration
    )
    write_csv(
        RUN_ROOT / "data" / "fig5_tail_selected_parameters.csv", tail_selection
    )
    write_csv(
        RUN_ROOT / "data" / "fig5_tail_evaluation_runs.csv", tail_evaluation
    )
    write_csv(
        RUN_ROOT / "data" / "fig5_tail_evaluation_summary.csv",
        summarize_rows(
            tail_evaluation,
            ("tail_severity", "method"),
            (
                "cycle_length_s",
                "receiver_overlap_rate",
                "packet_delivery_ratio",
                "aggregate_delivered_reception_goodput_bps",
                "broadcast_transition_violation_rate",
                "scheduled_edge_max_transition_violation_rate",
            ),
        ),
    )

    ablation, cross_orders, asymmetric_costs = run_joint_ablation(
        database, config, selected["RDVS-MAC"]
    )
    write_csv(RUN_ROOT / "data" / "fig6_joint_ablation_runs.csv", ablation)
    write_csv(
        RUN_ROOT / "data" / "fig6_joint_ablation_summary.csv",
        summarize_rows(ablation, ("regime", "variant"), CORE_METRICS),
    )
    write_csv(RUN_ROOT / "data" / "fig6_cross_order_runs.csv", cross_orders)
    write_csv(
        RUN_ROOT / "data" / "asymmetric_cost_runs.csv", asymmetric_costs
    )

    write_scale_dynamic_outputs(database, config, selected)
    write_experiment_manifest(config, selected)


if __name__ == "__main__":
    main()
