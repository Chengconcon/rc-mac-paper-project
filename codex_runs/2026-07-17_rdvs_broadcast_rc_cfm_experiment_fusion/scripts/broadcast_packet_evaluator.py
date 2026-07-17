#!/usr/bin/env python3
"""Packet-level evaluation for periodic all-member underwater broadcast."""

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
    # Main metrics. One source transaction succeeds only when every peer receives it.
    all_member_throughput_packets_per_s_per_node: float
    average_aoi_s: float
    scheduling_conflict_rate: float
    packet_delivery_ratio: float
    # Supplementary accounting and backward-compatible aliases.
    receiver_copy_throughput_packets_per_s_per_node: float
    network_throughput_packets_per_s_per_node: float
    average_update_interval_s: float
    update_interval_pair_coverage: float
    collision_rate: float
    receiver_overlap_rate: float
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
    generated_source_packets: int
    attempted_source_packets: int
    successful_all_member_source_packets: int
    replaced_unsent_source_packets: int
    evaluation_duration_s: float


REGIME_TARGET_SNR_DB = {
    "E1": 18.0,
    "E2": 17.0,
    "E3": 15.5,
    "E4": 13.5,
    "E5": 12.5,
    "E6": 10.5,
}


def periodic_generation_plan(
    starts_by_frame: Sequence[np.ndarray],
    timeline_cycle_lengths_s: Sequence[float],
    generation_period_s: float,
    evaluation_duration_s: float | None = None,
) -> tuple[np.ndarray, np.ndarray, int, int]:
    """Map opportunities to the freshest unsent periodic state per source.

    Each generated state is attempted at most once. If several states arrive before
    the next opportunity, only the newest remains in the one-packet source buffer.
    """

    if generation_period_s <= 0.0:
        raise ValueError("generation_period_s must be positive")
    frame_count = len(starts_by_frame)
    node_count = len(starts_by_frame[0])
    origins = np.cumsum([0.0, *timeline_cycle_lengths_s[:-1]])
    generations = np.full((frame_count, node_count), np.nan, dtype=float)
    active = np.zeros((frame_count, node_count), dtype=bool)
    last_attempted = np.full(node_count, -np.inf, dtype=float)
    replaced = 0
    for frame_index, starts in enumerate(starts_by_frame):
        for source, relative_start in enumerate(starts):
            absolute_start = float(origins[frame_index] + relative_start)
            if evaluation_duration_s is not None and absolute_start >= evaluation_duration_s:
                continue
            newest = generation_period_s * np.floor(
                (absolute_start + 1e-12) / generation_period_s
            )
            if newest > last_attempted[source] + 1e-12:
                if np.isfinite(last_attempted[source]):
                    arrivals = int(
                        round((newest - last_attempted[source]) / generation_period_s)
                    )
                    replaced += max(0, arrivals - 1)
                active[frame_index, source] = True
                generations[frame_index, source] = newest
                last_attempted[source] = newest
    total_duration = (
        float(sum(timeline_cycle_lengths_s))
        if evaluation_duration_s is None
        else float(evaluation_duration_s)
    )
    generated_per_source = int(np.floor(max(total_duration - 1e-12, 0.0) / generation_period_s)) + 1
    return generations, active, generated_per_source * node_count, replaced


def average_pairwise_aoi(
    successful_updates: dict[tuple[int, int], list[tuple[float, float]]],
    node_count: int,
    duration_s: float,
) -> float:
    """Time-average AoI over every ordered pair without survivor filtering."""

    if duration_s <= 0.0:
        raise ValueError("duration_s must be positive")
    pair_areas: list[float] = []
    for source in range(node_count):
        for receiver in range(node_count):
            if source == receiver:
                continue
            last_time = 0.0
            last_generation = 0.0
            area = 0.0
            updates = sorted(successful_updates.get((source, receiver), []))
            for receive_time, generation_time in updates:
                receive_time = max(float(receive_time), 0.0)
                if receive_time > duration_s:
                    continue
                if receive_time <= last_time or generation_time < last_generation:
                    continue
                start_age = last_time - last_generation
                interval = receive_time - last_time
                area += start_age * interval + 0.5 * interval * interval
                last_time = receive_time
                last_generation = float(generation_time)
            start_age = last_time - last_generation
            interval = duration_s - last_time
            area += start_age * interval + 0.5 * interval * interval
            pair_areas.append(area / duration_s)
    return float(np.mean(pair_areas))


