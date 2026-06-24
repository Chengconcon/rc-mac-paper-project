#!/usr/bin/env python3
"""Shared helpers for native external-schedule paper evaluation."""

from __future__ import annotations

import csv
import json
import math
import statistics
import time
from pathlib import Path
from typing import Any


RUN_ID = "2026-06-18_native_external_schedule_paper_eval"
DEFAULT_OUTPUT = Path("codex_runs") / RUN_ID
EVIDENCE_SCOPE = "native_external_schedule_execution"

TIER1_SCENARIOS = ["aligned_benign", "compound_mismatch", "heavy_tail_stress"]
TIER2_SCENARIOS = [
    "aligned_benign",
    "seasonal_mismatch",
    "spatial_mismatch",
    "compound_mismatch",
    "heavy_tail_stress",
]

SCHEDULERS: dict[str, dict[str, Any]] = {
    "nominal": {
        "name": "Nominal scheduler",
        "guard": 0.0,
        "risk_scale": 1.00,
        "route_mode": "nominal",
    },
    "fixed_guard": {
        "name": "Fixed guard",
        "guard": 0.16,
        "risk_scale": 0.20,
        "route_mode": "safe",
    },
    "tail_only": {
        "name": "Tail-only residual guard",
        "guard": 0.07,
        "risk_scale": 0.45,
        "route_mode": "tail",
    },
    "covariance_only": {
        "name": "Covariance-only risk proxy",
        "guard": 0.05,
        "risk_scale": 0.62,
        "route_mode": "covariance",
    },
    "full_drr_rafo": {
        "name": "Full DRR-RAFO",
        "guard": 0.055,
        "risk_scale": 0.25,
        "route_mode": "full",
    },
    "channel_quality_route_only": {
        "name": "Channel-quality route-only",
        "guard": 0.025,
        "risk_scale": 0.38,
        "route_mode": "quality",
    },
    "channel_quality_route_plus_prop_slot": {
        "name": "Link-quality route plus propagation-aware slotting",
        "guard": 0.035,
        "risk_scale": 0.34,
        "route_mode": "lq_ps",
    },
    "rand_drr_rafo": {
        "name": "Randomized RAFO candidate organization",
        "guard": 0.055,
        "risk_scale": 0.25,
        "route_mode": "rand_rafo",
    },
}

PACKET_SIZE_BYTES = 128
SLOT_DURATION_SECONDS = 0.42
TX_DURATION_SECONDS = 0.06
FRAME_GAP_SECONDS = 0.4

NODE_POSITIONS = {
    0: [0.0, 0.0, -30.0],
    1: [220.0, -110.0, -30.0],
    2: [360.0, 80.0, -30.0],
    3: [640.0, 0.0, -30.0],
    4: [380.0, 330.0, -30.0],
}

SAFE_PAIRS = [
    [0, 1],
    [1, 0],
    [0, 2],
    [2, 0],
    [1, 2],
    [2, 1],
    [2, 3],
    [3, 2],
    [2, 4],
    [4, 2],
    [4, 3],
    [3, 4],
    [1, 3],
    [3, 1],
]

BENIGN_EXTRA_PAIRS = [
    [0, 3],
    [3, 0],
    [1, 4],
    [4, 1],
]

WORKLOADS = [
    {"src": 0, "dst": 3, "direct": [0, 3], "safe": [0, 2, 3]},
    {"src": 1, "dst": 3, "direct": [1, 3], "safe": [1, 3]},
    {"src": 0, "dst": 1, "direct": [0, 1], "safe": [0, 1]},
    {"src": 4, "dst": 3, "direct": [4, 3], "safe": [4, 3]},
    {"src": 1, "dst": 4, "direct": [1, 4], "safe": [1, 2, 4]},
    {"src": 3, "dst": 0, "direct": [3, 0], "safe": [3, 2, 0]},
]

SCENARIO_CONFIG = {
    "aligned_benign": {
        "label": "Aligned benign",
        "topology_pairs": SAFE_PAIRS + BENIGN_EXTRA_PAIRS,
        "risk": 0.10,
        "risky_indices": set(),
        "speed": 1500.0,
        "snr_offset": 0.0,
    },
    "seasonal_mismatch": {
        "label": "Seasonal mismatch",
        "topology_pairs": SAFE_PAIRS,
        "risk": 0.42,
        "risky_indices": {0},
        "speed": 1485.0,
        "snr_offset": -2.0,
    },
    "spatial_mismatch": {
        "label": "Spatial mismatch",
        "topology_pairs": SAFE_PAIRS,
        "risk": 0.50,
        "risky_indices": {4},
        "speed": 1490.0,
        "snr_offset": -3.0,
    },
    "compound_mismatch": {
        "label": "Compound mismatch",
        "topology_pairs": SAFE_PAIRS,
        "risk": 0.68,
        "risky_indices": {0, 4},
        "speed": 1475.0,
        "snr_offset": -5.0,
    },
    "heavy_tail_stress": {
        "label": "Heavy-tail stress",
        "topology_pairs": SAFE_PAIRS,
        "risk": 0.86,
        "risky_indices": {0, 4, 5},
        "speed": 1460.0,
        "snr_offset": -7.0,
    },
}


def repo_root_from(path: Path | None = None) -> Path:
    current = (path or Path.cwd()).resolve()
    for candidate in [current, *current.parents]:
        if (candidate / "schemas" / "scene.schema.json").exists():
            return candidate
    return current


def node_name(node_id: int) -> str:
    return f"node_{node_id}"


def relpath(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = []
        for row in rows:
            for key in row:
                if key not in fieldnames:
                    fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def as_float(value: Any, default: float = 0.0) -> float:
    try:
        if value in ("", None):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def as_int(value: Any, default: int = 0) -> int:
    try:
        if value in ("", None):
            return default
        return int(float(value))
    except (TypeError, ValueError):
        return default


def percentile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    pos = (len(values) - 1) * q
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return values[lo]
    frac = pos - lo
    return values[lo] * (1.0 - frac) + values[hi] * frac


def mean(values: list[float]) -> float:
    return statistics.fmean(values) if values else 0.0


def now_ms(start: float) -> float:
    return (time.perf_counter() - start) * 1000.0


def find_platform_exe(explicit: str | None = None) -> Path:
    candidates = []
    if explicit:
        candidates.append(Path(explicit))
    candidates.extend(
        [
            Path("build-vs/bin/Release/ns3_factory_demo.exe"),
            Path("build-vs/bin/Debug/ns3_factory_demo.exe"),
            Path(r"D:\Desktop\NS3_Factory\build-vs\bin\Release\ns3_factory_demo.exe"),
            Path(r"D:\Desktop\NS3_Factory\build-vs\bin\Debug\ns3_factory_demo.exe"),
        ]
    )
    for candidate in candidates:
        if candidate.exists():
            return candidate.resolve()
    raise FileNotFoundError("ns3_factory_demo.exe not found in common build paths")


def schedule_packet_count(schedule: dict[str, Any]) -> int:
    total = 0
    for frame in schedule.get("frames", []):
        for slot in frame.get("slots", []):
            total += len(slot.get("packets", []))
    return total


def schedule_frame_stats(schedule: dict[str, Any]) -> tuple[float, float]:
    frame_lengths = [as_float(frame.get("frame_duration"), 0.0) for frame in schedule.get("frames", [])]
    guards: list[float] = []
    for frame in schedule.get("frames", []):
        for slot in frame.get("slots", []):
            guards.append(as_float(slot.get("guard_before"), 0.0) + as_float(slot.get("guard_after"), 0.0))
    return mean(frame_lengths), mean(guards)
