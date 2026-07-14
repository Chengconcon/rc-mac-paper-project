#!/usr/bin/env python3
"""Common fair-input mechanisms for the next packet-level cascade matrix.

Every MAC receives the same receiver-side residual history.  Baselines only
use the statistics their model assumes; DRR-RAFO uses empirical differential
residuals, ordering, and reuse selection.
"""

from __future__ import annotations

import math
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Iterator

import numpy as np

import scripts.v952_fair_nspp_full_drr_rafo_eval as v952
import scripts.v956_evidence_experiment_matrix as v956
from cascade_packet_evaluator import (
    BellhopEvidenceGrid,
    BellhopLinkEvidence,
    PacketFrameMetrics,
    effective_schedule_duration_s,
    evaluate_packet_frames,
)
from run_true_cascade_main_matrix import (
    EPSILON,
    METHODS,
    PACKET_DURATION_S,
    PACKET_SIZE_BYTES,
    RUNTIME_MS,
)


METHOD_ORDER = METHODS
HISTORY_LIMIT = 48
SCHEDULE_REFRESH_FRAMES = 4


@dataclass(frozen=True)
class MechanismCase:
    case_id: str
    label: str
    mechanism: str
    source_case: str
    snr_mean_db: float
    p_nlos: float
    multipath_excess_delay_spread: float

    def evaluator_condition(self) -> dict[str, Any]:
        return {
            "condition": self.case_id,
            "description": self.label,
            "snr_mean_db": self.snr_mean_db,
            "p_nlos": self.p_nlos,
            "multipath_excess_delay_spread": self.multipath_excess_delay_spread,
        }


# These cases are mechanism declarations, not an empirical occurrence model.
# Bellhop links supply nominal delay, receive power, and ray spread; the
# mechanism controls how that evidence evolves across frames.
MECHANISM_CASES = (
    MechanismCase("E1", "Stable", "stable", "VAL-01", 74.63, 0.015, 0.000),
    MechanismCase("E2", "Correlated Gaussian", "correlated_gaussian", "VAL-02", 74.56, 0.020, 0.004),
    MechanismCase("E3", "Independent Gaussian", "independent_gaussian", "VAL-03", 72.14, 0.040, 0.010),
    MechanismCase("E4", "Ray-switch mixture", "ray_mixture", "VAL-04", 75.17, 0.060, 0.030),
    MechanismCase("E5", "Stratified drift", "stratified_drift", "VAL-05", 72.61, 0.120, 0.020),
    MechanismCase("E6", "NLOS burst", "nlos_burst", "VAL-06", 68.73, 0.280, 0.055),
)
CASE_BY_ID = {case.case_id: case for case in MECHANISM_CASES}


@contextmanager
def packet_duration_context(duration_s: float) -> Iterator[None]:
    original = float(v956.base.PACKET_DURATION)
    v956.base.PACKET_DURATION = duration_s
    try:
        yield
    finally:
        v956.base.PACKET_DURATION = original


def source_snr_bounds() -> tuple[float, float]:
    values = [case.snr_mean_db for case in MECHANISM_CASES]
    return min(values), max(values)


def nominal_links(grid: BellhopEvidenceGrid, node_count: int) -> tuple[list[BellhopLinkEvidence], np.ndarray]:
    profiles = v956.network_profiles(node_count)
    links = grid.sample_many(np.asarray(profiles["distance_m"], dtype=float))
    delays = np.asarray([link.propagation_delay_s for link in links], dtype=float)
    return links, delays


def base_slot_duration(links: list[BellhopLinkEvidence]) -> float:
    spreads = np.asarray([link.multipath_spread_s for link in links], dtype=float)
    return float(PACKET_DURATION_S + np.quantile(spreads, 0.75))


