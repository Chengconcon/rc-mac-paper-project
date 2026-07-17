#!/usr/bin/env python3
"""Residual-calibrated transition costs for one-hop formation broadcast."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np


@dataclass(frozen=True)
class DirectedLinkEvidence:
    tx: int
    rx: int
    range_m: float
    source_depth_m: float
    receiver_depth_m: float
    sampled_range_m: float
    sampled_source_depth_m: float
    sampled_receiver_depth_m: float
    nominal_delay_s: float
    received_power_db: float
    multipath_spread_s: float
    direct_ray_present: bool
    arrival_count: int


@dataclass(frozen=True)
class TransitionCostResult:
    costs_s: np.ndarray
    residual_centers_s: np.ndarray
    sample_counts: np.ndarray
    fallback_count: int


class BellhopArrivalDatabase:
    """Read-only sampler for the persisted WOA/Bellhop arrival grid."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        self.frequency_hz = float(payload["frequency_hz"])
        self.source_level_db = float(payload["source_level_db"])
        self.source_depths_m = np.asarray(payload["source_depths_m"], dtype=float)
        self.receiver_depths_m = np.asarray(payload["receiver_depths_m"], dtype=float)
        self.ranges_m = np.asarray(payload["ranges_m"], dtype=float)
        self._arrivals = payload["arrivals"]

    def sample(
        self,
        tx: int,
        rx: int,
        range_m: float,
        source_depth_m: float,
        receiver_depth_m: float,
    ) -> DirectedLinkEvidence:
        source_index = int(np.argmin(np.abs(self.source_depths_m - source_depth_m)))
        receiver_index = int(
            np.argmin(np.abs(self.receiver_depths_m - receiver_depth_m))
        )
        range_index = int(np.argmin(np.abs(self.ranges_m - range_m)))
        components = self._arrivals[source_index][receiver_index][range_index]
        if components:
            powers = np.asarray(
                [10.0 ** (float(item["amp_db"]) / 10.0) for item in components]
            )
            delays = np.asarray([float(item["delay_s"]) for item in components])
            nominal_delay = float(np.min(delays))
            received_power = float(10.0 * np.log10(np.sum(powers)))
            spread = float(np.max(delays) - np.min(delays))
            direct = any(
                int(item["sb"]) == 0 and int(item["bb"]) == 0
                for item in components
            )
        else:
            nominal_delay = float(range_m / 1500.0)
            received_power = -999.0
            spread = 0.0
            direct = False
        return DirectedLinkEvidence(
            tx=tx,
            rx=rx,
            range_m=float(range_m),
            source_depth_m=float(source_depth_m),
            receiver_depth_m=float(receiver_depth_m),
            sampled_range_m=float(self.ranges_m[range_index]),
            sampled_source_depth_m=float(self.source_depths_m[source_index]),
            sampled_receiver_depth_m=float(self.receiver_depths_m[receiver_index]),
            nominal_delay_s=nominal_delay,
            received_power_db=received_power,
            multipath_spread_s=spread,
            direct_ray_present=direct,
            arrival_count=len(components),
        )


def formation_geometry(node_count: int) -> np.ndarray:
    """Deterministic compact formation within the persisted Bellhop grid."""

    if node_count < 3:
        raise ValueError("Broadcast formation requires at least three members")
    angles = 2.0 * np.pi * np.arange(node_count, dtype=float) / node_count
    radial = 1250.0 + 180.0 * np.sin(3.0 * angles) + 90.0 * np.cos(5.0 * angles)
    x = radial * np.cos(angles)
    y = 0.78 * radial * np.sin(angles)
    depth_grid = np.asarray([500.0, 550.0, 600.0, 650.0, 700.0])
    depths = depth_grid[np.arange(node_count) % len(depth_grid)]
    return np.column_stack((x, y, depths))


