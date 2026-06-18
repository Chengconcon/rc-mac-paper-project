#!/usr/bin/env python3
"""Pilot RC-MAC guard and timing evaluator.

This helper consumes the pilot cycle trace produced by rc_mac_trace_adapter.py
and generates schedule/guard/metric traces for internal validation.

It is deliberately scoped as a pilot evaluator, not the final experiment engine.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import time
from collections import defaultdict
from pathlib import Path
from statistics import mean, median, pstdev


BASELINES = [
    "nominal",
    "fixed_guard",
    "link_level",
    "tail_only",
    "covariance_only",
    "full_rc_mac",
    "full_rc_mac_equal_slot",
    "full_rc_mac_one_opportunity",
]


def parse_float(value: object, default: float = math.nan) -> float:
    if value is None:
        return default
    text = str(value).strip()
    if not text:
        return default
    try:
        return float(text)
    except ValueError:
        return default


def parse_int(value: object, default: int = 0) -> int:
    if value is None:
        return default
    text = str(value).strip()
    if not text:
        return default
    try:
        return int(float(text))
    except ValueError:
        return default


def finite(values: list[float]) -> list[float]:
    return [v for v in values if math.isfinite(v)]


def quantile(values: list[float], q: float) -> float:
    vals = sorted(finite(values))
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


def summarize(values: list[float]) -> dict[str, float | int]:
    vals = finite(values)
    if not vals:
        return {"mean": math.nan, "p50": math.nan, "p95": math.nan, "max": math.nan, "count": 0}
    return {
        "mean": mean(vals),
        "p50": median(vals),
        "p95": quantile(vals, 0.95),
        "max": max(vals),
        "count": len(vals),
    }


def load_cycle_trace(path: Path) -> dict[int, dict[str, dict[str, object]]]:
    by_cycle: dict[int, dict[str, dict[str, object]]] = defaultdict(dict)
    with path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            cycle_id = parse_int(row.get("cycle_id"), default=-1)
            link_id = str(row.get("link_id", ""))
            if cycle_id < 0 or not link_id:
                continue
            by_cycle[cycle_id][link_id] = {
                "cycle_id": cycle_id,
                "link_id": link_id,
                "tx_id": parse_int(row.get("tx_id")),
                "rx_id": parse_int(row.get("rx_id")),
                "nominal_delay_s": parse_float(row.get("nominal_delay_s")),
                "timing_observation_s": parse_float(row.get("timing_observation_s")),
                "delay_residual_s": parse_float(row.get("delay_residual_s")),
                "snr_db": parse_float(row.get("snr_db")),
                "is_nlos": parse_int(row.get("is_nlos")),
                "multipath_count": parse_int(row.get("multipath_count")),
            }
    return dict(sorted(by_cycle.items()))


def conflicts(left: dict[str, object], right: dict[str, object]) -> bool:
    if left["link_id"] == right["link_id"]:
        return False
    ltx, lrx = int(left["tx_id"]), int(left["rx_id"])
    rtx, rrx = int(right["tx_id"]), int(right["rx_id"])
    return bool(
        ltx == rtx
        or lrx == rrx
        or ltx == rrx
        or lrx == rtx
    )


def build_reusable_slots(opps: list[dict[str, object]]) -> list[list[str]]:
    slots: list[list[str]] = []
    by_id = {str(o["link_id"]): o for o in opps}
    for opp in sorted(opps, key=lambda item: str(item["link_id"])):
        opp_id = str(opp["link_id"])
        placed = False
        for slot in slots:
            if all(not conflicts(opp, by_id[existing]) for existing in slot):
                slot.append(opp_id)
                placed = True
                break
        if not placed:
            slots.append([opp_id])
    return slots


def residual_history(
    cycles: dict[int, dict[str, dict[str, object]]],
    cycle_id: int,
    link_id: str,
    window: int,
) -> list[float]:
    vals: list[float] = []
    for t in range(cycle_id - window, cycle_id):
        row = cycles.get(t, {}).get(link_id)
        if not row:
            continue
        value = float(row["delay_residual_s"])
        if math.isfinite(value):
            vals.append(value)
    return vals


def residual_center(history: list[float]) -> float:
    vals = finite(history)
    return mean(vals) if vals else 0.0


def sample_cov(left: list[float], right: list[float]) -> float:
    n = min(len(left), len(right))
    if n < 2:
        return 0.0
    lvals = left[-n:]
    rvals = right[-n:]
    lm = mean(lvals)
    rm = mean(rvals)
    return sum((a - lm) * (b - rm) for a, b in zip(lvals, rvals)) / (n - 1)


def sample_var(values: list[float]) -> float:
    vals = finite(values)
    if len(vals) < 2:
        return 0.0
    m = mean(vals)
    return sum((v - m) ** 2 for v in vals) / (len(vals) - 1)


def guard_value(
    baseline: str,
    left_id: str,
    right_id: str,
    histories: dict[str, list[float]],
    centers: dict[str, float],
    q_min: float,
    gamma: float,
    rho: float,
    fixed_guard_s: float,
) -> tuple[float, float, float, bool]:
    if baseline == "nominal":
        return 0.0, 0.0, 0.0, False
    if baseline == "fixed_guard":
        return fixed_guard_s, 0.0, fixed_guard_s, False

    left = histories.get(left_id, [])
    right = histories.get(right_id, [])
    lc = centers.get(left_id, 0.0)
    rc = centers.get(right_id, 0.0)

    if not left or not right:
        return q_min + fixed_guard_s, 0.0, q_min + fixed_guard_s, True

    if baseline == "link_level":
        left_tail = max([v - lc for v in left] + [0.0])
        right_negative_tail = max([rc - v for v in right] + [0.0])
        q_tail = gamma * (left_tail + right_negative_tail)
        q_final = q_min + q_tail
        return q_tail, 0.0, q_final, False

    n = min(len(left), len(right))
    if n < 2:
        return q_min + fixed_guard_s, 0.0, q_min + fixed_guard_s, True
    lvals = left[-n:]
    rvals = right[-n:]
    z = [(a - lc) - (b - rc) for a, b in zip(lvals, rvals)]
    q_tail = gamma * max([max(v, 0.0) for v in z] + [0.0])
    var = max(sample_var(lvals) + sample_var(rvals) - 2.0 * sample_cov(lvals, rvals), 0.0)
    q_cov = rho * math.sqrt(var)

    if baseline == "tail_only":
        return q_tail, 0.0, q_min + q_tail, False
    if baseline == "covariance_only":
        return 0.0, q_cov, q_min + q_cov, False
    return q_tail, q_cov, q_min + max(q_tail, q_cov), False


def compute_pair_matrices(
    slots: list[list[str]],
    opp_by_id: dict[str, dict[str, object]],
    tilde_delay: dict[str, float],
    guard: dict[tuple[str, str], float],
    tx_duration_s: float,
) -> list[list[float]]:
    m = len(slots)
    sep = [[0.0 for _ in range(m)] for _ in range(m)]
    for i, left_slot in enumerate(slots):
        for j, right_slot in enumerate(slots):
            if i == j:
                continue
            required = 0.0
            for left_id in left_slot:
                for right_id in right_slot:
                    if not conflicts(opp_by_id[left_id], opp_by_id[right_id]):
                        continue
                    rhs = (
                        tx_duration_s
                        + guard.get((left_id, right_id), 0.0)
                        + tilde_delay[left_id]
                        - tilde_delay[right_id]
                    )
                    required = max(required, rhs)
            sep[i][j] = max(required, 0.0)
    return sep


def schedule_variable_slots(
    slots: list[list[str]],
    sep: list[list[float]],
    tx_duration_s: float,
) -> tuple[list[float], float]:
    m = len(slots)
    if m == 0:
        return [], 0.0
    starts = [0.0 for _ in range(m)]
    slot_min = [tx_duration_s if slot else 0.0 for slot in slots]
    for j in range(1, m):
        starts[j] = max(starts[j], starts[j - 1] + slot_min[j - 1])
        for i in range(j):
            starts[j] = max(starts[j], starts[i] + sep[i][j])
    frame_length = starts[-1] + slot_min[-1]
    for i in range(m):
        for j in range(m):
            if i == j:
                continue
            if j <= i:
                frame_length = max(frame_length, starts[i] - starts[j] + sep[i][j])
    return starts, frame_length


def schedule_equal_slots(
    slots: list[list[str]],
    sep: list[list[float]],
    tx_duration_s: float,
) -> tuple[list[float], float]:
    m = len(slots)
    if m == 0:
        return [], 0.0
    tau = tx_duration_s
    for i in range(m):
        for j in range(m):
            if i == j:
                continue
            distance = (j - i) % m
            if distance == 0:
                continue
            tau = max(tau, sep[i][j] / distance)
    starts = [i * tau for i in range(m)]
    return starts, m * tau


def evaluate_collisions(
    slots: list[list[str]],
    starts: list[float],
    frame_length: float,
    opp_by_id: dict[str, dict[str, object]],
    tx_duration_s: float,
) -> tuple[int, int, int, int]:
    slot_index = {opp_id: idx for idx, slot in enumerate(slots) for opp_id in slot}
    opp_ids = sorted(slot_index)
    collisions = 0
    checks = 0
    cross_collisions = 0
    cross_checks = 0
    for left_id in opp_ids:
        for right_id in opp_ids:
            if left_id == right_id:
                continue
            left = opp_by_id[left_id]
            right = opp_by_id[right_id]
            if not conflicts(left, right):
                continue
            i = slot_index[left_id]
            j = slot_index[right_id]
            if i == j:
                continue
            checks += 1
            wraps = j <= i
            if wraps:
                cross_checks += 1
            delta = starts[j] - starts[i] if j > i else frame_length - starts[i] + starts[j]
            interval = (
                delta
                + float(right["timing_observation_s"])
                - float(left["timing_observation_s"])
                - tx_duration_s
            )
            if interval < 0:
                collisions += 1
                if wraps:
                    cross_collisions += 1
    return collisions, checks, cross_collisions, cross_checks


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0].keys()) if rows else []
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def evaluate_cycle(
    cycles: dict[int, dict[str, dict[str, object]]],
    cycle_id: int,
    baseline: str,
    window: int,
    tx_duration_s: float,
    q_min: float,
    gamma: float,
    rho: float,
    fixed_guard_s: float,
    control_overhead_s: float,
    emit_traces: bool = True,
) -> tuple[dict[str, object], list[dict[str, object]], list[dict[str, object]]]:
    opp_by_id = cycles[cycle_id]
    opps = list(opp_by_id.values())
    if baseline == "full_rc_mac_one_opportunity":
        slots = [[str(opp["link_id"])] for opp in sorted(opps, key=lambda item: str(item["link_id"]))]
        guard_baseline = "full_rc_mac"
    else:
        slots = build_reusable_slots(opps)
        guard_baseline = "full_rc_mac" if baseline == "full_rc_mac_equal_slot" else baseline

    histories = {
        link_id: residual_history(cycles, cycle_id, link_id, window)
        for link_id in opp_by_id
    }
    centers = {link_id: residual_center(vals) for link_id, vals in histories.items()}

    tilde_delay: dict[str, float] = {}
    for link_id, opp in opp_by_id.items():
        nominal = float(opp["nominal_delay_s"])
        if guard_baseline in {"nominal", "fixed_guard"}:
            tilde_delay[link_id] = nominal
        else:
            tilde_delay[link_id] = nominal + centers[link_id]

    guard_trace: list[dict[str, object]] = []
    fallback_flags: list[int] = []
    guards: dict[tuple[str, str], float] = {}
    for left_id, left in opp_by_id.items():
        for right_id, right in opp_by_id.items():
            if left_id == right_id or not conflicts(left, right):
                continue
            q_tail, q_cov, q_final, fallback = guard_value(
                guard_baseline,
                left_id,
                right_id,
                histories,
                centers,
                q_min,
                gamma,
                rho,
                fixed_guard_s,
            )
            guards[(left_id, right_id)] = q_final
            fallback_flags.append(int(fallback))
            if emit_traces:
                guard_trace.append(
                    {
                        "cycle_id": cycle_id,
                        "baseline": baseline,
                        "ordered_pair": f"{left_id}|{right_id}",
                        "q_tail_s": q_tail,
                        "q_cov_s": q_cov,
                        "q_final_s": q_final,
                        "fallback_used": int(fallback),
                        "history_left_n": len(histories.get(left_id, [])),
                        "history_right_n": len(histories.get(right_id, [])),
                    }
                )

    sep = compute_pair_matrices(slots, opp_by_id, tilde_delay, guards, tx_duration_s)
    if baseline == "full_rc_mac_equal_slot":
        starts, frame_length = schedule_equal_slots(slots, sep, tx_duration_s)
    else:
        starts, frame_length = schedule_variable_slots(slots, sep, tx_duration_s)

    collisions, checks, cross_collisions, cross_checks = evaluate_collisions(
        slots, starts, frame_length, opp_by_id, tx_duration_s
    )
    total_tx = len(opp_by_id) * tx_duration_s
    mean_tilde = mean(finite(list(tilde_delay.values()))) if tilde_delay else 0.0
    metric = {
        "cycle_id": cycle_id,
        "baseline": baseline,
        "slot_count": len(slots),
        "opportunity_count": len(opp_by_id),
        "frame_length_s": frame_length,
        "update_interval_s": frame_length + control_overhead_s,
        "collision_checks": checks,
        "collisions": collisions,
        "collision_rate": collisions / checks if checks else 0.0,
        "cross_frame_checks": cross_checks,
        "cross_frame_collisions": cross_collisions,
        "cross_frame_collision_rate": cross_collisions / cross_checks if cross_checks else 0.0,
        "channel_utilization": total_tx / frame_length if frame_length > 0 else math.nan,
        "access_delay_proxy_s": frame_length / 2.0 + tx_duration_s + mean_tilde,
        "fallback_rate": mean(fallback_flags) if fallback_flags else 0.0,
    }

    schedule_trace: list[dict[str, object]] = []
    if emit_traces:
        for slot_id, (slot, start) in enumerate(zip(slots, starts), start=1):
            for opp_id in slot:
                schedule_trace.append(
                    {
                        "cycle_id": cycle_id,
                        "baseline": baseline,
                        "slot_id": slot_id,
                        "slot_start_s": start,
                        "frame_length_s": frame_length,
                        "opportunity_id": opp_id,
                        "link_id": opp_id,
                        "tx_duration_s": tx_duration_s,
                        "tilde_delay_s": tilde_delay[opp_id],
                    }
                )
    return metric, schedule_trace, guard_trace


def aggregate_metrics(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    by_baseline: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        by_baseline[str(row["baseline"])].append(row)

    out: list[dict[str, object]] = []
    for baseline in BASELINES:
        items = by_baseline.get(baseline, [])
        if not items:
            continue
        record: dict[str, object] = {"baseline": baseline, "cycle_count": len(items)}
        for key in [
            "frame_length_s",
            "update_interval_s",
            "collision_rate",
            "cross_frame_collision_rate",
            "channel_utilization",
            "access_delay_proxy_s",
            "fallback_rate",
        ]:
            s = summarize([float(item[key]) for item in items])
            record[f"{key}_mean"] = s["mean"]
            record[f"{key}_p95"] = s["p95"]
            record[f"{key}_max"] = s["max"]
        out.append(record)
    nominal = next((row for row in out if row["baseline"] == "nominal"), None)
    if nominal:
        nominal_frame = float(nominal["frame_length_s_mean"])
        for row in out:
            row["mean_frame_overhead_vs_nominal_s"] = float(row["frame_length_s_mean"]) - nominal_frame
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Pilot RC-MAC guard and timing evaluator.")
    parser.add_argument("--cycle-trace", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--window", type=int, default=5)
    parser.add_argument("--tx-duration-s", type=float, default=0.3)
    parser.add_argument("--q-min-s", type=float, default=0.002)
    parser.add_argument("--gamma", type=float, default=1.2)
    parser.add_argument("--rho", type=float, default=1.0)
    parser.add_argument("--fixed-guard-s", type=float, default=0.02)
    parser.add_argument("--control-overhead-s", type=float, default=1.0)
    args = parser.parse_args()

    cycles = load_cycle_trace(args.cycle_trace)
    cycle_ids = sorted(cycles)
    eval_cycle_ids = [c for c in cycle_ids if c >= min(cycle_ids) + args.window]

    start = time.perf_counter()
    cycle_metrics: list[dict[str, object]] = []
    schedule_trace: list[dict[str, object]] = []
    guard_trace: list[dict[str, object]] = []
    for cycle_id in eval_cycle_ids:
        for baseline in BASELINES:
            metric, schedule_rows, guard_rows = evaluate_cycle(
                cycles,
                cycle_id,
                baseline,
                args.window,
                args.tx_duration_s,
                args.q_min_s,
                args.gamma,
                args.rho,
                args.fixed_guard_s,
                args.control_overhead_s,
            )
            cycle_metrics.append(metric)
            schedule_trace.extend(schedule_rows)
            guard_trace.extend(guard_rows)
    runtime_ms = (time.perf_counter() - start) * 1000.0

    summary = aggregate_metrics(cycle_metrics)
    for row in summary:
        row["pilot_runtime_ms_total"] = runtime_ms

    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.output_dir / "pilot_rc_mac_cycle_metrics.csv", cycle_metrics)
    write_csv(args.output_dir / "pilot_rc_mac_schedule_trace.csv", schedule_trace)
    write_csv(args.output_dir / "pilot_rc_mac_guard_trace.csv", guard_trace)
    write_csv(args.output_dir / "pilot_rc_mac_summary_metrics.csv", summary)

    meta = {
        "cycle_trace": str(args.cycle_trace),
        "output_dir": str(args.output_dir),
        "window": args.window,
        "tx_duration_s": args.tx_duration_s,
        "q_min_s": args.q_min_s,
        "gamma": args.gamma,
        "rho": args.rho,
        "fixed_guard_s": args.fixed_guard_s,
        "control_overhead_s": args.control_overhead_s,
        "input_cycle_count": len(cycle_ids),
        "evaluated_cycle_count": len(eval_cycle_ids),
        "baselines": BASELINES,
        "pilot_runtime_ms_total": runtime_ms,
        "summary": summary,
    }
    with (args.output_dir / "pilot_rc_mac_eval_summary.json").open("w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