def _markov_states(
    rng: np.random.Generator,
    frames: int,
    node_count: int,
    on_probability: float,
    persistence: float,
) -> np.ndarray:
    states = np.zeros((frames, node_count), dtype=bool)
    if frames == 0:
        return states
    states[0] = rng.random(node_count) < on_probability
    birth = on_probability * max(0.02, 1.0 - persistence)
    for frame in range(1, frames):
        keep = rng.random(node_count) < persistence
        starts = rng.random(node_count) < birth
        states[frame] = (states[frame - 1] & keep) | starts
    return states


def residual_trace(
    case: MechanismCase,
    links: list[BellhopLinkEvidence],
    frames: int,
    seed: int,
) -> np.ndarray:
    """Generate a receiver-side residual trace with a named physical mechanism."""

    rng = np.random.default_rng(seed + 1009 * int(case.case_id[1:]))
    node_count = len(links)
    index = np.arange(node_count, dtype=float)
    centered = index - np.mean(index)
    spread = np.asarray([link.multipath_spread_s for link in links], dtype=float)
    # The Bellhop arrival spread supplies node-specific late-ray separation.
    ray_offset = np.maximum(0.018, 0.46 * spread)
    base = rng.normal(0.0, 0.0013, size=(frames, node_count))

    if case.mechanism == "stable":
        common = rng.normal(0.0, 0.0012, size=(frames, 1))
        return base + common

    if case.mechanism == "correlated_gaussian":
        common = rng.normal(0.0, 0.0080, size=(frames, 1))
        local = rng.normal(0.0, 0.0015, size=(frames, node_count))
        return common + local

    if case.mechanism == "independent_gaussian":
        local = rng.normal(0.0, 0.0085, size=(frames, node_count))
        return base + local

    if case.mechanism == "ray_mixture":
        states = _markov_states(rng, frames, node_count, 0.22, 0.82)
        local = rng.normal(0.0, 0.0020, size=(frames, node_count))
        # A late-ray state is tied to the observed Bellhop spread rather than
        # a generic heavy-tail scalar.
        return base + local + states * ray_offset.reshape(1, -1)

    if case.mechanism == "stratified_drift":
        time = np.arange(frames, dtype=float).reshape(-1, 1)
        spatial = centered.reshape(1, -1) * 0.0030
        temporal = 0.010 * np.sin(2.0 * math.pi * time / 34.0)
        slow_drift = 0.00015 * time * (0.35 + index.reshape(1, -1) / max(node_count, 1))
        local = rng.normal(0.0, 0.0022, size=(frames, node_count))
        return base + spatial + temporal + slow_drift + local

    if case.mechanism == "nlos_burst":
        states = _markov_states(rng, frames, node_count, 0.26, 0.90)
        common_burst = _markov_states(rng, frames, 1, 0.18, 0.86)
        extra = rng.exponential(0.026, size=(frames, node_count))
        local = rng.normal(0.0, 0.0030, size=(frames, node_count))
        return base + local + states * (ray_offset.reshape(1, -1) + extra) + common_burst * 0.030

    raise ValueError(f"Unsupported mechanism {case.mechanism}")


def warmup_and_truth(
    case: MechanismCase,
    links: list[BellhopLinkEvidence],
    warmup_frames: int,
    test_frames: int,
    seed: int,
) -> tuple[np.ndarray, np.ndarray]:
    trace = residual_trace(case, links, warmup_frames + test_frames, seed)
    return trace[:warmup_frames], trace[warmup_frames:]


def calibration_guards(
    links: list[BellhopLinkEvidence],
    node_count: int,
    seed: int,
) -> dict[str, float]:
    stable = CASE_BY_ID["E1"]
    history, _ = warmup_and_truth(stable, links, HISTORY_LIMIT, 1, seed)
    pair_differences = [
        history[:, left] - history[:, right]
        for left in range(node_count)
        for right in range(node_count)
        if left != right
    ]
    stacked = np.concatenate(pair_differences)
    return {
        "fixed_guard_s": max(0.004, float(np.quantile(stacked, 0.99))),
        "pmac_guard_s": max(0.0025, float(np.quantile(stacked, 0.75))),
    }


