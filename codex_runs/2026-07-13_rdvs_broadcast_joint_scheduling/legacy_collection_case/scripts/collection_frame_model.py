#!/usr/bin/env python3
"""Residual-calibrated one-hop UUV formation collection frames."""

from __future__ import annotations

import itertools
import math
import time
from dataclasses import dataclass
from statistics import NormalDist
from typing import Iterable

import numpy as np


METHODS = ("ALOHA", "Fixed-TDMA", "Det-VS", "NSPP-MAC", "RDVS-MAC")
SCHEDULED_METHODS = METHODS[1:]


@dataclass(frozen=True)
class CollectionSchedule:
    method: str
    order: tuple[int, ...]
    starts_s: np.ndarray
    predicted_completion_s: float
    empirical_overlap: float
    guard_sum_s: float
    candidate_count: int
    runtime_ms: float
    variant: str = "full"


def ordered_differential_samples(
    history: np.ndarray,
    left: int,
    right: int,
    window_extension_s: np.ndarray,
) -> np.ndarray:
    """End-of-window residual for left minus start residual for right."""

    return history[:, left] + window_extension_s[left] - history[:, right]


def empirical_guard(
    history: np.ndarray,
    left: int,
    right: int,
    epsilon: float,
    window_extension_s: np.ndarray,
) -> float:
    samples = ordered_differential_samples(
        history, left, right, window_extension_s
    )
    return max(0.0, float(np.quantile(samples, 1.0 - epsilon)))


def gaussian_guard(
    history: np.ndarray,
    left: int,
    right: int,
    epsilon: float,
    common_window_s: float,
) -> float:
    samples = history[:, left] - history[:, right]
    quantile = float(np.mean(samples)) + NormalDist().inv_cdf(
        1.0 - epsilon
    ) * float(np.std(samples, ddof=1))
    return max(0.0, common_window_s + quantile)


def marginal_guard(
    history: np.ndarray,
    left: int,
    right: int,
    epsilon: float,
    window_extension_s: np.ndarray,
) -> float:
    left_high = float(
        np.quantile(
            history[:, left] + window_extension_s[left],
            1.0 - epsilon / 2.0,
        )
    )
    right_low = float(np.quantile(history[:, right], epsilon / 2.0))
    return max(0.0, left_high - right_low)


def starts_for_order(
    order: Iterable[int],
    tau_s: np.ndarray,
    packet_duration_s: float,
    guard_for_pair,
) -> tuple[np.ndarray, float]:
    selected = tuple(int(value) for value in order)
    starts = np.zeros(len(selected), dtype=float)
    by_node = {selected[0]: 0.0}
    guard_sum = 0.0
    for left, right in zip(selected[:-1], selected[1:]):
        guard = float(guard_for_pair(left, right))
        guard_sum += guard
        by_node[right] = by_node[left] + max(
            0.012,
            packet_duration_s + tau_s[left] - tau_s[right] + guard,
        )
    for node, value in by_node.items():
        starts[node] = value
    return starts, guard_sum


def receiver_overlap_probability(
    starts_s: np.ndarray,
    history: np.ndarray,
    tau_s: np.ndarray,
    packet_duration_s: float,
    window_extension_s: np.ndarray,
) -> float:
    arrivals = starts_s.reshape(1, -1) + tau_s.reshape(1, -1) + history
    ends = arrivals + packet_duration_s + window_extension_s.reshape(1, -1)
    hits = 0
    pairs = 0
    for left in range(history.shape[1]):
        for right in range(left + 1, history.shape[1]):
            pairs += history.shape[0]
            hits += int(
                np.sum(
                    (arrivals[:, left] < ends[:, right])
                    & (arrivals[:, right] < ends[:, left])
                )
            )
    return hits / max(pairs, 1)


def predicted_completion(
    starts_s: np.ndarray,
    history: np.ndarray,
    tau_s: np.ndarray,
    packet_duration_s: float,
    window_extension_s: np.ndarray,
) -> float:
    completion = np.max(
        starts_s.reshape(1, -1)
        + tau_s.reshape(1, -1)
        + history
        + packet_duration_s
        + window_extension_s.reshape(1, -1),
        axis=1,
    )
    return float(np.mean(completion))


def _greedy_order(
    node_count: int,
    edge_cost,
    start: int,
) -> list[int]:
    remaining = set(range(node_count))
    order = [start]
    remaining.remove(start)
    while remaining:
        next_node = min(remaining, key=lambda node: edge_cost(order[-1], node))
        order.append(next_node)
        remaining.remove(next_node)
    return order


