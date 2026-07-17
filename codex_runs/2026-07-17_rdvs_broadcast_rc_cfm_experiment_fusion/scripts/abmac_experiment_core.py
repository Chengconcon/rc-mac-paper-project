#!/usr/bin/env python3
"""Shared mechanics for the AB-MAC-style RDVS-MAC evaluation matrix."""

from __future__ import annotations

import csv
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import numpy as np

RUN_ROOT = Path(__file__).resolve().parents[1]
SOURCE_RUN_ROOT = RUN_ROOT.parent / "2026-07-17_rdvs_broadcast_mechanism_aligned_performance_search"
sys.path.insert(0, str(RUN_ROOT / "scripts"))

from broadcast_packet_evaluator import evaluate_broadcast_frames, metrics_dict
from broadcast_scheduler import solve_heuristic, starts_for_cycle
from broadcast_transition_model import (
    BellhopArrivalDatabase,
    deterministic_transition_cost_matrix,
    formation_geometry,
    generate_compound_tail_residuals,
    generate_named_residuals,
    materialize_directed_links,
    transition_cost_matrix,
)
from broadcast_schedule_builder import (
    ScheduleState,
    build_schedule,
    gaussian_transition_costs,
)


STANDARD_METRICS = (
    "all_member_throughput_packets_per_s_per_node",
    "average_aoi_s",
    "scheduling_conflict_rate",
    "packet_delivery_ratio",
)


@dataclass(frozen=True)
class LinkSnapshot:
    nominal_s: np.ndarray
    windows_s: np.ndarray
    powers_db: np.ndarray


def load_config() -> dict[str, Any]:
    return json.loads(
        (RUN_ROOT / "configs" / "broadcast_experiment.json").read_text(
            encoding="utf-8"
        )
    )


def load_database() -> BellhopArrivalDatabase:
    return BellhopArrivalDatabase(
        SOURCE_RUN_ROOT
        / "source_inputs"
        / "bellhop"
        / "woa23_april_18n150e_native_arrivals.json"
    )


def link_snapshot(database: BellhopArrivalDatabase, node_count: int) -> LinkSnapshot:
    _, nominal, windows, powers = materialize_directed_links(
        database, formation_geometry(node_count)
    )
    return LinkSnapshot(nominal, windows, powers)


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"No rows supplied for {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def method_control_overhead_s(
    method: str, node_count: int, config: dict[str, Any]
) -> float:
    if method in {"Aloha", "Fixed-TDMA", "AST-TDMA scheduling core"}:
        return 0.0
    schedule_bytes = float(config["control_header_bytes"]) + node_count * float(
        config["schedule_item_bytes"]
    )
    if method.startswith("RDVS") or method in {
        "Empirical Differential",
        "RDVS Residual-Aware Order",
        "NSPP-style Gaussian scheduler",
        "Gaussian Differential",
        "Gaussian-Differential",
        "Marginal-Guard",
    }:
        schedule_bytes += (
            node_count
            * (node_count - 1)
            * float(config["residual_report_bytes"])
            / float(config["schedule_update_period"])
        )
    return 8.0 * schedule_bytes / float(config["control_rate_bps"])


def residual_trace(
    condition: str,
    frames: int,
    links: LinkSnapshot,
    seed: int,
    *,
    severity: float | None = None,
) -> np.ndarray:
    if severity is not None:
        return generate_compound_tail_residuals(
            severity, frames, links.nominal_s, links.windows_s, seed
        )
    return generate_named_residuals(
        condition, frames, links.nominal_s, links.windows_s, seed
    )


