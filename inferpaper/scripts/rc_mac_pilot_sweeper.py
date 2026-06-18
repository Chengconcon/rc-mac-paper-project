#!/usr/bin/env python3
"""Run one-factor pilot sweeps for RC-MAC experiment design.

This script is internal. It explores parameter trends around a locked default
without treating the pilot trace as final TMC evidence.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import rc_mac_pilot_scheduler as sched  # noqa: E402


DEFAULTS = {
    "window": 5,
    "tx_duration_s": 0.3,
    "q_min_s": 0.002,
    "gamma": 1.2,
    "rho": 1.0,
    "fixed_guard_s": 0.02,
    "control_overhead_s": 1.0,
}


SWEEPS = {
    "window": [3, 5, 10, 20],
    "tx_duration_s": [0.1, 0.3, 0.8, 1.5],
    "gamma": [1.0, 1.2, 1.5],
    "rho": [0.0, 0.5, 1.0, 1.5],
    "fixed_guard_s": [0.01, 0.02, 0.05],
    "control_overhead_s": [0.0, 1.0, 3.0, 5.0],
}


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def available_nodes(cycles: dict[int, dict[str, dict[str, object]]]) -> list[int]:
    nodes: set[int] = set()
    for rows in cycles.values():
        for row in rows.values():
            nodes.add(int(row["tx_id"]))
            nodes.add(int(row["rx_id"]))
    return sorted(nodes)


def filter_cycles_by_nodes(
    cycles: dict[int, dict[str, dict[str, object]]],
    allowed_nodes: set[int],
) -> dict[int, dict[str, dict[str, object]]]:
    filtered: dict[int, dict[str, dict[str, object]]] = {}
    for cycle_id, rows in cycles.items():
        kept = {
            link_id: row
            for link_id, row in rows.items()
            if int(row["tx_id"]) in allowed_nodes and int(row["rx_id"]) in allowed_nodes
        }
        if kept:
            filtered[cycle_id] = kept
    return filtered


def classify_collision(rate: float) -> str:
    if not math.isfinite(rate):
        return "unknown"
    if rate == 0:
        return "zero"
    if rate < 0.001:
        return "near_zero"
    if rate <= 0.01:
        return "tradeoff_band"
    return "high"


def run_config(
    cycles: dict[int, dict[str, dict[str, object]]],
    config: dict[str, float | int],
) -> tuple[list[dict[str, object]], float]:
    cycle_ids = sorted(cycles)
    if not cycle_ids:
        return [], 0.0
    start_cycle = min(cycle_ids) + int(config["window"])
    eval_cycle_ids = [c for c in cycle_ids if c >= start_cycle]
    cycle_metrics: list[dict[str, object]] = []
    start = time.perf_counter()
    for cycle_id in eval_cycle_ids:
        for baseline in sched.BASELINES:
            metric, _schedule, _guards = sched.evaluate_cycle(
                cycles,
                cycle_id,
                baseline,
                int(config["window"]),
                float(config["tx_duration_s"]),
                float(config["q_min_s"]),
                float(config["gamma"]),
                float(config["rho"]),
                float(config["fixed_guard_s"]),
                float(config["control_overhead_s"]),
            )
            cycle_metrics.append(metric)
    runtime_ms = (time.perf_counter() - start) * 1000.0
    summary = sched.aggregate_metrics(cycle_metrics)
    return summary, runtime_ms


def build_one_factor_configs() -> list[dict[str, object]]:
    configs: list[dict[str, object]] = []
    seen: set[tuple[tuple[str, object], ...]] = set()
    for axis, values in SWEEPS.items():
        for value in values:
            cfg: dict[str, object] = dict(DEFAULTS)
            cfg[axis] = value
            cfg["sweep_axis"] = axis
            cfg["sweep_value"] = value
            frozen = tuple(sorted((k, v) for k, v in cfg.items() if k not in {"sweep_axis", "sweep_value"}))
            if frozen in seen:
                continue
            seen.add(frozen)
            configs.append(cfg)
    return configs


def main() -> int:
    parser = argparse.ArgumentParser(description="Run one-factor pilot sweeps.")
    parser.add_argument("--cycle-trace", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument(
        "--node-counts",
        default="all",
        help="Comma-separated node counts to test when available, or 'all'.",
    )
    args = parser.parse_args()

    cycles = sched.load_cycle_trace(args.cycle_trace)
    nodes = available_nodes(cycles)
    requested_node_counts: list[int | str]
    requested_node_counts = []
    for token in args.node_counts.split(","):
        value = token.strip().lower()
        if not value:
            continue
        if value == "all":
            requested_node_counts.append("all")
        else:
            requested_node_counts.append(int(value))

    rows: list[dict[str, object]] = []
    skipped: list[dict[str, object]] = []
    configs = build_one_factor_configs()
    total_start = time.perf_counter()

    for node_count in requested_node_counts:
        if node_count == "all":
            active_cycles = cycles
            node_label = "all"
            active_nodes = nodes
        else:
            if int(node_count) > len(nodes):
                skipped.append(
                    {
                        "node_count": node_count,
                        "reason": f"requested {node_count}, available {len(nodes)} in input trace",
                    }
                )
                continue
            active_nodes = nodes[: int(node_count)]
            active_cycles = filter_cycles_by_nodes(cycles, set(active_nodes))
            node_label = str(node_count)

        for config_index, config in enumerate(configs, start=1):
            summary, runtime_ms = run_config(active_cycles, config)
            for record in summary:
                row = {
                    "node_count": node_label,
                    "active_nodes": " ".join(str(n) for n in active_nodes),
                    "config_index": config_index,
                    "sweep_axis": config["sweep_axis"],
                    "sweep_value": config["sweep_value"],
                    "window": config["window"],
                    "tx_duration_s": config["tx_duration_s"],
                    "q_min_s": config["q_min_s"],
                    "gamma": config["gamma"],
                    "rho": config["rho"],
                    "fixed_guard_s": config["fixed_guard_s"],
                    "control_overhead_s": config["control_overhead_s"],
                    "config_runtime_ms": runtime_ms,
                    **record,
                }
                row["collision_band"] = classify_collision(float(row.get("collision_rate_mean", math.nan)))
                rows.append(row)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.output_dir / "pilot_parameter_sweep_summary.csv", rows)
    if skipped:
        write_csv(args.output_dir / "pilot_parameter_sweep_skipped.csv", skipped)

    meta = {
        "cycle_trace": str(args.cycle_trace),
        "output_dir": str(args.output_dir),
        "available_nodes": nodes,
        "requested_node_counts": requested_node_counts,
        "config_count": len(configs),
        "row_count": len(rows),
        "skipped": skipped,
        "runtime_ms_total": (time.perf_counter() - total_start) * 1000.0,
        "defaults": DEFAULTS,
        "sweeps": SWEEPS,
        "note": "Pilot one-factor sweep only; not final TMC evidence.",
    }
    with (args.output_dir / "pilot_parameter_sweep_summary.json").open("w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
