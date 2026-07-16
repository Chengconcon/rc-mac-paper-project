from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from broadcast_packet_evaluator import evaluate_broadcast_frames  # noqa: E402
from receiver_window_adapter import (  # noqa: E402
    ChannelObservation,
    ReceiverModelConfig,
    Transmission,
    settle_receptions,
)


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


def test_wrap_around_packets_enter_overlap_settlement():
    nominal, windows, powers, residuals, _, _ = _case(node_count=3, frames=1)
    nominal[np.isfinite(nominal)] = 0.0
    windows[np.isfinite(windows)] = 0.0
    starts = [np.asarray([0.0, 0.30, 0.60])]
    metrics, _ = evaluate_broadcast_frames(
        method="test",
        starts_by_frame=starts,
        cycle_lengths_s=[0.70],
        true_residuals_s=residuals,
        nominal_delays_s=nominal,
        window_extensions_s=windows,
        receive_powers_db=powers,
        regime="E1",
        packet_duration_s=0.20,
        packet_size_bytes=64,
        control_overhead_s=0.0,
        seed=8,
    )
    assert metrics.receiver_overlap_rate > 0.0


def test_control_stage_separates_adjacent_cycle_packet_events():
    nominal, windows, powers, residuals, _, _ = _case(node_count=3, frames=1)
    nominal[np.isfinite(nominal)] = 0.0
    windows[np.isfinite(windows)] = 0.0
    metrics, _ = evaluate_broadcast_frames(
        method="test",
        starts_by_frame=[np.asarray([0.0, 0.30, 0.60])],
        cycle_lengths_s=[0.70],
        true_residuals_s=residuals,
        nominal_delays_s=nominal,
        window_extensions_s=windows,
        receive_powers_db=powers,
        regime="E1",
        packet_duration_s=0.20,
        packet_size_bytes=64,
        control_overhead_s=0.15,
        seed=8,
    )
    assert metrics.cycle_length_s == 0.85
    assert metrics.receiver_overlap_rate == 0.0


def test_pre_transmission_switch_interval_is_half_duplex():
    packets = [
        Transmission(
            packet_id="incoming",
            tx_id=0,
            physical_tx_id=0,
            rx_id=1,
            tx_start_s=0.0,
            duration_s=0.04,
        ),
        Transmission(
            packet_id="node1_tx",
            tx_id=1,
            physical_tx_id=1,
            rx_id=2,
            tx_start_s=0.30,
            duration_s=0.20,
        ),
    ]
    channel = {
        (0, 1): ChannelObservation(
            propagation_delay_s=0.25,
            received_power_db=-60.0,
            noise_power_db=-90.0,
        ),
        (1, 2): ChannelObservation(
            propagation_delay_s=0.1,
            received_power_db=-60.0,
            noise_power_db=-90.0,
        ),
    }
    results = settle_receptions(
        packets,
        channel,
        ReceiverModelConfig(
            stochastic_per=False,
            half_duplex=True,
            pre_tx_switch_s=0.10,
        ),
    )
    incoming = next(result for result in results if result.packet_id == "incoming")
    assert incoming.half_duplex_conflict
    assert not incoming.success