def _context_entries(
    frame_index: int,
    frame_count: int,
    frame_origins_s: np.ndarray,
    timeline_cycle_lengths_s: Sequence[float],
) -> tuple[tuple[int, int, float], ...]:
    previous_frame = frame_index - 1 if frame_index > 0 else frame_index
    next_frame = frame_index + 1 if frame_index + 1 < frame_count else frame_index
    previous_shift = (
        float(frame_origins_s[previous_frame] - frame_origins_s[frame_index])
        if frame_index > 0
        else -float(timeline_cycle_lengths_s[frame_index])
    )
    next_shift = (
        float(frame_origins_s[next_frame] - frame_origins_s[frame_index])
        if frame_index + 1 < frame_count
        else float(timeline_cycle_lengths_s[frame_index])
    )
    return (
        (-1, previous_frame, previous_shift),
        (0, frame_index, 0.0),
        (1, next_frame, next_shift),
    )


def _overlap(left: tuple[float, float], right: tuple[float, float]) -> bool:
    return left[0] < right[1] and right[0] < left[1]


def _target_overlap_incidence(
    *,
    starts_by_frame: Sequence[np.ndarray],
    frame_origins_s: np.ndarray,
    timeline_cycle_lengths_s: Sequence[float],
    active: np.ndarray,
    residuals_s: np.ndarray,
    nominal_delays_s: np.ndarray,
    window_extensions_s: np.ndarray,
    packet_duration_s: float,
    frame_index: int,
) -> float:
    """Fraction of intended target receptions overlapped by another packet."""

    node_count = residuals_s.shape[1]
    windows: dict[int, list[tuple[int, int, tuple[float, float]]]] = {
        receiver: [] for receiver in range(node_count)
    }
    context_entries = _context_entries(
        frame_index,
        len(starts_by_frame),
        frame_origins_s,
        timeline_cycle_lengths_s,
    )
    for context_index, source_frame, shift in context_entries:
        starts = starts_by_frame[source_frame]
        for receiver in range(node_count):
            for source in range(node_count):
                if source == receiver or not active[source_frame, source]:
                    continue
                begin = (
                    shift
                    + float(starts[source])
                    + float(nominal_delays_s[source_frame, source, receiver])
                    + float(residuals_s[source_frame, source, receiver])
                )
                end = begin + packet_duration_s + float(
                    window_extensions_s[source_frame, source, receiver]
                )
                windows[receiver].append((context_index, source, (begin, end)))
    hits = 0
    total = 0
    for receiver, receiver_windows in windows.items():
        for source_context, source, target in receiver_windows:
            if source_context != 0:
                continue
            total += 1
            hits += int(
                any(
                    _overlap(target, other)
                    for other_context, other_source, other in receiver_windows
                    if not (
                        other_context == source_context and other_source == source
                    )
                )
            )
    return hits / max(total, 1)


