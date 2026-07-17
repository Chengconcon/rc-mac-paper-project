from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from broadcast_scheduler import (  # noqa: E402
    cycle_length,
    solve_exact_enumeration,
    solve_exact_held_karp,
    solve_heuristic,
    starts_for_cycle,
)


def _costs(node_count: int, seed: int = 3) -> np.ndarray:
    rng = np.random.default_rng(seed)
    costs = rng.uniform(0.2, 1.2, size=(node_count, node_count))
    np.fill_diagonal(costs, np.inf)
    return costs


def test_cyclic_boundary_constraint():
    costs = _costs(5)
    order = (0, 2, 4, 1, 3)
    starts, edges, frame = starts_for_cycle(order, costs)
    assert np.isclose(frame + starts[order[0]] - starts[order[-1]], edges[-1])


def test_fixed_order_recursion_matches_lp():
    costs = _costs(5)
    order = (0, 1, 2, 3, 4)
    starts, edges, frame = starts_for_cycle(order, costs)
    for index, left in enumerate(order[:-1]):
        right = order[index + 1]
        assert np.isclose(starts[right] - starts[left], costs[left, right])
    assert np.isclose(frame, sum(edges))


def test_held_karp_matches_enumeration():
    costs = _costs(7, seed=11)
    exact = solve_exact_held_karp(costs)
    enumerated = solve_exact_enumeration(costs)
    assert np.isclose(exact.cycle_length_s, enumerated.cycle_length_s)


def test_heuristic_never_beats_exact_numerically():
    costs = _costs(8, seed=17)
    nominal = _costs(8, seed=19)
    exact = solve_exact_held_karp(costs)
    heuristic = solve_heuristic(costs, nominal)
    assert heuristic.cycle_length_s >= exact.cycle_length_s - 1e-10


def test_cycle_length_rejects_duplicate_order():
    costs = _costs(4)
    try:
        cycle_length((0, 1, 1, 3), costs)
    except ValueError:
        return
    raise AssertionError("Duplicate order should be rejected")


def test_control_stage_protects_only_the_wrap_transition():
    costs = _costs(4, seed=31)
    order = (0, 1, 2, 3)
    control = 0.4
    starts, edges, frame = starts_for_cycle(order, costs, control)
    assert np.isclose(
        frame + control + starts[order[0]] - starts[order[-1]],
        max(control, edges[-1]),
    )
    assert frame + control >= starts[order[-1]] + edges[-1]


def test_control_aware_held_karp_matches_enumeration():
    costs = _costs(7, seed=41)
    exact = solve_exact_held_karp(costs, control_overhead_s=0.5)
    enumerated = solve_exact_enumeration(costs, control_overhead_s=0.5)
    assert np.isclose(exact.cycle_length_s, enumerated.cycle_length_s)
