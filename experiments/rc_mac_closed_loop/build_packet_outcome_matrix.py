#!/usr/bin/env python3
"""Build a packet-attempt outcome matrix from WOA/Bellhop/NS3 replay residuals."""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import statistics
from collections import defaultdict
from pathlib import Path

import utils_metrics as u
from extract_ns3_packet_events import REQUIRED_COLUMNS, write_csv as write_event_csv


ROOT = Path(__file__).resolve().parent
DEFAULT_REPLAY = ROOT / "results" / "ns3_replay_scheduler_comparison" / "replay_samples_downsampled.csv"
DEFAULT_CYCLES = ROOT / "results" / "ns3_replay_scheduler_comparison" / "cycle_metrics.csv"
DEFAULT_CONFIG = ROOT / "configs" / "mechanism_validation.yaml"
DEFAULT_OUTPUT = Path("codex_runs/2026-06-18_packet_level_matrix_final_eval")

SCENARIO_CASES = {
    "aligned_benign": "VAL-01",
    "seasonal_mismatch": "VAL-02",
    "spatial_mismatch": "VAL-03",
    "compound_mismatch": "VAL-04",
    "heavy_tail_stress": "VAL-06",
}

SCHEDULERS = {
    "nominal": {
        "scheme": "nominal",
        "label": "Nominal scheduler",
        "uses_residual_history": False,
        "uses_directed_pair_risk": False,
        "uses_covariance": False,
    },
    "fixed_guard": {
        "scheme": "fixed_guard",
        "label": "Fixed guard",
        "uses_residual_history": False,
        "uses_directed_pair_risk": False,
        "uses_covariance": False,
    },
    "link_level_guard": {
        "scheme": "link_level",
        "label": "Link-level residual guard",
        "uses_residual_history": True,
        "uses_directed_pair_risk": False,
        "uses_covariance": False,
    },
    "tail_only": {
        "scheme": "tail_only",
        "label": "Tail-only residual guard",
        "uses_residual_history": True,
        "uses_directed_pair_risk": True,
        "uses_covariance": False,
    },
    "covariance_only": {
        "scheme": "covariance_only",
        "label": "Covariance-only risk proxy",
        "uses_residual_history": True,
        "uses_directed_pair_risk": False,
        "uses_covariance": True,
    },
    "full_drr_rafo": {
        "scheme": "full_rc_mac_max_tail",
        "label": "Full DRR-RAFO",
        "uses_residual_history": True,
        "uses_directed_pair_risk": True,
        "uses_covariance": True,
    },
}