def control_overhead(method: str, node_count: int) -> float:
    internal = "DiffGuard" if method == "DRR-RAFO" else method
    return float(v952.control_overhead(internal, node_count, RUNTIME_MS[method]))


def _starts_from_order(
    order: list[int],
    tau: np.ndarray,
    duration_s: float,
    guard_for_pair: Any,
) -> np.ndarray:
    starts = {order[0]: 0.0}
    for previous, current in zip(order[:-1], order[1:]):
        guard = float(guard_for_pair(previous, current))
        starts[current] = starts[previous] + max(
            0.012,
            duration_s + tau[previous] - tau[current] + guard,
        )
    return np.asarray([starts[index] for index in range(len(order))], dtype=float)


def receiver_window_overlap_risk(
    starts: np.ndarray,
    residual_history: np.ndarray,
    tau: np.ndarray,
    packet_duration_s: float,
    window_extension_s: np.ndarray,
) -> float:
    """Empirical receiver-window overlap for a candidate schedule.

    This evaluates actual receiver windows, rather than point arrivals. The
    extension contains the observed Bellhop ray spread and any current
    receiver-window expansion inferred from received arrivals.
    """

    arrivals = starts.reshape(1, -1) + tau.reshape(1, -1) + residual_history
    ends = arrivals + packet_duration_s + window_extension_s.reshape(1, -1)
    hits = 0
    pairs = 0
    for left in range(arrivals.shape[1]):
        for right in range(left + 1, arrivals.shape[1]):
            hit = (arrivals[:, left] < ends[:, right]) & (
                arrivals[:, right] < ends[:, left]
            )
            hits += int(np.sum(hit))
            pairs += len(hit)
    return hits / max(pairs, 1)


