#!/usr/bin/env python3
"""Run same-frame and full-scheduler comparisons on imported NS3Factory replay samples.

This runner uses real WOA/Bellhop/NS-3 timing residuals imported by
import_ns3_factory_replay.py. NS3Factory event traces currently contain no
packet outcome records, so packet_failure_rate is kept at zero and the manifest
records that delivery/failure claims remain unavailable.
"""

from __future__ import annotations

import argparse
import csv
import re
from collections import defaultdict
from pathlib import Path

import utils_metrics as u


DEFAULT_RESULTS = Path(__file__).parent / "results"
DEFAULT_INPUT = DEFAULT_RESULTS / "ns3_factory_replay" / "ns3_factory_replay_samples.csv"
DEFAULT_CONFIG = Path(__file__).parent / "configs" / "mechanism_validation.yaml"
DEFAULT_OUTPUT = DEFAULT_RESULTS / "ns3_replay_scheduler_comparison"


SCHEMES = [
    "nominal",
    "fixed_guard",
    "link_level",
    "tail_only",
    "covariance_only",
    "full_rc_mac_max_tail",
]


def validation_case(scenario_id: str) -> str:
    match = re.search(r"rcmac_val_(\d+)_", scenario_id)
    if not match:
        return scenario_id
    return f"VAL-{int(match.group(1)):02d}"


def map_topology(label: str) -> str:
    if label.startswith("mesh"):
        return "mesh"
    if label.startswith("local_cluster"):
        return "local_cluster"
    if label.startswith("chain"):
        return "chain"
    return label or "unknown"


def load_replay_samples(path: Path, cycle_stride_s: int, max_cycles_per_scenario: int) -> dict[str, list[dict[str, object]]]:
    grouped: dict[str, list[dict[str, object]]] = defaultdict(list)
    seen_cycles: dict[str, set[int]] = defaultdict(set)
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            scenario_id = row["scenario_id"]
            time_s = float(row["time_s"])
            if int(round(time_s)) % cycle_stride_s != 0:
                continue
            cycle = int(round(time_s)) // cycle_stride_s
            if cycle not in seen_cycles[scenario_id] and len(seen_cycles[scenario_id]) >= max_cycles_per_scenario:
                continue
            seen_cycles[scenario_id].add(cycle)
            grouped[scenario_id].append(
                {
                    "cycle": cycle,
                    "topology": map_topology(row.get("topology_label", "")),
                    "node_count": int(float(row["node_count"])),
                    "link_id": row["link_id"],
                    "residual_model": validation_case(scenario_id),
                    "delay_residual_s": float(row["delay_residual_s"]),
                    "timing_observed": 1,
                    "packet_failure": 0,
                    "scenario_id": scenario_id,
                    "validation_case": validation_case(scenario_id),
                    "mismatch_label": row.get("mismatch_label", ""),
                    "topology_label": row.get("topology_label", ""),
                    "geometry_label": row.get("geometry_label", ""),
                    "snr_db": float(row.get("snr_db", 0.0)),
                    "is_nlos": int(float(row.get("is_nlos", 0))),
                    "ray_delay_spread_s": float(row.get("ray_delay_spread_s", 0.0)),
                }
            )
    return grouped