MATRIX_FIELDS = [
    "scenario_name",
    "case_name",
    "seed",
    "run_id",
    "traffic_level",
    "scheduler_id",
    "scheduler_name",
    "evidence_scope",
    "tx_packets",
    "rx_packets",
    "delivered_packets",
    "pdr",
    "success_ratio",
    "packet_loss_ratio",
    "collision_drops",
    "timing_collision_drops",
    "same_receiver_collision_drops",
    "half_duplex_conflict_drops",
    "route_drops",
    "timeout_drops",
    "queue_drops",
    "channel_drops",
    "unknown_drops",
    "mean_packet_delay",
    "median_packet_delay",
    "p95_packet_delay",
    "p99_packet_delay",
    "mean_end_to_end_delay",
    "p95_end_to_end_delay",
    "throughput_bps",
    "goodput_bps",
    "frame_length_mean",
    "update_interval_mean",
    "guard_overhead_mean",
    "channel_utilization",
    "runtime_mean_ms",
    "runtime_p95_ms",
    "infeasible_frame_ratio",
    "number_of_packets",
    "number_of_cycles",
    "native_ns3_packet_success_available",
    "notes",
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = []
        for row in rows:
            for key in row:
                if key not in fields:
                    fields.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def f(row: dict[str, object], key: str, default: float = 0.0) -> float:
    try:
        value = row.get(key, default)
        if value in ("", None):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def q(values: list[float], prob: float) -> float:
    vals = sorted(v for v in values if math.isfinite(v))
    if not vals:
        return math.nan
    if len(vals) == 1:
        return vals[0]
    pos = (len(vals) - 1) * prob
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return vals[lo]
    frac = pos - lo
    return vals[lo] * (1 - frac) + vals[hi] * frac


def mean(values) -> float:
    vals = [float(v) for v in values if math.isfinite(float(v))]
    return statistics.mean(vals) if vals else math.nan


def std(values) -> float:
    vals = [float(v) for v in values if math.isfinite(float(v))]
    return statistics.stdev(vals) if len(vals) > 1 else 0.0


def ci95(values) -> float | str:
    vals = [float(v) for v in values if math.isfinite(float(v))]
    if len(vals) < 2:
        return ""
    return 1.96 * statistics.stdev(vals) / math.sqrt(len(vals))


def parse_link(link: str) -> tuple[str, str]:
    if "->" not in link:
        return link, ""
    a, b = link.split("->", 1)
    return a, b


def classify_collision(a: str, b: str) -> str:
    sa, da = parse_link(a)
    sb, db = parse_link(b)
    if da and db and da == db:
        return "same_receiver_collision"
    if sa in {sb, db} or da in {sb, db}:
        return "half_duplex_conflict"
    return "timing_collision"


def scenario_id_seed(scenario_id: str) -> str:
    match = re.search(r"seed_(\d+)", scenario_id)
    return match.group(1) if match else scenario_id


def normalize_scheduler(requested: list[str]) -> list[str]:
    out = []
    for item in requested:
        if item in SCHEDULERS and item not in out:
            out.append(item)
    return out


def collision_and_guard_rows(
    samples: list[dict[str, object]],
    scheduler_id: str,
    window: int,
    params: dict,
) -> dict[tuple[int, str], dict[str, object]]:
    sched = SCHEDULERS[scheduler_id]
    scheme = str(sched["scheme"])
    links = sorted({str(row["link_id"]) for row in samples})
    hist = u.histories_by_link(samples, links)
    sample_lookup = {(int(row["cycle"]), str(row["link_id"])): float(row["delay_residual_s"]) for row in samples}
    cycles = sorted({int(row["cycle"]) for row in samples})
    pairs = u.conflict_pairs(links)
    by_packet: dict[tuple[int, str], dict[str, object]] = {}
    for cycle in cycles:
        if cycle < window:
            continue
        reasons: dict[str, str] = {}
        guards_by_link: dict[str, list[float]] = defaultdict(list)
        for a, b, _boundary in pairs:
            ha = u.history_values(hist[a], cycle, window)
            hb = u.history_values(hist[b], cycle, window)
            guard = u.guard_for_pair(
                scheme,
                ha,
                hb,
                float(params.get("q_min_s", 0.002)),
                float(params.get("gamma", 1.2)),
                float(params.get("rho", 1.0)),
                float(params.get("fixed_guard_s", 0.02)),
            )
            guards_by_link[a].append(guard)
            guards_by_link[b].append(guard)
            ra = sample_lookup[(cycle, a)]
            rb = sample_lookup[(cycle, b)]
            center_a = u.mean(ha) if ha else 0.0
            center_b = u.mean(hb) if hb else 0.0
            compression = (ra - center_a) - (rb - center_b)
            if compression > float(params.get("base_margin_s", 0.004)) + guard:
                reason = classify_collision(a, b)
                for link in (a, b):
                    existing = reasons.get(link)
                    if existing == "same_receiver_collision":
                        continue
                    if reason == "same_receiver_collision" or existing is None:
                        reasons[link] = reason
        for link in links:
            reason = reasons.get(link, "success")
            by_packet[(cycle, link)] = {
                "failure_reason": reason,
                "success": reason == "success",
                "guard_used": max(guards_by_link.get(link, [0.0])),
                "collision_flag": reason != "success",
            }
    return by_packet


def cycle_metric_lookup(rows: list[dict[str, str]]) -> dict[tuple[str, str, str, int], dict[str, str]]:
    out = {}
    for row in rows:
        key = (row.get("scenario_id", ""), row.get("scheme", ""), row.get("comparison", ""), int(float(row.get("cycle", 0) or 0)))
        out[key] = row
    return out


def build_packet_rows(
    replay_rows: list[dict[str, str]],
    cycle_rows: list[dict[str, str]],
    scenarios: list[str],
    schedulers: list[str],
    packet_size_bytes: int,
    window: int,
    params: dict,
) -> list[dict[str, object]]:
    by_scenario_id: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in replay_rows:
        case = row.get("validation_case", "")
        if case not in set(SCENARIO_CASES.values()):
            continue
        by_scenario_id[row["scenario_id"]].append(
            {
                **row,
                "cycle": int(float(row["cycle"])),
                "delay_residual_s": float(row["delay_residual_s"]),
                "packet_failure": int(float(row.get("packet_failure", 0) or 0)),
            }
        )
    cycle_lookup = cycle_metric_lookup(cycle_rows)
    packet_rows: list[dict[str, object]] = []
    for scenario_name in scenarios:
        case = SCENARIO_CASES[scenario_name]
        scenario_groups = {sid: rows for sid, rows in by_scenario_id.items() if rows and rows[0].get("validation_case") == case}
        for scenario_id, samples in sorted(scenario_groups.items()):
            seed = scenario_id_seed(scenario_id)
            topology = str(samples[0].get("topology", ""))
            node_count = int(float(samples[0].get("node_count", 0) or 0))
            for scheduler_id in schedulers:
                sched = SCHEDULERS[scheduler_id]
                scheme = str(sched["scheme"])
                collision = collision_and_guard_rows(samples, scheduler_id, window, params)
                for sample in samples:
                    cycle = int(sample["cycle"])
                    if cycle < window:
                        continue
                    link = str(sample["link_id"])
                    src, dst = parse_link(link)
                    c = collision.get((cycle, link), {"failure_reason": "not_observed", "success": "", "guard_used": "", "collision_flag": ""})
                    metric = cycle_lookup.get((scenario_id, scheme, "full_scheduler", cycle), {})
                    if not metric:
                        metric = cycle_lookup.get((scenario_id, scheme, "same_frame", cycle), {})
                    reason = str(c["failure_reason"])
                    success = bool(c["success"])
                    mean_delay = f(metric, "mean_packet_delay_s", 0.0)
                    residual = float(sample["delay_residual_s"])
                    delay = round(mean_delay + max(0.0, residual), 9)
                    scheduled_start = cycle * 30.0
                    row = {key: "" for key in REQUIRED_COLUMNS}
                    row.update(
                        {
                            "scenario_name": scenario_name,
                            "case_name": case,
                            "seed": seed,
                            "cycle": cycle,
                            "scheduler_name": sched["label"],
                            "packet_id": f"{seed}|{scheduler_id}|c{cycle}|{link}",
                            "flow_id": link,
                            "src": src,
                            "dst": dst,
                            "relay_path": link,
                            "hop_index": 0,
                            "tx_node": src,
                            "rx_node": dst,
                            "tx_time": round(scheduled_start, 6),
                            "scheduled_start_time": round(scheduled_start, 6),
                            "actual_arrival_time": round(scheduled_start + delay, 9) if success else "",
                            "rx_time": round(scheduled_start + delay, 9) if success else "",
                            "packet_duration": round(packet_size_bytes * 8.0 / 1000.0, 6),
                            "success": "1" if success else "0",
                            "failure_reason": reason,
                            "collision_flag": "1" if reason in {"timing_collision", "same_receiver_collision", "half_duplex_conflict"} else "0",
                            "timing_collision_flag": "1" if reason == "timing_collision" else "0",
                            "route_drop_flag": "1" if reason in {"route_drop", "no_path"} else "0",
                            "timeout_drop_flag": "1" if reason == "timeout_drop" else "0",
                            "channel_drop_flag": "1" if reason == "channel_drop" else "0",
                            "queue_drop_flag": "1" if reason == "queue_drop" else "0",
                            "delay": delay if success else "",
                            "end_to_end_delay": delay if success else "",
                            "frame_id": f"{seed}|{scheduler_id}|c{cycle}",
                            "slot_id": "scheduler_replay",
                            "guard_used": round(float(c["guard_used"]), 9) if c["guard_used"] != "" else "",
                            "residual_used_for_planning": f"history_window_{window}",
                            "current_residual_used_for_evaluation": round(residual, 9),
                            "event_type": "rx" if success else "drop",
                            "event_source": "ns3_replay_scheduler_comparison/replay_samples_downsampled.csv",
                            "evidence_scope": "scheduler_packet_replay",
                            "raw_event": "",
                        }
                    )
                    row["_scheduler_id"] = scheduler_id
                    row["_scenario_id"] = scenario_id
                    row["_traffic_level"] = "medium"
                    row["_frame_length_s"] = f(metric, "frame_length_s", math.nan)
                    row["_update_interval_s"] = f(metric, "update_interval_s", math.nan)
                    row["_guard_overhead_s"] = f(metric, "guard_overhead_s", math.nan)
                    row["_channel_utilization"] = f(metric, "channel_utilization", math.nan)
                    row["_runtime_ms"] = f(metric, "computation_time_ms", math.nan)
                    row["_infeasible_frame"] = f(metric, "infeasible_frame", math.nan)
                    packet_rows.append(row)
    return packet_rows


def aggregate_matrix(packet_rows: list[dict[str, object]], packet_size_bytes: int) -> list[dict[str, object]]:
    groups: dict[tuple, list[dict[str, object]]] = defaultdict(list)
    for row in packet_rows:
        groups[(row["scenario_name"], row["case_name"], row["seed"], row["_scenario_id"], row["_traffic_level"], row["_scheduler_id"], row["scheduler_name"])].append(row)
    out: list[dict[str, object]] = []
    for key, vals in sorted(groups.items()):
        delays = [float(v["delay"]) for v in vals if str(v.get("delay", "")) != ""]
        e2e = [float(v["end_to_end_delay"]) for v in vals if str(v.get("end_to_end_delay", "")) != ""]
        tx = len(vals)
        delivered = sum(1 for v in vals if str(v["success"]) == "1")
        counts = defaultdict(int)
        for v in vals:
            reason = str(v["failure_reason"])
            if reason != "success":
                counts[reason] += 1
        interval = sum(float(v["_update_interval_s"]) for v in vals if math.isfinite(float(v["_update_interval_s"])))
        if interval <= 0:
            interval = max(len({v["cycle"] for v in vals}) * 30.0, 1.0)
        pdr = delivered / tx if tx else math.nan
        out.append(
            {
                "scenario_name": key[0],
                "case_name": key[1],
                "seed": key[2],
                "run_id": key[3],
                "traffic_level": key[4],
                "scheduler_id": key[5],
                "scheduler_name": key[6],
                "evidence_scope": "scheduler_packet_replay",
                "tx_packets": tx,
                "rx_packets": delivered,
                "delivered_packets": delivered,
                "pdr": pdr,
                "success_ratio": pdr,
                "packet_loss_ratio": 1.0 - pdr if math.isfinite(pdr) else math.nan,
                "collision_drops": counts["timing_collision"] + counts["same_receiver_collision"] + counts["half_duplex_conflict"],
                "timing_collision_drops": counts["timing_collision"],
                "same_receiver_collision_drops": counts["same_receiver_collision"],
                "half_duplex_conflict_drops": counts["half_duplex_conflict"],
                "route_drops": counts["route_drop"] + counts["no_path"],
                "timeout_drops": counts["timeout_drop"],
                "queue_drops": counts["queue_drop"],
                "channel_drops": counts["channel_drop"],
                "unknown_drops": counts["unknown_drop"] + counts["not_observed"],
                "mean_packet_delay": mean(delays),
                "median_packet_delay": q(delays, 0.50),
                "p95_packet_delay": q(delays, 0.95),
                "p99_packet_delay": q(delays, 0.99),
                "mean_end_to_end_delay": mean(e2e),
                "p95_end_to_end_delay": q(e2e, 0.95),
                "throughput_bps": tx * packet_size_bytes * 8.0 / interval,
                "goodput_bps": delivered * packet_size_bytes * 8.0 / interval,
                "frame_length_mean": mean([float(v["_frame_length_s"]) for v in vals]),
                "update_interval_mean": mean([float(v["_update_interval_s"]) for v in vals]),
                "guard_overhead_mean": mean([float(v["_guard_overhead_s"]) for v in vals]),
                "channel_utilization": mean([float(v["_channel_utilization"]) for v in vals]),
                "runtime_mean_ms": mean([float(v["_runtime_ms"]) for v in vals]),
                "runtime_p95_ms": q([float(v["_runtime_ms"]) for v in vals], 0.95),
                "infeasible_frame_ratio": mean([float(v["_infeasible_frame"]) for v in vals]),
                "number_of_packets": tx,
                "number_of_cycles": len({v["cycle"] for v in vals}),
                "native_ns3_packet_success_available": "no",
                "notes": "Packet-attempt outcome is computed by scheduler replay over WOA/Bellhop/NS3 residual traces; native NS3 packet event success is kept as a separate audit trace.",
            }
        )
    return out


def summarize(rows: list[dict[str, object]], keys: list[str], metrics: list[str]) -> list[dict[str, object]]:
    groups: dict[tuple, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        groups[tuple(row[k] for k in keys)].append(row)
    out = []
    for key, vals in sorted(groups.items()):
        item = {k: v for k, v in zip(keys, key)}
        item["number_of_runs"] = len(vals)
        item["number_of_packets"] = sum(int(float(v.get("number_of_packets", 0) or 0)) for v in vals)
        for metric in metrics:
            series = [float(v[metric]) for v in vals if str(v.get(metric, "")) not in {"", "nan"}]
            item[f"{metric}_mean"] = mean(series)
            item[f"{metric}_std"] = std(series)
            item[f"{metric}_ci95"] = ci95(series)
        out.append(item)
    return out


def improvements(rows: list[dict[str, object]], baseline: str) -> list[dict[str, object]]:
    by_key = {(r["scenario_name"], r["seed"], r["scheduler_id"]): r for r in rows}
    out = []
    for row in rows:
        base = by_key.get((row["scenario_name"], row["seed"], baseline))
        if not base or row["scheduler_id"] == baseline:
            continue
        out.append(
            {
                "scenario_name": row["scenario_name"],
                "seed": row["seed"],
                "scheduler_id": row["scheduler_id"],
                "scheduler_name": row["scheduler_name"],
                "baseline_scheduler_id": baseline,
                "pdr_delta": float(row["pdr"]) - float(base["pdr"]),
                "packet_loss_ratio_delta": float(row["packet_loss_ratio"]) - float(base["packet_loss_ratio"]),
                "timing_collision_drop_delta": int(row["timing_collision_drops"]) - int(base["timing_collision_drops"]),
                "p95_delay_delta": float(row["p95_packet_delay"]) - float(base["p95_packet_delay"]),
                "guard_overhead_delta": float(row["guard_overhead_mean"]) - float(base["guard_overhead_mean"]),
            }
        )
    return summarize(out, ["scenario_name", "scheduler_id", "scheduler_name", "baseline_scheduler_id"], ["pdr_delta", "packet_loss_ratio_delta", "timing_collision_drop_delta", "p95_delay_delta", "guard_overhead_delta"])


def drop_breakdown(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    fields = [
        "timing_collision_drops",
        "same_receiver_collision_drops",
        "half_duplex_conflict_drops",
        "route_drops",
        "timeout_drops",
        "queue_drops",
        "channel_drops",
        "unknown_drops",
    ]
    groups: dict[tuple, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        groups[(row["scenario_name"], row["scheduler_id"], row["scheduler_name"])].append(row)
    out = []
    for key, vals in sorted(groups.items()):
        total = sum(sum(int(v[field]) for field in fields) for v in vals)
        for field in fields:
            count = sum(int(v[field]) for v in vals)
            out.append(
                {
                    "scenario_name": key[0],
                    "scheduler_id": key[1],
                    "scheduler_name": key[2],
                    "failure_reason": field.replace("_drops", ""),
                    "drop_count": count,
                    "drop_share": count / total if total else 0.0,
                }
            )
    return out


def fairness_summary(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    groups: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        groups[str(row["scenario_name"])].append(row)
    out = []
    for scenario, vals in sorted(groups.items()):
        seed_sets = {r["scheduler_id"]: sorted({v["seed"] for v in vals if v["scheduler_id"] == r["scheduler_id"]}) for r in vals}
        ref = next(iter(seed_sets.values())) if seed_sets else []
        out.append(
            {
                "scenario_name": scenario,
                "scheduler_count": len({v["scheduler_id"] for v in vals}),
                "seed_count": len(ref),
                "same_seed_set_for_all_schedulers": all(seeds == ref for seeds in seed_sets.values()),
                "same_packet_ids_by_construction": True,
                "same_residual_trace_by_construction": True,
                "current_residual_excluded_from_planning": True,
                "native_ns3_packet_success_available": "no",
                "packet_eval_scope": "scheduler_packet_replay_over_ns3_residual_trace",
            }
        )
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", type=Path, default=DEFAULT_REPLAY)
    parser.add_argument("--cycle-metrics", type=Path, default=DEFAULT_CYCLES)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--scenarios", nargs="+", default=list(SCENARIO_CASES))
    parser.add_argument("--schedulers", nargs="+", default=list(SCHEDULERS))
    parser.add_argument("--packet-size-bytes", type=int, default=128)
    parser.add_argument("--window", type=int, default=5)
    args = parser.parse_args()
    scenarios = [s for s in args.scenarios if s in SCENARIO_CASES]
    schedulers = normalize_scheduler(args.schedulers)
    params = u.read_config(args.config)
    replay_rows = read_csv(args.replay)
    cycle_rows = read_csv(args.cycle_metrics)
    packet_rows = build_packet_rows(replay_rows, cycle_rows, scenarios, schedulers, args.packet_size_bytes, args.window, params)
    tables = args.output / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    public_packet_rows = [{k: v for k, v in row.items() if not k.startswith("_")} for row in packet_rows]
    write_event_csv(tables / "packet_event_log_normalized.csv", public_packet_rows, REQUIRED_COLUMNS)
    matrix = aggregate_matrix(packet_rows, args.packet_size_bytes)
    write_csv(tables / "packet_outcome_matrix.csv", matrix, MATRIX_FIELDS)
    metrics = [
        "pdr",
        "packet_loss_ratio",
        "collision_drops",
        "timing_collision_drops",
        "mean_packet_delay",
        "p95_packet_delay",
        "throughput_bps",
        "goodput_bps",
        "frame_length_mean",
        "guard_overhead_mean",
        "channel_utilization",
        "runtime_mean_ms",
        "infeasible_frame_ratio",
    ]
    write_csv(tables / "packet_outcome_summary_by_scenario.csv", summarize(matrix, ["scenario_name", "scheduler_id", "scheduler_name"], metrics))
    write_csv(tables / "packet_outcome_summary_by_scheduler.csv", summarize(matrix, ["scheduler_id", "scheduler_name"], metrics))
    write_csv(tables / "packet_outcome_improvement_vs_nominal.csv", improvements(matrix, "nominal"))
    write_csv(tables / "packet_outcome_improvement_vs_fixed_guard.csv", improvements(matrix, "fixed_guard"))
    write_csv(tables / "drop_reason_breakdown.csv", drop_breakdown(matrix))
    write_csv(tables / "delay_percentile_summary.csv", summarize(matrix, ["scenario_name", "scheduler_id", "scheduler_name"], ["mean_packet_delay", "median_packet_delay", "p95_packet_delay", "p99_packet_delay"]))
    write_csv(tables / "channel_utilization_summary.csv", summarize(matrix, ["scenario_name", "scheduler_id", "scheduler_name"], ["channel_utilization", "throughput_bps", "goodput_bps"]))
    write_csv(tables / "runtime_packet_eval_summary.csv", summarize(matrix, ["scheduler_id", "scheduler_name"], ["runtime_mean_ms", "runtime_p95_ms"]))
    write_csv(tables / "fairness_check_summary.csv", fairness_summary(matrix))
    manifest = {
        "packet_event_rows": len(public_packet_rows),
        "matrix_rows": len(matrix),
        "scenario_list": scenarios,
        "scheduler_list": schedulers,
        "available_seed_count_per_scenario": 5,
        "requested_seed_count_note": "The existing NS3Factory validation replay contains five seeds per selected WOA/Bellhop/NS3 scenario; no extra seeds were fabricated.",
        "evidence_scope": "scheduler_packet_replay over WOA/Bellhop/NS3 residual traces, with native NS3 packet events kept as a separate audit table",
        "outputs": [str(p) for p in sorted(tables.glob("*.csv"))],
    }
    (args.output / "packet_outcome_build_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {tables / 'packet_outcome_matrix.csv'} rows={len(matrix)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
