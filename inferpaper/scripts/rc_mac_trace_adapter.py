#!/usr/bin/env python3
"""Build pilot RC-MAC residual traces from NS3/Bellhop replay CSV output.

This is an internal experiment helper. It is not manuscript text.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, median, pstdev


def parse_float(value: str | None, default: float = math.nan) -> float:
    if value is None:
        return default
    text = str(value).strip()
    if not text:
        return default
    try:
        return float(text)
    except ValueError:
        return default


def parse_int(value: str | None, default: int = 0) -> int:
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


def stats(values: list[float]) -> dict[str, float | int]:
    vals = finite(values)
    if not vals:
        return {
            "count": 0,
            "mean": math.nan,
            "std": math.nan,
            "min": math.nan,
            "p50": math.nan,
            "p90": math.nan,
            "p95": math.nan,
            "p99": math.nan,
            "max": math.nan,
        }
    return {
        "count": len(vals),
        "mean": mean(vals),
        "std": pstdev(vals) if len(vals) > 1 else 0.0,
        "min": min(vals),
        "p50": median(vals),
        "p90": quantile(vals, 0.90),
        "p95": quantile(vals, 0.95),
        "p99": quantile(vals, 0.99),
        "max": max(vals),
    }


def euclidean(row: dict[str, str]) -> float:
    tx = [parse_float(row.get(f"tx_{axis}")) for axis in ("x", "y", "z")]
    rx = [parse_float(row.get(f"rx_{axis}")) for axis in ("x", "y", "z")]
    if any(not math.isfinite(v) for v in tx + rx):
        return math.nan
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(tx, rx)))


def build_cycle_rows(
    raw_rows: list[dict[str, str]],
    cycle_duration_s: float,
    c0: float,
    observation_field: str,
) -> list[dict[str, object]]:
    out: list[dict[str, object]] = []
    for row in raw_rows:
        time_s = parse_float(row.get("time_s"))
        tx_id = parse_int(row.get("tx_id"))
        rx_id = parse_int(row.get("rx_id"))
        range_m = euclidean(row)
        nominal_delay_s = range_m / c0 if math.isfinite(range_m) and c0 > 0 else math.nan
        timing_observation_s = parse_float(row.get(observation_field))
        delay_residual_s = (
            timing_observation_s - nominal_delay_s
            if math.isfinite(timing_observation_s) and math.isfinite(nominal_delay_s)
            else math.nan
        )
        cycle_id = int(math.floor(time_s / cycle_duration_s)) if math.isfinite(time_s) else -1
        out.append(
            {
                "cycle_id": cycle_id,
                "time_s": time_s,
                "link_id": f"{tx_id}->{rx_id}",
                "tx_id": tx_id,
                "rx_id": rx_id,
                "tx_x": parse_float(row.get("tx_x")),
                "tx_y": parse_float(row.get("tx_y")),
                "tx_z": parse_float(row.get("tx_z")),
                "rx_x": parse_float(row.get("rx_x")),
                "rx_y": parse_float(row.get("rx_y")),
                "rx_z": parse_float(row.get("rx_z")),
                "range_m": range_m,
                "nominal_delay_s": nominal_delay_s,
                "timing_observation_s": timing_observation_s,
                "delay_residual_s": delay_residual_s,
                "packet_success_flag": 1 if math.isfinite(timing_observation_s) else 0,
                "snr_db": parse_float(row.get("snr_db")),
                "is_nlos": parse_int(row.get("is_nlos"), default=0),
                "multipath_count": parse_int(row.get("multipath_count"), default=0),
                "observation_rule": observation_field.replace("_s", ""),
                "nominal_rule": "geometry_c0",
            }
        )
    return out


def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = list(rows[0].keys()) if rows else []
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def residual_stats(cycle_rows: list[dict[str, object]]) -> list[dict[str, object]]:
    by_link: dict[str, list[float]] = defaultdict(list)
    by_link_snr: dict[str, list[float]] = defaultdict(list)
    by_link_nlos: dict[str, list[int]] = defaultdict(list)
    for row in cycle_rows:
        link_id = str(row["link_id"])
        by_link[link_id].append(float(row["delay_residual_s"]))
        by_link_snr[link_id].append(float(row["snr_db"]))
        by_link_nlos[link_id].append(int(row["is_nlos"]))

    records: list[dict[str, object]] = []
    for link_id in sorted(by_link):
        s = stats(by_link[link_id])
        positive = [max(v, 0.0) for v in finite(by_link[link_id])]
        records.append(
            {
                "scope": "link",
                "id": link_id,
                **s,
                "positive_p95": quantile(positive, 0.95),
                "snr_median_db": median(finite(by_link_snr[link_id])) if finite(by_link_snr[link_id]) else math.nan,
                "nlos_rate": mean(by_link_nlos[link_id]) if by_link_nlos[link_id] else math.nan,
            }
        )

    all_residuals = [float(row["delay_residual_s"]) for row in cycle_rows]
    all_snr = [float(row["snr_db"]) for row in cycle_rows]
    all_nlos = [int(row["is_nlos"]) for row in cycle_rows]
    s = stats(all_residuals)
    records.insert(
        0,
        {
            "scope": "all",
            "id": "all",
            **s,
            "positive_p95": quantile([max(v, 0.0) for v in finite(all_residuals)], 0.95),
            "snr_median_db": median(finite(all_snr)) if finite(all_snr) else math.nan,
            "nlos_rate": mean(all_nlos) if all_nlos else math.nan,
        },
    )
    return records


def differential_stats(cycle_rows: list[dict[str, object]]) -> list[dict[str, object]]:
    by_cycle_rx: dict[tuple[int, int], list[dict[str, object]]] = defaultdict(list)
    for row in cycle_rows:
        by_cycle_rx[(int(row["cycle_id"]), int(row["rx_id"]))].append(row)

    pair_values: dict[str, list[float]] = defaultdict(list)
    for (_cycle_id, _rx_id), rows in by_cycle_rx.items():
        rows = sorted(rows, key=lambda r: str(r["link_id"]))
        for i, left in enumerate(rows):
            for right in rows[i + 1 :]:
                left_res = float(left["delay_residual_s"])
                right_res = float(right["delay_residual_s"])
                if not (math.isfinite(left_res) and math.isfinite(right_res)):
                    continue
                pair_id = f"{left['link_id']}|{right['link_id']}"
                pair_values[pair_id].append(left_res - right_res)

    records: list[dict[str, object]] = []
    for pair_id in sorted(pair_values):
        values = pair_values[pair_id]
        positive = [max(v, 0.0) for v in finite(values)]
        records.append(
            {
                "conflict_pair_id": pair_id,
                **stats(values),
                "positive_p95": quantile(positive, 0.95),
                "positive_max": max(positive) if positive else math.nan,
            }
        )
    return records


def main() -> int:
    parser = argparse.ArgumentParser(description="Build pilot RC-MAC residual traces from replay CSV.")
    parser.add_argument("--input", required=True, type=Path, help="Raw NS3/Bellhop replay summary CSV.")
    parser.add_argument("--output-dir", required=True, type=Path, help="Output directory.")
    parser.add_argument("--cycle-duration-s", type=float, default=1.0)
    parser.add_argument("--c0", type=float, default=1500.0)
    parser.add_argument("--observation-field", default="first_arrival_delay_s")
    args = parser.parse_args()

    with args.input.open("r", encoding="utf-8", newline="") as f:
        raw_rows = list(csv.DictReader(f))

    cycle_rows = build_cycle_rows(raw_rows, args.cycle_duration_s, args.c0, args.observation_field)
    res_stats = residual_stats(cycle_rows)
    diff_stats = differential_stats(cycle_rows)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.output_dir / "pilot_rc_mac_cycle_trace.csv", cycle_rows)
    write_csv(args.output_dir / "pilot_residual_stats.csv", res_stats)
    write_csv(args.output_dir / "pilot_differential_residual_stats.csv", diff_stats)

    summary = {
        "input": str(args.input),
        "rows": len(raw_rows),
        "cycle_rows": len(cycle_rows),
        "cycle_duration_s": args.cycle_duration_s,
        "c0": args.c0,
        "observation_field": args.observation_field,
        "cycle_count": len({row["cycle_id"] for row in cycle_rows}),
        "link_count": len({row["link_id"] for row in cycle_rows}),
        "differential_pair_count": len(diff_stats),
        "overall_residual_stats": res_stats[0] if res_stats else {},
    }
    with (args.output_dir / "pilot_summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
