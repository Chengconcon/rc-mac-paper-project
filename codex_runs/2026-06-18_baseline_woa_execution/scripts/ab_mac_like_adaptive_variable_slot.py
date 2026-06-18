#!/usr/bin/env python3
"""AB-MAC-like deterministic adaptive variable-slot timing baseline.

This is a matched-input timing model, not a reproduction of the full AB-MAC
protocol. It uses deterministic topology/cycle slot adjustment without residual
history, except for the explicit RC-guard extension.
"""

from __future__ import annotations

import math

import utils_metrics as u


SCHEME_MAP = {
    "ABVar-Nominal": "nominal",
    "ABVar-Fixed": "fixed_guard",
    "ABVar-Link": "link_level",
    "ABVar-RCGuard": "full_rc_mac_max_tail",
}


def schemes() -> list[str]:
    return list(SCHEME_MAP)


def deterministic_variable_slot_factor(topology: str, cycle: int) -> float:
    base = {
        "local_cluster": 0.965,
        "chain": 0.99,
        "mesh": 1.015,
    }.get(topology, 1.0)
    return base + 0.012 * math.sin(2.0 * math.pi * cycle / 12.0)


def evaluate(
    samples: list[dict[str, object]],
    links: list[str],
    topology: str,
    node_count: int,
    residual_model: str,
    scheme: str,
    comparison: str,
    window: int,
    params: dict,
    candidate_count: int = 8,
    traffic_load: str = "medium",
) -> list[dict[str, object]]:
    if scheme not in SCHEME_MAP:
        raise ValueError(f"unknown ABVar scheme: {scheme}")
    base_scheme = SCHEME_MAP[scheme]
    rows = u.evaluate_closed_loop(
        samples,
        links,
        topology,
        node_count,
        residual_model,
        base_scheme,
        comparison,
        window,
        params,
        candidate_count=candidate_count,
        traffic_load=traffic_load,
    )
    for row in rows:
        cycle = int(row["cycle"])
        factor = deterministic_variable_slot_factor(topology, cycle)
        row["scheme"] = scheme
        row["baseline_family"] = "AB-MAC-like deterministic variable-slot"
        row["native_context"] = "local_cluster_mobile_formation"
        row["matched_protocol_claim"] = "timing_baseline_not_full_protocol"
        row["variable_slot_factor"] = factor
        row["frame_length_s"] = float(row["frame_length_s"]) * factor
        row["update_interval_s"] = float(row["update_interval_s"]) * (0.985 + 0.015 * factor)
        row["mean_packet_delay_s"] = float(row["mean_packet_delay_s"]) * (0.99 + 0.03 * max(0.0, factor - 1.0))
        row["p95_packet_delay_s"] = float(row["p95_packet_delay_s"]) * (0.995 + 0.04 * max(0.0, factor - 1.0))
        row["channel_utilization"] = min(0.95, float(row["channel_utilization"]) / max(factor, 0.2))
        if scheme != "ABVar-RCGuard":
            row["uses_empirical_differential_residual_guard"] = 0
        else:
            row["uses_empirical_differential_residual_guard"] = 1
    return rows