def moving_formation_geometry(base_geometry: np.ndarray, cycle_index: int) -> np.ndarray:
    """Slow rotation and bounded deformation; geometry is fixed within a cycle."""

    geometry = np.asarray(base_geometry, dtype=float).copy()
    angle = 0.004 * float(cycle_index)
    rotation = np.asarray(
        [[math.cos(angle), -math.sin(angle)], [math.sin(angle), math.cos(angle)]]
    )
    geometry[:, :2] = geometry[:, :2] @ rotation.T
    node_phase = 2.0 * np.pi * np.arange(len(geometry)) / len(geometry)
    deformation = 1.0 + 0.025 * np.sin(
        2.0 * np.pi * cycle_index / 80.0 + node_phase
    )
    geometry[:, :2] *= deformation.reshape(-1, 1)
    geometry[:, 2] += 8.0 * np.sin(
        2.0 * np.pi * cycle_index / 96.0 + node_phase
    )
    return geometry


def materialize_directed_links(
    database: BellhopArrivalDatabase,
    geometry: np.ndarray,
) -> tuple[list[DirectedLinkEvidence], np.ndarray, np.ndarray, np.ndarray]:
    node_count = int(geometry.shape[0])
    nominal = np.full((node_count, node_count), np.nan, dtype=float)
    windows = np.full((node_count, node_count), np.nan, dtype=float)
    powers = np.full((node_count, node_count), np.nan, dtype=float)
    rows: list[DirectedLinkEvidence] = []
    for tx in range(node_count):
        for rx in range(node_count):
            if tx == rx:
                continue
            horizontal = float(np.linalg.norm(geometry[tx, :2] - geometry[rx, :2]))
            vertical = float(geometry[tx, 2] - geometry[rx, 2])
            distance = math.hypot(horizontal, vertical)
            link = database.sample(
                tx,
                rx,
                distance,
                float(geometry[tx, 2]),
                float(geometry[rx, 2]),
            )
            rows.append(link)
            nominal[tx, rx] = link.nominal_delay_s
            windows[tx, rx] = link.multipath_spread_s
            powers[tx, rx] = link.received_power_db
    expected = node_count * (node_count - 1)
    if len(rows) != expected or np.sum(np.isfinite(nominal)) != expected:
        raise RuntimeError("Directed Bellhop link materialization is incomplete")
    return rows, nominal, windows, powers


def _markov_states(
    rng: np.random.Generator,
    length: int,
    enter: float,
    leave: float,
    initial: bool = False,
) -> np.ndarray:
    states = np.zeros(length, dtype=bool)
    states[0] = initial
    for index in range(1, length):
        if states[index - 1]:
            states[index] = rng.random() >= leave
        else:
            states[index] = rng.random() < enter
    return states


