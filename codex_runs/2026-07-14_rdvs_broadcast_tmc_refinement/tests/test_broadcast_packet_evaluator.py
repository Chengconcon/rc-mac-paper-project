from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from broadcast_packet_evaluator import evaluate_broadcast_frames  # noqa: E402


def _case(node_count: int = 4, frames: int = 2):
    nominal = np.full((node_count, node_count), np.nan)
    windows = np.full((node_count, node_count), np.nan)
    powers = np.full((node_count, node_count), np.nan)
    for tx in range(node_count):
        for rx in range(node_count):
            if tx != rx:
                nominal[tx, rx] = 0.12 + 0.005 * abs(tx - rx)
                windows[tx, rx] = 0.002
                powers[tx, rx] = -65.0 - abs(tx - rx)
    residuals = np.zeros((frames, node_count, node_count))
    residuals[:, np.arange(node_count), np.arange(node_count)] = np.nan
    starts = [np.arange(node_count) * 0.35 for _ in range(frames)]
    cycles = [node_count * 0.35 for _ in range(frames)]
    return nominal, windows, powers, residuals, starts, cycles


def test_packet_event_count_equals_n_times_n_minus_1():
    nominal, windows, powers, residuals, starts, cycles = _case()
    _, events = evaluate_broadcast_frames(
        method="test",
        starts_by_frame=starts,
        cycle_lengths_s=cycles,
        true_residuals_s=residuals,
        nominal_delays_s=nominal,
        window_extensions_s=windows,
        receive_powers_db=powers,
        regime="E1",
        packet_duration_s=0.20,
        packet_size_bytes=64,
        control_overhead_s=0.01,
        seed=9,
        collect_events=True,
    )
    assert len(events) == 2 * 4 * 3


def test_same_seed_baseline_fairness():
    nominal, windows, powers, residuals, starts, cycles = _case()
    kwargs = dict(
        starts_by_frame=starts,
        cycle_lengths_s=cycles,
        true_residuals_s=residuals,
        nominal_delays_s=nominal,
        window_extensions_s=windows,
        receive_powers_db=powers,
        regime="E1",
        packet_duration_s=0.20,
        packet_size_bytes=64,
        control_overhead_s=0.01,
        seed=99,
        collect_events=False,
    )
    first, _ = evaluate_broadcast_frames(method="A", **kwargs)
    second, _ = evaluate_broadcast_frames(method="B", **kwargs)
    assert first == second

