#!/usr/bin/env python3
"""Exact and bounded heuristic solvers for directed cyclic broadcast order."""

from __future__ import annotations

import itertools
import time
from dataclasses import dataclass
from typing import Iterable

import numpy as np


@dataclass(frozen=True)
class CycleSolution:
    order: tuple[int, ...]
    cycle_length_s: float
    starts_s: np.ndarray
    edge_allocations_s: tuple[float, ...]
    runtime_ms: float
    candidate_count: int
    solver: str


def cycle_length(
    order: Iterable[int],
    costs_s: np.ndarray,
    control_overhead_s: float = 0.0,
) -> float:
    """Return the data-frame length with control protecting the wrap edge.

    If the last-to-first transition requires ``c_wrap``, the data frame only
    needs to reserve ``max(0, c_wrap - T_ctrl)`` after the final start.  The
    complete broadcast cycle remains data-frame length plus ``T_ctrl``.
    """
    sequence = tuple(int(node) for node in order)
    if not sequence:
        raise ValueError("A cycle requires at least one node")
    if len(set(sequence)) != len(sequence):
        raise ValueError("Cycle order contains duplicate nodes")
    non_wrap = sum(
        costs_s[left, sequence[index + 1]]
        for index, left in enumerate(sequence[:-1])
    )
    wrap = float(costs_s[sequence[-1], sequence[0]])
    return float(non_wrap + max(0.0, wrap - float(control_overhead_s)))


def starts_for_cycle(
    order: Iterable[int],
    costs_s: np.ndarray,
    control_overhead_s: float = 0.0,
) -> tuple[np.ndarray, tuple[float, ...], float]:
    sequence = tuple(int(node) for node in order)
    node_count = len(sequence)
    starts = np.zeros(node_count, dtype=float)
    edge_allocations: list[float] = []
    elapsed = 0.0
    for index, left in enumerate(sequence):
        right = sequence[(index + 1) % node_count]
        allocation = float(costs_s[left, right])
        edge_allocations.append(allocation)
        if index < node_count - 1:
            elapsed += allocation
            starts[right] = elapsed
    frame_length = elapsed + max(
        0.0, edge_allocations[-1] - float(control_overhead_s)
    )
    return starts, tuple(edge_allocations), float(frame_length)


def fixed_nominal_order(nominal_delay_s: np.ndarray) -> tuple[int, ...]:
    """Canonical non-residual order from each member's mean outgoing delay."""

    means = np.nanmean(nominal_delay_s, axis=1)
    return tuple(int(node) for node in np.argsort(means))


def solve_exact_held_karp(
    costs_s: np.ndarray,
    control_overhead_s: float = 0.0,
) -> CycleSolution:
    start_time = time.perf_counter()
    costs = np.asarray(costs_s, dtype=float)
    node_count = costs.shape[0]
    if costs.shape != (node_count, node_count):
        raise ValueError("Cost matrix must be square")
    if node_count > 10:
        raise ValueError("Exact Held-Karp solver is limited to N <= 10")
    start = 0
    dp: dict[tuple[int, int], tuple[float, int | None]] = {
        (1 << start, start): (0.0, None)
    }
    for subset_size in range(2, node_count + 1):
        for subset in itertools.combinations(range(1, node_count), subset_size - 1):
            mask = 1 << start
            for node in subset:
                mask |= 1 << node
            for last in subset:
                previous_mask = mask ^ (1 << last)
                candidates = []
                for previous in range(node_count):
                    state = dp.get((previous_mask, previous))
                    if state is None:
                        continue
                    candidates.append((state[0] + costs[previous, last], previous))
                if candidates:
                    dp[(mask, last)] = min(candidates, key=lambda item: item[0])
    full_mask = (1 << node_count) - 1
    closing = [
        (
            dp[(full_mask, last)][0]
            + max(0.0, costs[last, start] - float(control_overhead_s)),
            last,
        )
        for last in range(1, node_count)
        if (full_mask, last) in dp
    ]
    if not closing:
        raise RuntimeError("No finite Hamiltonian cycle exists")
    optimum, last = min(closing, key=lambda item: item[0])
    reverse_path = [last]
    mask = full_mask
    while last != start:
        _, previous = dp[(mask, last)]
        if previous is None:
            break
        mask ^= 1 << last
        last = previous
        reverse_path.append(last)
    order = tuple(reversed(reverse_path))
    starts, allocations, verified = starts_for_cycle(
        order, costs, control_overhead_s
    )
    if not np.isclose(verified, optimum, rtol=1e-11, atol=1e-11):
        raise AssertionError("Held-Karp reconstruction does not match optimum")
    return CycleSolution(
        order=order,
        cycle_length_s=verified,
        starts_s=starts,
        edge_allocations_s=allocations,
        runtime_ms=1000.0 * (time.perf_counter() - start_time),
        candidate_count=len(dp),
        solver="held-karp",
    )


