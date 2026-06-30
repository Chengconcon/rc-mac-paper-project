"""Adapter for comparing uploaded NSPP-MAC logic with RC-MAC timing studies."""

from __future__ import annotations

from typing import Any

import numpy as np

try:
    from .nspp_mac import SOUND_SPEED, evaluate_nspp_mac, nspp_mac_schedule
except ImportError:  # pragma: no cover - direct script execution fallback
    from nspp_mac import SOUND_SPEED, evaluate_nspp_mac, nspp_mac_schedule


def nspp_mac_guard_adapter(
    nominal_delay: np.ndarray,
    node_position_std: float,
    sound_speed: float = SOUND_SPEED,
    packet_duration: float = 0.12,
    confidence_level: float = 0.93,
    link_geometry: Any | None = None,
    residual_samples: np.ndarray | None = None,
    **kwargs: Any,
) -> dict[str, float]:
    """Adapt uploaded NSPP-MAC timing to a common residual-window interface."""
    nominal_delay = np.asarray(nominal_delay, dtype=float)
    distances = np.maximum(0.0, nominal_delay * sound_speed)
    error_ratio = float(kwargs.get("error_ratio", max(0.01, node_position_std / max(1.0, float(np.max(distances))))))
    eta = float(confidence_level)
    schedule = nspp_mac_schedule(
        distances,
        packet_duration=packet_duration,
        sound_speed=sound_speed,
        eta=eta,
        error_ratio=error_ratio,
    )
    starts = np.asarray(schedule["starts"], dtype=float)
    if residual_samples is None:
        return evaluate_nspp_mac(
            distances,
            packet_duration=packet_duration,
            sound_speed=sound_speed,
            eta=eta,
            error_ratio=error_ratio,
            mc_runs=int(kwargs.get("mc_runs", 200)),
            sending_rate_kbps=float(kwargs.get("sending_rate_kbps", 4.0)),
            seed=kwargs.get("seed"),
        )

    residual_samples = np.asarray(residual_samples, dtype=float)
    tau = nominal_delay.reshape(1, -1)
    arrivals = starts.reshape(1, -1) + tau + residual_samples
    ends = arrivals + packet_duration
    overlaps = 0
    total = 0
    for i in range(arrivals.shape[1]):
        for j in range(i + 1, arrivals.shape[1]):
            total += arrivals.shape[0]
            overlaps += int(np.count_nonzero((arrivals[:, i] < ends[:, j]) & (arrivals[:, j] < ends[:, i])))
    overlap_rate = overlaps / total if total else 0.0
    packet_delay = arrivals + packet_duration
    completion_samples = np.max(packet_delay, axis=1) if packet_delay.size else np.asarray([0.0])
    completion = float(np.mean(completion_samples))
    useful_bits = len(nominal_delay) * packet_duration * float(kwargs.get("sending_rate_kbps", 4.0)) * 1000.0
    return {
        "guard_overhead": float(schedule["guard_overhead"]),
        "receiver_side_overlap_rate": float(overlap_rate),
        "collision_probability": float(overlap_rate),
        "mean_packet_delay": float(np.mean(packet_delay)) if packet_delay.size else 0.0,
        "p95_packet_delay": float(np.percentile(packet_delay, 95.0)) if packet_delay.size else 0.0,
        "frame_completion_time": completion,
        "update_interval": completion,
        "goodput": useful_bits * max(0.0, 1.0 - overlap_rate) / completion if completion > 0 else 0.0,
        "original_delivery": max(0.0, min(1.0, 1.0 - overlap_rate)),
    }