def fair_starts(
    method: str,
    history: np.ndarray,
    tau: np.ndarray,
    links: list[BellhopLinkEvidence],
    duration_s: float,
    condition: dict[str, Any],
    calibration: dict[str, float],
    seed: int,
    epsilon: float = EPSILON,
    drr_variant: str = "full",
    observed_window_excess_s: float | None = None,
) -> np.ndarray:
    """Build one schedule without passing environment truth to any baseline."""

    node_count = history.shape[1]
    with packet_duration_context(duration_s):
        if method == "ALOHA":
            rng = np.random.default_rng(seed)
            window = duration_s * (3.00 + 0.42 * node_count + 0.065 * node_count**2)
            starts = rng.uniform(0.0, window, size=node_count)
            rng.shuffle(starts)
            return starts.astype(float)

        if method == "Fixed-MAC":
            slot = duration_s + float(np.max(tau) - np.min(tau)) + calibration["fixed_guard_s"]
            return np.arange(node_count, dtype=float) * slot

        if method == "PMAC":
            order = list(np.argsort(tau))
            return _starts_from_order(
                order,
                tau,
                duration_s,
                lambda _left, _right: calibration["pmac_guard_s"],
            )

        if method == "NSPP-MAC":
            # NSPP receives the same observations but compresses them to one
            # Gaussian position-error scale, as required by its model.
            fitted_sigma_m = max(1.0, float(np.std(history)) * 1500.0)
            # The common packet waveform includes the nominal q75 Bellhop
            # arrival spread. NSPP does not use a per-link spread map, the
            # controlled excess spread, or empirical receiver-window risk.
            with packet_duration_context(duration_s):
                schedule = v956.base.schedule_guard_method(
                    "NSPP-MAC",
                    history,
                    epsilon,
                    tau,
                    order=list(np.argsort(tau)),
                    sigma_p=fitted_sigma_m,
                )
            return np.asarray(schedule["starts"], dtype=float)

        if method == "DRR-RAFO":
            # A receiver observes the complete accepted arrival window.  With
            # a q75 common base duration, the differential guard only needs
            # the per-link excess window of the preceding transmitter.
            spread = np.asarray(
                [link.multipath_spread_s for link in links],
                dtype=float,
            )
            common_spread = float(np.quantile(spread, 0.75))
            controlled_spread = (
                float(observed_window_excess_s)
                if observed_window_excess_s is not None
                else float(condition.get("multipath_excess_delay_spread", 0.0))
            )
            window_extension = spread + controlled_spread
            guard_history = history + (spread - common_spread).reshape(1, -1)
            drr_window_duration = PACKET_DURATION_S + common_spread + controlled_spread
            if drr_variant == "w/o residual-aware order":
                orders = [list(np.argsort(tau))]
            elif drr_variant == "w/o candidate-frame/reuse selection":
                orders = [v956.base.diff_order(guard_history, epsilon)]
            else:
                orders = v952.drr_rafo_candidate_orders(guard_history, tau, epsilon)
            best_starts: np.ndarray | None = None
            best_key: tuple[float, ...] | None = None
            with packet_duration_context(drr_window_duration):
                for order in orders:
                    guard_method = {
                        "w/o differential guard": "PropOnly",
                        "w/o adaptive slot": "FixedGuard",
                    }.get(drr_variant, "DiffGuard")
                    linear = v952.linear_guard_schedule(
                        guard_method,
                        guard_history,
                        epsilon,
                        tau,
                        order,
                        sigma_p=max(1.0, float(np.std(guard_history)) * 1500.0),
                    )
                    candidates = [linear]
                    if drr_variant != "w/o candidate-frame/reuse selection":
                        candidates.append(
                            v952.reuse_compacted_schedule(
                                linear,
                                guard_history,
                                tau,
                                epsilon,
                            )
                        )
                    for candidate in candidates:
                        starts = np.asarray(candidate["starts"], dtype=float)
                        overlap_risk = receiver_window_overlap_risk(
                            starts,
                            history,
                            tau,
                            PACKET_DURATION_S,
                            window_extension,
                        )
                        completion = float(
                            np.mean(
                                np.max(
                                    starts.reshape(1, -1)
                                    + tau.reshape(1, -1)
                                    + history
                                    + PACKET_DURATION_S
                                    + window_extension.reshape(1, -1),
                                    axis=1,
                                )
                            )
                        )
                        violation = max(0.0, overlap_risk - epsilon)
                        key = (
                            float(violation > 0.0),
                            violation,
                            completion,
                            float(candidate.get("guard_overhead", 0.0)),
                        )
                        if best_key is None or key < best_key:
                            best_key = key
                            best_starts = starts
            if best_starts is None:
                raise RuntimeError("No DRR-RAFO candidate schedule selected")
            return best_starts

    raise ValueError(method)


def aggregate_packet_metrics(
    frame_metrics: list[PacketFrameMetrics],
    node_count: int,
) -> dict[str, float]:
    success = sum(metric.original_delivery * node_count for metric in frame_metrics)
    interval_sum = sum(metric.update_interval_s for metric in frame_metrics)
    total = max(len(frame_metrics) * node_count, 1)
    return {
        "mean_pairwise_overlap_probability": float(np.mean([metric.mean_pairwise_overlap_probability for metric in frame_metrics])),
        "packet_interruption_rate": float(1.0 - success / total),
        "original_delivery": float(success / total),
        "update_interval_s": float(np.mean([metric.update_interval_s for metric in frame_metrics])),
        "reliable_throughput_bps": float(success * PACKET_SIZE_BYTES * 8.0 / max(interval_sum, 1e-9)),
        "frame_interrupted": float(np.mean([metric.frame_interrupted for metric in frame_metrics])),
        "collision_drop_rate": float(np.mean([metric.collision_drop_rate for metric in frame_metrics])),
        "low_sinr_drop_rate": float(np.mean([metric.low_sinr_drop_rate for metric in frame_metrics])),
        "per_drop_rate": float(np.mean([metric.per_drop_rate for metric in frame_metrics])),
        "capture_success_rate": float(np.mean([metric.capture_success_rate for metric in frame_metrics])),
    }