def solve_exact_enumeration(
    costs_s: np.ndarray,
    control_overhead_s: float = 0.0,
) -> CycleSolution:
    start_time = time.perf_counter()
    node_count = costs_s.shape[0]
    best_order: tuple[int, ...] | None = None
    best_cost = float("inf")
    count = 0
    for suffix in itertools.permutations(range(1, node_count)):
        order = (0, *suffix)
        value = cycle_length(order, costs_s, control_overhead_s)
        count += 1
        if value < best_cost:
            best_cost = value
            best_order = order
    if best_order is None:
        raise RuntimeError("Enumeration produced no cycle")
    starts, allocations, value = starts_for_cycle(
        best_order, costs_s, control_overhead_s
    )
    return CycleSolution(
        best_order,
        value,
        starts,
        allocations,
        1000.0 * (time.perf_counter() - start_time),
        count,
        "enumeration",
    )


def _nearest_neighbor(costs_s: np.ndarray, start: int) -> tuple[int, ...]:
    remaining = set(range(costs_s.shape[0])) - {start}
    order = [start]
    while remaining:
        next_node = min(
            remaining,
            key=lambda node: (float(costs_s[order[-1], node]), node),
        )
        order.append(next_node)
        remaining.remove(next_node)
    return tuple(order)


def _rotate_to_zero(order: Iterable[int]) -> tuple[int, ...]:
    sequence = tuple(order)
    index = sequence.index(0)
    return sequence[index:] + sequence[:index]


def _local_improve(
    seed: tuple[int, ...],
    costs_s: np.ndarray,
    max_rounds: int,
    control_overhead_s: float,
) -> tuple[int, ...]:
    current = _rotate_to_zero(seed)
    current_cost = cycle_length(current, costs_s, control_overhead_s)
    node_count = len(current)
    for _ in range(max_rounds):
        best = current
        best_cost = current_cost
        # Directed segment reversal (2-opt candidate).
        for left in range(1, node_count - 1):
            for right in range(left + 1, node_count):
                trial = current[:left] + tuple(reversed(current[left:right + 1])) + current[right + 1:]
                value = cycle_length(trial, costs_s, control_overhead_s)
                if value < best_cost - 1e-12:
                    best, best_cost = trial, value
        # Directed single-node relocate.
        for source in range(1, node_count):
            node = current[source]
            reduced = current[:source] + current[source + 1:]
            for target in range(1, node_count):
                trial = reduced[:target] + (node,) + reduced[target:]
                value = cycle_length(trial, costs_s, control_overhead_s)
                if value < best_cost - 1e-12:
                    best, best_cost = trial, value
        # Directed Or-opt blocks of length two and three.
        for block_size in (2, 3):
            for source in range(1, node_count - block_size + 1):
                block = current[source:source + block_size]
                reduced = current[:source] + current[source + block_size:]
                for target in range(1, len(reduced) + 1):
                    trial = reduced[:target] + block + reduced[target:]
                    value = cycle_length(trial, costs_s, control_overhead_s)
                    if value < best_cost - 1e-12:
                        best, best_cost = trial, value
        if best_cost >= current_cost - 1e-12:
            break
        current, current_cost = best, best_cost
    return current


def solve_heuristic(
    costs_s: np.ndarray,
    nominal_delay_s: np.ndarray,
    candidate_limit: int = 64,
    max_local_rounds: int = 8,
    control_overhead_s: float = 0.0,
) -> CycleSolution:
    start_time = time.perf_counter()
    node_count = costs_s.shape[0]
    seeds: list[tuple[int, ...]] = [
        _nearest_neighbor(costs_s, start) for start in range(node_count)
    ]
    fixed = fixed_nominal_order(nominal_delay_s)
    seeds.extend(
        [
            fixed,
            tuple(reversed(fixed)),
            tuple(int(node) for node in np.argsort(np.min(costs_s, axis=1))),
            tuple(int(node) for node in np.argsort(np.mean(costs_s, axis=1))),
        ]
    )
    unique: list[tuple[int, ...]] = []
    seen: set[tuple[int, ...]] = set()
    for seed in seeds:
        key = _rotate_to_zero(seed)
        if key not in seen:
            unique.append(key)
            seen.add(key)
        if len(unique) >= candidate_limit:
            break
    improved = [
        _local_improve(
            seed, costs_s, max_local_rounds, float(control_overhead_s)
        )
        for seed in unique
    ]
    best = min(
        improved,
        key=lambda order: cycle_length(order, costs_s, control_overhead_s),
    )
    starts, allocations, value = starts_for_cycle(
        best, costs_s, control_overhead_s
    )
    return CycleSolution(
        order=best,
        cycle_length_s=value,
        starts_s=starts,
        edge_allocations_s=allocations,
        runtime_ms=1000.0 * (time.perf_counter() - start_time),
        candidate_count=len(unique),
        solver="bounded-directed-local-search",
    )
