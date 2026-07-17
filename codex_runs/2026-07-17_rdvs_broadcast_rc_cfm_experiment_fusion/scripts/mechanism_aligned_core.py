#!/usr/bin/env python3
"""Common execution core for mechanism-aligned RDVS-MAC experiments."""

from __future__ import annotations

import copy
import math
from typing import Any

import numpy as np

from abmac_experiment_core import (
    LinkSnapshot,
    aloha_timeline,
    method_control_overhead_s,
)
from broadcast_packet_evaluator import evaluate_broadcast_frames, metrics_dict
from broadcast_schedule_builder import ScheduleState, build_schedule
from broadcast_scheduler import solve_heuristic, starts_for_cycle
from broadcast_transition_model import (
    generate_compound_tail_residuals,
    generate_named_residuals,
    transition_cost_matrix,
)


MAIN_METHODS = (
    "Aloha",
    "Fixed-TDMA",
    "AST-TDMA scheduling core",
    "AB-MAC scheduling core",
    "NSPP-style Gaussian scheduler",
    "RDVS-MAC",
)


def configured(base: dict[str, Any], parameters: dict[str, Any] | None) -> dict[str, Any]:
    result = copy.deepcopy(base)
    if parameters:
        result.update(parameters)
    return result


def condition_trace(
    condition: str,
    frames: int,
    links: LinkSnapshot,
    seed: int,
) -> np.ndarray:
    if condition.startswith("Severity-"):
        severity = float(condition.split("-", 1)[1])
        return generate_compound_tail_residuals(
            severity,
            frames,
            links.nominal_s,
            links.windows_s,
            seed,
        )
    if condition.startswith("Order-Asymmetry-"):
        level = condition.rsplit("-", 1)[-1]
        strength = {"Low": 0.05, "Medium": 0.60, "High": 1.50}[level]
        rng = np.random.default_rng(seed)
        node_count = links.nominal_s.shape[0]
        values = np.full((frames, node_count, node_count), np.nan, dtype=float)
        hidden_order = tuple(range(0, node_count, 2)) + tuple(range(1, node_count, 2))
        successor = {
            left: hidden_order[(index + 1) % node_count]
            for index, left in enumerate(hidden_order)
        }
        for tx in range(node_count):
            for rx in range(node_count):
                if tx == rx:
                    continue
                base = rng.normal(0.0, 0.004, size=frames)
                if rx == successor[tx]:
                    values[:, tx, rx] = base
                    continue
                state = np.zeros(frames, dtype=bool)
                for index in range(1, frames):
                    state[index] = (
                        rng.random() >= 0.16
                        if state[index - 1]
                        else rng.random() < 0.09
                    )
                directed_scale = 0.020 + 0.004 * ((3 * tx + rx) % 5)
                values[:, tx, rx] = base + strength * state * rng.lognormal(
                    mean=np.log(directed_scale), sigma=0.38, size=frames
                )
        return values
    if condition == "E1-E6 Composite":
        pieces: list[np.ndarray] = []
        consumed = 0
        for index, name in enumerate(("E1", "E2", "E3", "E4", "E5", "E6")):
            count = frames - consumed if index == 5 else frames // 6
            pieces.append(
                generate_named_residuals(
                    name,
                    count,
                    links.nominal_s,
                    links.windows_s,
                    seed + 10007 * (index + 1),
                )
            )
            consumed += count
        return np.concatenate(pieces, axis=0)
    if condition != "Composite Representative":
        return generate_named_residuals(
            condition, frames, links.nominal_s, links.windows_s, seed
        )
    components = (
        ("Gaussian Model-Matched", 0.35),
        ("Common-Mode Dominant", 0.20),
        ("Skewed Late-Multipath", 0.25),
        ("Compound Persistent-NLOS", 0.20),
    )
    pieces: list[np.ndarray] = []
    consumed = 0
    for index, (name, weight) in enumerate(components):
        count = frames - consumed if index == len(components) - 1 else int(round(frames * weight))
        pieces.append(
            generate_named_residuals(
                name,
                count,
                links.nominal_s,
                links.windows_s,
                seed + 10007 * (index + 1),
            )
        )
        consumed += count
    return np.concatenate(pieces, axis=0)


def _sample_truth_at_origins(
    truth_grid: np.ndarray,
    origins_s: np.ndarray,
) -> np.ndarray:
    indices = np.clip(np.rint(origins_s).astype(int), 0, truth_grid.shape[0] - 1)
    return truth_grid[indices]