def generate_link_residuals(
    regime: str,
    frames: int,
    nominal_s: np.ndarray,
    window_s: np.ndarray,
    seed: int,
) -> np.ndarray:
    """Generate physically bounded directed-link residual histories."""

    rng = np.random.default_rng(seed)
    node_count = nominal_s.shape[0]
    values = np.full((frames, node_count, node_count), np.nan, dtype=float)
    time = np.arange(frames, dtype=float)
    finite_windows = window_s[np.isfinite(window_s)]
    spread_scale = max(float(np.quantile(finite_windows, 0.75)), 0.004)
    finite_nominal = nominal_s[np.isfinite(nominal_s)]
    nominal_low = float(np.min(finite_nominal))
    nominal_span = max(float(np.max(finite_nominal)) - nominal_low, 1e-9)
    window_low = float(np.min(finite_windows))
    window_span = max(float(np.max(finite_windows)) - window_low, 1e-9)
    receiver_common = rng.normal(0.0, 0.0035, size=(frames, node_count))
    source_common = rng.normal(0.0, 0.0015, size=(frames, node_count))
    global_drift = 0.0025 * np.sin(2.0 * np.pi * time / 31.0)
    receiver_burst = np.zeros((frames, node_count), dtype=float)
    if regime == "E6":
        for rx in range(node_count):
            state = _markov_states(rng, frames, enter=0.06, leave=0.25)
            receiver_burst[:, rx] = state * rng.exponential(0.012, size=frames)

    for tx in range(node_count):
        for rx in range(node_count):
            if tx == rx:
                continue
            link_noise = rng.normal(0.0, 0.002, size=frames)
            if regime == "E1":
                trace = 0.35 * receiver_common[:, rx] + 0.4 * link_noise
            elif regime == "E2":
                # Receiver-common mismatch cancels in r_ik-r_jk.
                trace = 2.2 * receiver_common[:, rx] + 0.45 * link_noise
            elif regime == "E3":
                # A stationary, low-variance Gaussian condition keeps the
                # active receiver-window constraint stable.  This is the
                # model-matched operating region for Gaussian-Differential.
                trace = rng.normal(0.0, 0.0020, size=frames)
            elif regime == "E4":
                state = _markov_states(rng, frames, enter=0.10, leave=0.28)
                link_spread = max(float(window_s[tx, rx]), 0.004)
                late_ray = state * rng.lognormal(
                    mean=np.log(max(1.8 * link_spread, 0.010)), sigma=0.28, size=frames
                )
                trace = receiver_common[:, rx] + link_noise + late_ray
            elif regime == "E5":
                delay_position = (float(nominal_s[tx, rx]) - nominal_low) / nominal_span
                spread_position = (float(window_s[tx, rx]) - window_low) / window_span
                spatial = 0.003 * (delay_position - 0.5)
                slow_period = 37.0 + 12.0 * delay_position + 8.0 * spread_position
                slow = 0.004 * np.sin(
                    2.0 * np.pi * time / slow_period + np.pi * delay_position
                )
                trace = global_drift + spatial + slow + receiver_common[:, rx] + link_noise
            elif regime == "E6":
                state = _markov_states(rng, frames, enter=0.13, leave=0.12)
                excess = state * rng.exponential(
                    scale=max(2.6 * float(window_s[tx, rx]), 0.018), size=frames
                )
                trace = (
                    receiver_common[:, rx]
                    + source_common[:, tx]
                    + link_noise
                    + excess
                    + receiver_burst[:, rx]
                )
            else:
                raise ValueError(f"Unknown residual regime: {regime}")
            values[:, tx, rx] = trace
    return values


def generate_compound_tail_residuals(
    severity: float,
    frames: int,
    nominal_s: np.ndarray,
    window_s: np.ndarray,
    seed: int,
) -> np.ndarray:
    """Interpolate from Gaussian residuals to linked multipath/NLOS tails."""

    if not 0.0 <= severity <= 1.0:
        raise ValueError("severity must lie in [0,1]")
    rng = np.random.default_rng(seed)
    node_count = nominal_s.shape[0]
    values = np.full((frames, node_count, node_count), np.nan, dtype=float)
    time = np.arange(frames, dtype=float)
    finite_nominal = nominal_s[np.isfinite(nominal_s)]
    low = float(np.min(finite_nominal))
    span = max(float(np.max(finite_nominal)) - low, 1e-9)
    receiver_common = rng.normal(0.0, 0.0035, size=(frames, node_count))
    receiver_burst = np.zeros((frames, node_count), dtype=float)
    for rx in range(node_count):
        burst_state = _markov_states(
            rng,
            frames,
            enter=0.01 + 0.05 * severity,
            leave=0.35 - 0.10 * severity,
        )
        receiver_burst[:, rx] = burst_state * rng.exponential(
            0.003 + 0.010 * severity, size=frames
        )
    for tx in range(node_count):
        for rx in range(node_count):
            if tx == rx:
                continue
            link_spread = max(float(window_s[tx, rx]), 0.004)
            delay_position = (float(nominal_s[tx, rx]) - low) / span
            gaussian = rng.normal(0.0, 0.0075, size=frames)
            late_state = _markov_states(
                rng,
                frames,
                enter=0.02 + 0.08 * severity,
                leave=0.36 - 0.16 * severity,
            )
            late_ray = late_state * rng.lognormal(
                mean=np.log(max((0.5 + 1.5 * severity) * link_spread, 0.004)),
                sigma=0.18 + 0.18 * severity,
                size=frames,
            )
            nlos_state = _markov_states(
                rng,
                frames,
                enter=0.01 + 0.07 * severity,
                leave=0.40 - 0.20 * severity,
            )
            nlos_excess = nlos_state * rng.exponential(
                0.003 + severity * max(1.8 * link_spread, 0.012), size=frames
            )
            slow_drift = (
                severity
                * (0.001 + 0.003 * delay_position)
                * np.sin(2.0 * np.pi * time / (42.0 + 18.0 * delay_position))
            )
            compound = (
                0.7 * receiver_common[:, rx]
                + late_ray
                + nlos_excess
                + receiver_burst[:, rx]
                + slow_drift
            )
            values[:, tx, rx] = gaussian + severity * compound
    return values