def candidate_orders(
    history: np.ndarray,
    tau_s: np.ndarray,
    epsilon: float,
    window_extension_s: np.ndarray,
    mode: str,
    limit: int = 24,
) -> list[list[int]]:
    node_count = history.shape[1]
    common_window = float(np.quantile(window_extension_s, 0.75))
    if mode == "empirical":
        raw_edge = lambda left, right: empirical_guard(
            history, left, right, epsilon, window_extension_s
        )
    elif mode == "gaussian":
        raw_edge = lambda left, right: gaussian_guard(
            history, left, right, epsilon, common_window
        )
    elif mode == "nominal":
        raw_edge = lambda left, right: max(0.0, tau_s[left] - tau_s[right])
    else:
        raise ValueError(mode)

    edge_matrix = np.zeros((node_count, node_count), dtype=float)
    for left in range(node_count):
        for right in range(node_count):
            if left != right:
                edge_matrix[left, right] = raw_edge(left, right)
    edge = lambda left, right: float(edge_matrix[left, right])

    starts = list(range(node_count)) if node_count <= 12 else list(
        np.linspace(0, node_count - 1, 6, dtype=int)
    )
    orders = [_greedy_order(node_count, edge, start) for start in starts]
    orders.extend([list(np.argsort(tau_s)), list(np.argsort(-tau_s))])
    if mode != "nominal":
        orders.extend(
            [
                list(np.argsort(np.mean(history, axis=0))),
                list(np.argsort(np.quantile(history, 1.0 - epsilon, axis=0))),
            ]
        )
    seed_order = orders[0]
    for index in range(min(node_count - 1, 8)):
        trial = seed_order.copy()
        trial[index], trial[index + 1] = trial[index + 1], trial[index]
        orders.append(trial)

    unique: list[list[int]] = []
    seen: set[tuple[int, ...]] = set()
    for order in orders:
        key = tuple(int(value) for value in order)
        if key not in seen:
            unique.append(list(key))
            seen.add(key)
        if len(unique) >= limit:
            break
    return unique


def _select_best_order(
    orders: Iterable[Iterable[int]],
    history: np.ndarray,
    tau_s: np.ndarray,
    packet_duration_s: float,
    epsilon: float,
    window_extension_s: np.ndarray,
    guard_mode: str,
) -> tuple[tuple[int, ...], np.ndarray, float, float, int]:
    common_window = float(np.quantile(window_extension_s, 0.75))
    if guard_mode == "empirical":
        guard = lambda left, right: empirical_guard(
            history, left, right, epsilon, window_extension_s
        )
    elif guard_mode == "gaussian":
        guard = lambda left, right: gaussian_guard(
            history, left, right, epsilon, common_window
        )
    elif guard_mode == "marginal":
        guard = lambda left, right: marginal_guard(
            history, left, right, epsilon, window_extension_s
        )
    elif guard_mode == "nominal":
        guard = lambda _left, _right: common_window
    else:
        raise ValueError(guard_mode)
    guard_cache: dict[tuple[int, int], float] = {}
    raw_guard = guard

    def cached_guard(left: int, right: int) -> float:
        key = (left, right)
        if key not in guard_cache:
            guard_cache[key] = float(raw_guard(left, right))
        return guard_cache[key]

    best = None
    count = 0
    for order in orders:
        count += 1
        starts, guard_sum = starts_for_order(
            order, tau_s, packet_duration_s, cached_guard
        )
        completion = predicted_completion(
            starts,
            history,
            tau_s,
            packet_duration_s,
            window_extension_s,
        )
        # Pairwise risk is enforced by the ordered guard constraints. Candidate
        # ranking therefore minimizes collection completion; empirical overlap
        # is evaluated once for the selected order instead of for every order.
        key = (completion, guard_sum)
        if best is None or key < best[0]:
            best = (key, tuple(order), starts, completion, guard_sum)
    if best is None:
        raise RuntimeError("No collection-frame order was evaluated")
    selected_overlap = receiver_overlap_probability(
        best[2],
        history,
        tau_s,
        packet_duration_s,
        window_extension_s,
    )
    return best[1], best[2], selected_overlap, best[3], count