def _as_frame_cube(values: np.ndarray, frame_count: int, node_count: int) -> np.ndarray:
    array = np.asarray(values, dtype=float)
    if array.ndim == 2:
        array = np.repeat(array.reshape(1, node_count, node_count), frame_count, axis=0)
    if array.shape != (frame_count, node_count, node_count):
        raise ValueError("Link evidence must be N x N or frame x N x N")
    return array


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
    generation_period_s: float | None = None,
    generation_times_by_frame: np.ndarray | None = None,
    active_sources_by_frame: np.ndarray | None = None,
    evaluation_duration_s: float | None = None,
) -> tuple[BroadcastPacketMetrics, list[dict[str, object]]]:
    starts_list = [np.asarray(item, dtype=float) for item in starts_by_frame]
    frame_lengths = [float(item) for item in cycle_lengths_s]
    timeline_cycles = [value + float(control_overhead_s) for value in frame_lengths]
    frame_count, node_count, width = true_residuals_s.shape
    if width != node_count or len(starts_list) != frame_count or len(frame_lengths) != frame_count:
        raise ValueError("Broadcast frame inputs have inconsistent dimensions")
    if any(len(starts) != node_count for starts in starts_list):
        raise ValueError("Every frame requires one opportunity per source")
    frame_origins = np.cumsum([0.0, *timeline_cycles[:-1]])

    if generation_times_by_frame is not None or active_sources_by_frame is not None:
        if generation_times_by_frame is None or active_sources_by_frame is None:
            raise ValueError("Explicit generation times and active mask must be paired")
        generations = np.asarray(generation_times_by_frame, dtype=float)
        active = np.asarray(active_sources_by_frame, dtype=bool)
        if generations.shape != (frame_count, node_count) or active.shape != generations.shape:
            raise ValueError("Traffic plan must have shape frame x node")
        generated_source_packets = int(np.sum(active))
        replaced_unsent = 0
    elif generation_period_s is not None:
        generations, active, generated_source_packets, replaced_unsent = periodic_generation_plan(
            starts_list,
            timeline_cycles,
            float(generation_period_s),
            evaluation_duration_s=evaluation_duration_s,
        )
    else:
        generations = np.repeat(frame_origins.reshape(-1, 1), node_count, axis=1)
        active = np.ones((frame_count, node_count), dtype=bool)
        generated_source_packets = frame_count * node_count
        replaced_unsent = 0

    regimes = [regime] * frame_count if isinstance(regime, str) else list(regime)
    if len(regimes) != frame_count:
        raise ValueError("One residual regime label is required per frame")
    target_snr_values = [None] * frame_count if target_snr_db is None else (
        [float(target_snr_db)] * frame_count if isinstance(target_snr_db, (int, float))
        else [float(value) for value in target_snr_db]
    )
    severity_values = [None] * frame_count if tail_severity is None else (
        [float(tail_severity)] * frame_count if isinstance(tail_severity, (int, float))
        else [float(value) for value in tail_severity]
    )
    if len(target_snr_values) != frame_count or len(severity_values) != frame_count:
        raise ValueError("Optional channel controls require one value per frame")
    nominal = _as_frame_cube(nominal_delays_s, frame_count, node_count)
    windows = _as_frame_cube(window_extensions_s, frame_count, node_count)
    powers = _as_frame_cube(receive_powers_db, frame_count, node_count)
    selected = tuple(range(frame_count)) if evaluation_indices is None else tuple(int(i) for i in evaluation_indices)
    if not selected or min(selected) < 0 or max(selected) >= frame_count:
        raise ValueError("evaluation_indices must select at least one valid frame")

    event_rows: list[dict[str, object]] = []
    success_count = 0
    observation_count = 0
    expected_events = 0
    reason_counts: dict[str, int] = {}
    overlap_target_count = 0
    delays: list[float] = []
    source_successes: dict[tuple[int, int], int] = {}
    successful_updates: dict[tuple[int, int], list[tuple[float, float]]] = {}
    overlap_values: list[float] = []

    for frame_index in selected:
        overlap_values.append(_target_overlap_incidence(
            starts_by_frame=starts_list,
            frame_origins_s=frame_origins,
            timeline_cycle_lengths_s=timeline_cycles,
            active=active,
            residuals_s=true_residuals_s,
            nominal_delays_s=nominal,
            window_extensions_s=windows,
            packet_duration_s=packet_duration_s,
            frame_index=frame_index,
        ))
        target_regime = regimes[frame_index]
        target_snr = REGIME_TARGET_SNR_DB.get(target_regime, 18.0) if target_snr_values[frame_index] is None else float(target_snr_values[frame_index])
        expected_events += int(np.sum(active[frame_index])) * (node_count - 1)
        for receiver in range(node_count):
            incoming = powers[frame_index, :, receiver]
            finite = incoming[np.isfinite(incoming)]
            noise_db = float(np.median(finite) - target_snr)
            packets: list[Transmission] = []
            channel: dict[tuple[int, int], ChannelObservation] = {}
            for context_index, source_frame, shift in _context_entries(
                frame_index, frame_count, frame_origins, timeline_cycles
            ):
                for source in range(node_count):
                    if not active[source_frame, source]:
                        continue
                    virtual_tx = (context_index + 1) * node_count + source
                    generation_local = float(generations[source_frame, source] - frame_origins[frame_index])
                    packet_id = f"target{frame_index}_ctx{context_index}_frame{source_frame}_tx{source}_rx{receiver}"
                    packets.append(Transmission(
                        packet_id=packet_id,
                        tx_id=virtual_tx,
                        physical_tx_id=source,
                        rx_id=receiver,
                        tx_start_s=shift + float(starts_list[source_frame][source]),
                        duration_s=packet_duration_s,
                        packet_size_bytes=packet_size_bytes,
                        flow_id=f"broadcast_source_{source}",
                        generation_time_s=generation_local,
                        route_choice=method,
                    ))
                    if source == receiver:
                        continue
                    positive_delay = max(0.0, float(true_residuals_s[source_frame, source, receiver]))
                    severity = severity_values[source_frame]
                    if apply_residual_power_penalty:
                        fade_scale = 1.7 + 3.3 * float(severity or 0.0)
                        fade_db = fade_scale * positive_delay / max(float(windows[source_frame, source, receiver]), 0.008)
                    else:
                        fade_db = 0.0
                    channel[(virtual_tx, receiver)] = ChannelObservation(
                        propagation_delay_s=max(1e-6, float(nominal[source_frame, source, receiver]) + float(true_residuals_s[source_frame, source, receiver])),
                        received_power_db=float(powers[source_frame, source, receiver]) - fade_db,
                        noise_power_db=noise_db,
                        multipath_spread_s=max(0.0, float(windows[source_frame, source, receiver])),
                        available=np.isfinite(powers[source_frame, source, receiver]),
                        is_nlos=target_regime in {"Persistent-NLOS", "Compound-Persistent-NLOS", "E6"} and positive_delay > 0.02,
                    )
            results = settle_receptions(packets, channel, ReceiverModelConfig(
                mode="sinr_per",
                decode_threshold_db=8.0,
                capture_margin_db=6.0,
                seed=seed + frame_index * 1009,
                stochastic_per=True,
                half_duplex=True,
                pre_tx_switch_s=switch_time_s,
                per_logistic_width_db=per_logistic_width_db,
            ))
            intended = [result for result in results if f"target{frame_index}_ctx0_" in result.packet_id and result.tx_id != result.rx_id]
            if len(intended) != int(np.sum(active[frame_index])) - int(active[frame_index, receiver]):
                raise AssertionError("Receiver did not produce the expected target outcomes")
            for result in intended:
                success_count += int(result.success)
                source_successes[(frame_index, int(result.tx_id))] = source_successes.get((frame_index, int(result.tx_id)), 0) + int(result.success)
                if result.success:
                    pair = (int(result.tx_id), receiver)
                    successful_updates.setdefault(pair, []).append((
                        float(frame_origins[frame_index] + result.rx_end_s),
                        float(generations[frame_index, int(result.tx_id)]),
                    ))
                overlap_target_count += int(result.overlap_fraction > 0.0 or result.half_duplex_conflict)
                reason_counts[result.failure_reason] = reason_counts.get(result.failure_reason, 0) + 1
                delays.append(float(result.end_to_end_delay_s))
                observed = bool(result.success or (not result.half_duplex_conflict and np.isfinite(result.nominal_snr_db) and result.nominal_snr_db >= preamble_detection_threshold_db))
                observation_count += int(observed)
                if collect_events:
                    event_rows.append({
                        "method": method,
                        "regime": target_regime,
                        "frame_index": frame_index,
                        "source_node": int(result.tx_id),
                        "generation_time_s": float(generations[frame_index, int(result.tx_id)]),
                        "residual_observed": observed,
                        **result.to_dict(),
                    })

    if collect_events and len(event_rows) != expected_events:
        raise AssertionError(f"Expected {expected_events} target events, observed {len(event_rows)}")
    total_time = (
        float(sum(timeline_cycles[index] for index in selected))
        if evaluation_duration_s is None
        else float(evaluation_duration_s)
    )
    attempted_sources = int(sum(int(active[frame, source]) for frame in selected for source in range(node_count)))
    all_member_successes = sum(
        int(source_successes.get((frame, source), 0) == node_count - 1)
        for frame in selected for source in range(node_count) if active[frame, source]
    )
    pair_intervals: list[float] = []
    pairs_with_two = 0
    for updates in successful_updates.values():
        times = np.asarray([item[0] for item in updates], dtype=float)
        if times.size >= 2:
            pairs_with_two += 1
            pair_intervals.append(float(np.mean(np.diff(np.sort(times)))))
    ordered_pairs = node_count * (node_count - 1)
    collision_failures = reason_counts.get("half_duplex_conflict", 0) + reason_counts.get("collision_capture_failed", 0)
    ratio = success_count / max(expected_events, 1)
    receiver_copy_throughput = success_count / max(total_time * node_count, 1e-12)
    all_member_throughput = all_member_successes / max(total_time * node_count, 1e-12)
    average_aoi = average_pairwise_aoi(successful_updates, node_count, total_time)
    scheduling_conflict = overlap_target_count / max(expected_events, 1)
    metrics = BroadcastPacketMetrics(
        all_member_throughput_packets_per_s_per_node=all_member_throughput,
        average_aoi_s=average_aoi,
        scheduling_conflict_rate=scheduling_conflict,
        packet_delivery_ratio=ratio,
        receiver_copy_throughput_packets_per_s_per_node=receiver_copy_throughput,
        network_throughput_packets_per_s_per_node=receiver_copy_throughput,
        average_update_interval_s=float(np.mean(pair_intervals)) if pair_intervals else float("nan"),
        update_interval_pair_coverage=pairs_with_two / max(ordered_pairs, 1),
        collision_rate=scheduling_conflict,
        receiver_overlap_rate=float(np.mean(overlap_values)) if overlap_values else 0.0,
        all_destination_broadcast_success_ratio=all_member_successes / max(attempted_sources, 1),
        aggregate_delivered_reception_goodput_bps=success_count * packet_size_bytes * 8.0 / max(total_time, 1e-12),
        cycle_length_s=float(np.mean([timeline_cycles[index] for index in selected])),
        packet_interruption_rate=1.0 - ratio,
        half_duplex_drop_rate=reason_counts.get("half_duplex_conflict", 0) / max(expected_events, 1),
        collision_drop_rate=reason_counts.get("collision_capture_failed", 0) / max(expected_events, 1),
        scheduling_induced_packet_loss_rate=collision_failures / max(expected_events, 1),
        low_sinr_drop_rate=reason_counts.get("low_sinr", 0) / max(expected_events, 1),
        per_drop_rate=reason_counts.get("per_drop", 0) / max(expected_events, 1),
        mean_reception_delay_s=float(np.mean(delays)) if delays else float("nan"),
        p95_reception_delay_s=float(np.quantile(delays, 0.95)) if delays else float("nan"),
        residual_observation_ratio=observation_count / max(expected_events, 1),
        generated_source_packets=generated_source_packets,
        attempted_source_packets=attempted_sources,
        successful_all_member_source_packets=all_member_successes,
        replaced_unsent_source_packets=replaced_unsent,
        evaluation_duration_s=total_time,
    )
    return metrics, event_rows


def metrics_dict(metrics: BroadcastPacketMetrics) -> dict[str, float | int]:
    return asdict(metrics)