def aggregate_with_case(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    groups: dict[tuple, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        key = (
            row.get("validation_case"),
            row.get("topology"),
            row.get("node_count"),
            row.get("mismatch_label"),
            row.get("geometry_label"),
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
        scenario_ids = sorted({str(v["scenario_id"]) for v in vals})
        row = {
            "validation_case": key[0],
            "topology": key[1],
            "node_count": key[2],
            "mismatch_label": key[3],
            "geometry_label": key[4],
            "scheme": key[5],
            "comparison": key[6],
            "traffic_load": key[7],
            "candidate_count": key[8],
            "window": key[9],
            "scenario_count": len(scenario_ids),
            "cycle_count": len(vals),
        }
        for metric in metrics:
            series = [float(v[metric]) for v in vals]
            row[f"{metric}_mean"] = u.mean(series)
            row[f"{metric}_p95"] = u.quantile(series, 0.95)
        out.append(row)
    return out


def residual_characteristics_by_case(samples_by_scenario: dict[str, list[dict[str, object]]]) -> list[dict[str, object]]:
    merged: dict[str, list[dict[str, object]]] = defaultdict(list)
    for rows in samples_by_scenario.values():
        for row in rows:
            merged[str(row["validation_case"])].append(row)
    out: list[dict[str, object]] = []
    for case, rows in sorted(merged.items()):
        values = [float(r["delay_residual_s"]) for r in rows]
        out.append(
            {
                "validation_case": case,
                "sample_count": len(values),
                "scenario_count": len({str(r["scenario_id"]) for r in rows}),
                "topology": sorted({str(r["topology"]) for r in rows})[0],
                "mismatch_label": sorted({str(r["mismatch_label"]) for r in rows})[0],
                "geometry_label": sorted({str(r["geometry_label"]) for r in rows})[0],
                "residual_mean_s": u.mean(values),
                "residual_std_s": u.std(values),
                "residual_p05_s": u.quantile(values, 0.05),
                "residual_p50_s": u.quantile(values, 0.50),
                "residual_p95_s": u.quantile(values, 0.95),
                "abs_residual_p95_s": u.quantile([abs(v) for v in values], 0.95),
                "snr_mean_db": u.mean(float(r["snr_db"]) for r in rows),
                "nlos_fraction": u.mean(float(r["is_nlos"]) for r in rows),
                "ray_delay_spread_p95_s": u.quantile([float(r["ray_delay_spread_s"]) for r in rows], 0.95),
            }
        )
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--cycle-stride-s", type=int, default=30)
    parser.add_argument("--max-cycles-per-scenario", type=int, default=61)
    parser.add_argument("--window", type=int, default=5)
    parser.add_argument("--candidate-count", type=int, default=8)
    parser.add_argument("--traffic-load", type=str, default="medium")
    args = parser.parse_args()

    cfg = u.read_config(args.config)
    samples_by_scenario = load_replay_samples(args.input, args.cycle_stride_s, args.max_cycles_per_scenario)
    all_cycle_rows: list[dict[str, object]] = []
    replay_samples: list[dict[str, object]] = []
    for scenario_id, samples in sorted(samples_by_scenario.items()):
        if not samples:
            continue
        links = sorted({str(row["link_id"]) for row in samples})
        topology = str(samples[0]["topology"])
        node_count = int(samples[0]["node_count"])
        case = str(samples[0]["validation_case"])
        mismatch = str(samples[0]["mismatch_label"])
        geometry = str(samples[0]["geometry_label"])
        replay_samples.extend(samples)
        for scheme in SCHEMES:
            for comparison in ("same_frame", "full_scheduler"):
                rows = u.evaluate_closed_loop(
                    samples,
                    links,
                    topology,
                    node_count,
                    case,
                    scheme,
                    comparison,
                    args.window,
                    cfg,
                    candidate_count=args.candidate_count,
                    traffic_load=args.traffic_load,
                )
                for row in rows:
                    row["experiment"] = "ns3_factory_replay_scheduler"
                    row["scenario_id"] = scenario_id
                    row["validation_case"] = case
                    row["mismatch_label"] = mismatch
                    row["geometry_label"] = geometry
                all_cycle_rows.extend(rows)

    summary = aggregate_with_case(all_cycle_rows)
    residuals = residual_characteristics_by_case(samples_by_scenario)
    outputs = [
        args.output_dir / "replay_samples_downsampled.csv",
        args.output_dir / "cycle_metrics.csv",
        args.output_dir / "summary.csv",
        args.output_dir / "residual_characteristics_by_case.csv",
        args.output_dir / "manifest.json",
    ]
    u.write_csv(outputs[0], replay_samples)
    u.write_csv(outputs[1], all_cycle_rows)
    u.write_csv(outputs[2], summary)
    u.write_csv(outputs[3], residuals)
    u.write_json(
        outputs[4],
        u.manifest_payload(
            "ns3_factory_replay_scheduler_comparison",
            args.config,
            outputs[:-1],
            "completed",
            [
                f"input={args.input}",
                f"cycle_stride_s={args.cycle_stride_s}",
                f"max_cycles_per_scenario={args.max_cycles_per_scenario}",
                f"scenarios={len(samples_by_scenario)}",
                f"downsampled_samples={len(replay_samples)}",
                f"cycle_metrics={len(all_cycle_rows)}",
                "Uses real WOA/Bellhop/NS-3 timing residuals.",
                "NS3Factory event traces are empty; packet delivery/failure outcome is not claimed.",
            ],
        ),
    )
    print(f"wrote {outputs[4]}")


if __name__ == "__main__":
    main()