NAMED_RESIDUAL_CONDITIONS = (
    "Baseline",
    "Common-Mode",
    "Gaussian",
    "Late-Multipath",
    "Persistent-NLOS",
    "Gaussian Model-Matched",
    "Common-Mode Dominant",
    "Skewed Late-Multipath",
    "Compound Persistent-NLOS",
)


def generate_mechanism_residuals(
    condition: str,
    frames: int,
    nominal_s: np.ndarray,
    window_s: np.ndarray,
    seed: int,
) -> np.ndarray:
    """Generate statistically diagnosed mechanism-isolation residuals.

    These conditions alter timing residuals only. The Bellhop link powers,
    packet duration, traffic process, and receiver model remain fixed.
    """

    rng = np.random.default_rng(seed)
    node_count = nominal_s.shape[0]
    values = np.full((frames, node_count, node_count), np.nan, dtype=float)
    time = np.arange(frames, dtype=float)
    receiver_common = rng.normal(0.0, 0.055, size=(frames, node_count))
    source_common = rng.normal(0.0, 0.006, size=(frames, node_count))
    slow_global = 0.012 * np.sin(2.0 * np.pi * time / 73.0)
    for tx in range(node_count):
        for rx in range(node_count):
            if tx == rx:
                continue
            if condition == "Gaussian Model-Matched":
                trace = rng.normal(0.0, 0.010, size=frames)
            elif condition == "Common-Mode Dominant":
                # More than 99% of raw variance is receiver-common before
                # taking paired differences; the independent term remains.
                trace = receiver_common[:, rx] + rng.normal(
                    0.0, 0.004, size=frames
                )
            elif condition == "Skewed Late-Multipath":
                late = rng.random(frames) < 0.10
                excess = late * rng.lognormal(
                    mean=np.log(max(0.045, 3.0 * float(window_s[tx, rx]))),
                    sigma=0.55,
                    size=frames,
                )
                trace = rng.normal(0.0, 0.004, size=frames) + excess
            elif condition == "Compound Persistent-NLOS":
                state = _markov_states(
                    rng,
                    frames,
                    enter=0.08 + 0.015 * ((tx + rx) % 3),
                    leave=0.10 + 0.02 * ((2 * tx + rx) % 3),
                )
                direction_scale = 0.020 + 0.007 * (
                    (3 * tx + 2 * rx) % 5
                )
                excess = state * rng.lognormal(
                    mean=np.log(direction_scale), sigma=0.45, size=frames
                )
                directed_drift = (
                    0.004 + 0.002 * ((tx - rx) % 4)
                ) * np.sin(2.0 * np.pi * time / (39.0 + 3.0 * tx) + 0.4 * rx)
                trace = (
                    0.35 * receiver_common[:, rx]
                    + source_common[:, tx]
                    + slow_global
                    + directed_drift
                    + rng.normal(0.0, 0.005, size=frames)
                    + excess
                )
            else:
                raise ValueError(f"Unknown mechanism condition: {condition}")
            values[:, tx, rx] = trace
    return values


