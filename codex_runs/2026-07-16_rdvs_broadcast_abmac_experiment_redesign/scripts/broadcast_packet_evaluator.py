#!/usr/bin/env python3
"""Continuous-cycle packet settlement for all-member formation broadcast."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable, Sequence

import numpy as np

from receiver_window_adapter import (
    ChannelObservation,
    ReceiverModelConfig,
    Transmission,
    settle_receptions,
)


@dataclass(frozen=True)
class BroadcastPacketMetrics:
    network_throughput_packets_per_s_per_node: float
    average_update_interval_s: float
    update_interval_pair_coverage: float
    collision_rate: float
    receiver_overlap_rate: float
    packet_delivery_ratio: float
    all_destination_broadcast_success_ratio: float
    aggregate_delivered_reception_goodput_bps: float
    cycle_length_s: float
    packet_interruption_rate: float
    half_duplex_drop_rate: float
    collision_drop_rate: float
    scheduling_induced_packet_loss_rate: float
    low_sinr_drop_rate: float
    per_drop_rate: float
    mean_reception_delay_s: float
    p95_reception_delay_s: float
    residual_observation_ratio: float


REGIME_TARGET_SNR_DB = {
    "E1": 18.0,
    "E2": 17.0,
    "E3": 15.5,
    "E4": 13.5,
    "E5": 12.5,
    "E6": 10.5,
}


def _context_indices(frame_index: int, frame_count: int) -> tuple[int, int, int]:
    return (
        max(0, frame_index - 1),
        frame_index,
        min(frame_count - 1, frame_index + 1),
    )


def _context_shifts(
    frame_index: int,
    cycle_lengths_s: Sequence[float],
) -> tuple[float, float, float]:
    previous = max(0, frame_index - 1)
    return (
        -float(cycle_lengths_s[previous]),
        0.0,
        float(cycle_lengths_s[frame_index]),
    )


def _overlap(left: tuple[float, float], right: tuple[float, float]) -> bool:
    return left[0] < right[1] and right[0] < left[1]


def _target_overlap_incidence(
    *,
    starts_by_frame: Sequence[np.ndarray],
    cycle_lengths_s: Sequence[float],
    residuals_s: np.ndarray,
    nominal_delays_s: np.ndarray,
    window_extensions_s: np.ndarray,
    packet_duration_s: float,
    frame_index: int,
) -> float:
    """Fraction of intended target receptions overlapped by any adjacent-cycle packet."""

    node_count = residuals_s.shape[1]
    context = _context_indices(frame_index, len(starts_by_frame))
    shifts = _context_shifts(frame_index, cycle_lengths_s)
    hits = 0
    total = 0
    for receiver in range(node_count):
        windows: list[tuple[int, int, tuple[float, float]]] = []
        for context_slot, source_frame in enumerate(context):
            starts = starts_by_frame[source_frame]
            residual = residuals_s[source_frame]
            nominal = nominal_delays_s[source_frame]
            windows_for_frame = window_extensions_s[source_frame]
            for source in range(node_count):
                if source == receiver:
                    continue
                begin = (
                    shifts[context_slot]
                    + float(starts[source])
                    + float(nominal[source, receiver])
                    + float(residual[source, receiver])
                )
                end = (
                    begin
                    + packet_duration_s
                    + float(windows_for_frame[source, receiver])
                )
                windows.append((context_slot, source, (begin, end)))
        for context_slot, source, target_window in windows:
            if context_slot != 1:
                continue
            total += 1
            hits += int(
                any(
                    _overlap(target_window, other_window)
                    for other_slot, other_source, other_window in windows
                    if not (other_slot == context_slot and other_source == source)
                )
            )
    return hits / max(total, 1)


def evaluate_broadcast_frames(
    *,
    method: str,
    starts_by_frame: Iterable[np.ndarray],
    cycle_lengths_s: Iterable[float],
    true_residuals_s: np.ndarray,
    nominal_delays_s: np.ndarray,
    window_extensions_s: np.ndarray,
    receive_powers_db: np.ndarray,
    regime: str | Sequence[str],
    packet_duration_s: float,
    packet_size_bytes: int,
    control_overhead_s: float,
    seed: int,
    switch_time_s: float = 0.0,
    collect_events: bool = False,
    evaluation_indices: Iterable[int] | None = None,
    preamble_detection_threshold_db: float = 4.0,
    target_snr_db: float | Sequence[float] | None = None,
    tail_severity: float | Sequence[float] | None = None,
    apply_residual_power_penalty: bool = False,
    per_logistic_width_db: float = 1.35,
) -> tuple[BroadcastPacketMetrics, list[dict[str, object]]]:
    starts_list = [np.asarray(item, dtype=float) for item in starts_by_frame]
    frame_cycle_list = [float(item) for item in cycle_lengths_s]
    timeline_cycle_list = [
        frame_length + float(control_overhead_s)
        for frame_length in frame_cycle_list
    ]
    frame_count, node_count, width = true_residuals_s.shape
    if (
        width != node_count
        or len(starts_list) != frame_count
        or len(frame_cycle_list) != frame_count
    ):
        raise ValueError("Broadcast frame inputs have inconsistent dimensions")
    if isinstance(regime, str):
        regimes = [regime] * frame_count
    else:
        regimes = list(regime)
        if len(regimes) != frame_count:
            raise ValueError("One residual regime label is required per frame")
    target_snr_values = (
        [None] * frame_count
        if target_snr_db is None
        else (
            [float(target_snr_db)] * frame_count
            if isinstance(target_snr_db, (int, float))
            else [float(value) for value in target_snr_db]
        )
    )
    severity_values = (
        [None] * frame_count
        if tail_severity is None
        else (
            [float(tail_severity)] * frame_count
            if isinstance(tail_severity, (int, float))
            else [float(value) for value in tail_severity]
        )
    )
    if len(target_snr_values) != frame_count or len(severity_values) != frame_count:
        raise ValueError("Optional channel controls require one value per frame")
    nominal_by_frame = np.asarray(nominal_delays_s, dtype=float)
    windows_by_frame = np.asarray(window_extensions_s, dtype=float)
    powers_by_frame = np.asarray(receive_powers_db, dtype=float)
    if nominal_by_frame.ndim == 2:
        nominal_by_frame = np.repeat(
            nominal_by_frame.reshape(1, node_count, node_count), frame_count, axis=0
        )
    if windows_by_frame.ndim == 2:
        windows_by_frame = np.repeat(
            windows_by_frame.reshape(1, node_count, node_count), frame_count, axis=0
        )
    if powers_by_frame.ndim == 2:
        powers_by_frame = np.repeat(
            powers_by_frame.reshape(1, node_count, node_count), frame_count, axis=0
        )
    expected_shape = (frame_count, node_count, node_count)
    if (
        nominal_by_frame.shape != expected_shape
        or windows_by_frame.shape != expected_shape
        or powers_by_frame.shape != expected_shape
    ):
        raise ValueError("Link evidence must be N x N or frame x N x N")
    selected = (
        tuple(range(frame_count))
        if evaluation_indices is None
        else tuple(int(index) for index in evaluation_indices)
    )
    if not selected or min(selected) < 0 or max(selected) >= frame_count:
        raise ValueError("evaluation_indices must select at least one valid frame")

    expected_events = len(selected) * node_count * (node_count - 1)
    event_rows: list[dict[str, object]] = []
    success_count = 0
    observation_count = 0
    reason_counts: dict[str, int] = {}
    overlap_values: list[float] = []
    delays: list[float] = []
    source_successes: dict[tuple[int, int], int] = {}
    successful_reception_times: dict[tuple[int, int], list[float]] = {}
    frame_origins = np.cumsum([0.0, *timeline_cycle_list[:-1]])

    for frame_index in selected:
        context = _context_indices(frame_index, frame_count)
        shifts = _context_shifts(frame_index, timeline_cycle_list)
        overlap_values.append(
            _target_overlap_incidence(
                starts_by_frame=starts_list,
                cycle_lengths_s=timeline_cycle_list,
                residuals_s=true_residuals_s,
                nominal_delays_s=nominal_by_frame,
                window_extensions_s=windows_by_frame,
                packet_duration_s=packet_duration_s,
                frame_index=frame_index,
            )
        )
        target_regime = regimes[frame_index]
        target_snr = (
            REGIME_TARGET_SNR_DB[target_regime]
            if target_snr_values[frame_index] is None
            else float(target_snr_values[frame_index])
        )
        for receiver in range(node_count):
            incoming_powers = powers_by_frame[frame_index, :, receiver]
            finite = incoming_powers[np.isfinite(incoming_powers)]
            noise_db = float(np.median(finite) - target_snr)
            packets: list[Transmission] = []
            channel: dict[tuple[int, int], ChannelObservation] = {}
            for context_slot, source_frame in enumerate(context):
                starts = starts_list[source_frame]
                residual = true_residuals_s[source_frame]
                source_regime = regimes[source_frame]
                nominal = nominal_by_frame[source_frame]
                windows_for_frame = windows_by_frame[source_frame]
                powers = powers_by_frame[source_frame]
                for source in range(node_count):
                    virtual_tx = context_slot * node_count + source
                    packet_id = (
                        f"target{frame_index}_ctx{context_slot}_"
                        f"frame{source_frame}_tx{source}_rx{receiver}"
                    )
                    packets.append(
                        Transmission(
                            packet_id=packet_id,
                            tx_id=virtual_tx,
                            physical_tx_id=source,
                            rx_id=receiver,
                            tx_start_s=shifts[context_slot] + float(starts[source]),
                            duration_s=packet_duration_s,
                            packet_size_bytes=packet_size_bytes,
                            flow_id=f"broadcast_source_{source}",
                            generation_time_s=0.0,
                            route_choice=method,
                        )
                    )
                    if source == receiver:
                        continue
                    positive_delay = max(0.0, float(residual[source, receiver]))
                    severity = severity_values[source_frame]
                    if apply_residual_power_penalty:
                        regime_fade = (
                            {
                                "E1": 1.0,
                                "E2": 1.2,
                                "E3": 1.7,
                                "E4": 3.2,
                                "E5": 2.7,
                                "E6": 5.0,
                            }.get(source_regime, 1.0)
                            if severity is None
                            else 1.7 + 3.3 * float(severity)
                        )
                        fade_db = regime_fade * positive_delay / max(
                            float(windows_for_frame[source, receiver]), 0.008
                        )
                    else:
                        fade_db = 0.0
                    channel[(virtual_tx, receiver)] = ChannelObservation(
                        propagation_delay_s=max(
                            1e-6,
                            float(nominal[source, receiver])
                            + float(residual[source, receiver]),
                        ),
                        received_power_db=float(powers[source, receiver])
                        - fade_db,
                        noise_power_db=noise_db,
                        multipath_spread_s=max(
                            0.0, float(windows_for_frame[source, receiver])
                        ),
                        available=np.isfinite(powers[source, receiver]),
                        is_nlos=(
                            source_regime in {"E4", "E6"}
                            if severity is None
                            else float(severity) >= 0.4
                        )
                        and positive_delay > 0.02,
                    )
            config = ReceiverModelConfig(
                mode="sinr_per",
                decode_threshold_db=8.0,
                capture_margin_db=6.0,
                seed=seed + frame_index * 1009,
                stochastic_per=True,
                half_duplex=True,
                pre_tx_switch_s=switch_time_s,
                per_logistic_width_db=per_logistic_width_db,
            )
            results = settle_receptions(packets, channel, config)
            intended = [
                result
                for result in results
                if f"target{frame_index}_ctx1_" in result.packet_id
                and result.tx_id != result.rx_id
            ]
            if len(intended) != node_count - 1:
                raise AssertionError("Receiver did not produce N-1 target outcomes")
            for result in intended:
                success_count += int(result.success)
                source_successes[(frame_index, int(result.tx_id))] = (
                    source_successes.get((frame_index, int(result.tx_id)), 0)
                    + int(result.success)
                )
                if result.success:
                    pair = (int(result.tx_id), receiver)
                    successful_reception_times.setdefault(pair, []).append(
                        float(frame_origins[frame_index] + result.rx_end_s)
                    )
                reason_counts[result.failure_reason] = (
                    reason_counts.get(result.failure_reason, 0) + 1
                )
                delays.append(float(result.end_to_end_delay_s))
                observed = bool(
                    result.success
                    or (
                        not result.half_duplex_conflict
                        and np.isfinite(result.nominal_snr_db)
                        and result.nominal_snr_db >= preamble_detection_threshold_db
                    )
                )
                observation_count += int(observed)
                if collect_events:
                    event_rows.append(
                        {
                            "method": method,
                            "regime": target_regime,
                            "frame_index": frame_index,
                            "source_node": int(result.tx_id),
                            "residual_observed": observed,
                            **result.to_dict(),
                        }
                    )

    if collect_events and len(event_rows) != expected_events:
        raise AssertionError(
            f"Expected {expected_events} target events, observed {len(event_rows)}"
        )
    total = expected_events
    total_time = float(sum(timeline_cycle_list[index] for index in selected))
    ratio = success_count / max(total, 1)
    all_destination_successes = sum(
        int(source_successes.get((frame_index, source), 0) == node_count - 1)
        for frame_index in selected
        for source in range(node_count)
    )
    pair_update_intervals = []
    for times in successful_reception_times.values():
        ordered = np.sort(np.asarray(times, dtype=float))
        if ordered.size >= 2:
            pair_update_intervals.append(float(np.mean(np.diff(ordered))))
    ordered_pair_count = node_count * (node_count - 1)
    collision_failures = (
        reason_counts.get("half_duplex_conflict", 0)
        + reason_counts.get("collision_capture_failed", 0)
    )
    metrics = BroadcastPacketMetrics(
        network_throughput_packets_per_s_per_node=(
            success_count / max(total_time * node_count, 1e-12)
        ),
        average_update_interval_s=(
            float(np.mean(pair_update_intervals))
            if pair_update_intervals
            else float("nan")
        ),
        update_interval_pair_coverage=(
            len(pair_update_intervals) / max(ordered_pair_count, 1)
        ),
        collision_rate=collision_failures / max(total, 1),
        receiver_overlap_rate=float(np.mean(overlap_values)),
        packet_delivery_ratio=ratio,
        all_destination_broadcast_success_ratio=(
            all_destination_successes / (len(selected) * node_count)
        ),
        aggregate_delivered_reception_goodput_bps=(
            success_count * packet_size_bytes * 8.0 / max(total_time, 1e-12)
        ),
        cycle_length_s=float(
            np.mean([timeline_cycle_list[index] for index in selected])
        ),
        packet_interruption_rate=1.0 - ratio,
        half_duplex_drop_rate=reason_counts.get("half_duplex_conflict", 0)
        / max(total, 1),
        collision_drop_rate=reason_counts.get("collision_capture_failed", 0)
        / max(total, 1),
        scheduling_induced_packet_loss_rate=(
            collision_failures
        )
        / max(total, 1),
        low_sinr_drop_rate=reason_counts.get("low_sinr", 0) / max(total, 1),
        per_drop_rate=reason_counts.get("per_drop", 0) / max(total, 1),
        mean_reception_delay_s=float(np.mean(delays)),
        p95_reception_delay_s=float(np.quantile(delays, 0.95)),
        residual_observation_ratio=observation_count / max(total, 1),
    )
    return metrics, event_rows


def metrics_dict(metrics: BroadcastPacketMetrics) -> dict[str, float]:
    return {key: float(value) for key, value in asdict(metrics).items()}
