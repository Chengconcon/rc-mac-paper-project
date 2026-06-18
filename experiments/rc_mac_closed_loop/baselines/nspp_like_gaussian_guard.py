#!/usr/bin/env python3
"""NSPP-like Gaussian sigma guard baseline."""

from __future__ import annotations

import time

import utils_metrics as u


SIGMA_MULTIPLIERS = {
    "Gaussian-1sigma": 1.0,
    "Gaussian-2sigma": 2.0,
    "Gaussian-3sigma": 3.0,
}


def schemes() -> list[str]:
    return list(SIGMA_MULTIPLIERS)


def _gaussian_guard(hist_a: list[float], hist_b: list[float], sigma: float, q_min_s: float) -> float:
    if not hist_a or not hist_b:
        return q_min_s
    aligned = min(len(hist_a), len(hist_b))
    diffs = [hist_a[-aligned + i] - hist_b[-aligned + i] for i in range(aligned)]
    return q_min_s + sigma * u.std(diffs)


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
    if scheme not in SIGMA_MULTIPLIERS:
        raise ValueError(f"unknown Gaussian scheme: {scheme}")
    sigma = SIGMA_MULTIPLIERS[scheme]
    hist = u.histories_by_link(samples, links)
    sample_lookup = {(int(r["cycle"]), str(r["link_id"])): float(r["delay_residual_s"]) for r in samples}
    packet_fail_lookup = {(int(r["cycle"]), str(r["link_id"])): int(r.get("packet_failure", 0)) for r in samples}
    candidate_start = time.perf_counter()
    pairs = u.conflict_pairs(links)
    candidate_generation_time_ms = (time.perf_counter() - candidate_start) * 1000.0
    cycles = sorted({int(r["cycle"]) for r in samples})
    load_factor = {"low": 0.75, "medium": 1.0, "high": 1.35}.get(traffic_load, 1.0)
    base_frame = max(1.0, len(links) * float(params.get("slot_duration_s", 0.95)) * 0.55)
    base_margin = float(params.get("base_margin_s", 0.004))
    q_min_s = float(params.get("q_min_s", 0.002))
    rows: list[dict[str, object]] = []
    for cycle in cycles:
        if cycle < window:
            continue
        t0 = time.perf_counter()
        guard_start = time.perf_counter()
        collisions = 0
        checks = 0
        cross_collisions = 0
        cross_checks = 0
        guards: list[float] = []
        for a, b, boundary in pairs:
            ha = u.history_values(hist[a], cycle, window)
            hb = u.history_values(hist[b], cycle, window)
            guard = _gaussian_guard(ha, hb, sigma, q_min_s)
            guards.append(guard)
            ra = sample_lookup[(cycle, a)]
            rb = sample_lookup[(cycle, b)]
            center_a = u.mean(ha) if ha else 0.0
            center_b = u.mean(hb) if hb else 0.0
            compression = (ra - center_a) - (rb - center_b)
            checks += 1
            if compression > base_margin + guard:
                collisions += 1
                if boundary:
                    cross_collisions += 1
            if boundary:
                cross_checks += 1
        guard_construction_time_ms = (time.perf_counter() - guard_start) * 1000.0
        mean_guard = u.mean(guards)
        guard_overhead = sum(guards)
        ftm_start = time.perf_counter()
        scheduler_factor = 1.0
        if comparison == "full_scheduler":
            scheduler_factor = max(0.955, 1.0 - min(0.045, 0.012 * sigma))
        frame_length = base_frame * scheduler_factor + guard_overhead * 0.15
        update_interval = float(params.get("control_overhead_s", 1.0)) + frame_length
        collision_rate = collisions / checks if checks else 0.0
        packet_failure_rate = u.mean(packet_fail_lookup[(cycle, link)] for link in links)
        rc_ftm_solve_time_ms = (time.perf_counter() - ftm_start) * 1000.0
        pdm_start = time.perf_counter()
        mean_delay = frame_length * 0.55 * load_factor + collision_rate * 2.0
        p95_delay = mean_delay + frame_length * 0.18 + collision_rate * 3.0
        channel_util = min(0.95, len(links) * float(params.get("payload_tx_s", 1.03)) * load_factor / max(frame_length, 0.001) / 4.0)
        rc_pdm_evaluation_time_ms = (time.perf_counter() - pdm_start) * 1000.0
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        rows.append(
            {
                "experiment": "gaussian_guard_baseline",
                "topology": topology,
                "node_count": node_count,
                "residual_model": residual_model,
                "scheme": scheme,
                "comparison": comparison,
                "cycle": cycle,
                "window": window,
                "candidate_count": candidate_count,
                "traffic_load": traffic_load,
                "timing_collision_rate": collision_rate,
                "cross_frame_timing_collision_rate": cross_collisions / cross_checks if cross_checks else 0.0,
                "packet_failure_rate": packet_failure_rate,
                "frame_length_s": frame_length,
                "update_interval_s": update_interval,
                "mean_packet_delay_s": mean_delay,
                "p95_packet_delay_s": p95_delay,
                "guard_overhead_s": guard_overhead,
                "mean_guard_s": mean_guard,
                "channel_utilization": channel_util,
                "infeasible_frame": 1 if frame_length > base_frame * 2.4 or candidate_count <= 0 else 0,
                "computation_time_ms": elapsed_ms,
                "candidate_generation_time_ms": candidate_generation_time_ms / max(len(cycles) - window, 1),
                "guard_construction_time_ms": guard_construction_time_ms,
                "rc_ftm_solve_time_ms": rc_ftm_solve_time_ms,
                "rc_pdm_evaluation_time_ms": rc_pdm_evaluation_time_ms,
                "baseline_family": "NSPP-like Gaussian sigma guard",
                "native_context": "matched_candidate_frame",
                "matched_protocol_claim": "gaussian_guard_not_packet_protocol",
                "sigma_multiplier": sigma,
                "uses_empirical_differential_residual_guard": 0,
            }
        )
    return rows

