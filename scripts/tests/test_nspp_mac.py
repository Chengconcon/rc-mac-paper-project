from __future__ import annotations

import sys
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.baselines.nspp_mac import (  # noqa: E402
    collision_probability,
    evaluate_nspp_mac,
    fixed_guard_schedule,
    generate_nodes,
    nspp_mac_schedule,
    polling_schedule,
)
from scripts.baselines.nspp_mac_adapter import nspp_mac_guard_adapter  # noqa: E402


def test_nspp_mac_schedule_shapes() -> None:
    _, distances = generate_nodes(3, 100.0, seed=7)
    schedule = nspp_mac_schedule(distances, packet_duration=0.5, eta=0.93)
    assert schedule["starts"].shape == distances.shape
    assert schedule["guard_overhead"] >= 0.0


def test_uploaded_reference_schedules_execute() -> None:
    _, distances = generate_nodes(2, 100.0, seed=3)
    nspp = nspp_mac_schedule(distances, packet_duration=0.5)
    tdma, tdma_guard = fixed_guard_schedule(distances, packet_duration=0.5)
    polling, polling_guard = polling_schedule(distances, packet_duration=0.5)
    assert collision_probability(distances, nspp["starts"], 0.5, mc_runs=8, seed=11) >= 0.0
    assert tdma.shape == distances.shape and tdma_guard >= 0.0
    assert polling.shape == distances.shape and polling_guard >= 0.0


def test_evaluate_and_adapter_metrics() -> None:
    distances = np.asarray([0.0, 120.0, 240.0, 360.0], dtype=float)
    metrics = evaluate_nspp_mac(distances, packet_duration=0.12, mc_runs=10, seed=5)
    for key in ["guard_overhead", "receiver_side_overlap_rate", "mean_packet_delay", "goodput"]:
        assert key in metrics
        assert metrics[key] >= 0.0

    residuals = np.zeros((20, 4), dtype=float)
    adapted = nspp_mac_guard_adapter(
        nominal_delay=distances / 1500.0,
        node_position_std=10.0,
        sound_speed=1500.0,
        packet_duration=0.12,
        confidence_level=0.93,
        residual_samples=residuals,
    )
    assert adapted["frame_completion_time"] >= adapted["mean_packet_delay"] > 0.0


if __name__ == "__main__":
    test_nspp_mac_schedule_shapes()
    test_uploaded_reference_schedules_execute()
    test_evaluate_and_adapter_metrics()
    print("test_nspp_mac: pass")
