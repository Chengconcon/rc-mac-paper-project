from __future__ import annotations

import numpy as np

from collection_frame_model import (
    build_collection_schedule,
    empirical_guard,
    exact_rdvs_schedule,
)


def fixture(node_count: int = 6):
    rng = np.random.default_rng(17)
    common = rng.normal(0.0, 0.01, size=(96, 1))
    local = rng.normal(0.0, 0.0015, size=(96, node_count))
    history = common + local
    tau = np.linspace(0.35, 1.25, node_count)
    window = np.linspace(0.002, 0.010, node_count)
    return history, tau, window


def test_common_mode_cancels_from_differential_guard():
    history, _, window = fixture()
    with_common = empirical_guard(history, 0, 1, 0.02, window)
    centered = history - np.mean(history, axis=1, keepdims=True)
    without_common = empirical_guard(centered, 0, 1, 0.02, window)
    assert abs(with_common - without_common) < 1e-10


def test_rdvs_uses_unique_nonconcurrent_starts():
    history, tau, window = fixture()
    schedule = build_collection_schedule(
        method="RDVS-MAC",
        history=history,
        tau_s=tau,
        packet_duration_s=0.12,
        epsilon=0.02,
        window_extension_s=window,
        fixed_guard_s=0.01,
        seed=3,
    )
    assert len(set(np.round(schedule.starts_s, 10))) == len(tau)
    assert sorted(schedule.order) == list(range(len(tau)))


def test_exact_completion_is_not_worse_than_heuristic():
    history, tau, window = fixture(6)
    heuristic = build_collection_schedule(
        method="RDVS-MAC",
        history=history,
        tau_s=tau,
        packet_duration_s=0.12,
        epsilon=0.02,
        window_extension_s=window,
        fixed_guard_s=0.01,
        seed=5,
    )
    exact = exact_rdvs_schedule(
        history=history,
        tau_s=tau,
        packet_duration_s=0.12,
        epsilon=0.02,
        window_extension_s=window,
    )
    assert exact.predicted_completion_s <= heuristic.predicted_completion_s + 1e-10


def test_det_vs_schedule_does_not_depend_on_residual_history():
    history, tau, window = fixture()
    shifted = history.copy()
    shifted[:, ::2] += 0.5
    shifted[:, 1::2] -= 0.4
    common = {
        "method": "Det-VS",
        "tau_s": tau,
        "packet_duration_s": 0.12,
        "epsilon": 0.02,
        "window_extension_s": window,
        "fixed_guard_s": 0.01,
        "seed": 7,
    }
    first = build_collection_schedule(history=history, **common)
    second = build_collection_schedule(history=shifted, **common)
    assert first.order == second.order
    np.testing.assert_allclose(first.starts_s, second.starts_s)
