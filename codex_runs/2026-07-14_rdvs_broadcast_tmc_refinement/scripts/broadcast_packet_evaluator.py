#!/usr/bin/env python3
"""Packet-level settlement for all-member one-hop formation broadcast."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable

import numpy as np

from receiver_window_adapter import (
    ChannelObservation,
    ReceiverModelConfig,
    Transmission,
    settle_receptions,
)


@dataclass(frozen=True)
class BroadcastPacketMetrics:
    receiver_overlap_rate: float
    broadcast_reception_ratio: float
    reliable_broadcast_throughput_bps: float
    cycle_length_s: float
    packet_interruption_rate: float
    half_duplex_drop_rate: float
    collision_drop_rate: float
    low_sinr_drop_rate: float
    per_drop_rate: float
    mean_reception_delay_s: float


REGIME_TARGET_SNR_DB = {
    "E1": 18.0,
    "E2": 17.0,
    "E3": 15.5,
    "E4": 13.5,
    "E5": 12.5,
    "E6": 10.5,
}


def _receiver_overlap_rate(
    starts_s: np.ndarray,
    residual_s: np.ndarray,
    nominal_delay_s: np.ndarray,
    window_extension_s: np.ndarray,
    packet_duration_s: float,
) -> float:
    node_count = len(starts_s)
    overlaps = 0
    pairs = 0
    for receiver in range(node_count):
        windows = []
        for source in range(node_count):
            if source == receiver:
                continue
            begin = (
                float(starts_s[source])
                + float(nominal_delay_s[source, receiver])
                + float(residual_s[source, receiver])
            )
            end = begin + packet_duration_s + float(window_extension_s[source, receiver])
            windows.append((begin, end))
        for left in range(len(windows)):
            for right in range(left + 1, len(windows)):
                pairs += 1
                overlaps += int(
                    windows[left][0] < windows[right][1]
                    and windows[right][0] < windows[left][1]
                )
    return overlaps / max(pairs, 1)


def evaluate_broadcast_frames(
    *,
    method: str,
    starts_by_frame: Iterable[np.ndarray],
    cycle_lengths_s: Iterable[float],
    true_residuals_s: np.ndarray,
    nominal_delays_s: np.ndarray,
    window_extensions_s: np.ndarray,
    receive_powers_db: np.ndarray,
    regime: str,
    packet_duration_s: float,
    packet_size_bytes: int,
    control_overhead_s: float,
    seed: int,
    collect_events: bool = False,
) -> tuple[BroadcastPacketMetrics, list[dict[str, object]]]:
    starts_list = [np.asarray(item, dtype=float) for item in starts_by_frame]
    cycle_list = [float(item) for item in cycle_lengths_s]
    frame_count, node_count, width = true_residuals_s.shape
    if width != node_count or len(starts_list) != frame_count or len(cycle_list) != frame_count:
        raise ValueError("Broadcast frame inputs have inconsistent dimensions")
    expected_events = frame_count * node_count * (node_count - 1)
    target_snr = REGIME_TARGET_SNR_DB[regime]
    event_rows: list[dict[str, object]] = []
    success_count = 0
    reason_counts: dict[str, int] = {}
    overlap_values: list[float] = []
    delays: list[float] = []

    config = ReceiverModelConfig(
        mode="sinr_per",
        decode_threshold_db=8.0,
        capture_margin_db=6.0,
        seed=seed,
        stochastic_per=True,
        half_duplex=True,
    )
    for frame_index in range(frame_count):
        starts = starts_list[frame_index]
        residual = true_residuals_s[frame_index]
        overlap_values.append(
            _receiver_overlap_rate(
                starts,
                residual,
                nominal_delays_s,
                window_extensions_s,
                packet_duration_s,
            )
        )
        for receiver in range(node_count):
            incoming_powers = receive_powers_db[:, receiver]
            finite = incoming_powers[np.isfinite(incoming_powers)]
            noise_db = float(np.median(finite) - target_snr)
            packets: list[Transmission] = []
            channel: dict[tuple[int, int], ChannelObservation] = {}
            for source in range(node_count):
                packet_id = f"cycle{frame_index}_tx{source}_rx{receiver}"
                packets.append(
                    Transmission(
                        packet_id=packet_id,
                        tx_id=source,
                        rx_id=receiver,
                        tx_start_s=float(starts[source]),
                        duration_s=packet_duration_s,
                        packet_size_bytes=packet_size_bytes,
                        flow_id=f"broadcast_source_{source}",
                        generation_time_s=0.0,
                        route_choice=method,
                    )
                )
                if source == receiver:
                    # The self entry is intentionally channel-less. It is not
                    # an intended reception, but its TX interval enforces the
                    # receiver's half-duplex state for all other packets.
                    continue
                positive_delay = max(0.0, float(residual[source, receiver]))
                regime_fade = {"E1": 1.0, "E2": 1.2, "E3": 1.7, "E4": 3.2, "E5": 2.7, "E6": 5.0}[regime]
                fade_db = regime_fade * positive_delay / max(
                    float(window_extensions_s[source, receiver]), 0.008
                )
                channel[(source, receiver)] = ChannelObservation(
                    propagation_delay_s=max(
                        1e-6,
                        float(nominal_delays_s[source, receiver])
                        + float(residual[source, receiver]),
                    ),
                    received_power_db=float(receive_powers_db[source, receiver]) - fade_db,
                    noise_power_db=noise_db,
                    multipath_spread_s=max(
                        0.0, float(window_extensions_s[source, receiver])
                    ),
                    available=np.isfinite(receive_powers_db[source, receiver]),
                    is_nlos=regime in {"E4", "E6"} and positive_delay > 0.02,
                )
            results = settle_receptions(packets, channel, config)
            intended = [result for result in results if result.tx_id != result.rx_id]
            if len(intended) != node_count - 1:
                raise AssertionError("Receiver did not produce N-1 intended outcomes")
            for result in intended:
                success_count += int(result.success)
                reason_counts[result.failure_reason] = reason_counts.get(result.failure_reason, 0) + 1
                delays.append(float(result.end_to_end_delay_s))
                if collect_events:
                    event_rows.append(
                        {
                            "method": method,
                            "regime": regime,
                            "frame_index": frame_index,
                            **result.to_dict(),
                        }
                    )

    if collect_events and len(event_rows) != expected_events:
        raise AssertionError(
            f"Expected {expected_events} intended events, observed {len(event_rows)}"
        )
    total = expected_events
    total_time = float(np.sum(cycle_list) + frame_count * control_overhead_s)
    ratio = success_count / max(total, 1)
    metrics = BroadcastPacketMetrics(
        receiver_overlap_rate=float(np.mean(overlap_values)),
        broadcast_reception_ratio=ratio,
        reliable_broadcast_throughput_bps=(
            success_count * packet_size_bytes * 8.0 / max(total_time, 1e-12)
        ),
        cycle_length_s=float(np.mean(cycle_list) + control_overhead_s),
        packet_interruption_rate=1.0 - ratio,
        half_duplex_drop_rate=reason_counts.get("half_duplex_conflict", 0) / max(total, 1),
        collision_drop_rate=reason_counts.get("collision_capture_failed", 0) / max(total, 1),
        low_sinr_drop_rate=reason_counts.get("low_sinr", 0) / max(total, 1),
        per_drop_rate=reason_counts.get("per_drop", 0) / max(total, 1),
        mean_reception_delay_s=float(np.mean(delays)),
    )
    return metrics, event_rows


def metrics_dict(metrics: BroadcastPacketMetrics) -> dict[str, float]:
    return {key: float(value) for key, value in asdict(metrics).items()}

