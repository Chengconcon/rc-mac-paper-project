#!/usr/bin/env python3
"""Aggregate RC-MAC scenario-baseline summaries into case-baseline tables."""

from __future__ import annotations

import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev


DEFAULT_KEYS = [
    "objective_mean",
    "frame_length_s_mean",
    "mean_frame_overhead_vs_nominal_s",
    "update_interval_s_mean",
    "mean_packet_delay_s_mean",
    "p95_packet_delay_s_mean",
    "max_packet_delay_s_mean",
    "packet_count_mean",
    "infeasible_packet_rate_mean",
    "mean_hop_count_mean",
    "mean_service_wait_s_mean",
    "max_service_wait_s_mean",
    "mean_link_queue_wait_s_mean",
    "max_link_queue_wait_s_mean",
    "collision_rate_mean",
    "cross_frame_collision_rate_mean",
    "channel_utilization_mean",
    "mean_guard_s_mean",
    "max_guard_s_mean",
    "infeasible_cycle_rate",
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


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


def fnum(value: str | object) -> float:
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return math.nan


def finite(values: list[float]) -> list[float]:
    return [v for v in values if math.isfinite(v)]


def p95(values: list[float]) -> float:
    vals = sorted(finite(values))
    if not vals:
        return math.nan
    idx = max(0, min(len(vals) - 1, math.ceil(0.95 * len(vals)) - 1))
    return vals[idx]


def main() -> int:
    parser = argparse.ArgumentParser(description="Aggregate RC-MAC candidate summary by case and baseline.")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    rows = read_csv(args.input)
    grouped: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        grouped[(row["case_id"], row["baseline"])].append(row)

    out: list[dict[str, object]] = []
    for (case_id, baseline), items in sorted(grouped.items()):
        record: dict[str, object] = {
            "case_id": case_id,
            "baseline": baseline,
            "scenario_count": len(items),
            "evaluated_cycle_count_total": sum(int(fnum(row.get("evaluated_cycle_count", "0"))) for row in items),
            "packet_demand_mode": ";".join(sorted({row.get("packet_demand_mode", "") for row in items})),
        }
        for key in DEFAULT_KEYS:
            vals = finite([fnum(row.get(key, "")) for row in items])
            out_key = key[:-5] if key.endswith("_mean") else key
            record[f"{out_key}_mean"] = mean(vals) if vals else math.nan
            record[f"{out_key}_std"] = stdev(vals) if len(vals) > 1 else 0.0
            record[f"{out_key}_p95"] = p95(vals)
        out.append(record)

    write_csv(args.output, out)
    print(f"wrote {len(out)} rows to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
