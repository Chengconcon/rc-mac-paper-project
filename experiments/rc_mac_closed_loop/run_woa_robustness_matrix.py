#!/usr/bin/env python3
"""Audit WOA/Bellhop/NS-3 availability and run the available timing matrix."""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import utils_metrics as u
from baselines import nspp_like_gaussian_guard as gaussian


DEFAULT_CONFIG = Path(__file__).parent / "configs" / "woa_robustness_matrix.yaml"
DEFAULT_OUTPUT = Path(__file__).parent / "results" / "woa_robustness_matrix"
DEFAULT_PLATFORM_CONFIG = Path(__file__).parent / "configs" / "woa_bellhop_ns3_case_matrix.yaml"
DEFAULT_PLATFORM_OUTPUT = Path(__file__).parent / "results" / "woa_bellhop_ns3_case_matrix"

SCHEME_MAP = {
    "Nominal": "nominal",
    "Fixed": "fixed_guard",
    "Link-level": "link_level",
    "Full RC-MAC": "full_rc_mac_max_tail",
}

METRICS = [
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
]


def run_platform_adapter(platform_config: Path, platform_output: Path) -> bool:
    root = Path(__file__).parent
    platform_output.mkdir(parents=True, exist_ok=True)
    commands = [
        [sys.executable, str(root / "prepare_woa_case_matrix.py"), "--config", str(platform_config), "--output-dir", str(platform_output)],
        [sys.executable, str(root / "run_bellhop_case_matrix.py"), "--config", str(platform_config), "--output-dir", str(platform_output)],
        [sys.executable, str(root / "run_ns3_packet_replay_adapter.py"), "--config", str(platform_config), "--output-dir", str(root / "results" / "ns3_factory_adapted"), "--execute"],
        [
            sys.executable,
            str(root / "map_ns3_packet_events.py"),
            "--input-dir",
            str(root / "results" / "ns3_factory_adapted" / "ns3_packet_event_raw"),
            "--output-dir",
            str(root / "results" / "ns3_factory_adapted"),
        ],
    ]
    log_path = platform_output / "platform_adapter_run_log.jsonl"
    ok = True
    with log_path.open("w", encoding="utf-8") as log:
        for command in commands:
            result = subprocess.run(command, cwd=str(root.parents[1]), text=True, capture_output=True)
            log.write(
                json.dumps(
                    {
                        "command": command,
                        "returncode": result.returncode,
                        "stdout": result.stdout[-2000:],
                        "stderr": result.stderr[-2000:],
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
            if result.returncode != 0:
                ok = False
                break
    u.write_json(
        platform_output / "platform_adapter_manifest.json",
        {
            "experiment": "woa_bellhop_ns3_platform_adapter",
            "status": "completed" if ok else "failed_downgrade_to_timing_replay_required",
            "commands": commands,
            "log": str(log_path),
            "outputs": [
                str(platform_output / "woa_case_manifest.json"),
                str(platform_output / "bellhop_case_manifest.json"),
                str(root / "results" / "ns3_factory_adapted" / "ns3_adapter_manifest.json"),
                str(root / "results" / "ns3_factory_adapted" / "packet_outcome_mapping_manifest.json"),
            ],
        },
    )
    return ok


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def normalize_path(path: str | Path) -> Path:
    p = Path(path)
    if not p.is_absolute():
        p = repo_root() / p
    return p


def classify_file(path: Path) -> list[str]:
    name = path.name.lower()
    suffix = path.suffix.lower()
    cats: list[str] = []
    if suffix in {".nc", ".netcdf"} and ("woa" in name or "temp" in name or "sal" in name or "ssp" in name):
        cats.append("woa_netcdf")
    if any(tok in name for tok in ("annual", "_ann", "ann_")):
        cats.append("annual_fields")
    if any(tok in name for tok in ("season", "winter", "summer", "spring", "autumn", "fall")):
        cats.append("seasonal_fields")
    if any(tok in name for tok in ("monthly", "month", "_m01", "_m02", "_m03", "_m04", "_m05", "_m06", "_m07", "_m08", "_m09", "_m10", "_m11", "_m12")):
        cats.append("monthly_fields")
    if any(tok in name for tok in ("grid", "cell", "metadata")) and suffix in {".csv", ".json", ".nc", ".txt"}:
        cats.append("grid_metadata")
    if suffix in {".arr", ".arrival", ".arrivals"} or "arrival" in name:
        cats.append("bellhop_arrivals")
    if suffix in {".shd", ".tl"} or "transmission_loss" in name or re.search(r"(^|[_-])tl([_.-]|$)", name):
        cats.append("transmission_loss")
    if "packet" in name and any(tok in name for tok in ("outcome", "delivery", "success", "failure", "rx")) and suffix in {".csv", ".json"}:
        cats.append("ns3_packet_outcomes")
    if "event" in name and suffix in {".csv", ".json"}:
        cats.append("packet_events")
    return cats


def scan_availability(roots: list[Path], timing_replay: Path) -> dict[str, object]:
    categories = {
        "woa_netcdf": [],
        "annual_fields": [],
        "seasonal_fields": [],
        "monthly_fields": [],
        "grid_metadata": [],
        "bellhop_arrivals": [],
        "transmission_loss": [],
        "ns3_packet_outcomes": [],
        "packet_events": [],
        "existing_timing_replay_samples": [],
    }
    scanned = {}
    for root in roots:
        root = root.resolve()
        scanned[str(root)] = {"exists": root.exists(), "visited_files_limited": 0}
        if not root.exists():
            continue
        visited = 0
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in {".git", ".venv", "node_modules", "__pycache__", "build-vs", "build"}]
            for filename in filenames:
                visited += 1
                path = Path(dirpath) / filename
                for cat in classify_file(path):
                    bucket = categories[cat]
                    if len(bucket) < 40:
                        bucket.append(str(path))
                if visited >= 50000:
                    break
            if visited >= 50000:
                break
        scanned[str(root)]["visited_files_limited"] = visited
    if timing_replay.exists():
        categories["existing_timing_replay_samples"].append(str(timing_replay))
    required_for_full = [
        "woa_netcdf",
        "annual_fields",
        "seasonal_fields",
        "monthly_fields",
        "grid_metadata",
        "bellhop_arrivals",
        "transmission_loss",
        "ns3_packet_outcomes",
    ]
    availability = {
        "scanned_roots": scanned,
        "categories": {key: {"available": bool(vals), "count_recorded": len(vals), "examples": vals[:10]} for key, vals in categories.items()},
        "full_matrix_ready": all(categories[key] for key in required_for_full),
        "timing_replay_available": bool(categories["existing_timing_replay_samples"]),
        "traffic_smoke_packet_events_are_formal_packet_outcomes": False,
        "required_for_full_matrix": required_for_full,
    }
    if availability["full_matrix_ready"]:
        availability["execution_mode"] = "full_ready_but_current_runner_keeps_timing_replay_until_packet_outcome_schema_is_mapped"
    elif availability["timing_replay_available"]:
        availability["execution_mode"] = "timing_replay_only"
    else:
        availability["execution_mode"] = "availability_audit_only"
    return availability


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


def evaluate_scheme(
    samples: list[dict[str, object]],
    links: list[str],
    topology: str,
    node_count: int,
    residual_model: str,
    scheme_label: str,
    comparison: str,
    cfg: dict,
) -> list[dict[str, object]]:
    if scheme_label == "Gaussian-2sigma":
        return gaussian.evaluate(
            samples,
            links,
            topology,
            node_count,
            residual_model,
            "Gaussian-2sigma",
            comparison,
            int(cfg["window"]),
            cfg,
            candidate_count=int(cfg["candidate_count"]),
            traffic_load=str(cfg["traffic_load"]),
        )
    rows = u.evaluate_closed_loop(
        samples,
        links,
        topology,
        node_count,
        residual_model,
        SCHEME_MAP[scheme_label],
        comparison,
        int(cfg["window"]),
        cfg,
        candidate_count=int(cfg["candidate_count"]),
        traffic_load=str(cfg["traffic_load"]),
    )
    for row in rows:
        row["scheme"] = scheme_label
    return rows


def summarize_scheduler(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    keys = ["validation_case", "topology", "node_count", "mismatch_label", "geometry_label", "scheme", "comparison", "traffic_load", "candidate_count", "window"]
    groups: dict[tuple[str, ...], list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        groups[tuple(str(row.get(k, "")) for k in keys)].append(row)
    out: list[dict[str, object]] = []
    for key, vals in sorted(groups.items()):
        row: dict[str, object] = {k: key[i] for i, k in enumerate(keys)}
        row["scenario_count"] = len({str(v["scenario_id"]) for v in vals})
        row["cycle_count"] = len(vals)
        row["timing_replay_only"] = True
        row["packet_outcome_available"] = False
        for metric in METRICS:
            series = [float(v[metric]) for v in vals if metric in v]
            row[f"{metric}_mean"] = u.mean(series)
            row[f"{metric}_p95"] = u.quantile(series, 0.95)
        out.append(row)
    return out


def residual_characteristics(samples_by_scenario: dict[str, list[dict[str, object]]]) -> list[dict[str, object]]:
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


def packet_outcome_summary(samples_by_scenario: dict[str, list[dict[str, object]]]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for scenario_id, samples in sorted(samples_by_scenario.items()):
        if not samples:
            continue
        first = samples[0]
        rows.append(
            {
                "scenario_id": scenario_id,
                "validation_case": first["validation_case"],
                "mismatch_label": first["mismatch_label"],
                "topology": first["topology"],
                "sample_count": len(samples),
                "packet_outcome_available": False,
                "packet_failure_rate_mean": "",
                "note": "Imported NS3Factory replay provides timing residuals only; packet delivery/failure outcome schema is unavailable.",
            }
        )
    return rows


def write_limitations(path: Path, availability: dict[str, object], scheduler_rows: list[dict[str, object]]) -> None:
    mode = availability.get("execution_mode", "unknown")
    lines = [
        "# WOA Robustness Limitations",
        "",
        f"- Execution mode: `{mode}`.",
        "- The runner audits external WOA/Bellhop/NS-3 assets, then runs the maximum imported timing-replay submatrix available in this repository.",
        "- Current imported replay rows contain WOA/Bellhop/NS-3 timing residuals and acoustic metadata, but they do not provide formal packet delivery/failure outcomes.",
        "- Traffic-smoke event summaries are not used as packet-outcome evidence.",
        f"- Scheduler summary rows generated: {len(scheduler_rows)}.",
        "- Results can support timing-collision, frame-length, update-interval, and packet-delay timing claims under imported WOA/Bellhop/NS-3 residuals.",
        "- Results cannot yet support end-to-end packet delivery, throughput, or failure-rate claims for a complete WOA robustness matrix.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--mode", choices=["timing-replay", "platform-adapter"], default="timing-replay")
    parser.add_argument("--platform-config", type=Path, default=DEFAULT_PLATFORM_CONFIG)
    parser.add_argument("--platform-output-dir", type=Path, default=DEFAULT_PLATFORM_OUTPUT)
    args = parser.parse_args()

    cfg = u.read_config(args.config)
    if args.mode == "platform-adapter":
        ok = run_platform_adapter(args.platform_config, args.platform_output_dir)
        if ok:
            print(f"wrote {args.platform_output_dir / 'platform_adapter_manifest.json'}")
            return 0
        print("platform adapter failed; downgrading to timing replay")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    timing_replay = normalize_path(cfg["timing_replay_samples"])
    roots = [Path(p) for p in cfg.get("external_roots", [])] + [Path(__file__).parent / "results" / "ns3_factory_replay"]
    availability = scan_availability(roots, timing_replay)

    outputs = [
        args.output_dir / "data_availability.json",
        args.output_dir / "woa_case_manifest.json",
        args.output_dir / "woa_residual_characteristics.csv",
        args.output_dir / "woa_scheduler_summary.csv",
        args.output_dir / "woa_packet_outcome_summary.csv",
        args.output_dir / "woa_robustness_limitations.md",
    ]
    u.write_json(outputs[0], availability)

    samples_by_scenario: dict[str, list[dict[str, object]]] = {}
    all_cycle_rows: list[dict[str, object]] = []
    if timing_replay.exists():
        samples_by_scenario = load_replay_samples(timing_replay, int(cfg["cycle_stride_s"]), int(cfg["max_cycles_per_scenario"]))
        for scenario_id, samples in sorted(samples_by_scenario.items()):
            if not samples:
                continue
            links = sorted({str(row["link_id"]) for row in samples})
            topology = str(samples[0]["topology"])
            node_count = int(samples[0]["node_count"])
            case = str(samples[0]["validation_case"])
            mismatch = str(samples[0]["mismatch_label"])
            geometry = str(samples[0]["geometry_label"])
            for scheme in cfg["schemes"]:
                for comparison in cfg["comparisons"]:
                    rows = evaluate_scheme(samples, links, topology, node_count, case, str(scheme), str(comparison), cfg)
                    for row in rows:
                        row["experiment"] = "woa_robustness_timing_replay"
                        row["scenario_id"] = scenario_id
                        row["validation_case"] = case
                        row["mismatch_label"] = mismatch
                        row["geometry_label"] = geometry
                        row["timing_replay_only"] = True
                        row["packet_outcome_available"] = False
                    all_cycle_rows.extend(rows)

    residual_rows = residual_characteristics(samples_by_scenario)
    scheduler_rows = summarize_scheduler(all_cycle_rows)
    packet_rows = packet_outcome_summary(samples_by_scenario)
    u.write_json(
        outputs[1],
        {
            "experiment": "woa_robustness_matrix",
            "timing_replay_only": True,
            "full_matrix_completed": False,
            "packet_outcome_available": False,
            "scenarios": len(samples_by_scenario),
            "cycle_metric_rows": len(all_cycle_rows),
            "scheduler_summary_rows": len(scheduler_rows),
            "schemes": cfg["schemes"],
            "comparisons": cfg["comparisons"],
            "availability_file": str(outputs[0]),
            "limitations": str(outputs[5]),
        },
    )
    u.write_csv(outputs[2], residual_rows)
    u.write_csv(outputs[3], scheduler_rows)
    u.write_csv(outputs[4], packet_rows)
    write_limitations(outputs[5], availability, scheduler_rows)
    print(f"wrote {outputs[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