def _scheduled_timeline(
    schedule: ScheduleState,
    control_overhead_s: float,
    duration_s: float,
) -> tuple[list[np.ndarray], list[float], np.ndarray]:
    total_cycle = schedule.cycle_length_s + control_overhead_s
    frames = int(math.ceil(duration_s / total_cycle)) + 1
    starts = [schedule.starts_s] * frames
    lengths = [schedule.cycle_length_s] * frames
    origins = np.arange(frames, dtype=float) * total_cycle
    return starts, lengths, origins


def _aloha_timeline_for_duration(
    node_count: int,
    seed: int,
    config: dict[str, Any],
    duration_s: float,
) -> tuple[list[np.ndarray], list[float], np.ndarray]:
    period = float(config["traffic_generation_period_s"])
    frames = int(math.ceil(duration_s / period)) + 1
    starts, lengths = aloha_timeline(node_count, frames, seed + 770003, config)
    origins = np.arange(frames, dtype=float) * period
    return starts, lengths, origins


def build_protocol_schedule(
    method: str,
    history: np.ndarray,
    links: LinkSnapshot,
    alpha: float,
    config: dict[str, Any],
) -> ScheduleState:
    control = method_control_overhead_s(method, links.nominal_s.shape[0], config)
    return build_schedule(
        method,
        history,
        links.nominal_s,
        links.windows_s,
        alpha,
        config,
        control_overhead_s=control,
    )


def evaluate_static_protocol(
    *,
    method: str,
    condition: str,
    node_count: int,
    seed: int,
    alpha: float,
    links: LinkSnapshot,
    base_config: dict[str, Any],
    parameters: dict[str, Any] | None = None,
    duration_s: float | None = None,
    collect_events: bool = False,
) -> tuple[dict[str, Any], list[dict[str, object]]]:
    config = configured(base_config, parameters)
    duration = float(duration_s or config["evaluation_duration_s"])
    history_frames = int(config["history_frames"])
    history = condition_trace(condition, history_frames, links, seed + 1100003)
    truth_grid = condition_trace(
        condition,
        int(math.ceil(duration)) + 8,
        links,
        seed + 2200003,
    )
    if method == "Aloha":
        starts, frame_lengths, origins = _aloha_timeline_for_duration(
            node_count, seed, config, duration
        )
        control = 0.0
        data_frame = float(config["traffic_generation_period_s"])
        runtime_ms = 0.0
        order = "contention"
    else:
        schedule = build_protocol_schedule(method, history, links, alpha, config)
        control = method_control_overhead_s(method, node_count, config)
        starts, frame_lengths, origins = _scheduled_timeline(
            schedule, control, duration
        )
        data_frame = schedule.cycle_length_s
        runtime_ms = schedule.runtime_ms
        order = "-".join(map(str, schedule.order))
    truth = _sample_truth_at_origins(truth_grid, origins)
    metrics, events = evaluate_broadcast_frames(
        method=method,
        starts_by_frame=starts,
        cycle_lengths_s=frame_lengths,
        true_residuals_s=truth,
        nominal_delays_s=links.nominal_s,
        window_extensions_s=links.windows_s,
        receive_powers_db=links.powers_db,
        regime=condition,
        packet_duration_s=float(config["packet_duration_s"]),
        packet_size_bytes=int(config["packet_size_bytes"]),
        control_overhead_s=control,
        switch_time_s=float(config["switch_time_s"]),
        seed=seed,
        collect_events=collect_events,
        target_snr_db=float(config["target_snr_db"]),
        per_logistic_width_db=float(config.get("per_logistic_width_db", 1.35)),
        generation_period_s=float(config["traffic_generation_period_s"]),
        evaluation_duration_s=duration,
    )
    row: dict[str, Any] = {
        "method": method,
        "condition": condition,
        "node_count": node_count,
        "seed": seed,
        "alpha": alpha,
        "history_frames": history_frames,
        "minimum_transition_samples": int(config["minimum_transition_samples"]),
        "schedule_update_period": int(config["schedule_update_period"]),
        "fallback_margin_s": float(config["fallback_margin_s"]),
        "traffic_generation_period_s": float(config["traffic_generation_period_s"]),
        "data_frame_length_s": data_frame,
        "control_overhead_s": control,
        "scheduler_runtime_ms": runtime_ms,
        "order": order,
        **metrics_dict(metrics),
    }
    return row, events


