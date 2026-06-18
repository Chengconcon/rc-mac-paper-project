#!/usr/bin/env python3
"""Import archived NS3_Factory WOA/Bellhop/NS-3 validation results.

The importer is intentionally read-only with respect to NS3_Factory. It scans
the existing validation CSV/rays outputs and writes replay-ready residual
samples plus a compact manifest under this repository.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean


DEFAULT_NS3_ROOT = Path(r"D:\Desktop\NS3_Factory")
DEFAULT_OUT_DIR = Path("experiments/rc_mac_closed_loop/results/ns3_factory_replay")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def safe_float(value: object, default: float = 0.0) -> float:
    try:
        if value in {"", None, "nan", "NaN"}:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def safe_int(value: object, default: int = 0) -> int:
    try:
        if value in {"", None}:
            return default
        return int(float(value))
    except (TypeError, ValueError):
        return default


def percentile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    pos = (len(ordered) - 1) * q
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return ordered[int(pos)]
    weight = pos - lo
    return ordered[lo] * (1 - weight) + ordered[hi] * weight


def stddev(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    mu = mean(values)
    return math.sqrt(sum((v - mu) ** 2 for v in values) / (len(values) - 1))


def load_scene_meta(ns3_root: Path, scenario_id: str) -> dict[str, object]:
    path = ns3_root / "scenarios" / "rc_mac_validation" / f"{scenario_id}.json"
    if not path.exists():
        return {
            "scenario_id": scenario_id,
            "node_count": "",
            "tags": [],
            "mismatch_label": "",
            "topology_label": "",
            "geometry_label": "",
        }
    data = json.loads(path.read_text(encoding="utf-8"))
    metadata = data.get("scenario_metadata", {})
    tags = [str(tag) for tag in metadata.get("project_tags", [])]
    node_count = len(data.get("nodes", []))
    mismatch_label = next(
        (tag for tag in tags if tag in {"aligned", "seasonal", "spatial", "compound", "biased", "drifted", "stress"}),
        "",
    )
    topology_label = next(
        (
            tag
            for tag in tags
            if tag in {"mesh_diamond", "local_cluster", "chain", "star"} or tag.endswith("_topology")
        ),
        "",
    )
    geometry_label = next((tag for tag in tags if "km" in tag or "dimension" in tag or tag.startswith("cluster_")), "")
    return {
        "scenario_id": scenario_id,
        "node_count": node_count,
        "tags": tags,
        "mismatch_label": mismatch_label,
        "topology_label": topology_label,
        "geometry_label": geometry_label,
        "description": metadata.get("description", ""),
    }


def load_rays(path: Path) -> dict[tuple[int, int], dict[str, float]]:
    if not path.exists():
        return {}
    try:
        entries = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    result: dict[tuple[int, int], dict[str, float]] = {}
    for entry in entries:
        tx = safe_int(entry.get("tx_id"))
        rx = safe_int(entry.get("rx_id"))
        rays = entry.get("rays", []) or []
        delays = [safe_float(ray.get("delay_s")) for ray in rays]
        amps = [safe_float(ray.get("amplitude_db")) for ray in rays]
        spread = max(delays) - min(delays) if delays else 0.0
        direct_count = sum(
            1
            for ray in rays
            if safe_int(ray.get("surface_bounces")) == 0 and safe_int(ray.get("bottom_bounces")) == 0
        )
        bounced_count = max(len(rays) - direct_count, 0)
        result[(tx, rx)] = {
            "ray_count": len(rays),
            "ray_delay_spread_s": spread,
            "ray_direct_count": direct_count,
            "ray_bounced_count": bounced_count,
            "strongest_ray_db": max(amps) if amps else 0.0,
        }
    return result


def asset_manifest(ns3_root: Path, out_dir: Path, scenario_count: int, sample_count: int) -> dict[str, object]:
    woa_files = sorted(str(path) for path in (ns3_root / "data" / "woss_cache" / "_remote" / "woa23").glob("*.nc"))
    bellhop_arr = sorted(str(path) for path in (ns3_root / "data" / "bellhop").glob("*.arr"))
    bellhop_json = sorted(str(path) for path in (ns3_root / "data" / "bellhop").glob("*_arrivals.json"))
    bellhop_grid = sorted(str(path) for path in (ns3_root / "data" / "bellhop").glob("*_grid.json"))
    ns3_exe = ns3_root / "build-vs" / "bin" / "Release" / "ns3_factory_demo.exe"
    return {
        "ns3_root": str(ns3_root),
        "out_dir": str(out_dir),
        "ns3_executable": str(ns3_exe),
        "ns3_executable_exists": ns3_exe.exists(),
        "woa23_file_count": len(woa_files),
        "woa23_files": woa_files,
        "bellhop_arr_count": len(bellhop_arr),
        "bellhop_arr_files": bellhop_arr,
        "bellhop_arrivals_json_count": len(bellhop_json),
        "bellhop_arrivals_json_files": bellhop_json,
        "bellhop_grid_count": len(bellhop_grid),
        "bellhop_grid_files": bellhop_grid,
        "imported_scenario_count": scenario_count,
        "imported_sample_count": sample_count,
    }


def build_samples(ns3_root: Path) -> tuple[list[dict[str, object]], list[dict[str, object]], dict[str, dict[str, object]]]:
    results_dir = ns3_root / "results" / "rc_mac_validation"
    summary_files = sorted(results_dir.glob("*_summary.csv"))
    samples: list[dict[str, object]] = []
    scene_meta: dict[str, dict[str, object]] = {}

    for summary_path in summary_files:
        scenario_id = summary_path.name.removesuffix("_summary.csv")
        meta = load_scene_meta(ns3_root, scenario_id)
        scene_meta[scenario_id] = meta
        ray_map = load_rays(summary_path.with_name(f"{scenario_id}_summary_rays.json"))
        for idx, row in enumerate(read_csv(summary_path)):
            tx = safe_int(row.get("tx_id"))
            rx = safe_int(row.get("rx_id"))
            delay_s = safe_float(row.get("delay_s"))
            first_arrival_s = safe_float(row.get("first_arrival_delay_s"))
            residual_s = first_arrival_s - delay_s
            ray_info = ray_map.get((tx, rx), {})
            samples.append(
                {
                    "scenario_id": scenario_id,
                    "sample_index": idx,
                    "time_s": safe_float(row.get("time_s")),
                    "node_count": meta.get("node_count", ""),
                    "mismatch_label": meta.get("mismatch_label", ""),
                    "topology_label": meta.get("topology_label", ""),
                    "geometry_label": meta.get("geometry_label", ""),
                    "tx_id": tx,
                    "rx_id": rx,
                    "link_id": f"{tx}->{rx}",
                    "delay_s": delay_s,
                    "first_arrival_delay_s": first_arrival_s,
                    "delay_residual_s": residual_s,
                    "abs_delay_residual_s": abs(residual_s),
                    "receive_power_db": safe_float(row.get("receive_power_db")),
                    "received_level_db": safe_float(row.get("received_level_db")),
                    "noise_level_db": safe_float(row.get("noise_level_db")),
                    "snr_db": safe_float(row.get("snr_db")),
                    "pseudo_range_m": safe_float(row.get("pseudo_range_m")),
                    "multipath_count": safe_int(row.get("multipath_count")),
                    "is_nlos": safe_int(row.get("is_nlos")),
                    "arc_length_m": safe_float(row.get("arc_length_m")),
                    "nlos_bias_m": safe_float(row.get("nlos_bias_m")),
                    "ray_count": safe_int(ray_info.get("ray_count")),
                    "ray_delay_spread_s": safe_float(ray_info.get("ray_delay_spread_s")),
                    "ray_direct_count": safe_int(ray_info.get("ray_direct_count")),
                    "ray_bounced_count": safe_int(ray_info.get("ray_bounced_count")),
                    "strongest_ray_db": safe_float(ray_info.get("strongest_ray_db")),
                }
            )

    grouped: dict[str, list[dict[str, object]]] = defaultdict(list)
    for sample in samples:
        grouped[str(sample["scenario_id"])].append(sample)

    summaries: list[dict[str, object]] = []
    for scenario_id, rows in grouped.items():
        residuals = [safe_float(row["delay_residual_s"]) for row in rows]
        abs_residuals = [abs(v) for v in residuals]
        snrs = [safe_float(row["snr_db"]) for row in rows]
        spreads = [safe_float(row["ray_delay_spread_s"]) for row in rows]
        nlos = [safe_float(row["is_nlos"]) for row in rows]
        multipath = [safe_float(row["multipath_count"]) for row in rows]
        meta = scene_meta.get(scenario_id, {})
        summaries.append(
            {
                "scenario_id": scenario_id,
                "sample_count": len(rows),
                "node_count": meta.get("node_count", ""),
                "mismatch_label": meta.get("mismatch_label", ""),
                "topology_label": meta.get("topology_label", ""),
                "geometry_label": meta.get("geometry_label", ""),
                "delay_residual_mean_s": mean(residuals) if residuals else 0.0,
                "delay_residual_std_s": stddev(residuals),
                "abs_delay_residual_mean_s": mean(abs_residuals) if abs_residuals else 0.0,
                "abs_delay_residual_p95_s": percentile(abs_residuals, 0.95),
                "abs_delay_residual_max_s": max(abs_residuals) if abs_residuals else 0.0,
                "snr_mean_db": mean(snrs) if snrs else 0.0,
                "snr_p05_db": percentile(snrs, 0.05),
                "nlos_fraction": mean(nlos) if nlos else 0.0,
                "multipath_count_mean": mean(multipath) if multipath else 0.0,
                "ray_delay_spread_mean_s": mean(spreads) if spreads else 0.0,
                "ray_delay_spread_p95_s": percentile(spreads, 0.95),
            }
        )

    return samples, summaries, scene_meta


def write_notes(path: Path, manifest: dict[str, object], summaries: list[dict[str, object]]) -> None:
    worst = sorted(summaries, key=lambda row: safe_float(row["abs_delay_residual_p95_s"]), reverse=True)[:5]
    lines = [
        "# NS3_Factory replay import",
        "",
        f"- Source root: `{manifest['ns3_root']}`",
        f"- Imported scenarios: {manifest['imported_scenario_count']}",
        f"- Imported link/time samples: {manifest['imported_sample_count']}",
        f"- WOA23 files: {manifest['woa23_file_count']}",
        f"- Bellhop `.arr` files: {manifest['bellhop_arr_count']}",
        f"- Bellhop arrivals JSON files: {manifest['bellhop_arrivals_json_count']}",
        f"- NS3 executable exists: {manifest['ns3_executable_exists']}",
        "",
        "## Highest residual-p95 scenarios",
        "",
        "| scenario | N | label | abs residual p95 (s) | SNR mean (dB) | NLOS fraction |",
        "|---|---:|---|---:|---:|---:|",
    ]
    for row in worst:
        lines.append(
            "| {scenario_id} | {node_count} | {mismatch_label} | {p95:.6g} | {snr:.3f} | {nlos:.3f} |".format(
                scenario_id=row["scenario_id"],
                node_count=row["node_count"],
                mismatch_label=row["mismatch_label"],
                p95=safe_float(row["abs_delay_residual_p95_s"]),
                snr=safe_float(row["snr_mean_db"]),
                nlos=safe_float(row["nlos_fraction"]),
            )
        )
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ns3-root", type=Path, default=DEFAULT_NS3_ROOT)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = parser.parse_args()

    ns3_root = args.ns3_root.resolve()
    out_dir = args.out_dir.resolve()
    if not ns3_root.exists():
        raise FileNotFoundError(ns3_root)

    samples, summaries, scene_meta = build_samples(ns3_root)
    sample_fields = [
        "scenario_id",
        "sample_index",
        "time_s",
        "node_count",
        "mismatch_label",
        "topology_label",
        "geometry_label",
        "tx_id",
        "rx_id",
        "link_id",
        "delay_s",
        "first_arrival_delay_s",
        "delay_residual_s",
        "abs_delay_residual_s",
        "receive_power_db",
        "received_level_db",
        "noise_level_db",
        "snr_db",
        "pseudo_range_m",
        "multipath_count",
        "is_nlos",
        "arc_length_m",
        "nlos_bias_m",
        "ray_count",
        "ray_delay_spread_s",
        "ray_direct_count",
        "ray_bounced_count",
        "strongest_ray_db",
    ]
    summary_fields = [
        "scenario_id",
        "sample_count",
        "node_count",
        "mismatch_label",
        "topology_label",
        "geometry_label",
        "delay_residual_mean_s",
        "delay_residual_std_s",
        "abs_delay_residual_mean_s",
        "abs_delay_residual_p95_s",
        "abs_delay_residual_max_s",
        "snr_mean_db",
        "snr_p05_db",
        "nlos_fraction",
        "multipath_count_mean",
        "ray_delay_spread_mean_s",
        "ray_delay_spread_p95_s",
    ]
    write_csv(out_dir / "ns3_factory_replay_samples.csv", samples, sample_fields)
    write_csv(out_dir / "ns3_factory_replay_characteristics.csv", summaries, summary_fields)

    manifest = asset_manifest(ns3_root, out_dir, len(scene_meta), len(samples))
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "ns3_factory_asset_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    write_notes(out_dir / "ns3_factory_replay_notes.md", manifest, summaries)
    print(f"Imported {len(samples)} samples from {len(scene_meta)} scenarios into {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