def protocol_schedule(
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


def aloha_timeline(
    node_count: int,
    frames: int,
    seed: int,
    config: dict[str, Any],
) -> tuple[list[np.ndarray], list[float]]:
    period = float(config.get("traffic_generation_period_s", config["aloha_attempt_period_s"]))
    duration = float(config["packet_duration_s"])
    backoff = float(config.get("aloha_backoff_window_s", period - duration))
    if period <= duration or backoff <= 0.0 or backoff > period - duration:
        raise ValueError("Aloha period/backoff does not fit one packet")
    rng = np.random.default_rng(seed)
    starts = [
        rng.uniform(0.0, backoff, size=node_count) for _ in range(frames)
    ]
    return starts, [period] * frames


def evaluate_protocol(
    *,
    method: str,
    condition: str,
    node_count: int,
    seed: int,
    frames: int,
    alpha: float,
    links: LinkSnapshot,
    history: np.ndarray,
    truth: np.ndarray,
    config: dict[str, Any],
    severity: float | None = None,
    collect_events: bool = False,
) -> tuple[dict[str, Any], list[dict[str, object]]]:
    if method == "Aloha":
        starts, cycles = aloha_timeline(node_count, frames, seed + 770003, config)
        schedule_runtime_ms = 0.0
        order = "contention"
        data_frame_s = float(config.get("traffic_generation_period_s", config["aloha_attempt_period_s"]))
    else:
        schedule = protocol_schedule(method, history, links, alpha, config)
        starts = [schedule.starts_s] * frames
        cycles = [schedule.cycle_length_s] * frames
        schedule_runtime_ms = schedule.runtime_ms
        order = "-".join(map(str, schedule.order))
        data_frame_s = schedule.cycle_length_s
    control = method_control_overhead_s(method, node_count, config)
    metrics, events = evaluate_broadcast_frames(
        method=method,
        starts_by_frame=starts,
        cycle_lengths_s=cycles,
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
        tail_severity=severity,
        apply_residual_power_penalty=False,
        per_logistic_width_db=float(config.get("per_logistic_width_db", 1.35)),
        generation_period_s=float(config["traffic_generation_period_s"]),
    )
    row = {
        "method": method,
        "condition": condition,
        "node_count": node_count,
        "seed": seed,
        "frames": frames,
        "alpha": alpha,
        "severity_eta": "" if severity is None else severity,
        "data_frame_length_s": data_frame_s,
        "control_overhead_s": control,
        "scheduler_runtime_ms": schedule_runtime_ms,
        "order": order,
        **metrics_dict(metrics),
    }
    return row, events


def evaluate_schedule_state(
    *,
    label: str,
    condition: str,
    node_count: int,
    seed: int,
    frames: int,
    alpha: float,
    links: LinkSnapshot,
    truth: np.ndarray,
    schedule: ScheduleState,
    config: dict[str, Any],
    control_overhead_s: float = 0.0,
    collect_events: bool = False,
) -> tuple[dict[str, Any], list[dict[str, object]]]:
    metrics, events = evaluate_broadcast_frames(
        method=label,
        starts_by_frame=[schedule.starts_s] * frames,
        cycle_lengths_s=[schedule.cycle_length_s] * frames,
        true_residuals_s=truth,
        nominal_delays_s=links.nominal_s,
        window_extensions_s=links.windows_s,
        receive_powers_db=links.powers_db,
        regime=condition,
        packet_duration_s=float(config["packet_duration_s"]),
        packet_size_bytes=int(config["packet_size_bytes"]),
        control_overhead_s=control_overhead_s,
        switch_time_s=float(config["switch_time_s"]),
        seed=seed,
        collect_events=collect_events,
        target_snr_db=float(config["target_snr_db"]),
        apply_residual_power_penalty=False,
        per_logistic_width_db=float(config.get("per_logistic_width_db", 1.35)),
        generation_period_s=float(config["traffic_generation_period_s"]),
    )
    return (
        {
            "method": label,
            "condition": condition,
            "node_count": node_count,
            "seed": seed,
            "frames": frames,
            "alpha": alpha,
            "data_frame_length_s": schedule.cycle_length_s,
            "control_overhead_s": control_overhead_s,
            "scheduler_runtime_ms": schedule.runtime_ms,
            "order": "-".join(map(str, schedule.order)),
            **metrics_dict(metrics),
        },
        events,
    )


def estimator_schedule(
    estimator: str,
    history: np.ndarray,
    links: LinkSnapshot,
    alpha: float,
    config: dict[str, Any],
    order: tuple[int, ...],
) -> ScheduleState:
    method = {
        "Deterministic Interval": "AST-TDMA scheduling core",
        "Marginal Quantile": "Marginal-Guard",
        "Gaussian Differential": "Gaussian-Differential",
        "Empirical Differential": "RDVS-MAC",
    }[estimator]
    return build_schedule(
        method,
        history,
        links.nominal_s,
        links.windows_s,
        alpha,
        config,
        order_override=order,
        control_overhead_s=method_control_overhead_s(method, links.nominal_s.shape[0], config),
    )


def empirical_costs(
    history: np.ndarray,
    links: LinkSnapshot,
    alpha: float,
    config: dict[str, Any],
) -> tuple[np.ndarray, np.ndarray]:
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
    return result.costs_s, result.residual_centers_s


def geometry_order(links: LinkSnapshot, config: dict[str, Any]) -> tuple[int, ...]:
    costs = deterministic_transition_cost_matrix(
        links.nominal_s,
        links.windows_s,
        float(config["packet_duration_s"]),
        float(config["switch_time_s"]),
    )
    return solve_heuristic(
        costs,
        links.nominal_s,
        candidate_limit=int(config["heuristic_candidate_limit"]),
        max_local_rounds=int(config["heuristic_local_rounds"]),
        control_overhead_s=method_control_overhead_s("AB-MAC scheduling core", links.nominal_s.shape[0], config),
    ).order


def order_schedule(
    variant: str,
    history: np.ndarray,
    links: LinkSnapshot,
    alpha: float,
    seed: int,
    config: dict[str, Any],
) -> ScheduleState:
    costs, centers = empirical_costs(history, links, alpha, config)
    node_count = links.nominal_s.shape[0]
    if variant == "Random Order":
        order = tuple(int(x) for x in np.random.default_rng(seed).permutation(node_count))
    elif variant == "Fixed-ID Order":
        order = tuple(range(node_count))
    elif variant == "AB-MAC Geometry Order":
        order = geometry_order(links, config)
    elif variant == "RDVS Residual-Aware Order":
        order = solve_heuristic(
            costs,
            links.nominal_s,
            candidate_limit=int(config["heuristic_candidate_limit"]),
            max_local_rounds=int(config["heuristic_local_rounds"]),
        ).order
    else:
        raise ValueError(f"Unknown order variant: {variant}")
    control = method_control_overhead_s("RDVS-MAC", node_count, config)
    starts, allocations, frame = starts_for_cycle(order, costs, control)
    return ScheduleState(
        variant,
        order,
        starts,
        frame,
        allocations,
        0.0,
        centers,
        0,
        history.shape[0],
        costs,
    )


def summarize(
    rows: list[dict[str, Any]], group_keys: Iterable[str], metrics: Iterable[str]
) -> list[dict[str, Any]]:
    keys = tuple(group_keys)
    groups: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
    for row in rows:
        groups.setdefault(tuple(row[key] for key in keys), []).append(row)
    output: list[dict[str, Any]] = []
    for group_index, (group, members) in enumerate(sorted(groups.items(), key=str)):
        record = dict(zip(keys, group))
        for metric_index, metric in enumerate(metrics):
            values = np.asarray([float(row[metric]) for row in members], dtype=float)
            values = values[np.isfinite(values)]
            if not values.size:
                record[f"mean_{metric}"] = float("nan")
                record[f"ci95_low_{metric}"] = float("nan")
                record[f"ci95_high_{metric}"] = float("nan")
                continue
            rng = np.random.default_rng(910000 + group_index * 101 + metric_index)
            samples = rng.choice(
                values,
                size=(10000, values.size),
                replace=True,
            ).mean(axis=1)
            low, high = np.quantile(samples, [0.025, 0.975])
            record[f"mean_{metric}"] = float(np.mean(values))
            record[f"ci95_low_{metric}"] = float(low)
            record[f"ci95_high_{metric}"] = float(high)
        record["realizations"] = len(members)
        output.append(record)
    return output