def evaluate_online_case(
    *,
    grid: BellhopEvidenceGrid,
    case: MechanismCase,
    method: str,
    node_count: int,
    seed: int,
    frames: int,
    feedback_mode: str = "fresh",
    collect_events: bool = False,
    epsilon: float = EPSILON,
    drr_variant: str = "full",
) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    """Evaluate a causal schedule trace under fresh or loss-observed history."""

    links, tau = nominal_links(grid, node_count)
    history, truth = warmup_and_truth(case, links, HISTORY_LIMIT, frames, seed)
    calibration = calibration_guards(links, node_count, seed + 71)
    duration_s = base_slot_duration(links)
    condition = case.evaluator_condition()
    snr_bounds = source_snr_bounds()
    state_age = np.zeros(node_count, dtype=int)
    last_observed = history[-1].copy()
    frame_metrics: list[PacketFrameMetrics] = []
    frame_rows: list[dict[str, Any]] = []
    event_rows: list[dict[str, Any]] = []
    starts: np.ndarray | None = None

    for frame_index, residual in enumerate(truth):
        if starts is None or frame_index % SCHEDULE_REFRESH_FRAMES == 0:
            starts = fair_starts(
                method,
                history,
                tau,
                links,
                duration_s,
                condition,
                calibration,
                seed + frame_index * 101,
                epsilon=epsilon,
                drr_variant=drr_variant,
            )
        metrics, events = evaluate_packet_frames(
            method=method,
            starts_for_frame=lambda _frame, current=starts: current,
            true_residuals_s=residual.reshape(1, -1),
            nominal_delays_s=tau,
            links=links,
            condition=condition,
            evidence_snr_bounds_db=snr_bounds,
            packet_duration_s=PACKET_DURATION_S,
            packet_size_bytes=PACKET_SIZE_BYTES,
            control_overhead_s=control_overhead(method, node_count),
            seed=seed + frame_index * 17,
            # Delivery outcomes are needed even when event rows are not
            # persisted because the causal feedback path updates per node.
            collect_event_rows=True,
        )
        frame_metrics.append(metrics)
        delivered = np.zeros(node_count, dtype=bool)
        for event in events:
            delivered[int(event["tx_id"]) - 1] = bool(event["success"])
            if collect_events:
                event_rows.append(
                    {
                        "case": case.case_id,
                        "method": method,
                        "seed": seed,
                        "frame_index": frame_index,
                        **event,
                    }
                )
        if feedback_mode == "fresh":
            observed = residual
            state_age[:] = 0
        elif feedback_mode == "loss_feedback":
            observed = np.where(delivered, residual, last_observed)
            state_age = np.where(delivered, 0, state_age + 1)
        else:
            raise ValueError(feedback_mode)
        last_observed = observed.copy()
        history = np.vstack([history, observed.reshape(1, -1)])[-HISTORY_LIMIT:]
        frame_rows.append(
            {
                "case": case.case_id,
                "method": method,
                "seed": seed,
                "frame_index": frame_index,
                "feedback_mode": feedback_mode,
                "mean_state_age_frames": float(np.mean(state_age)),
                "p95_state_age_frames": float(np.quantile(state_age, 0.95)),
                **metrics.__dict__,
            }
        )

    summary = {
        "case": case.case_id,
        "case_label": case.label,
        "mechanism": case.mechanism,
        "method": method,
        "node_count": node_count,
        "seed": seed,
        "frames": frames,
        "feedback_mode": feedback_mode,
        "epsilon": epsilon,
        "drr_variant": drr_variant,
        **aggregate_packet_metrics(frame_metrics, node_count),
        "mean_state_age_frames": float(np.mean([row["mean_state_age_frames"] for row in frame_rows])),
        "p95_state_age_frames": float(np.quantile([row["p95_state_age_frames"] for row in frame_rows], 0.95)),
    }
    return summary, frame_rows, event_rows
