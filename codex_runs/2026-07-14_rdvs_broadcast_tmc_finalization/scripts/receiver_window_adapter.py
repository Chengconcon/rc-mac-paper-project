#!/usr/bin/env python3
"""Receiver-side packet settlement for Bellhop/NS3Factory evidence.

The adapter keeps NS3Factory read-only.  It consumes per-link acoustic
observations and settles concurrent packet receptions after every receive
window has closed.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import asdict, dataclass
from typing import Iterable, Mapping


@dataclass(frozen=True)
class ChannelObservation:
    propagation_delay_s: float
    received_power_db: float
    noise_power_db: float
    multipath_spread_s: float = 0.0
    available: bool = True
    is_nlos: bool = False


@dataclass(frozen=True)
class Transmission:
    packet_id: str
    tx_id: int
    rx_id: int
    tx_start_s: float
    duration_s: float
    packet_size_bytes: int = 256
    flow_id: str = ""
    generation_time_s: float = 0.0
    deadline_s: float | None = None
    route_choice: str = ""
    physical_tx_id: int | None = None


@dataclass(frozen=True)
class ReceiverModelConfig:
    mode: str = "sinr_per"
    decode_threshold_db: float = 8.0
    capture_margin_db: float = 6.0
    eesm_beta_db: float = 3.0
    per_logistic_width_db: float = 1.35
    per_reference_bytes: int = 256
    seed: int = 20260709
    stochastic_per: bool = True
    half_duplex: bool = True
    pre_tx_switch_s: float = 0.0


@dataclass(frozen=True)
class ReceptionResult:
    packet_id: str
    flow_id: str
    tx_id: int
    rx_id: int
    tx_start_s: float
    rx_start_s: float
    rx_end_s: float
    success: bool
    failure_reason: str
    nominal_snr_db: float
    effective_sinr_db: float
    packet_error_rate: float
    overlap_fraction: float
    interferer_count: int
    captured: bool
    half_duplex_conflict: bool
    end_to_end_delay_s: float
    deadline_missed: bool
    route_choice: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def db_to_linear(value_db: float) -> float:
    return 10.0 ** (value_db / 10.0)


def linear_to_db(value: float) -> float:
    return 10.0 * math.log10(max(value, 1e-30))


def _stable_uniform(seed: int, packet_id: str) -> float:
    digest = hashlib.sha256(f"{seed}:{packet_id}".encode("utf-8")).digest()
    integer = int.from_bytes(digest[:8], byteorder="big", signed=False)
    return (integer + 0.5) / float(2**64)


def _window(
    transmission: Transmission,
    observation: ChannelObservation,
) -> tuple[float, float]:
    start = transmission.tx_start_s + observation.propagation_delay_s
    end = start + transmission.duration_s + max(0.0, observation.multipath_spread_s)
    return start, end


def _overlap(left: tuple[float, float], right: tuple[float, float]) -> float:
    return max(0.0, min(left[1], right[1]) - max(left[0], right[0]))


def _union_length(intervals: Iterable[tuple[float, float]]) -> float:
    ordered = sorted((start, end) for start, end in intervals if end > start)
    if not ordered:
        return 0.0
    total = 0.0
    current_start, current_end = ordered[0]
    for start, end in ordered[1:]:
        if start <= current_end:
            current_end = max(current_end, end)
        else:
            total += current_end - current_start
            current_start, current_end = start, end
    return total + current_end - current_start


def _effective_sinr_db(
    desired_window: tuple[float, float],
    signal_power_db: float,
    noise_power_db: float,
    interferers: list[tuple[tuple[float, float], float]],
    beta_db: float,
) -> float:
    breakpoints = {desired_window[0], desired_window[1]}
    for interval, _ in interferers:
        start = max(desired_window[0], interval[0])
        end = min(desired_window[1], interval[1])
        if end > start:
            breakpoints.update((start, end))
    ordered = sorted(breakpoints)
    duration = desired_window[1] - desired_window[0]
    signal_linear = db_to_linear(signal_power_db)
    noise_linear = db_to_linear(noise_power_db)
    beta_linear = db_to_linear(beta_db)
    weighted_exponentials = 0.0
    for start, end in zip(ordered, ordered[1:]):
        segment_duration = end - start
        if segment_duration <= 0.0:
            continue
        midpoint = 0.5 * (start + end)
        interference_linear = sum(
            db_to_linear(power_db)
            for interval, power_db in interferers
            if interval[0] <= midpoint < interval[1]
        )
        sinr_linear = signal_linear / (noise_linear + interference_linear)
        weighted_exponentials += (
            segment_duration / duration
        ) * math.exp(-sinr_linear / beta_linear)
    effective_linear = -beta_linear * math.log(max(weighted_exponentials, 1e-300))
    return linear_to_db(effective_linear)


def _packet_error_rate(
    effective_sinr_db: float,
    packet_size_bytes: int,
    config: ReceiverModelConfig,
) -> float:
    exponent = (
        effective_sinr_db - config.decode_threshold_db
    ) / max(config.per_logistic_width_db, 1e-9)
    if exponent >= 50.0:
        reference_per = 0.0
    elif exponent <= -50.0:
        reference_per = 1.0
    else:
        reference_per = 1.0 / (1.0 + math.exp(exponent))
    length_scale = max(packet_size_bytes, 1) / max(config.per_reference_bytes, 1)
    return min(1.0, max(0.0, 1.0 - (1.0 - reference_per) ** length_scale))


def settle_receptions(
    transmissions: Iterable[Transmission],
    channel: Mapping[tuple[int, int], ChannelObservation],
    config: ReceiverModelConfig | None = None,
) -> list[ReceptionResult]:
    """Settle all intended receptions using cross-link interference evidence."""

    config = config or ReceiverModelConfig()
    packets = sorted(
        transmissions,
        key=lambda packet: (packet.tx_start_s, packet.packet_id),
    )
    tx_windows = {
        packet.packet_id: (
            packet.tx_start_s - max(0.0, config.pre_tx_switch_s),
            packet.tx_start_s + packet.duration_s,
        )
        for packet in packets
    }
    results: list[ReceptionResult] = []

    for desired in packets:
        observation = channel.get((desired.tx_id, desired.rx_id))
        if observation is None or not observation.available:
            rx_start = desired.tx_start_s + (
                observation.propagation_delay_s if observation is not None else 0.0
            )
            rx_end = rx_start + desired.duration_s
            results.append(
                ReceptionResult(
                    packet_id=desired.packet_id,
                    flow_id=desired.flow_id,
                    tx_id=(
                        desired.physical_tx_id
                        if desired.physical_tx_id is not None
                        else desired.tx_id
                    ),
                    rx_id=desired.rx_id,
                    tx_start_s=desired.tx_start_s,
                    rx_start_s=rx_start,
                    rx_end_s=rx_end,
                    success=False,
                    failure_reason="no_arrival",
                    nominal_snr_db=float("-inf"),
                    effective_sinr_db=float("-inf"),
                    packet_error_rate=1.0,
                    overlap_fraction=0.0,
                    interferer_count=0,
                    captured=False,
                    half_duplex_conflict=False,
                    end_to_end_delay_s=rx_end - desired.generation_time_s,
                    deadline_missed=True,
                    route_choice=desired.route_choice,
                )
            )
            continue

        desired_window = _window(desired, observation)
        interferers: list[tuple[tuple[float, float], float]] = []
        overlap_intervals: list[tuple[float, float]] = []
        strongest_interferer_db = float("-inf")
        for other in packets:
            if other.packet_id == desired.packet_id or other.tx_id == desired.tx_id:
                continue
            cross_observation = channel.get((other.tx_id, desired.rx_id))
            if cross_observation is None or not cross_observation.available:
                continue
            cross_window = _window(other, cross_observation)
            if _overlap(desired_window, cross_window) <= 0.0:
                continue
            interferers.append((cross_window, cross_observation.received_power_db))
            overlap_intervals.append(
                (
                    max(desired_window[0], cross_window[0]),
                    min(desired_window[1], cross_window[1]),
                )
            )
            strongest_interferer_db = max(
                strongest_interferer_db,
                cross_observation.received_power_db,
            )

        half_duplex_conflict = False
        if config.half_duplex:
            for other in packets:
                physical_tx = (
                    other.physical_tx_id
                    if other.physical_tx_id is not None
                    else other.tx_id
                )
                if physical_tx != desired.rx_id:
                    continue
                if _overlap(desired_window, tx_windows[other.packet_id]) > 0.0:
                    half_duplex_conflict = True
                    break

        duration = desired_window[1] - desired_window[0]
        overlap_fraction = min(
            1.0,
            _union_length(overlap_intervals) / max(duration, 1e-12),
        )
        nominal_snr_db = observation.received_power_db - observation.noise_power_db
        effective_sinr_db = _effective_sinr_db(
            desired_window,
            observation.received_power_db,
            observation.noise_power_db,
            interferers,
            config.eesm_beta_db,
        )
        captured = bool(interferers) and (
            observation.received_power_db - strongest_interferer_db
            >= config.capture_margin_db
        )
        packet_error_rate = _packet_error_rate(
            effective_sinr_db,
            desired.packet_size_bytes,
            config,
        )

        if config.mode == "window":
            success = not interferers and not half_duplex_conflict
        elif config.mode == "sinr_per":
            success = (
                not half_duplex_conflict
                and (
                    _stable_uniform(config.seed, desired.packet_id) >= packet_error_rate
                    if config.stochastic_per
                    else packet_error_rate < 0.5
                )
            )
        else:
            raise ValueError(f"Unsupported receiver mode: {config.mode}")

        if success:
            reason = "success_capture" if captured else "success"
        elif half_duplex_conflict:
            reason = "half_duplex_conflict"
        elif interferers and not captured:
            reason = "collision_capture_failed"
        elif effective_sinr_db < config.decode_threshold_db:
            reason = "low_sinr"
        else:
            reason = "per_drop"

        end_to_end_delay = desired_window[1] - desired.generation_time_s
        deadline_missed = (
            desired.deadline_s is not None
            and end_to_end_delay > desired.deadline_s
        )
        results.append(
            ReceptionResult(
                packet_id=desired.packet_id,
                flow_id=desired.flow_id,
                tx_id=(
                    desired.physical_tx_id
                    if desired.physical_tx_id is not None
                    else desired.tx_id
                ),
                rx_id=desired.rx_id,
                tx_start_s=desired.tx_start_s,
                rx_start_s=desired_window[0],
                rx_end_s=desired_window[1],
                success=success,
                failure_reason=reason,
                nominal_snr_db=nominal_snr_db,
                effective_sinr_db=effective_sinr_db,
                packet_error_rate=packet_error_rate,
                overlap_fraction=overlap_fraction,
                interferer_count=len(interferers),
                captured=captured,
                half_duplex_conflict=half_duplex_conflict,
                end_to_end_delay_s=end_to_end_delay,
                deadline_missed=deadline_missed,
                route_choice=desired.route_choice,
            )
        )
    return results
