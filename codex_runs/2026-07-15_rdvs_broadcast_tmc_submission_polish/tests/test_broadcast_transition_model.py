from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from broadcast_transition_model import (  # noqa: E402
    all_directed_transition_violations,
    deterministic_transition_cost_matrix,
    marginal_transition_cost_matrix,
    transition_cost_matrix,
    transition_required_samples,
)


def _matrices(node_count: int = 4):
    nominal = np.full((node_count, node_count), np.nan)
    windows = np.full((node_count, node_count), np.nan)
    for i in range(node_count):
        for k in range(node_count):
            if i != k:
                nominal[i, k] = 0.20 + 0.015 * i + 0.008 * k
                windows[i, k] = 0.004 + 0.001 * ((2 * i + k) % 3)
    return nominal, windows


def test_receiver_interval_separation():
    nominal, windows = _matrices()
    history = np.zeros((48, 4, 4))
    history[:, np.arange(4), np.arange(4)] = np.nan
    result = transition_cost_matrix(history, nominal, windows, 0.20, 0.01, 0.05)
    assert result.costs_s[0, 1] >= 0.21
    assert np.isinf(result.costs_s[0, 0])


def test_common_mode_cancellation():
    nominal, windows = _matrices()
    rng = np.random.default_rng(7)
    history = rng.normal(0.0, 0.001, size=(64, 4, 4))
    history[:, np.arange(4), np.arange(4)] = np.nan
    receiver_common = rng.normal(0.0, 0.05, size=(64, 4))
    shifted = history + receiver_common[:, None, :]
    shifted[:, np.arange(4), np.arange(4)] = np.nan
    base, _ = transition_required_samples(history, nominal, windows, 0.20, 0.01)
    common, _ = transition_required_samples(shifted, nominal, windows, 0.20, 0.01)
    # Common receiver error cancels in all common-receiver differences. The
    # half-duplex term is deliberately receiver-specific and may still move.
    assert np.allclose(base[:, 0, 1], common[:, 0, 1], atol=0.15)


def test_directional_transition_cost():
    nominal, windows = _matrices()
    history = np.zeros((64, 4, 4))
    history[:, np.arange(4), np.arange(4)] = np.nan
    history[-8:, 0, 2] = 0.08
    forward = transition_cost_matrix(history, nominal, windows, 0.20, 0.01, 0.05)
    assert forward.costs_s[0, 1] != forward.costs_s[1, 0]


def test_half_duplex_transition():
    nominal, windows = _matrices(3)
    nominal[0, 1] = 0.55
    costs = deterministic_transition_cost_matrix(nominal, windows, 0.20, 0.03)
    expected = 0.20 + windows[0, 1] + nominal[0, 1] + 0.03
    assert costs[0, 1] >= expected - 1e-12


def test_fallback_is_counted():
    nominal, windows = _matrices(3)
    history = np.zeros((4, 3, 3))
    history[:, np.arange(3), np.arange(3)] = np.nan
    result = transition_cost_matrix(
        history, nominal, windows, 0.20, 0.01, 0.05, min_samples=24
    )
    assert result.fallback_count == 6
    deterministic = deterministic_transition_cost_matrix(
        nominal, windows, 0.20, 0.01
    )
    assert np.all(
        result.costs_s[np.isfinite(result.costs_s)]
        >= deterministic[np.isfinite(deterministic)]
    )


def test_missing_required_link_does_not_become_base_only_sample():
    nominal, windows = _matrices(3)
    history = np.zeros((48, 3, 3))
    history[:, np.arange(3), np.arange(3)] = np.nan
    history[:, 0, 2] = np.nan
    result = transition_cost_matrix(
        history, nominal, windows, 0.20, 0.01, 0.05, min_samples=24
    )
    assert result.sample_counts[0, 1] == 0
    assert result.fallback_count > 0


def test_marginal_guard_does_not_cancel_receiver_common_tail():
    nominal, windows = _matrices(4)
    nominal[np.isfinite(nominal)] = 0.05
    windows[np.isfinite(windows)] = 0.005
    rng = np.random.default_rng(19)
    history = rng.normal(0.0, 0.001, size=(96, 4, 4))
    history[:, np.arange(4), np.arange(4)] = np.nan
    history += rng.normal(0.0, 0.04, size=(96, 1, 4))
    history[:, np.arange(4), np.arange(4)] = np.nan
    empirical = transition_cost_matrix(
        history, nominal, windows, 0.20, 0.01, 0.05
    )
    marginal = marginal_transition_cost_matrix(
        history, nominal, windows, 0.20, 0.01, 0.05
    )
    assert marginal.costs_s[0, 1] > empirical.costs_s[0, 1]


def test_all_directed_violation_audits_unselected_edges():
    node_count = 3
    nominal = np.zeros((node_count, node_count))
    windows = np.zeros((node_count, node_count))
    residuals = np.zeros((2, node_count, node_count))
    residuals[:, np.arange(node_count), np.arange(node_count)] = np.nan
    costs = np.full((node_count, node_count), np.inf)
    costs[~np.eye(node_count, dtype=bool)] = 0.25
    costs[0, 2] = 0.05
    violations = all_directed_transition_violations(
        costs,
        residuals,
        np.zeros((node_count, node_count)),
        nominal,
        windows,
        packet_duration_s=0.20,
        switch_time_s=0.01,
    )
    assert violations.shape == (2, node_count, node_count)
    assert np.all(violations[:, 0, 2])
    assert not np.any(violations[:, 0, 1])
