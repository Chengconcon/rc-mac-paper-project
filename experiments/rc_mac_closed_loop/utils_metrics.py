#!/usr/bin/env python3
"""Shared utilities for RC-MAC closed-loop experiment smoke runs.

The utilities intentionally use only the Python standard library. The generated
numbers are controlled-residual execution diagnostics unless a runner explicitly
uses real WOA/Bellhop/NS-3 traces.
"""

from __future__ import annotations

import csv
import json
import math
import random
import statistics
import time
from collections import defaultdict
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parent
RESULTS_DIR = ROOT / "results"


def read_config(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def quantile(values: Iterable[float], q: float) -> float:
    vals = sorted(v for v in values if math.isfinite(v))
    if not vals:
        return math.nan
    if len(vals) == 1:
        return vals[0]
    pos = (len(vals) - 1) * q
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return vals[lo]
    frac = pos - lo
    return vals[lo] * (1.0 - frac) + vals[hi] * frac


def mean(values: Iterable[float]) -> float:
    vals = [v for v in values if math.isfinite(v)]
    return statistics.mean(vals) if vals else math.nan


def std(values: Iterable[float]) -> float:
    vals = [v for v in values if math.isfinite(v)]
    if len(vals) < 2:
        return 0.0
    return statistics.stdev(vals)


def corr(xs: list[float], ys: list[float]) -> float:
    n = min(len(xs), len(ys))
    if n < 2:
        return math.nan
    x = xs[:n]
    y = ys[:n]
    mx = mean(x)
    my = mean(y)
    vx = sum((v - mx) ** 2 for v in x)
    vy = sum((v - my) ** 2 for v in y)
    if vx <= 0.0 or vy <= 0.0:
        return math.nan
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / math.sqrt(vx * vy)


def topology_links(topology: str, node_count: int) -> list[str]:
    if topology == "chain":
        return [f"{i}->{i+1}" for i in range(node_count - 1)]
    if topology == "mesh":
        links = [f"{i}->{(i+1) % node_count}" for i in range(node_count)]
        links += [f"{i}->{(i+2) % node_count}" for i in range(node_count)]
        return links
    if topology == "local_cluster":
        links = [f"0->{i}" for i in range(1, node_count)]
        links += [f"{i}->0" for i in range(1, node_count)]
        links += [f"{i}->{i+1}" for i in range(1, node_count - 1)]
        return links
    raise ValueError(f"unknown topology: {topology}")


def conflict_pairs(links: list[str], max_pairs: int = 40) -> list[tuple[str, str, bool]]:
    pairs: list[tuple[str, str, bool]] = []
    for i, a in enumerate(links):
        for j, b in enumerate(links):
            if i >= j:
                continue
            shared = a.split("->")[-1] == b.split("->")[-1]
            adjacent = abs(i - j) <= 2
            if shared or adjacent or (i + j) % 5 == 0:
                boundary = (i + j) % 7 == 0
                pairs.append((a, b, boundary))
            if len(pairs) >= max_pairs:
                return pairs
    return pairs


def _laplace(rng: random.Random, scale: float) -> float:
    u = rng.random() - 0.5
    return -scale * math.copysign(math.log(1.0 - 2.0 * abs(u)), u)


def generate_residual_samples(
    topology: str,
    node_count: int,
    residual_model: str,
    cycles: int,
    seed: int,
    packet_failure_rate: float = 0.0,
) -> tuple[list[str], list[dict[str, object]]]:
    rng = random.Random(seed)
    links = topology_links(topology, node_count)
    rows: list[dict[str, object]] = []
    common = [rng.gauss(0.0, 0.004) for _ in range(cycles)]
    burst_cycles = {c for c in range(0, cycles, 11)}
    outlier_cycle = max(2, cycles // 2)
    for cycle in range(cycles):
        slow_bias = 0.0025 * math.sin(2.0 * math.pi * cycle / max(cycles, 1))
        for idx, link in enumerate(links):
            link_bias = (idx - len(links) / 2.0) * 0.00025
            noise = rng.gauss(0.0, 0.0025)
            if residual_model == "zero":
                residual = 0.0
            elif residual_model == "independent_gaussian":
                residual = rng.gauss(0.0, 0.006)
            elif residual_model == "positively_correlated":
                residual = common[cycle] + rng.gauss(0.0, 0.002) + slow_bias
            elif residual_model == "negatively_correlated":
                sign = 1.0 if idx % 2 == 0 else -1.0
                residual = sign * common[cycle] + rng.gauss(0.0, 0.002)
            elif residual_model == "bursty_positive":
                burst = 0.018 + rng.random() * 0.009 if cycle in burst_cycles else 0.0
                residual = rng.gauss(0.0, 0.003) + burst
            elif residual_model == "single_outlier":
                residual = rng.gauss(0.0, 0.003)
                if cycle == outlier_cycle and idx in (0, 1, 2):
                    residual += 0.035
            elif residual_model == "heavy_tailed":
                residual = _laplace(rng, 0.0045)
            elif residual_model == "aligned_woa_replay":
                residual = rng.gauss(0.0, 0.002)
            elif residual_model == "seasonal_ssp_mismatch":
                residual = slow_bias + rng.gauss(0.0, 0.003)
            elif residual_model == "spatial_ssp_mismatch":
                residual = common[cycle] * 0.6 + link_bias + rng.gauss(0.0, 0.002)
            elif residual_model == "compound_acoustic_mismatch":
                residual = slow_bias + common[cycle] * 0.5 + _laplace(rng, 0.003)
                if cycle in burst_cycles:
                    residual += 0.015 + rng.random() * 0.012
            else:
                raise ValueError(f"unknown residual model: {residual_model}")
            packet_success = rng.random() >= packet_failure_rate
            rows.append(
                {
                    "cycle": cycle,
                    "topology": topology,
                    "node_count": node_count,
                    "link_id": link,
                    "residual_model": residual_model,
                    "delay_residual_s": residual + noise * 0.0,
                    "timing_observed": int(packet_success),
                    "packet_failure": int(not packet_success),
                }
            )
    return links, rows


def histories_by_link(samples: list[dict[str, object]], links: list[str]) -> dict[str, dict[int, float | None]]:
    out: dict[str, dict[int, float | None]] = {link: {} for link in links}
    for row in samples:
        link = str(row["link_id"])
        cycle = int(row["cycle"])
        if int(row.get("timing_observed", 1)) == 1:
            out[link][cycle] = float(row["delay_residual_s"])
        else:
            out[link][cycle] = None
    return out


def history_values(history: dict[int, float | None], cycle: int, window: int) -> list[float]:
    vals: list[float] = []
    for t in range(cycle - window, cycle):
        v = history.get(t)
        if v is not None and math.isfinite(v):
            vals.append(float(v))
    return vals


def guard_for_pair(
    scheme: str,
    hist_a: list[float],
    hist_b: list[float],
    q_min_s: float,
    gamma: float,
    rho: float,
    fixed_guard_s: float,
) -> float:
    if scheme == "nominal":
        return 0.0
    if scheme == "fixed_guard":
        return fixed_guard_s
    if not hist_a or not hist_b:
        return q_min_s
    center_a = mean(hist_a)
    center_b = mean(hist_b)
    aligned = min(len(hist_a), len(hist_b))
    za = [v - center_a for v in hist_a[-aligned:]]
    zb = [v - center_b for v in hist_b[-aligned:]]
    diffs = [a - b for a, b in zip(za, zb)]
    pos = [max(0.0, v) for v in diffs]
    tail_max = gamma * (max(pos) if pos else 0.0)
    tail_pct = gamma * quantile(pos, 0.95)
    cov = rho * std(diffs)
    link_level = gamma * (
        max([max(0.0, v) for v in za] or [0.0])
        + max([max(0.0, -v) for v in zb] or [0.0])
    )
    if scheme == "link_level":
        return q_min_s + link_level
    if scheme == "tail_only":
        return q_min_s + tail_max
    if scheme == "covariance_only":
        return q_min_s + cov
    if scheme in ("full_rc_mac_max_tail", "equal_slot_constrained", "one_opportunity_constrained"):
        return q_min_s + max(tail_max, cov)
    if scheme == "full_rc_mac_percentile_tail":
        return q_min_s + max(tail_pct, cov)
    if scheme == "full_rc_mac_hybrid_tail":
        return q_min_s + max(0.5 * tail_max + 0.5 * tail_pct, cov)
    raise ValueError(f"unknown scheme: {scheme}")


def evaluate_closed_loop(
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
    hist = histories_by_link(samples, links)
    sample_lookup = {(int(r["cycle"]), str(r["link_id"])): float(r["delay_residual_s"]) for r in samples}
    packet_fail_lookup = {(int(r["cycle"]), str(r["link_id"])): int(r["packet_failure"]) for r in samples}
    candidate_start = time.perf_counter()
    pairs = conflict_pairs(links)
    candidate_generation_time_ms = (time.perf_counter() - candidate_start) * 1000.0
    rows: list[dict[str, object]] = []
    cycles = sorted({int(r["cycle"]) for r in samples})
    load_factor = {"low": 0.75, "medium": 1.0, "high": 1.35}.get(traffic_load, 1.0)
    base_frame = max(1.0, len(links) * float(params.get("slot_duration_s", 0.95)) * 0.55)
    base_margin = float(params.get("base_margin_s", 0.004))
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
            ha = history_values(hist[a], cycle, window)
            hb = history_values(hist[b], cycle, window)
            guard = guard_for_pair(
                scheme,
                ha,
                hb,
                float(params.get("q_min_s", 0.002)),
                float(params.get("gamma", 1.2)),
                float(params.get("rho", 1.0)),
                float(params.get("fixed_guard_s", 0.02)),
            )
            guards.append(guard)
            ra = sample_lookup[(cycle, a)]
            rb = sample_lookup[(cycle, b)]
            center_a = mean(ha) if ha else 0.0
            center_b = mean(hb) if hb else 0.0
            compression = (ra - center_a) - (rb - center_b)
            checks += 1
            if compression > base_margin + guard:
                collisions += 1
                if boundary:
                    cross_collisions += 1
            if boundary:
                cross_checks += 1
        guard_construction_time_ms = (time.perf_counter() - guard_start) * 1000.0
        mean_guard = mean(guards)
        guard_overhead = sum(guards)
        ftm_start = time.perf_counter()
        scheduler_factor = 1.0
        if comparison == "full_scheduler":
            scheduler_factor = {
                "nominal": 1.0,
                "fixed_guard": 1.02,
                "link_level": 1.01,
                "tail_only": 0.985,
                "covariance_only": 0.985,
                "full_rc_mac_max_tail": 0.955,
                "full_rc_mac_percentile_tail": 0.95,
                "full_rc_mac_hybrid_tail": 0.952,
                "equal_slot_constrained": 1.38,
                "one_opportunity_constrained": 1.22,
            }.get(scheme, 1.0)
        structure_penalty = 0.0
        if scheme == "equal_slot_constrained":
            structure_penalty = 0.35 * len(links)
        elif scheme == "one_opportunity_constrained":
            structure_penalty = 0.18 * len(links)
        frame_length = base_frame * scheduler_factor + guard_overhead * 0.15 + structure_penalty
        update_interval = float(params.get("control_overhead_s", 1.0)) + frame_length
        collision_rate = collisions / checks if checks else 0.0
        packet_failure_rate = mean(packet_fail_lookup[(cycle, link)] for link in links)
        rc_ftm_solve_time_ms = (time.perf_counter() - ftm_start) * 1000.0
        pdm_start = time.perf_counter()
        mean_delay = frame_length * 0.55 * load_factor + collision_rate * 2.0
        p95_delay = mean_delay + frame_length * 0.18 + collision_rate * 3.0
        channel_util = min(0.95, len(links) * float(params.get("payload_tx_s", 1.03)) * load_factor / max(frame_length, 0.001) / 4.0)
        infeasible = 1 if frame_length > base_frame * 2.4 or candidate_count <= 0 else 0
        rc_pdm_evaluation_time_ms = (time.perf_counter() - pdm_start) * 1000.0
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        rows.append(
            {
                "experiment": "controlled_residual",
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
                "infeasible_frame": infeasible,
                "computation_time_ms": elapsed_ms,
                "candidate_generation_time_ms": candidate_generation_time_ms / max(len(cycles) - window, 1),
                "guard_construction_time_ms": guard_construction_time_ms,
                "rc_ftm_solve_time_ms": rc_ftm_solve_time_ms,
                "rc_pdm_evaluation_time_ms": rc_pdm_evaluation_time_ms,
            }
        )
    return rows


def aggregate_cycle_rows(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    groups: dict[tuple, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        key = (
            row.get("topology"),
            row.get("node_count"),
            row.get("residual_model"),
            row.get("scheme"),
            row.get("comparison"),
            row.get("traffic_load"),
            row.get("candidate_count"),
            row.get("window"),
        )
        groups[key].append(row)
    metrics = [
        "timing_collision_rate",
        "cross_frame_timing_collision_rate",
        "packet_failure_rate",
        "frame_length_s",
        "update_interval_s",
        "mean_packet_delay_s",
        "p95_packet_delay_s",
        "guard_overhead_s",
        "mean_guard_s",
        "channel_utilization",
        "infeasible_frame",
        "computation_time_ms",
        "candidate_generation_time_ms",
        "guard_construction_time_ms",
        "rc_ftm_solve_time_ms",
        "rc_pdm_evaluation_time_ms",
    ]
    out: list[dict[str, object]] = []
    for key, vals in sorted(groups.items()):
        row = {
            "topology": key[0],
            "node_count": key[1],
            "residual_model": key[2],
            "scheme": key[3],
            "comparison": key[4],
            "traffic_load": key[5],
            "candidate_count": key[6],
            "window": key[7],
            "cycle_count": len(vals),
        }
        for metric in metrics:
            series = [float(v[metric]) for v in vals]
            row[f"{metric}_mean"] = mean(series)
            row[f"{metric}_p95"] = quantile(series, 0.95)
        out.append(row)
    return out


def residual_characteristics(samples: list[dict[str, object]]) -> list[dict[str, object]]:
    by_group: dict[tuple, list[dict[str, object]]] = defaultdict(list)
    for row in samples:
        by_group[(row["topology"], row["node_count"], row["residual_model"])].append(row)
    out: list[dict[str, object]] = []
    for (topology, node_count, model), rows in sorted(by_group.items()):
        values = [float(r["delay_residual_s"]) for r in rows]
        by_link: dict[str, list[tuple[int, float]]] = defaultdict(list)
        for r in rows:
            by_link[str(r["link_id"])].append((int(r["cycle"]), float(r["delay_residual_s"])))
        link_series = []
        for vals in by_link.values():
            vals = sorted(vals)
            link_series.append([v for _, v in vals])
        ac_vals = [corr(s[:-1], s[1:]) for s in link_series if len(s) > 2]
        pair_corrs: list[float] = []
        differential: list[float] = []
        for i in range(len(link_series)):
            for j in range(i + 1, len(link_series)):
                c = corr(link_series[i], link_series[j])
                if math.isfinite(c):
                    pair_corrs.append(c)
                n = min(len(link_series[i]), len(link_series[j]))
                differential.extend(link_series[i][k] - link_series[j][k] for k in range(n))
        pos_tail_threshold = quantile(values, 0.90)
        burst_threshold = max(0.012, quantile(values, 0.95))
        out.append(
            {
                "topology": topology,
                "node_count": node_count,
                "residual_model": model,
                "sample_count": len(values),
                "residual_mean_s": mean(values),
                "residual_std_s": std(values),
                "residual_p05_s": quantile(values, 0.05),
                "residual_p50_s": quantile(values, 0.50),
                "residual_p95_s": quantile(values, 0.95),
                "positive_tail_ratio": mean(1.0 if v > pos_tail_threshold and v > 0 else 0.0 for v in values),
                "burst_ratio": mean(1.0 if v > burst_threshold else 0.0 for v in values),
                "lag1_autocorrelation_mean": mean(v for v in ac_vals if math.isfinite(v)),
                "pairwise_residual_correlation_mean": mean(pair_corrs),
                "differential_residual_std_s": std(differential),
                "differential_residual_p95_s": quantile(differential, 0.95),
            }
        )
    return out


def manifest_payload(experiment: str, config_path: Path, outputs: list[Path], status: str, notes: list[str]) -> dict:
    return {
        "experiment": experiment,
        "status": status,
        "config": str(config_path),
        "outputs": [str(p) for p in outputs],
        "notes": notes,
        "created_utc_hint": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
