#!/usr/bin/env python3
"""Schedule construction used by the AB-MAC-style RDVS-MAC experiments."""

from __future__ import annotations

import time
from dataclasses import dataclass
from statistics import NormalDist
from typing import Any

import numpy as np

from broadcast_scheduler import (
    CycleSolution,
    solve_exact_held_karp,
    solve_heuristic,
    starts_for_cycle,
)
from broadcast_transition_model import (
    TransitionCostResult,
    deterministic_transition_cost_matrix,
    marginal_transition_cost_matrix,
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
    control_overhead_s: float,
) -> CycleSolution:
    if costs.shape[0] <= int(config["exact_solver_max_nodes"]):
        return solve_exact_held_karp(costs, control_overhead_s)
    return solve_heuristic(
        costs,
        nominal,
        candidate_limit=int(config["heuristic_candidate_limit"]),
        max_local_rounds=int(config["heuristic_local_rounds"]),
        control_overhead_s=control_overhead_s,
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
    control_overhead_s: float = 0.0,
) -> ScheduleState:
    started = time.perf_counter()
    node_count = nominal.shape[0]
    fixed = tuple(range(node_count))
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

    if method in {
        "AST-TDMA scheduling core",
        "AB-MAC scheduling core",
        "AB-MAC (adapted)",
    }:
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
    elif method in {"Gaussian-Differential", "NSPP-style Gaussian scheduler"}:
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
            optimize_order = method != "AST-TDMA scheduling core"
        order = (
            _optimize_cycle(costs, nominal, config, control_overhead_s).order
            if optimize_order
            else fixed
        )
    starts, allocations, frame = starts_for_cycle(
        order, costs, control_overhead_s
    )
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


def masked_observation(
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
