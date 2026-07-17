from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from abmac_experiment_core import aloha_timeline  # noqa: E402
from broadcast_packet_evaluator import (  # noqa: E402
    average_pairwise_aoi,
    evaluate_broadcast_frames,
    periodic_generation_plan,
)
from run_abmac_style_experiments import choose_alpha  # noqa: E402


def test_standard_throughput_and_pair_update_interval_definitions():
    node_count = 3
    frames = 4
    nominal = np.full((node_count, node_count), np.nan)
    windows = np.full((node_count, node_count), np.nan)
    powers = np.full((node_count, node_count), np.nan)
    residuals = np.zeros((frames, node_count, node_count))
    for tx in range(node_count):
        residuals[:, tx, tx] = np.nan
        for rx in range(node_count):
            if tx != rx:
                nominal[tx, rx] = 0.05
                windows[tx, rx] = 0.0
                powers[tx, rx] = -50.0
    cycle = 1.20
    metrics, _ = evaluate_broadcast_frames(
        method="definition-test",
        starts_by_frame=[np.asarray([0.0, 0.35, 0.70])] * frames,
        cycle_lengths_s=[cycle] * frames,
        true_residuals_s=residuals,
        nominal_delays_s=nominal,
        window_extensions_s=windows,
        receive_powers_db=powers,
        regime="Baseline",
        packet_duration_s=0.10,
        packet_size_bytes=64,
        control_overhead_s=0.0,
        seed=17,
        target_snr_db=40.0,
    )
    assert metrics.packet_delivery_ratio == 1.0
    assert metrics.update_interval_pair_coverage == 1.0
    assert np.isclose(metrics.average_update_interval_s, cycle)
    expected = frames * node_count * (node_count - 1) / (frames * cycle * node_count)
    assert np.isclose(metrics.network_throughput_packets_per_s_per_node, expected)
    assert metrics.collision_rate == 0.0


def test_aloha_attempts_are_bounded_and_reproducible():
    config = {"aloha_attempt_period_s": 12.0, "packet_duration_s": 1.0}
    first, cycles = aloha_timeline(10, 4, 99, config)
    second, _ = aloha_timeline(10, 4, 99, config)
    assert cycles == [12.0] * 4
    assert all(np.allclose(left, right) for left, right in zip(first, second))
    assert all(np.all((starts >= 0.0) & (starts <= 11.0)) for starts in first)


def test_alpha_rule_uses_collision_as_the_one_percent_tie_breaker():
    rows = [
        {"method": "RDVS-MAC", "alpha": 0.02, "average_update_interval_s": 10.0, "collision_rate": 0.04},
        {"method": "RDVS-MAC", "alpha": 0.03, "average_update_interval_s": 10.09, "collision_rate": 0.01},
        {"method": "RDVS-MAC", "alpha": 0.05, "average_update_interval_s": 10.2, "collision_rate": 0.0},
    ]
    assert choose_alpha(rows) == {"RDVS-MAC": 0.03}


def test_all_member_throughput_does_not_multiply_one_broadcast_by_receivers():
    node_count = 3
    frames = 3
    nominal = np.zeros((node_count, node_count))
    windows = np.zeros((node_count, node_count))
    powers = np.full((node_count, node_count), -50.0)
    residuals = np.zeros((frames, node_count, node_count))
    for matrix in (nominal, windows, powers):
        np.fill_diagonal(matrix, np.nan)
    residuals[:, np.arange(node_count), np.arange(node_count)] = np.nan
    metrics, _ = evaluate_broadcast_frames(
        method="definition-test",
        starts_by_frame=[np.asarray([0.0, 0.3, 0.6])] * frames,
        cycle_lengths_s=[1.0] * frames,
        true_residuals_s=residuals,
        nominal_delays_s=nominal,
        window_extensions_s=windows,
        receive_powers_db=powers,
        regime="Baseline",
        packet_duration_s=0.1,
        packet_size_bytes=64,
        control_overhead_s=0.0,
        seed=3,
        target_snr_db=40.0,
    )
    assert np.isclose(
        metrics.receiver_copy_throughput_packets_per_s_per_node,
        (node_count - 1) * metrics.all_member_throughput_packets_per_s_per_node,
    )


def test_aoi_includes_pairs_with_no_successful_update():
    assert np.isclose(average_pairwise_aoi({}, node_count=4, duration_s=20.0), 10.0)


def test_periodic_source_buffer_replaces_intermediate_states():
    generations, active, generated, replaced = periodic_generation_plan(
        [np.asarray([0.0, 0.0]), np.asarray([0.0, 0.0])],
        [100.0, 100.0],
        generation_period_s=25.0,
    )
    assert np.all(active)
    assert np.allclose(generations, [[0.0, 0.0], [100.0, 100.0]])
    assert generated == 16
    assert replaced == 6