def build_estimator_schedule(
    estimator: str,
    history: np.ndarray,
    links: LinkSnapshot,
    alpha: float,
    config: dict[str, Any],
) -> ScheduleState:
    method = {
        "Marginal": "Marginal-Guard",
        "Gaussian differential": "NSPP-style Gaussian scheduler",
        "Empirical differential": "RDVS-MAC",
    }[estimator]
    common_control = method_control_overhead_s(
        "RDVS-MAC", links.nominal_s.shape[0], config
    )
    return build_schedule(
        method,
        history,
        links.nominal_s,
        links.windows_s,
        alpha,
        config,
        control_overhead_s=common_control,
    )


def build_order_schedule(
    variant: str,
    history: np.ndarray,
    links: LinkSnapshot,
    alpha: float,
    config: dict[str, Any],
) -> ScheduleState:
    control = method_control_overhead_s("RDVS-MAC", links.nominal_s.shape[0], config)
    result = transition_cost_matrix(
        history,
        links.nominal_s,
        links.windows_s,
        float(config["packet_duration_s"]),
        float(config["switch_time_s"]),
        alpha,
        min_samples=int(config["minimum_transition_samples"]),
        fallback_margin_s=float(config["fallback_margin_s"]),
    )
    node_count = links.nominal_s.shape[0]
    if variant == "Random":
        order = tuple(
            int(value)
            for value in np.random.default_rng(
                int(np.nan_to_num(np.sum(history), nan=0.0) * 1e6) % (2**32)
            ).permutation(node_count)
        )
    elif variant == "Fixed-ID":
        order = tuple(range(node_count))
    elif variant == "Geometry":
        geometry_schedule = build_schedule(
            "AB-MAC scheduling core",
            history,
            links.nominal_s,
            links.windows_s,
            alpha,
            config,
            control_overhead_s=control,
        )
        order = geometry_schedule.order
    elif variant == "Residual-aware":
        order = solve_heuristic(
            result.costs_s,
            links.nominal_s,
            candidate_limit=int(config["heuristic_candidate_limit"]),
            max_local_rounds=int(config["heuristic_local_rounds"]),
            control_overhead_s=control,
        ).order
    else:
        raise ValueError(f"Unknown order variant: {variant}")
    starts, allocations, frame = starts_for_cycle(
        order, result.costs_s, control
    )
    return ScheduleState(
        variant,
        order,
        starts,
        frame,
        allocations,
        0.0,
        result.residual_centers_s,
        result.fallback_count,
        int(np.min(result.sample_counts[np.isfinite(result.costs_s)])),
        result.costs_s,
    )


def evaluate_schedule_static(
    *,
    label: str,
    condition: str,
    node_count: int,
    seed: int,
    alpha: float,
    links: LinkSnapshot,
    schedule: ScheduleState,
    base_config: dict[str, Any],
    parameters: dict[str, Any] | None = None,
    duration_s: float | None = None,
) -> dict[str, Any]:
    config = configured(base_config, parameters)
    duration = float(duration_s or config["evaluation_duration_s"])
    control = method_control_overhead_s("RDVS-MAC", node_count, config)
    starts, frame_lengths, origins = _scheduled_timeline(schedule, control, duration)
    truth_grid = condition_trace(
        condition,
        int(math.ceil(duration)) + 8,
        links,
        seed + 2200003,
    )
    truth = _sample_truth_at_origins(truth_grid, origins)
    metrics, _ = evaluate_broadcast_frames(
        method=label,
        starts_by_frame=starts,
        cycle_lengths_s=frame_lengths,
        true_residuals_s=truth,
        nominal_delays_s=links.nominal_s,
        window_extensions_s=links.windows_s,
        receive_powers_db=links.powers_db,
        regime=condition,
        packet_duration_s=float(config["packet_duration_s"]),
        packet_size_bytes=int(config["packet_size_bytes"]),
        control_overhead_s=control,
        switch_time_s=float(config["switch_time_s"]),
        seed=seed,
        target_snr_db=float(config["target_snr_db"]),
        per_logistic_width_db=float(config.get("per_logistic_width_db", 1.35)),
        generation_period_s=float(config["traffic_generation_period_s"]),
        evaluation_duration_s=duration,
    )
    return {
        "method": label,
        "condition": condition,
        "node_count": node_count,
        "seed": seed,
        "alpha": alpha,
        "data_frame_length_s": schedule.cycle_length_s,
        "control_overhead_s": control,
        "order": "-".join(map(str, schedule.order)),
        **metrics_dict(metrics),
    }
