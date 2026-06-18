#!/usr/bin/env python3
"""Generate per-seed NS3 Factory scenario JSON files for RC-MAC stages.

The generated scenarios are internal execution artifacts. They keep the JSON
shape close to existing NS3 Factory scenarios and avoid manuscript-level claims
about mismatch cases before the corresponding WOA/Bellhop environment databases
exist.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
from copy import deepcopy
from pathlib import Path
from typing import Any


DEFAULT_NS3_ROOT = Path("D:/Desktop/NS3_Factory")
DEFAULT_TEMPLATE = DEFAULT_NS3_ROOT / "scenarios" / "dimension5_native_replay_deep_120.json"
DEFAULT_ENV_DB = DEFAULT_NS3_ROOT / "data" / "env_databases" / "dimension5_18n150e_deep_env.json"
DEFAULT_MANIFEST = Path("experiment_manifests/rc_mac_final_case_manifest.csv")
DEFAULT_OUTPUT_DIR = Path("experiment_manifests/generated_scenarios/smoke")


DEPTH_SEQUENCE = [500.0, 550.0, 600.0, 650.0, 700.0, 625.0, 575.0, 675.0]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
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


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def sanitize_id(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", value.strip().lower())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    return cleaned or "case"


def as_int(row: dict[str, str], key: str) -> int:
    return int(float(row[key]))


def as_float(row: dict[str, str], key: str) -> float:
    return float(row[key])


def directed(edges: list[tuple[int, int]]) -> list[list[int]]:
    pairs: list[list[int]] = []
    seen: set[tuple[int, int]] = set()
    for a, b in edges:
        for src, dst in ((a, b), (b, a)):
            if src == dst or (src, dst) in seen:
                continue
            seen.add((src, dst))
            pairs.append([src, dst])
    return pairs


def chain_positions(n: int, spacing_m: float) -> list[tuple[float, float, float]]:
    return [(i * spacing_m, 0.0, DEPTH_SEQUENCE[i % len(DEPTH_SEQUENCE)]) for i in range(n)]


def mesh_positions(n: int, scene_scale_m: float) -> list[tuple[float, float, float]]:
    if n == 1:
        return [(scene_scale_m / 2.0, scene_scale_m / 2.0, DEPTH_SEQUENCE[0])]

    base = [
        (0.10, 0.50),
        (0.50, 0.10),
        (0.90, 0.50),
        (0.50, 0.90),
        (0.25, 0.25),
        (0.75, 0.75),
        (0.25, 0.75),
        (0.75, 0.25),
        (0.50, 0.50),
        (0.10, 0.10),
        (0.90, 0.90),
        (0.10, 0.90),
    ]
    points: list[tuple[float, float, float]] = []
    for i in range(n):
        if i < len(base):
            x_norm, y_norm = base[i]
        else:
            angle = 2.0 * math.pi * (i - len(base)) / max(1, n - len(base))
            x_norm = 0.5 + 0.35 * math.cos(angle)
            y_norm = 0.5 + 0.35 * math.sin(angle)
        points.append((x_norm * scene_scale_m, y_norm * scene_scale_m, DEPTH_SEQUENCE[i % len(DEPTH_SEQUENCE)]))
    return points


def cluster_positions(
    n: int,
    scene_scale_m: float,
    intra_cluster_m: float,
    inter_cluster_m: float,
) -> list[tuple[float, float, float]]:
    left_count = (n + 1) // 2
    right_count = n - left_count
    radius = max(200.0, intra_cluster_m / 2.5)
    center_a = (scene_scale_m * 0.20, scene_scale_m * 0.50)
    center_b = (center_a[0] + inter_cluster_m, scene_scale_m * 0.50)
    max_x = max(scene_scale_m * 0.95, center_b[0] + radius)
    if max_x > scene_scale_m:
        center_b = (scene_scale_m * 0.80, scene_scale_m * 0.50)

    points: list[tuple[float, float, float]] = []
    for cluster_index, (count, center) in enumerate(((left_count, center_a), (right_count, center_b))):
        for j in range(count):
            idx = len(points)
            angle = 2.0 * math.pi * j / max(1, count) + cluster_index * 0.35
            x = center[0] + radius * math.cos(angle)
            y = center[1] + radius * math.sin(angle)
            points.append((x, y, DEPTH_SEQUENCE[idx % len(DEPTH_SEQUENCE)]))
    return points


def euclidean_xy(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def chain_pairs(n: int) -> list[list[int]]:
    edges = [(i, i + 1) for i in range(n - 1)]
    edges.extend((i, i + 2) for i in range(n - 2))
    return directed(edges)


def mesh_pairs(points: list[tuple[float, float, float]], max_degree: int = 3) -> list[list[int]]:
    n = len(points)
    undirected: set[tuple[int, int]] = set()
    for i in range(n):
        distances = sorted(
            ((euclidean_xy(points[i], points[j]), j) for j in range(n) if j != i),
            key=lambda item: item[0],
        )
        for _, j in distances[:max_degree]:
            a, b = sorted((i, j))
            undirected.add((a, b))
    return directed(sorted(undirected))


def cluster_pairs(n: int) -> list[list[int]]:
    left_count = (n + 1) // 2
    left = list(range(left_count))
    right = list(range(left_count, n))
    edges: list[tuple[int, int]] = []
    for group in (left, right):
        for i, a in enumerate(group):
            for b in group[i + 1 :]:
                edges.append((a, b))
    bridge_count = min(len(left), len(right), 2)
    for i in range(bridge_count):
        edges.append((left[i], right[i]))
    if len(right) >= 2 and len(left) >= 2:
        edges.append((left[-1], right[0]))
    return directed(edges)


def build_geometry(row: dict[str, str]) -> tuple[list[tuple[float, float, float]], list[list[int]]]:
    n = as_int(row, "node_count")
    topology = row["topology"]
    if topology == "chain":
        points = chain_positions(n, as_float(row, "chain_spacing_m"))
        return points, chain_pairs(n)
    if topology == "mesh_diamond":
        points = mesh_positions(n, as_float(row, "scene_scale_m"))
        return points, mesh_pairs(points, max_degree=3)
    if topology in {"local_cluster", "sparse_cluster"}:
        points = cluster_positions(
            n,
            as_float(row, "scene_scale_m"),
            as_float(row, "intra_cluster_m"),
            as_float(row, "inter_cluster_m"),
        )
        return points, cluster_pairs(n)
    raise ValueError(f"unsupported topology: {topology}")


def velocity_components(node_id: int, speed_mps: float, seed: int) -> tuple[float, float, float]:
    angle_deg = (seed % 360) + 47.0 * node_id
    angle = math.radians(angle_deg)
    horizontal = max(0.0, speed_mps)
    vx = horizontal * math.cos(angle)
    vy = horizontal * math.sin(angle)
    vz = 0.08 * ((node_id % 3) - 1)
    return round(vx, 4), round(vy, 4), round(vz, 4)


def build_nodes(points: list[tuple[float, float, float]], speed_mps: float, seed: int) -> list[dict[str, Any]]:
    nodes: list[dict[str, Any]] = []
    for node_id, (x, y, z) in enumerate(points):
        vx, vy, vz = velocity_components(node_id, speed_mps, seed)
        nodes.append(
            {
                "id": node_id,
                "role": "sensor",
                "position": [round(x, 3), round(y, 3), round(z, 3)],
                "communication_range_m": 5000,
                "tx_power_db": 190,
                "center_frequency_hz": 12000,
                "mobility": {
                    "model": "constant_velocity",
                    "vx": vx,
                    "vy": vy,
                    "vz": vz,
                },
                "routing": {
                    "protocol": "static",
                },
            }
        )
    return nodes


def build_transmission_params(env_db: dict[str, Any]) -> dict[str, Any]:
    artifacts = env_db.get("artifacts", {})
    build = env_db.get("build", {})
    params: dict[str, Any] = {
        "environment_database_id": env_db["id"],
        "grid_file": artifacts["grid_file"],
        "arr_json_file": artifacts.get("arr_json_file", ""),
        "bathymetry_file": artifacts.get("bathymetry_file", ""),
        "arrivals_query_mode": "interpolate",
    }
    if build.get("source_level_db") is not None:
        params["source_level_db"] = build["source_level_db"]
    if build.get("water_depth_m") is not None:
        params["water_depth_m"] = build["water_depth_m"]
    if build.get("max_bounces") is not None:
        params["max_bounces"] = build["max_bounces"]
    return params


def scenario_description(row: dict[str, str], seed: int) -> str:
    mismatch = row["mismatch_profile"]
    stage = row["stage"]
    mismatch_note = (
        f"The mismatch profile is an execution label in {stage} generation; "
        "this scenario still uses the available dimension5_18n150e_deep_env database."
        if mismatch != "aligned"
        else f"Aligned {stage} scenario using the available dimension5_18n150e_deep_env database."
    )
    return (
        f"RC-MAC {stage} scenario from case {row['case_id']} with seed {seed}. "
        f"topology={row['topology']}, geometry={row['geometry_profile']}, "
        f"N={row['node_count']}, mismatch_label={mismatch}. {mismatch_note}"
    )


def build_scenario(
    template: dict[str, Any],
    env_db: dict[str, Any],
    row: dict[str, str],
    seed: int,
    stats_root: str,
) -> dict[str, Any]:
    scenario = deepcopy(template)
    safe_case = sanitize_id(row["case_id"])
    scenario_id = f"rcmac_{safe_case}_seed_{seed}"
    points, pairs = build_geometry(row)

    scenario["simulation"] = {
        "duration": as_float(row, "simulation_duration_s"),
        "scheduler": "virtual",
        "seed": seed,
        "time_step_ms": 1000,
    }
    scenario["scenario_metadata"] = {
        "scenario_id": scenario_id,
        "name": scenario_id,
        "version": "1.0.0",
        "project_tags": [
            "rc_mac",
            f"tmc_{row['stage']}",
            row["topology"],
            row["geometry_profile"],
            row["mismatch_profile"],
            f"n{row['node_count']}",
        ],
        "description": scenario_description(row, seed),
    }
    scenario["nodes"] = build_nodes(points, as_float(row, "speed_mps"), seed)
    scenario["topology"] = {
        "deployment_type": "p2p",
        "logical_type": row["topology"],
        "pairs": pairs,
    }
    scenario["environment"] = {
        "boundary": {
            "surface": "calm",
            "bottom": "sand",
        },
    }
    scenario["noise"] = {
        "composition": [
            {
                "type": "ambient_constant",
                "value_db": 50,
            }
        ]
    }
    scenario["transmission"] = {
        "type": "bellhop",
        "params": build_transmission_params(env_db),
    }
    scenario["measurement"] = {
        "engine_name": "default_measurement_engine",
        "outputs": [
            "first_arrival_delay",
            "multipath_profile",
            "received_level",
            "pseudo_range",
        ],
        "noise_std": 2.0,
        "dr_noise_std": 0.22,
    }
    scenario["output"] = {
        "trace": "ascii",
        "stats_file": f"{stats_root}/{scenario_id}_summary.csv",
        "archive_experiment": False,
    }
    scenario["ui"] = {
        "theme": "ocean_tech",
        "enable_3d_view": False,
        "default_dashboard": "studio",
    }
    return scenario


def validate_scenario(scenario: dict[str, Any]) -> None:
    required = [
        "simulation",
        "scenario_metadata",
        "nodes",
        "topology",
        "environment",
        "noise",
        "transmission",
        "measurement",
        "output",
        "ui",
    ]
    missing = [key for key in required if key not in scenario]
    if missing:
        raise ValueError(f"missing required top-level fields: {missing}")
    if not scenario["nodes"]:
        raise ValueError("scenario has no nodes")
    node_ids = {int(node["id"]) for node in scenario["nodes"]}
    for src, dst in scenario["topology"].get("pairs", []):
        if src not in node_ids or dst not in node_ids:
            raise ValueError(f"invalid pair [{src}, {dst}] for node ids {sorted(node_ids)}")
    params = scenario["transmission"].get("params", {})
    if scenario["transmission"].get("type") == "bellhop" and not params.get("grid_file"):
        raise ValueError("bellhop scenario missing transmission.params.grid_file")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate RC-MAC stage scenarios.")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    parser.add_argument("--env-db", type=Path, default=DEFAULT_ENV_DB)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--stage", default="smoke")
    parser.add_argument("--stats-root", default="")
    parser.add_argument("--executable-output-dir", type=Path, default=None)
    args = parser.parse_args()

    rows = [row for row in read_csv(args.manifest) if row["stage"] == args.stage]
    if not rows:
        raise SystemExit(f"no rows found for stage={args.stage}")

    template = load_json(args.template)
    env_db = load_json(args.env_db)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    if args.executable_output_dir is not None:
        args.executable_output_dir.mkdir(parents=True, exist_ok=True)
    stats_root = args.stats_root or f"results/rc_mac_{args.stage}"

    index_rows: list[dict[str, object]] = []
    for row in rows:
        seed_start = as_int(row, "seed_start")
        seed_count = as_int(row, "seed_count")
        for offset in range(seed_count):
            seed = seed_start + offset
            scenario = build_scenario(template, env_db, row, seed, stats_root)
            validate_scenario(scenario)
            scenario_id = scenario["scenario_metadata"]["scenario_id"]
            scenario_path = args.output_dir / f"{scenario_id}.json"
            with scenario_path.open("w", encoding="utf-8") as f:
                json.dump(scenario, f, ensure_ascii=False, indent=2)
                f.write("\n")
            executable_scenario_path = ""
            if args.executable_output_dir is not None:
                executable_path = args.executable_output_dir / f"{scenario_id}.json"
                with executable_path.open("w", encoding="utf-8") as f:
                    json.dump(scenario, f, ensure_ascii=False, indent=2)
                    f.write("\n")
                executable_scenario_path = executable_path.as_posix()
            index_rows.append(
                {
                    "scenario_id": scenario_id,
                    "case_id": row["case_id"],
                    "stage": row["stage"],
                    "seed": seed,
                    "scenario_file": scenario_path.as_posix(),
                    "executable_scenario_file": executable_scenario_path,
                    "stats_file": scenario["output"]["stats_file"],
                    "node_count": row["node_count"],
                    "topology": row["topology"],
                    "geometry_profile": row["geometry_profile"],
                    "mismatch_profile": row["mismatch_profile"],
                    "pair_count": len(scenario["topology"]["pairs"]),
                    "environment_database_id": env_db["id"],
                }
            )

    index_path = args.output_dir / f"{args.stage}_scenario_index.csv"
    write_csv(index_path, index_rows)

    summary = {
        "stage": args.stage,
        "case_group_count": len(rows),
        "scenario_count": len(index_rows),
        "output_dir": str(args.output_dir),
        "index_path": str(index_path),
        "stats_root": stats_root,
        "executable_output_dir": str(args.executable_output_dir) if args.executable_output_dir else "",
        "environment_database_id": env_db["id"],
        "note": "Mismatch labels beyond aligned are execution labels until matching environment databases are generated.",
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
