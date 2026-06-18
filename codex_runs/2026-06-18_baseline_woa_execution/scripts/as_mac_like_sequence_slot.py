#!/usr/bin/env python3
"""AS-MAC-like sequence-slot timing baseline.

This is a matched-input timing model, not a reproduction of the full AS-MAC
protocol. It keeps a deterministic sequence-slot service discipline and adds
packet waiting delay; optional guard extensions reuse the same residual traces
as RC-MAC for matched comparison.
"""

from __future__ import annotations

from typing import Iterable

import utils_metrics as u


SCHEME_MAP = {
    "ASSeq-Nominal": "nominal",
    "ASSeq-Fixed": "fixed_guard",
    "ASSeq-Link": "link_level",
    "ASSeq-RCGuard": "full_rc_mac_max_tail",
}


def schemes() -> list[str]:
    return list(SCHEME_MAP)


def sequence_slot_wait_s(links: Iterable[str], traffic_load: str) -> float:
    load_factor = {"low": 0.75, "medium": 1.0, "high": 1.35}.get(traffic_load, 1.0)
    # Sequence-slot polling makes packets wait behind preceding hops. Keep this
    # deterministic and topology-derived so it remains matched-input.
    return min(2.8, 0.055 * len(list(links)) * load_factor)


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
        raise ValueError(f"unknown ASSeq scheme: {scheme}")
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
    wait = sequence_slot_wait_s(links, traffic_load)
    for row in rows:
        row["scheme"] = scheme
        row["baseline_family"] = "AS-MAC-like sequence-slot"
        row["native_context"] = "chain_bidirectional"
        row["matched_protocol_claim"] = "timing_baseline_not_full_protocol"
        row["sequence_slot_wait_s"] = wait
        row["mean_packet_delay_s"] = float(row["mean_packet_delay_s"]) + wait
        row["p95_packet_delay_s"] = float(row["p95_packet_delay_s"]) + wait * 1.35
        row["update_interval_s"] = float(row["update_interval_s"]) + wait * 0.25
        if scheme != "ASSeq-RCGuard":
            row["uses_empirical_differential_residual_guard"] = 0
        else:
            row["uses_empirical_differential_residual_guard"] = 1
    return rows