def generate_named_residuals(
    condition: str,
    frames: int,
    nominal_s: np.ndarray,
    window_s: np.ndarray,
    seed: int,
) -> np.ndarray:
    """Generate one mechanism-isolation condition without changing link SNR."""

    if condition in {
        "Gaussian Model-Matched",
        "Common-Mode Dominant",
        "Skewed Late-Multipath",
        "Compound Persistent-NLOS",
    }:
        return generate_mechanism_residuals(
            condition, frames, nominal_s, window_s, seed
        )
    if condition in {"E1", "E2", "E3", "E4", "E5", "E6"}:
        return generate_link_residuals(
            condition, frames, nominal_s, window_s, seed
        )
    legacy_regime = {
        "Baseline": "E1",
        "Common-Mode": "E2",
        "Gaussian": "E3",
        "Late-Multipath": "E4",
        "Persistent-NLOS": "E6",
    }.get(condition)
    if legacy_regime is None:
        raise ValueError(f"Unknown residual condition: {condition}")
    return generate_link_residuals(
        legacy_regime, frames, nominal_s, window_s, seed
    )


def transition_required_samples(
    residual_history_s: np.ndarray,
    nominal_delay_s: np.ndarray,
    window_extension_s: np.ndarray,
    packet_duration_s: float,
    switch_time_s: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Return Y_ij,t samples and per-link residual centers."""

    history = np.asarray(residual_history_s, dtype=float)
    if history.ndim != 3 or history.shape[1] != history.shape[2]:
        raise ValueError("Residual history must have shape H x N x N")
    node_count = history.shape[1]
    centers = np.zeros((node_count, node_count), dtype=float)
    for tx in range(node_count):
        for rx in range(node_count):
            if tx != rx:
                finite = history[:, tx, rx][np.isfinite(history[:, tx, rx])]
                centers[tx, rx] = float(np.median(finite)) if finite.size else 0.0
    centered = history - centers.reshape(1, node_count, node_count)
    corrected = nominal_delay_s + centers
    return _required_samples_from_centered(
        centered,
        corrected,
        window_extension_s,
        packet_duration_s,
        switch_time_s,
    ), centers


def _required_samples_from_centered(
    centered: np.ndarray,
    corrected_delay_s: np.ndarray,
    window_extension_s: np.ndarray,
    packet_duration_s: float,
    switch_time_s: float,
) -> np.ndarray:
    node_count = centered.shape[1]
    samples = np.full((centered.shape[0], node_count, node_count), np.nan)
    base = packet_duration_s + switch_time_s
    for left in range(node_count):
        for right in range(node_count):
            if left == right:
                continue
            terms = [np.full(centered.shape[0], base)]
            half_duplex = (
                packet_duration_s
                + window_extension_s[left, right]
                + corrected_delay_s[left, right]
                + centered[:, left, right]
                + switch_time_s
            )
            terms.append(half_duplex)
            valid = np.isfinite(half_duplex)
            for receiver in range(node_count):
                if receiver in (left, right):
                    continue
                common_receiver = (
                    packet_duration_s
                    + window_extension_s[left, receiver]
                    + corrected_delay_s[left, receiver]
                    - corrected_delay_s[right, receiver]
                    + centered[:, left, receiver]
                    - centered[:, right, receiver]
                )
                terms.append(common_receiver)
                valid &= np.isfinite(common_receiver)
            edge_samples = np.nanmax(np.vstack(terms), axis=0)
            edge_samples[~valid] = np.nan
            samples[:, left, right] = edge_samples
    return samples


def transition_cost_matrix(
    residual_history_s: np.ndarray,
    nominal_delay_s: np.ndarray,
    window_extension_s: np.ndarray,
    packet_duration_s: float,
    switch_time_s: float,
    alpha: float,
    min_samples: int = 24,
    fallback_margin_s: float = 0.010,
) -> TransitionCostResult:
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must lie in (0,1)")
    samples, centers = transition_required_samples(
        residual_history_s,
        nominal_delay_s,
        window_extension_s,
        packet_duration_s,
        switch_time_s,
    )
    node_count = samples.shape[1]
    costs = np.full((node_count, node_count), np.inf)
    counts = np.zeros((node_count, node_count), dtype=int)
    all_finite = samples[np.isfinite(samples)]
    fallback = (
        float(np.quantile(all_finite, 1.0 - alpha) + fallback_margin_s)
        if all_finite.size
        else packet_duration_s + switch_time_s + fallback_margin_s
    )
    fallback_count = 0
    deterministic = deterministic_transition_cost_matrix(
        nominal_delay_s,
        window_extension_s,
        packet_duration_s,
        switch_time_s,
    )
    for left in range(node_count):
        for right in range(node_count):
            if left == right:
                continue
            edge_samples = samples[:, left, right]
            edge_samples = edge_samples[np.isfinite(edge_samples)]
            counts[left, right] = edge_samples.size
            if edge_samples.size < min_samples:
                costs[left, right] = max(deterministic[left, right], fallback)
                fallback_count += 1
            else:
                costs[left, right] = max(
                    packet_duration_s + switch_time_s,
                    float(np.quantile(edge_samples, 1.0 - alpha)),
                )
    return TransitionCostResult(costs, centers, counts, fallback_count)


def deterministic_transition_cost_matrix(
    nominal_delay_s: np.ndarray,
    window_extension_s: np.ndarray,
    packet_duration_s: float,
    switch_time_s: float,
) -> np.ndarray:
    node_count = nominal_delay_s.shape[0]
    zero_history = np.zeros((1, node_count, node_count), dtype=float)
    for node in range(node_count):
        zero_history[:, node, node] = np.nan
    samples, _ = transition_required_samples(
        zero_history,
        nominal_delay_s,
        window_extension_s,
        packet_duration_s,
        switch_time_s,
    )
    costs = samples[0]
    np.fill_diagonal(costs, np.inf)
    return costs


def marginal_transition_cost_matrix(
    residual_history_s: np.ndarray,
    nominal_delay_s: np.ndarray,
    window_extension_s: np.ndarray,
    packet_duration_s: float,
    switch_time_s: float,
    alpha: float,
    min_samples: int = 24,
    fallback_margin_s: float = 0.010,
) -> TransitionCostResult:
    """Protect marginal residual tails without exploiting paired differences."""

    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must lie in (0,1)")
    history = np.asarray(residual_history_s, dtype=float)
    node_count = history.shape[1]
    centers = np.zeros((node_count, node_count), dtype=float)
    centered = np.full_like(history, np.nan)
    for tx in range(node_count):
        for rx in range(node_count):
            if tx == rx:
                continue
            finite = history[:, tx, rx][np.isfinite(history[:, tx, rx])]
            if finite.size:
                centers[tx, rx] = float(np.median(finite))
                centered[:, tx, rx] = history[:, tx, rx] - centers[tx, rx]
    corrected = nominal_delay_s + centers
    deterministic = deterministic_transition_cost_matrix(
        corrected, window_extension_s, packet_duration_s, switch_time_s
    )
    costs = np.full((node_count, node_count), np.inf)
    counts = np.zeros((node_count, node_count), dtype=int)
    fallback_samples = transition_required_samples(
        history,
        nominal_delay_s,
        window_extension_s,
        packet_duration_s,
        switch_time_s,
    )[0]
    all_finite = fallback_samples[np.isfinite(fallback_samples)]
    fallback = (
        float(np.quantile(all_finite, 1.0 - alpha) + fallback_margin_s)
        if all_finite.size
        else packet_duration_s + switch_time_s + fallback_margin_s
    )
    fallback_count = 0
    marginal_tail = max(alpha / 2.0, 1e-6)
    for left in range(node_count):
        for right in range(node_count):
            if left == right:
                continue
            required_links = [(left, right)]
            for receiver in range(node_count):
                if receiver not in (left, right):
                    required_links.extend(((left, receiver), (right, receiver)))
            counts[left, right] = min(
                int(np.sum(np.isfinite(centered[:, tx, rx])))
                for tx, rx in required_links
            )
            if counts[left, right] < min_samples:
                costs[left, right] = max(deterministic[left, right], fallback)
                fallback_count += 1
                continue
            terms = [packet_duration_s + switch_time_s]
            half_tail = float(
                np.quantile(
                    centered[:, left, right][
                        np.isfinite(centered[:, left, right])
                    ],
                    1.0 - alpha,
                )
            )
            terms.append(
                packet_duration_s
                + window_extension_s[left, right]
                + corrected[left, right]
                + half_tail
                + switch_time_s
            )
            for receiver in range(node_count):
                if receiver in (left, right):
                    continue
                left_values = centered[:, left, receiver]
                right_values = centered[:, right, receiver]
                left_tail = float(
                    np.quantile(
                        left_values[np.isfinite(left_values)], 1.0 - marginal_tail
                    )
                )
                negative_right_tail = float(
                    np.quantile(
                        -right_values[np.isfinite(right_values)],
                        1.0 - marginal_tail,
                    )
                )
                terms.append(
                    packet_duration_s
                    + window_extension_s[left, receiver]
                    + corrected[left, receiver]
                    - corrected[right, receiver]
                    + left_tail
                    + negative_right_tail
                )
            costs[left, right] = max(terms)
    return TransitionCostResult(costs, centers, counts, fallback_count)


def actual_transition_violations(
    order: Iterable[int],
    edge_allocations_s: Iterable[float],
    test_residual_s: np.ndarray,
    calibration_centers_s: np.ndarray,
    nominal_delay_s: np.ndarray,
    window_extension_s: np.ndarray,
    packet_duration_s: float,
    switch_time_s: float,
) -> np.ndarray:
    order_tuple = tuple(int(node) for node in order)
    allocations = tuple(float(value) for value in edge_allocations_s)
    if len(order_tuple) != len(allocations):
        raise ValueError("One allocation is required for every cyclic edge")
    corrected = nominal_delay_s + calibration_centers_s
    centered_test = test_residual_s - calibration_centers_s.reshape(
        1, *calibration_centers_s.shape
    )
    actual_samples = _required_samples_from_centered(
        centered_test,
        corrected,
        window_extension_s,
        packet_duration_s,
        switch_time_s,
    )
    violations = np.zeros((test_residual_s.shape[0], len(order_tuple)), dtype=bool)
    for edge_index, left in enumerate(order_tuple):
        right = order_tuple[(edge_index + 1) % len(order_tuple)]
        violations[:, edge_index] = (
            actual_samples[:, left, right] > allocations[edge_index] + 1e-12
        )
    return violations


def all_directed_transition_violations(
    transition_costs_s: np.ndarray,
    test_residual_s: np.ndarray,
    calibration_centers_s: np.ndarray,
    nominal_delay_s: np.ndarray,
    window_extension_s: np.ndarray,
    packet_duration_s: float,
    switch_time_s: float,
) -> np.ndarray:
    """Return frame-by-edge violations for every ordered transmitter pair."""

    costs = np.asarray(transition_costs_s, dtype=float)
    node_count = nominal_delay_s.shape[0]
    if costs.shape != (node_count, node_count):
        raise ValueError("Transition-cost matrix must be N x N")
    corrected = nominal_delay_s + calibration_centers_s
    centered_test = test_residual_s - calibration_centers_s.reshape(
        1, *calibration_centers_s.shape
    )
    actual_samples = _required_samples_from_centered(
        centered_test,
        corrected,
        window_extension_s,
        packet_duration_s,
        switch_time_s,
    )
    violations = np.zeros_like(actual_samples, dtype=bool)
    for left in range(node_count):
        for right in range(node_count):
            if left != right:
                violations[:, left, right] = (
                    actual_samples[:, left, right] > costs[left, right] + 1e-12
                )
    return violations