def build_collection_schedule(
    *,
    method: str,
    history: np.ndarray,
    tau_s: np.ndarray,
    packet_duration_s: float,
    epsilon: float,
    window_extension_s: np.ndarray,
    fixed_guard_s: float,
    seed: int,
    variant: str = "full",
) -> CollectionSchedule:
    started = time.perf_counter()
    node_count = history.shape[1]
    if method == "ALOHA":
        rng = np.random.default_rng(seed)
        contention_window = packet_duration_s * (
            3.0 + 0.42 * node_count + 0.065 * node_count**2
        )
        starts = rng.uniform(0.0, contention_window, size=node_count)
        order = tuple(int(value) for value in np.argsort(starts))
        guard_sum = 0.0
        candidate_count = 1
    elif method == "Fixed-TDMA":
        order = tuple(range(node_count))
        slot = (
            packet_duration_s
            + float(np.ptp(tau_s))
            + float(np.max(window_extension_s))
            + fixed_guard_s
        )
        starts = np.arange(node_count, dtype=float) * slot
        guard_sum = (node_count - 1) * (
            float(np.max(window_extension_s)) + fixed_guard_s
        )
        candidate_count = 1
    else:
        if method == "Det-VS":
            mode = "nominal"
            guard_mode = "nominal"
            extensions = np.full_like(
                window_extension_s,
                float(np.quantile(window_extension_s, 0.75)),
            )
        elif method == "NSPP-MAC":
            mode = "gaussian"
            guard_mode = "gaussian"
            extensions = np.full_like(
                window_extension_s,
                float(np.quantile(window_extension_s, 0.75)),
            )
        elif method == "RDVS-MAC":
            mode = "empirical"
            guard_mode = "empirical"
            extensions = window_extension_s.copy()
            if variant == "no differential residual":
                guard_mode = "marginal"
            elif variant == "no residual-aware order":
                mode = "nominal"
            elif variant == "no receive-window extension":
                extensions[:] = 0.0
            elif variant == "no variable slot":
                global_guard = max(
                    empirical_guard(
                        history, left, right, epsilon, extensions
                    )
                    for left in range(node_count)
                    for right in range(node_count)
                    if left != right
                )
                order = tuple(range(node_count))
                slot = packet_duration_s + float(np.ptp(tau_s)) + global_guard
                starts = np.arange(node_count, dtype=float) * slot
                guard_sum = (node_count - 1) * global_guard
                candidate_count = 1
                completion = predicted_completion(
                    starts,
                    history,
                    tau_s,
                    packet_duration_s,
                    window_extension_s,
                )
                overlap = receiver_overlap_probability(
                    starts,
                    history,
                    tau_s,
                    packet_duration_s,
                    window_extension_s,
                )
                return CollectionSchedule(
                    method,
                    order,
                    starts,
                    completion,
                    overlap,
                    guard_sum,
                    candidate_count,
                    1000.0 * (time.perf_counter() - started),
                    variant,
                )
        else:
            raise ValueError(method)
        if method == "RDVS-MAC" and variant == "no residual-aware order":
            orders = [list(np.argsort(tau_s))]
        else:
            orders = candidate_orders(
                history, tau_s, epsilon, extensions, mode=mode
            )
        selection_history = (
            np.zeros_like(history) if method == "Det-VS" else history
        )
        order, starts, overlap, completion, candidate_count = _select_best_order(
            orders,
            selection_history,
            tau_s,
            packet_duration_s,
            epsilon,
            extensions,
            guard_mode,
        )
        guard_sum = 0.0
        for left, right in zip(order[:-1], order[1:]):
            required = starts[right] - starts[left] - packet_duration_s
            required -= tau_s[left] - tau_s[right]
            guard_sum += max(0.0, float(required))

    overlap = receiver_overlap_probability(
        starts,
        history,
        tau_s,
        packet_duration_s,
        window_extension_s,
    )
    completion = predicted_completion(
        starts,
        history,
        tau_s,
        packet_duration_s,
        window_extension_s,
    )
    return CollectionSchedule(
        method=method,
        order=order,
        starts_s=starts,
        predicted_completion_s=completion,
        empirical_overlap=overlap,
        guard_sum_s=guard_sum,
        candidate_count=candidate_count,
        runtime_ms=1000.0 * (time.perf_counter() - started),
        variant=variant,
    )


def exact_rdvs_schedule(
    *,
    history: np.ndarray,
    tau_s: np.ndarray,
    packet_duration_s: float,
    epsilon: float,
    window_extension_s: np.ndarray,
) -> CollectionSchedule:
    if history.shape[1] > 9:
        raise ValueError("Exact enumeration is restricted to at most nine nodes")
    started = time.perf_counter()
    order, starts, overlap, completion, count = _select_best_order(
        itertools.permutations(range(history.shape[1])),
        history,
        tau_s,
        packet_duration_s,
        epsilon,
        window_extension_s,
        "empirical",
    )
    guard_sum = sum(
        empirical_guard(history, left, right, epsilon, window_extension_s)
        for left, right in zip(order[:-1], order[1:])
    )
    return CollectionSchedule(
        "Exact RDVS",
        order,
        starts,
        completion,
        overlap,
        guard_sum,
        count,
        1000.0 * (time.perf_counter() - started),
    )


def control_overhead_s(method: str, node_count: int) -> float:
    """Common frame-control exchange; ALOHA only keeps a synchronization beacon."""

    control_rate_bps = 6000.0
    if method == "ALOHA":
        return 8.0 * 24.0 / control_rate_bps
    schedule_bytes = 32 + 8 * node_count
    return 8.0 * schedule_bytes / control_rate_bps
