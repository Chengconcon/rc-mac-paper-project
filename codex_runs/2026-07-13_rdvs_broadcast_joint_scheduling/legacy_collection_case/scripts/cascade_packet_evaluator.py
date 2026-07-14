#!/usr/bin/env python3
"""Packet-level evaluation over copied WOA/Bellhop channel evidence."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import numpy as np

from receiver_window_adapter import (
    ChannelObservation,
    ReceiverModelConfig,
    Transmission,
    settle_receptions,
)


@dataclass(frozen=True)
class BellhopLinkEvidence:
    distance_m: float
    propagation_delay_s: float
    received_power_db: float
    multipath_spread_s: float
    direct_ray_present: bool
    arrival_count: int


@dataclass(frozen=True)
class PacketFrameMetrics:
    mean_pairwise_overlap_probability: float
    packet_interruption_rate: float
    original_delivery: float
    update_interval_s: float
    reliable_throughput_bps: float
    frame_interrupted: float
    collision_drop_rate: float
    low_sinr_drop_rate: float
    per_drop_rate: float
    capture_success_rate: float


class BellhopEvidenceGrid:
    """Read-only nearest-grid sampler for the persisted Bellhop arrivals."""

    def __init__(self, arrivals_json: Path, source_depth_m: float = 600.0,
                 receiver_depth_m: float = 600.0) -> None:
        self.path = arrivals_json
        payload = json.loads(arrivals_json.read_text(encoding="utf-8"))
        self.ranges = np.asarray(payload["ranges_m"], dtype=float)
        source_depths = np.asarray(payload["source_depths_m"], dtype=float)
        receiver_depths = np.asarray(payload["receiver_depths_m"], dtype=float)
        source_index = int(np.argmin(np.abs(source_depths - source_depth_m)))
        receiver_index = int(np.argmin(np.abs(receiver_depths - receiver_depth_m)))
        self._arrivals = payload["arrivals"][source_index][receiver_index]

    def sample(self, distance_m: float) -> BellhopLinkEvidence:
        range_index = int(np.argmin(np.abs(self.ranges - distance_m)))
        components = self._arrivals[range_index]
        if not components:
            return BellhopLinkEvidence(
                distance_m=float(self.ranges[range_index]),
                propagation_delay_s=distance_m / 1500.0,
                received_power_db=-999.0,
                multipath_spread_s=0.0,
                direct_ray_present=False,
                arrival_count=0,
            )
        powers = [10.0 ** (float(item["amp_db"]) / 10.0) for item in components]
        delays = [float(item["delay_s"]) for item in components]
        return BellhopLinkEvidence(
            distance_m=float(self.ranges[range_index]),
            propagation_delay_s=min(delays),
            received_power_db=10.0 * math.log10(sum(powers)),
            multipath_spread_s=max(delays) - min(delays),
            direct_ray_present=any(
                int(item["sb"]) == 0 and int(item["bb"]) == 0
                for item in components
            ),
            arrival_count=len(components),
        )

    def sample_many(self, distances_m: np.ndarray) -> list[BellhopLinkEvidence]:
        return [self.sample(float(distance)) for distance in distances_m]


def calibrated_target_snr_db(
    evidence_snr_db: float,
    minimum_evidence_snr_db: float,
    maximum_evidence_snr_db: float,
) -> float:
    """Map source-case SNR ordering to the modem-relevant 10--18 dB range."""

    span = max(maximum_evidence_snr_db - minimum_evidence_snr_db, 1e-9)
    normalized = (evidence_snr_db - minimum_evidence_snr_db) / span
    return 10.0 + 8.0 * min(1.0, max(0.0, normalized))


def effective_schedule_duration_s(
    links: list[BellhopLinkEvidence],
    condition: dict[str, Any],
    packet_duration_s: float,
) -> float:
    spreads = np.asarray([link.multipath_spread_s for link in links], dtype=float)
    controlled_excess = float(condition.get("multipath_excess_delay_spread", 0.0))
    return float(packet_duration_s + np.quantile(spreads, 0.75) + controlled_excess)


def pairwise_overlap_probability(
    starts_s: np.ndarray,
    observations: list[ChannelObservation],
    packet_duration_s: float,
) -> float:
    count = len(observations)
    if count < 2:
        return 0.0
    windows = [
        (
            float(starts_s[index]) + observation.propagation_delay_s,
            float(starts_s[index])
            + observation.propagation_delay_s
            + packet_duration_s
            + observation.multipath_spread_s,
        )
        for index, observation in enumerate(observations)
    ]
    hits = 0
    pairs = 0
    for left in range(count):
        for right in range(left + 1, count):
            pairs += 1
            hits += int(
                windows[left][0] < windows[right][1]
                and windows[right][0] < windows[left][1]
            )
    return hits / max(pairs, 1)


def evaluate_packet_frames(
    *,
    method: str,
    starts_for_frame: Callable[[int], np.ndarray],
    true_residuals_s: np.ndarray,
    nominal_delays_s: np.ndarray,
    links: list[BellhopLinkEvidence],
    condition: dict[str, Any],
    evidence_snr_bounds_db: tuple[float, float],
    packet_duration_s: float,
    packet_size_bytes: int,
    control_overhead_s: float,
    seed: int,
    collect_event_rows: bool = False,
) -> tuple[PacketFrameMetrics, list[dict[str, Any]]]:
    """Settle independent frames without feeding drops into later schedules."""

    node_count = len(links)
    if true_residuals_s.shape[1] != node_count:
        raise ValueError("Residual width and Bellhop link count differ")
    evidence_snr = float(condition.get("snr_mean_db", 70.0))
    target_snr = calibrated_target_snr_db(
        evidence_snr,
        evidence_snr_bounds_db[0],
        evidence_snr_bounds_db[1],
    )
    receive_powers = np.asarray([link.received_power_db for link in links], dtype=float)
    noise_power_db = float(np.median(receive_powers) - target_snr)
    controlled_spread = float(condition.get("multipath_excess_delay_spread", 0.0))
    # Optional controlled outage is used only by the E7 loss-feedback study.
    # It represents a frame-level acoustic blackout, rather than a scheduler
    # collision, and is deterministic for a given packet-evaluation seed.
    outage_probability = float(condition.get("outage_frame_probability", 0.0))
    outage_rng = np.random.default_rng(seed + 7919)

    total_packets = 0
    successful_packets = 0
    interrupted_frames = 0
    pairwise_values: list[float] = []
    intervals: list[float] = []
    reason_counts: dict[str, int] = {}
    event_rows: list[dict[str, Any]] = []
    config = ReceiverModelConfig(
        mode="sinr_per",
        decode_threshold_db=8.0,
        capture_margin_db=6.0,
        seed=seed,
        stochastic_per=True,
        half_duplex=True,
    )

    for frame_index, residual_row in enumerate(true_residuals_s):
        starts = np.asarray(starts_for_frame(frame_index), dtype=float)
        frame_outage = outage_rng.random() < outage_probability
        observations: list[ChannelObservation] = []
        packets: list[Transmission] = []
        for node_index, link in enumerate(links):
            residual = float(residual_row[node_index])
            fade_db = max(0.0, residual) * (
                4.0 + 16.0 * float(condition.get("p_nlos", 0.0))
            )
            observations.append(
                ChannelObservation(
                    propagation_delay_s=max(
                        1e-6,
                        float(nominal_delays_s[node_index]) + residual,
                    ),
                    received_power_db=link.received_power_db - fade_db,
                    noise_power_db=noise_power_db,
                    multipath_spread_s=max(
                        0.0,
                        link.multipath_spread_s + controlled_spread,
                    ),
                    available=link.arrival_count > 0 and not frame_outage,
                    is_nlos=not link.direct_ray_present,
                )
            )
            packets.append(
                Transmission(
                    packet_id=f"seed{seed}_frame{frame_index}_node{node_index}",
                    tx_id=node_index + 1,
                    rx_id=0,
                    tx_start_s=float(starts[node_index]),
                    duration_s=packet_duration_s,
                    packet_size_bytes=packet_size_bytes,
                    flow_id=f"node_{node_index + 1}_to_sink",
                    generation_time_s=0.0,
                    route_choice=method,
                )
            )
        channel = {
            (node_index + 1, 0): observation
            for node_index, observation in enumerate(observations)
        }
        results = settle_receptions(packets, channel, config)
        success_count = sum(result.success for result in results)
        total_packets += node_count
        successful_packets += success_count
        interrupted_frames += int(success_count < node_count)
        pairwise_values.append(
            pairwise_overlap_probability(
                starts,
                observations,
                packet_duration_s,
            )
        )
        frame_end = max(result.rx_end_s for result in results) + control_overhead_s
        intervals.append(frame_end)
        for result in results:
            reason_counts[result.failure_reason] = (
                reason_counts.get(result.failure_reason, 0) + 1
            )
            if collect_event_rows:
                event_rows.append(
                    {
                        "method": method,
                        "frame_index": frame_index,
                        **result.to_dict(),
                    }
                )

    packet_count = max(total_packets, 1)
    delivery = successful_packets / packet_count
    mean_interval = float(np.mean(intervals))
    throughput = successful_packets * packet_size_bytes * 8.0 / max(
        float(np.sum(intervals)),
        1e-9,
    )
    collision_drops = reason_counts.get("collision_capture_failed", 0)
    low_sinr_drops = reason_counts.get("low_sinr", 0)
    per_drops = reason_counts.get("per_drop", 0)
    capture_success = reason_counts.get("success_capture", 0)
    return (
        PacketFrameMetrics(
            mean_pairwise_overlap_probability=float(np.mean(pairwise_values)),
            packet_interruption_rate=1.0 - delivery,
            original_delivery=delivery,
            update_interval_s=mean_interval,
            reliable_throughput_bps=throughput,
            frame_interrupted=interrupted_frames / max(len(intervals), 1),
            collision_drop_rate=collision_drops / packet_count,
            low_sinr_drop_rate=low_sinr_drops / packet_count,
            per_drop_rate=per_drops / packet_count,
            capture_success_rate=capture_success / packet_count,
        ),
        event_rows,
    )
