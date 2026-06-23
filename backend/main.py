"""
NS3 Factory — FastAPI 桥接层
提供：
  GET  /api/scenarios          → 列出 scenarios/ 目录下的所有场景
  GET  /api/scenario/{name}    → 返回指定场景 JSON
  GET  /api/results            → 返回最新 CSV 结果（JSON 格式）
  POST /api/run                → 启动仿真，SSE 实时推送日志
  GET  /api/status             → 返回当前运行状态
"""

from __future__ import annotations

import asyncio
from bisect import bisect_left
import copy
import csv
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

# ── 路径常量 ──────────────────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parent.parent
SCENARIOS_DIR = ROOT / "scenarios"
RESULTS_DIR = ROOT / "results"
RUN_TEMP_DIR = ROOT / ".run_tmp"
ENV_DB_DIR = ROOT / "data" / "env_databases"
WOSS_SOURCES_DIR = ROOT / "data" / "woss_sources"
WOSS_CACHE_DIR = ROOT / "data" / "woss_cache"
WOSS_REMOTE_CACHE_DIR = WOSS_CACHE_DIR / "_remote"
WOA23_REMOTE_CACHE_DIR = WOSS_REMOTE_CACHE_DIR / "woa23"
NODE_TEMPLATES_FILE = ROOT / "data" / "node_templates.json"
EXPERIMENT_TEMPLATES_DIR = ROOT / "data" / "experiment_templates"
ENV_DB_SCHEMA_VERSION = 2
# 优先使用 build 目录 (CMake 默认), 回退到 build-vs (VS IDE)
_BUILD_DIR = ROOT / "build" / "bin" / "Release"
if not _BUILD_DIR.exists():
    _BUILD_DIR = ROOT / "build-vs" / "bin" / "Release"
EXE_PATH = _BUILD_DIR / "ns3_factory_demo.exe"
HISTORY_FILE = RESULTS_DIR / "run_history.json"
EXPERIMENT_ARCHIVES_DIR = RESULTS_DIR / "experiment_archives"
app = FastAPI(title="NS3 Factory API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:4173", "http://127.0.0.1:4174", "http://127.0.0.1:4175",
        "http://localhost:4173", "http://localhost:4174", "http://localhost:4175",
    ],
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["*"],
)

# ── 全局运行状态 ───────────────────────────────────────────────────────────────
_run_state: dict = {
    "phase": "idle",       # idle | running | done | error
    "scenario": None,
    "started_at": None,
    "ended_at": None,
    "exit_code": None,
}

# 每次仿真完成后追加一条记录（持久化到 HISTORY_FILE）
def _load_history() -> list[dict]:
    if HISTORY_FILE.exists():
        try:
            return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except Exception:
            return []
    return []


_run_history: list[dict] = _load_history()
_ARRIVALS_PREVIEW_CACHE: dict[str, dict] = {}


def _save_history() -> None:
    try:
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        HISTORY_FILE.write_text(
            json.dumps(_run_history, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    except OSError:
        pass  # 写入失败不追叙，不影响运行


def _nearest_axis_index(axis: list[float], value: float) -> int:
    if not axis:
        return 0
    best_index = 0
    best_distance = abs(axis[0] - value)
    for index in range(1, len(axis)):
        distance = abs(axis[index] - value)
        if distance < best_distance:
            best_distance = distance
            best_index = index
    return best_index


def _resolve_axis_interval(axis: list[float], value: float) -> dict:
    if not axis:
        return {
            "lower_index": 0,
            "upper_index": 0,
            "lower_value": 0.0,
            "upper_value": 0.0,
            "ratio": 0.0,
            "nearest_index": 0,
        }

    nearest_index = _nearest_axis_index(axis, value)
    if len(axis) == 1:
        return {
            "lower_index": 0,
            "upper_index": 0,
            "lower_value": axis[0],
            "upper_value": axis[0],
            "ratio": 0.0,
            "nearest_index": nearest_index,
        }

    insertion_index = bisect_left(axis, value)
    if insertion_index <= 0:
        lower_index = upper_index = 0
    elif insertion_index >= len(axis):
        lower_index = upper_index = len(axis) - 1
    else:
        lower_index = insertion_index - 1
        upper_index = insertion_index

    lower_value = axis[lower_index]
    upper_value = axis[upper_index]
    if upper_index == lower_index or upper_value <= lower_value:
        ratio = 0.0
    else:
        ratio = max(0.0, min(1.0, (value - lower_value) / (upper_value - lower_value)))

    return {
        "lower_index": lower_index,
        "upper_index": upper_index,
        "lower_value": lower_value,
        "upper_value": upper_value,
        "ratio": ratio,
        "nearest_index": nearest_index,
    }


def _axis_interpolation_weights(interval: dict) -> list[tuple[int, float]]:
    lower_index = int(interval.get("lower_index", 0) or 0)
    upper_index = int(interval.get("upper_index", 0) or 0)
    ratio = float(interval.get("ratio", 0.0) or 0.0)
    if lower_index == upper_index:
        return [(lower_index, 1.0)]
    lower_weight = max(0.0, 1.0 - ratio)
    upper_weight = max(0.0, ratio)
    weights: list[tuple[int, float]] = []
    if lower_weight > 0:
        weights.append((lower_index, lower_weight))
    if upper_weight > 0:
        weights.append((upper_index, upper_weight))
    return weights or [(lower_index, 1.0)]


def _get_arrivals_components(database: dict, source_index: int, receiver_index: int, range_index: int) -> list[dict]:
    try:
        raw_components = database["arrivals"][source_index][receiver_index][range_index]
    except (IndexError, KeyError, TypeError):
        return []
    if not isinstance(raw_components, list):
        return []
    return [component for component in raw_components if isinstance(component, dict)]


def _preview_component_signature_map(components: list[dict]) -> dict[tuple[int, int, int], dict]:
    grouped: dict[tuple[int, int], list[dict]] = {}
    for component in components:
        signature = (
            int(component.get("sb", 0) or 0),
            int(component.get("bb", 0) or 0),
        )
        grouped.setdefault(signature, []).append(component)

    signature_map: dict[tuple[int, int, int], dict] = {}
    for bounce_signature, bucket in grouped.items():
        bucket.sort(key=lambda item: float(item.get("delay_s", 0.0) or 0.0))
        for ordinal, component in enumerate(bucket):
            signature_map[(bounce_signature[0], bounce_signature[1], ordinal)] = component
    return signature_map


def _preview_amplitude_db_to_linear(amplitude_db: float) -> float:
    if not math.isfinite(amplitude_db) or amplitude_db <= -900.0:
        return 0.0
    return 10.0 ** (amplitude_db / 20.0)


def _preview_amplitude_linear_to_db(amplitude_linear: float) -> float:
    if amplitude_linear <= 1e-12:
        return -999.0
    return 20.0 * math.log10(amplitude_linear)


def _interpolate_preview_components(weighted_components: list[tuple[float, list[dict]]]) -> list[dict]:
    prepared = [
        (weight, _preview_component_signature_map(components))
        for weight, components in weighted_components
        if weight > 0
    ]
    if not prepared:
        return []

    total_reference_weight = sum(weight for weight, _signature_map in prepared)
    anchor_weight, anchor_map = max(prepared, key=lambda item: item[0])
    support_by_signature: dict[tuple[int, int, int], float] = {}
    for weight, signature_map in prepared:
        for signature in signature_map:
            support_by_signature[signature] = support_by_signature.get(signature, 0.0) + weight

    inclusion_threshold = max(0.15, anchor_weight * 0.75)
    signatures = set(anchor_map)
    signatures.update(
        signature
        for signature, support_weight in support_by_signature.items()
        if support_weight >= inclusion_threshold
    )

    interpolated: list[dict] = []
    for signature in signatures:
        total_weight = 0.0
        amplitude_linear_sum = 0.0
        delay_sum = 0.0
        launch_sum = 0.0
        arrival_sum = 0.0
        path_length_sum = 0.0

        for weight, signature_map in prepared:
            component = signature_map.get(signature)
            if component is None:
                continue
            total_weight += weight
            amplitude_linear_sum += weight * _preview_amplitude_db_to_linear(float(component.get("amp_db", -999.0) or -999.0))
            delay_sum += weight * float(component.get("delay_s", 0.0) or 0.0)
            launch_sum += weight * float(component.get("launch_deg", 0.0) or 0.0)
            arrival_sum += weight * float(component.get("arrival_deg", 0.0) or 0.0)
            path_length_sum += weight * float(component.get("path_m", 0.0) or 0.0)

        if total_weight <= 0:
            continue

        if signature not in anchor_map and total_weight < max(0.1, total_reference_weight * 0.12):
            continue

        amplitude_linear = amplitude_linear_sum / total_weight
        interpolated.append({
            "amp_db": round(_preview_amplitude_linear_to_db(amplitude_linear), 2),
            "delay_s": round(delay_sum / total_weight, 8),
            "launch_deg": round(launch_sum / total_weight, 2),
            "arrival_deg": round(arrival_sum / total_weight, 2),
            "sb": int(signature[0]),
            "bb": int(signature[1]),
            "path_m": round(path_length_sum / total_weight, 2),
        })

    interpolated.sort(key=lambda item: (float(item.get("delay_s", 0.0) or 0.0), -float(item.get("amp_db", -999.0) or -999.0)))
    return interpolated


def _load_arrivals_preview_database(arr_json_file: str) -> dict:
    rel_path = _normalize_rel_data_path(arr_json_file, "arr_json_file", required=True)
    assert rel_path is not None
    full = ROOT / rel_path
    mtime_ns = full.stat().st_mtime_ns

    cached = _ARRIVALS_PREVIEW_CACHE.get(rel_path)
    if isinstance(cached, dict) and cached.get("mtime_ns") == mtime_ns:
        payload = cached.get("payload")
        if isinstance(payload, dict):
            return payload

    try:
        raw = json.loads(full.read_text(encoding="utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to parse arrivals file: {exc}") from exc

    if not isinstance(raw, dict):
        raise HTTPException(status_code=500, detail="Arrivals file root must be a JSON object.")

    try:
        source_depths = [float(value) for value in raw.get("source_depths_m", [])]
        receiver_depths = [float(value) for value in raw.get("receiver_depths_m", [])]
        ranges = [float(value) for value in raw.get("ranges_m", [])]
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=500, detail=f"Arrivals file axes are invalid: {exc}") from exc

    arrivals = raw.get("arrivals")
    if not source_depths or not receiver_depths or not ranges or not isinstance(arrivals, list):
        raise HTTPException(status_code=500, detail="Arrivals file is missing source/receiver depth axes, range axis, or arrivals data.")

    payload = {
        "path": rel_path,
        "source_depths_m": source_depths,
        "receiver_depths_m": receiver_depths,
        "ranges_m": ranges,
        "arrivals": arrivals,
    }
    _ARRIVALS_PREVIEW_CACHE[rel_path] = {
        "mtime_ns": mtime_ns,
        "payload": payload,
    }
    return payload


def _query_arrivals_preview(
    *,
    arr_json_file: str,
    tx_x: float,
    tx_y: float,
    tx_z: float,
    rx_x: float,
    rx_y: float,
    rx_z: float,
    mode: str = "interpolate",
) -> dict:
    database = _load_arrivals_preview_database(arr_json_file)

    resolved_mode = (mode or "interpolate").strip().lower()
    if resolved_mode not in {"nearest", "interpolate"}:
        raise HTTPException(status_code=400, detail="mode must be 'nearest' or 'interpolate'")

    horizontal_range = math.hypot(rx_x - tx_x, rx_y - tx_y)
    source_depth = abs(float(tx_z))
    receiver_depth = abs(float(rx_z))

    source_interval = _resolve_axis_interval(database["source_depths_m"], source_depth)
    receiver_interval = _resolve_axis_interval(database["receiver_depths_m"], receiver_depth)
    range_interval = _resolve_axis_interval(database["ranges_m"], horizontal_range)

    source_index = int(source_interval["nearest_index"])
    receiver_index = int(receiver_interval["nearest_index"])
    range_index = int(range_interval["nearest_index"])

    if resolved_mode == "nearest":
        raw_components = _get_arrivals_components(database, source_index, receiver_index, range_index)
        response_mode = "nearest"
        contributing_samples = 1
    else:
        weighted_components: list[tuple[float, list[dict]]] = []
        for source_corner_index, source_weight in _axis_interpolation_weights(source_interval):
            for receiver_corner_index, receiver_weight in _axis_interpolation_weights(receiver_interval):
                for range_corner_index, range_weight in _axis_interpolation_weights(range_interval):
                    weight = source_weight * receiver_weight * range_weight
                    if weight <= 0:
                        continue
                    weighted_components.append((
                        weight,
                        _get_arrivals_components(database, source_corner_index, receiver_corner_index, range_corner_index),
                    ))

        raw_components = _interpolate_preview_components(weighted_components)
        contributing_samples = len(weighted_components)
        response_mode = "interpolated" if contributing_samples > 1 else "nearest"

    rays: list[dict] = []
    if isinstance(raw_components, list):
        for component in raw_components:
            if not isinstance(component, dict):
                continue
            rays.append({
                "delay_s": float(component.get("delay_s", 0.0) or 0.0),
                "amplitude_db": float(component.get("amp_db", 0.0) or 0.0),
                "surface_bounces": int(component.get("sb", 0) or 0),
                "bottom_bounces": int(component.get("bb", 0) or 0),
                "launch_angle_deg": float(component.get("launch_deg", 0.0) or 0.0),
                "arrival_angle_deg": float(component.get("arrival_deg", 0.0) or 0.0),
                "path_length_m": float(component.get("path_m", 0.0) or 0.0),
            })

    return {
        "mode": response_mode,
        "contributing_samples": contributing_samples,
        "query_distance_m": horizontal_range,
        "nearest_range_m": database["ranges_m"][range_index],
        "range_bounds_m": [range_interval["lower_value"], range_interval["upper_value"]],
        "query_source_depth_m": source_depth,
        "nearest_source_depth_m": database["source_depths_m"][source_index],
        "source_depth_bounds_m": [source_interval["lower_value"], source_interval["upper_value"]],
        "query_receiver_depth_m": receiver_depth,
        "nearest_receiver_depth_m": database["receiver_depths_m"][receiver_index],
        "receiver_depth_bounds_m": [receiver_interval["lower_value"], receiver_interval["upper_value"]],
        "rays": rays,
    }


def _extract_environment_sampling_axes(artifacts: dict, build: dict) -> tuple[list[float], list[float]]:
    source_depths = _normalize_float_list(build.get("source_depths"))
    receiver_depths = _normalize_float_list(build.get("receiver_depths"))
    source_depth = _optional_float(build.get("source_depth_m"))
    if not source_depths and source_depth is not None:
        source_depths = [source_depth]

    arr_json_file = _optional_text(artifacts.get("arr_json_file"))
    if arr_json_file and (not source_depths or not receiver_depths):
        try:
            database = _load_arrivals_preview_database(arr_json_file)
            if not source_depths:
                source_depths = [float(value) for value in database.get("source_depths_m", [])]
            if not receiver_depths:
                receiver_depths = [float(value) for value in database.get("receiver_depths_m", [])]
        except Exception:
            pass

    return source_depths, receiver_depths


def _to_workspace_path(path: Path | None) -> str | None:
    if path is None:
        return None
    try:
        return str(path.relative_to(ROOT)).replace("\\", "/")
    except ValueError:
        return str(path).replace("\\", "/")


def _make_experiment_archive_id(scenario_name: str, timestamp: float) -> str:
    stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(timestamp))
    milliseconds = int((timestamp - int(timestamp)) * 1000)
    safe_scenario = re.sub(r"[^a-zA-Z0-9_-]", "", scenario_name) or "scenario"
    return f"{stamp}-{safe_scenario}-{milliseconds:03d}"


def _normalize_experiment_archive_id(archive_id: str) -> str:
    normalized = (archive_id or "").strip()
    if not normalized or any(token in normalized for token in ("/", "\\", "..")):
        raise HTTPException(status_code=400, detail="Invalid archive id.")
    return normalized


def _archive_manifest_path(archive_id: str) -> Path:
    return EXPERIMENT_ARCHIVES_DIR / archive_id / "manifest.json"


def _load_scenario_payload(name: str) -> dict:
    path = _scenario_path(name)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Scenario not found.")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Scenario '{name}' is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise HTTPException(status_code=400, detail=f"Scenario '{name}' must be a JSON object.")
    return data


def _copy_artifact_to_archive(source: Path | None, archive_dir: Path, target_name: str | None = None) -> str | None:
    if source is None or not source.exists() or not source.is_file():
        return None
    archive_dir.mkdir(parents=True, exist_ok=True)
    destination = archive_dir / (target_name or source.name)
    shutil.copy2(source, destination)
    return _to_workspace_path(destination)


def _numeric_values(rows: list[dict], key: str) -> list[float]:
    values: list[float] = []
    for row in rows:
        value = row.get(key)
        if isinstance(value, bool):
            continue
        if isinstance(value, (int, float)):
            values.append(float(value))
    return values


def _summarize_results(results: list[dict], events: list[dict], rays: list[dict]) -> dict:
    delays = _numeric_values(results, "delay_s")
    levels = _numeric_values(results, "received_level_db")
    snrs = _numeric_values(results, "snr_db")
    tx_ids = {row.get("tx_id") for row in results if row.get("tx_id") is not None}
    rx_ids = {row.get("rx_id") for row in results if row.get("rx_id") is not None}
    event_codes = sorted({str(row.get("event_code")) for row in events if row.get("event_code")})

    return {
        "rows": len(results),
        "event_rows": len(events),
        "ray_rows": len(rays),
        "transmitter_count": len(tx_ids),
        "receiver_count": len(rx_ids),
        "avg_delay_s": (sum(delays) / len(delays)) if delays else None,
        "max_delay_s": max(delays) if delays else None,
        "avg_received_level_db": (sum(levels) / len(levels)) if levels else None,
        "min_received_level_db": min(levels) if levels else None,
        "avg_snr_db": (sum(snrs) / len(snrs)) if snrs else None,
        "unique_event_code_count": len(event_codes),
        "event_codes": event_codes[:8],
    }


def _build_experiment_archive(
    *,
    scenario_name: str,
    scenario_payload: dict,
    resolved_scene_path: Path | None,
    exit_code: int,
    ended_at: float,
    results: list[dict],
    events: list[dict],
    recent_logs: list[str],
    csv_file: Path | None,
    event_file: Path | None,
) -> dict | None:
    output = scenario_payload.get("output")
    if not isinstance(output, dict) or not bool(output.get("archive_experiment")):
        return None

    archive_id = _make_experiment_archive_id(scenario_name, ended_at)
    archive_dir = EXPERIMENT_ARCHIVES_DIR / archive_id
    archive_dir.mkdir(parents=True, exist_ok=True)

    scenario_snapshot = _copy_artifact_to_archive(_scenario_path(scenario_name), archive_dir, "scenario_snapshot.json")
    execution_scene = _copy_artifact_to_archive(resolved_scene_path, archive_dir, "execution_scene.json")
    results_csv = _copy_artifact_to_archive(csv_file, archive_dir)
    events_json = _copy_artifact_to_archive(event_file, archive_dir)

    rays_file = None
    if csv_file is not None:
        candidate = csv_file.parent / f"{csv_file.stem}_rays.json"
        if candidate.exists() and candidate.is_file():
            rays_file = candidate
    rays = _read_json_records(rays_file) if rays_file else []
    rays_json = _copy_artifact_to_archive(rays_file, archive_dir)

    transmission = scenario_payload.get("transmission") if isinstance(scenario_payload.get("transmission"), dict) else {}
    transmission_params = transmission.get("params") if isinstance(transmission.get("params"), dict) else {}
    scenario_meta = scenario_payload.get("scenario_metadata") if isinstance(scenario_payload.get("scenario_metadata"), dict) else {}
    manifest_path = archive_dir / "manifest.json"
    manifest = {
        "id": archive_id,
        "scenario": scenario_name,
        "created_at": ended_at,
        "status": "success" if exit_code == 0 else "error",
        "exit_code": exit_code,
        "trace_mode": str(output.get("trace") or ""),
        "transmission_type": str(transmission.get("type") or ""),
        "environment_database_id": transmission_params.get("environment_database_id"),
        "scenario_metadata": {
            "name": str(scenario_meta.get("name") or scenario_name),
            "version": str(scenario_meta.get("version") or ""),
            "description": str(scenario_meta.get("description") or ""),
        },
        "summary": _summarize_results(results, events, rays),
        "files": {
            "manifest": _to_workspace_path(manifest_path),
            "scenario_snapshot": scenario_snapshot,
            "execution_scene": execution_scene,
            "results_csv": results_csv,
            "events_json": events_json,
            "rays_json": rays_json,
        },
        "logs": recent_logs[-20:],
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def _read_experiment_archive_manifest(archive_id: str) -> dict:
    manifest_path = _archive_manifest_path(archive_id)
    if not manifest_path.exists() or not manifest_path.is_file():
        raise HTTPException(status_code=404, detail=f"Experiment archive '{archive_id}' not found.")
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Experiment archive '{archive_id}' is unreadable: {exc}") from exc
    if not isinstance(data, dict):
        raise HTTPException(status_code=500, detail=f"Experiment archive '{archive_id}' manifest is invalid.")
    return data


def _resolve_workspace_data_path(path_text: str | None) -> Path | None:
    normalized = str(path_text or "").strip().replace("\\", "/")
    if not normalized:
        return None
    candidate = (ROOT / normalized).resolve()
    try:
        candidate.relative_to(ROOT.resolve())
    except ValueError:
        return None
    if not candidate.exists() or not candidate.is_file():
        return None
    return candidate


def _build_experiment_archive_detail(manifest: dict) -> dict:
    files = manifest.get("files") if isinstance(manifest.get("files"), dict) else {}
    results_path = _resolve_workspace_data_path(files.get("results_csv"))
    events_path = _resolve_workspace_data_path(files.get("events_json"))
    rays_path = _resolve_workspace_data_path(files.get("rays_json"))

    detail = dict(manifest)
    detail["metrics"] = _read_csv_results(results_path) if results_path else []
    detail["events"] = _read_json_records(events_path) if events_path else []
    detail["rays"] = _read_json_records(rays_path) if rays_path else []
    return detail


def _to_report_number(value: object) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _to_report_int(value: object) -> int:
    if isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    return 0


def _build_experiment_report_snapshot(manifest: dict) -> dict:
    summary = manifest.get("summary") if isinstance(manifest.get("summary"), dict) else {}
    event_codes = summary.get("event_codes") if isinstance(summary.get("event_codes"), list) else []
    scenario_metadata = manifest.get("scenario_metadata") if isinstance(manifest.get("scenario_metadata"), dict) else {}
    return {
        "id": str(manifest.get("id") or ""),
        "scenario": str(manifest.get("scenario") or ""),
        "created_at": float(manifest.get("created_at") or 0),
        "status": str(manifest.get("status") or "unknown"),
        "exit_code": _to_report_int(manifest.get("exit_code")),
        "trace_mode": str(manifest.get("trace_mode") or ""),
        "transmission_type": str(manifest.get("transmission_type") or ""),
        "environment_database_id": manifest.get("environment_database_id"),
        "scenario_metadata": {
            "name": str(scenario_metadata.get("name") or manifest.get("scenario") or ""),
            "version": str(scenario_metadata.get("version") or ""),
            "description": str(scenario_metadata.get("description") or ""),
        },
        "rows": _to_report_int(summary.get("rows")),
        "event_rows": _to_report_int(summary.get("event_rows")),
        "ray_rows": _to_report_int(summary.get("ray_rows")),
        "transmitter_count": _to_report_int(summary.get("transmitter_count")),
        "receiver_count": _to_report_int(summary.get("receiver_count")),
        "avg_delay_s": _to_report_number(summary.get("avg_delay_s")),
        "max_delay_s": _to_report_number(summary.get("max_delay_s")),
        "avg_received_level_db": _to_report_number(summary.get("avg_received_level_db")),
        "min_received_level_db": _to_report_number(summary.get("min_received_level_db")),
        "avg_snr_db": _to_report_number(summary.get("avg_snr_db")),
        "unique_event_code_count": _to_report_int(summary.get("unique_event_code_count")),
        "event_codes": [str(item) for item in event_codes if item],
    }


def _rank_report_archives(archives: list[dict], metric_key: str, *, reverse: bool) -> list[dict]:
    ranked = [
        {"id": item["id"], "scenario": item["scenario"], "value": item.get(metric_key)}
        for item in archives
        if item.get(metric_key) is not None
    ]
    ranked.sort(key=lambda item: float(item["value"]), reverse=reverse)
    return ranked


def _build_report_delta(baseline: dict, target: dict, metric_key: str) -> dict:
    baseline_value = _to_report_number(baseline.get(metric_key))
    target_value = _to_report_number(target.get(metric_key))
    delta = None
    delta_percent = None
    if baseline_value is not None and target_value is not None:
        delta = target_value - baseline_value
        if baseline_value != 0:
            delta_percent = (delta / abs(baseline_value)) * 100.0
    return {
        "metric": metric_key,
        "baseline": baseline_value,
        "target": target_value,
        "delta": delta,
        "delta_percent": delta_percent,
    }


def _render_experiment_report_markdown(report: dict) -> str:
    archives = report.get("archives") if isinstance(report.get("archives"), list) else []
    lines = [
        "# 试验对比报告",
        "",
        f"- 生成时间：{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(float(report.get('generated_at') or 0)))}",
        f"- 归档数量：{report.get('archive_count', 0)}",
        f"- 场景范围：{report.get('scenario') or '多场景混合'}",
        "",
        "## 归档摘要",
        "",
        "| Archive | 场景 | 状态 | rows | events | rays | avg delay (s) | avg power (dB) | avg snr (dB) |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for item in archives:
        avg_delay = item.get("avg_delay_s")
        avg_power = item.get("avg_received_level_db")
        avg_snr = item.get("avg_snr_db")
        lines.append(
            f"| {item.get('id', '')} | {item.get('scenario', '')} | {item.get('status', '')} | {item.get('rows', 0)} | {item.get('event_rows', 0)} | {item.get('ray_rows', 0)} | {avg_delay:.6f} | {avg_power:.3f} | {avg_snr:.3f} |"
            if avg_delay is not None and avg_power is not None and avg_snr is not None
            else f"| {item.get('id', '')} | {item.get('scenario', '')} | {item.get('status', '')} | {item.get('rows', 0)} | {item.get('event_rows', 0)} | {item.get('ray_rows', 0)} | {'—' if avg_delay is None else f'{avg_delay:.6f}'} | {'—' if avg_power is None else f'{avg_power:.3f}'} | {'—' if avg_snr is None else f'{avg_snr:.3f}'} |"
        )

    notes = report.get("notes") if isinstance(report.get("notes"), list) else []
    if notes:
        lines.extend(["", "## 结论提示", ""])
        lines.extend(f"- {note}" for note in notes)

    pairwise = report.get("pairwise_deltas") if isinstance(report.get("pairwise_deltas"), list) else []
    if pairwise:
        lines.extend(["", "## 相对基线差异", ""])
        for item in pairwise:
            lines.append(f"### {item.get('target_id', '')} 相对 {item.get('baseline_id', '')}")
            lines.append("")
            lines.append("| 指标 | baseline | target | delta | delta % |")
            lines.append("| --- | ---: | ---: | ---: | ---: |")
            for delta_item in item.get("metrics", []):
                baseline_value = delta_item.get("baseline")
                target_value = delta_item.get("target")
                delta_value = delta_item.get("delta")
                delta_percent = delta_item.get("delta_percent")
                lines.append(
                    f"| {delta_item.get('metric', '')} | {'—' if baseline_value is None else f'{baseline_value:.6f}'} | {'—' if target_value is None else f'{target_value:.6f}'} | {'—' if delta_value is None else f'{delta_value:.6f}'} | {'—' if delta_percent is None else f'{delta_percent:.2f}%'} |"
                )
            lines.append("")

    rankings = report.get("rankings") if isinstance(report.get("rankings"), dict) else {}
    if rankings:
        lines.extend(["", "## 排名视图", ""])
        for title, items in rankings.items():
            if not isinstance(items, list) or not items:
                continue
            lines.append(f"### {title}")
            lines.append("")
            for index, item in enumerate(items, start=1):
                value = item.get("value")
                lines.append(f"{index}. {item.get('id', '')} ({'—' if value is None else f'{float(value):.6f}'})")
            lines.append("")

    return "\n".join(lines).strip() + "\n"


def _build_experiment_report(archive_ids: list[str]) -> dict:
    ordered_ids: list[str] = []
    for archive_id in archive_ids:
        normalized = _normalize_experiment_archive_id(archive_id)
        if normalized not in ordered_ids:
            ordered_ids.append(normalized)
    if not ordered_ids:
        raise HTTPException(status_code=400, detail="At least one archive id is required.")

    archives = [_build_experiment_report_snapshot(_read_experiment_archive_manifest(archive_id)) for archive_id in ordered_ids]
    scenario_names = {item["scenario"] for item in archives if item.get("scenario")}
    event_code_sets = [set(item.get("event_codes") or []) for item in archives]
    common_event_codes = sorted(set.intersection(*event_code_sets)) if event_code_sets else []
    report = {
        "generated_at": time.time(),
        "archive_count": len(archives),
        "archive_ids": ordered_ids,
        "scenario": next(iter(scenario_names)) if len(scenario_names) == 1 else None,
        "archives": archives,
        "common_event_codes": common_event_codes,
        "rankings": {
            "lowest_avg_delay_s": _rank_report_archives(archives, "avg_delay_s", reverse=False),
            "highest_avg_received_level_db": _rank_report_archives(archives, "avg_received_level_db", reverse=True),
            "highest_avg_snr_db": _rank_report_archives(archives, "avg_snr_db", reverse=True),
        },
        "pairwise_deltas": [],
        "notes": [],
    }

    if len(scenario_names) > 1:
        report["notes"].append("当前对比包含多个场景，链路数量和指标跨度可能不可直接横向解释。")
    if any(item.get("status") != "success" for item in archives):
        report["notes"].append("所选归档中包含失败运行，建议将失败记录与成功记录分组查看。")
    if common_event_codes:
        report["notes"].append(f"共有事件码 {len(common_event_codes)} 个，可作为稳定行为对照。")

    if len(archives) >= 2:
        baseline = archives[0]
        for target in archives[1:]:
            report["pairwise_deltas"].append({
                "baseline_id": baseline["id"],
                "target_id": target["id"],
                "metrics": [
                    _build_report_delta(baseline, target, "rows"),
                    _build_report_delta(baseline, target, "event_rows"),
                    _build_report_delta(baseline, target, "ray_rows"),
                    _build_report_delta(baseline, target, "avg_delay_s"),
                    _build_report_delta(baseline, target, "avg_received_level_db"),
                    _build_report_delta(baseline, target, "avg_snr_db"),
                ],
            })

    report["markdown"] = _render_experiment_report_markdown(report)
    return report


def _list_experiment_archive_manifests() -> list[dict]:
    manifests: list[dict] = []
    if not EXPERIMENT_ARCHIVES_DIR.exists():
        return manifests
    for manifest_path in EXPERIMENT_ARCHIVES_DIR.glob("*/manifest.json"):
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(data, dict):
            manifests.append(data)
    manifests.sort(key=lambda item: float(item.get("created_at") or 0), reverse=True)
    return manifests


def _compact_experiment_archive_manifest(manifest: dict) -> dict:
    return {key: value for key, value in manifest.items() if key != "logs"}


BUILTIN_NODE_TEMPLATES: list[dict] = [
    {
        "id": "tpl-sensor-periodic",
        "name": "传感器 · 周期上报",
        "description": "标准传感模板，周期上报 + ALOHA + Flooding。",
        "builtIn": True,
        "config": {
            "role": "sensor",
            "communication_range_m": 1800,
            "tx_power_db": 170,
            "center_frequency_hz": 12000,
            "mobility": {"model": "static"},
            "application": {"type": "periodic_report", "period_seconds": 10, "packet_size": 512},
            "mac": {"protocol": "aloha"},
            "routing": {"protocol": "flooding", "ttl": 10},
            "binding": {"nodeModelAssetId": "node-sensor-v1", "macProtocolAssetId": "mac-aloha", "routingProtocolAssetId": "routing-flooding"},
        },
    },
    {
        "id": "tpl-sink-aggregator",
        "name": "汇聚节点 · 轮询汇聚",
        "description": "中心汇聚模板，Polling + 静态路由。",
        "builtIn": True,
        "config": {
            "role": "sink",
            "communication_range_m": 2500,
            "tx_power_db": 180,
            "center_frequency_hz": 12000,
            "mobility": {"model": "static"},
            "application": {"type": "sink_aggregator"},
            "mac": {"protocol": "polling", "poll_interval_s": 2.0},
            "routing": {"protocol": "static"},
            "binding": {"nodeBaseAssetId": "node-sink-core", "macProtocolAssetId": "mac-polling", "routingProtocolAssetId": "routing-static"},
        },
    },
    {
        "id": "tpl-relay-forward",
        "name": "中继节点 · 转发增强",
        "description": "中继模板，不产生业务流量，负责转发。",
        "builtIn": True,
        "config": {
            "role": "relay",
            "communication_range_m": 2200,
            "tx_power_db": 178,
            "center_frequency_hz": 12000,
            "mobility": {"model": "static"},
            "application": {"type": "null"},
            "mac": {"protocol": "csma", "max_retries": 6},
            "routing": {"protocol": "aodv", "hello_interval_s": 1.0, "route_timeout_s": 3.0},
            "binding": {"macProtocolAssetId": "mac-csma", "routingProtocolAssetId": "routing-aodv"},
        },
    },
    {
        "id": "tpl-anchor-beacon",
        "name": "锚节点 · 定位信标",
        "description": "固定锚节点模板，周期信标广播。",
        "builtIn": True,
        "config": {
            "role": "anchor",
            "communication_range_m": 2000,
            "tx_power_db": 176,
            "center_frequency_hz": 12000,
            "mobility": {"model": "static"},
            "application": {"type": "beacon", "beacon_interval_s": 3, "packet_size": 64},
            "mac": {"protocol": "tdma", "slot_duration_ms": 100, "guard_time_ms": 10},
            "routing": {"protocol": "static"},
            "binding": {"macProtocolAssetId": "mac-tdma", "routingProtocolAssetId": "routing-static"},
        },
    },
    {
        "id": "tpl-hil-bridge",
        "name": "HIL 节点 · 桥接接口",
        "description": "硬件在环模板，适合外设接入与联调。",
        "builtIn": True,
        "config": {
            "role": "hil",
            "communication_range_m": 1800,
            "tx_power_db": 170,
            "center_frequency_hz": 12000,
            "mobility": {"model": "static"},
            "application": {"type": "periodic_report", "period_seconds": 10, "packet_size": 512},
            "mac": {"protocol": "csma", "max_retries": 5},
            "routing": {"protocol": "static"},
            "bridge": {"type": "container"},
            "binding": {"nodeBaseAssetId": "node-hil", "macProtocolAssetId": "mac-csma", "routingProtocolAssetId": "routing-static"},
        },
    },
]


def _load_custom_node_templates() -> list[dict]:
    if NODE_TEMPLATES_FILE.exists():
        try:
            data = json.loads(NODE_TEMPLATES_FILE.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return [item for item in data if isinstance(item, dict)]
        except Exception:
            return []
    return []


def _save_custom_node_templates(templates: list[dict]) -> None:
    NODE_TEMPLATES_FILE.parent.mkdir(parents=True, exist_ok=True)
    NODE_TEMPLATES_FILE.write_text(json.dumps(templates, ensure_ascii=False, indent=2), encoding="utf-8")


def _normalize_node_template(payload: dict, *, existing_id: str | None = None, built_in: bool = False) -> dict:
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Template payload must be an object.")

    name = str(payload.get("name") or "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="Template name is required.")

    config = payload.get("config")
    if not isinstance(config, dict):
        raise HTTPException(status_code=400, detail="Template config must be an object.")

    role = str(config.get("role") or "").strip()
    if not role:
        raise HTTPException(status_code=400, detail="Template config.role is required.")

    template_id = existing_id or _normalize_resource_name(str(payload.get("id") or name), "template id")
    description = str(payload.get("description") or "").strip()
    return {
        "id": template_id,
        "name": name,
        "description": description,
        "builtIn": built_in,
        "config": config,
    }


# ── 工具函数 ───────────────────────────────────────────────────────────────────
def _strip_ansi(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


def _read_csv_results(csv_path: Path) -> list[dict]:
    if not csv_path.exists():
        return []
    with csv_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = []
        for row in reader:
            parsed: dict = {}
            for k, v in row.items():
                try:
                    parsed[k] = float(v) if "." in v else int(v)
                except (ValueError, TypeError):
                    parsed[k] = v
            rows.append(parsed)
    return rows


def _read_json_records(path: Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []
    return data if isinstance(data, list) else []


def _normalize_scenario_name(name: str) -> str:
    normalized = (name or "").strip()
    if not normalized:
        raise HTTPException(status_code=400, detail="Scenario name is required.")
    if any(token in normalized for token in ("/", "\\", "..")):
        raise HTTPException(status_code=400, detail="Invalid scenario name.")
    return normalized


def _normalize_resource_name(name: str, label: str = "name") -> str:
    normalized = re.sub(r"[^a-zA-Z0-9_-]", "", (name or "").strip())
    if not normalized:
        raise HTTPException(status_code=400, detail=f"{label} is required")
    return normalized


def _scenario_path(name: str) -> Path:
    return SCENARIOS_DIR / f"{name}.json"


def _environment_database_path(name: str) -> Path:
    return ENV_DB_DIR / f"{name}.json"


def _woss_source_path(name: str) -> Path:
    return WOSS_SOURCES_DIR / f"{name}.json"


def _woss_cache_path(name: str) -> Path:
    return WOSS_CACHE_DIR / f"{name}.json"

def _experiment_template_path(name: str) -> Path:
    return EXPERIMENT_TEMPLATES_DIR / f"{name}.json"


def _to_rel_path(path: Path | str) -> str:
    return str(Path(path).relative_to(ROOT)).replace("\\", "/")


def _normalize_rel_data_path(value: str | None, field: str, *, required: bool = False, allow_missing: bool = False) -> str | None:
    path = (value or "").strip()
    if not path:
        if required:
            raise HTTPException(status_code=400, detail=f"{field} is required")
        return None
    if ".." in path or path.startswith("/") or path.startswith("\\"):
        raise HTTPException(status_code=400, detail=f"Invalid {field}")
    full = ROOT / path
    if not full.exists() or not full.is_file():
        if allow_missing:
            return str(Path(path)).replace("\\", "/")
        raise HTTPException(status_code=400, detail=f"{field} not found: {path}")
    return str(full.relative_to(ROOT)).replace("\\", "/")


def _clean_text(value: object, *, default: str = "") -> str:
    text = str(value or "").strip()
    return text or default


def _optional_text(value: object) -> str | None:
    text = str(value or "").strip()
    return text or None


def _optional_float(value: object) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _optional_int(value: object) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None

def _optional_bool(value: object) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and value in {0, 1}:
        return bool(value)
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "1", "yes", "on"}:
            return True
        if normalized in {"false", "0", "no", "off"}:
            return False
    return None


def _normalize_float_list(value: object) -> list[float]:
    if not isinstance(value, list):
        return []
    items: list[float] = []
    for item in value:
        parsed = _optional_float(item)
        if parsed is not None:
            items.append(parsed)
    return items


def _normalize_string_map(value: object) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    result: dict[str, str] = {}
    for key, raw in value.items():
        cleaned_key = _clean_text(key)
        cleaned_value = _clean_text(raw)
        if cleaned_key and cleaned_value:
            result[cleaned_key] = cleaned_value
    return result

def _normalize_string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    result: list[str] = []
    seen: set[str] = set()
    for item in value:
        cleaned = _clean_text(item)
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            result.append(cleaned)
    return result


def _merge_unique_strings(*groups: list[str]) -> list[str]:
    merged: list[str] = []
    seen: set[str] = set()
    for group in groups:
        for item in group:
            cleaned = _clean_text(item)
            if cleaned and cleaned not in seen:
                seen.add(cleaned)
                merged.append(cleaned)
    return merged

def _optional_resource_name(value: object, label: str) -> str | None:
    text = _optional_text(value)
    if not text:
        return None
    return _normalize_resource_name(text, label)


def _safe_cache_artifact_metadata(value: object) -> dict | None:
    source = value if isinstance(value, dict) else {}
    rel_path = _optional_text(source.get("path") if isinstance(value, dict) else value)
    if not rel_path:
        return None
    if ".." in rel_path or rel_path.startswith("/") or rel_path.startswith("\\"):
        return None

    file_path = ROOT / rel_path
    size_bytes = None
    modified_at = None
    if file_path.exists() and file_path.is_file():
        stat = file_path.stat()
        size_bytes = stat.st_size
        modified_at = stat.st_mtime

    return {
        "path": rel_path,
        "size_bytes": size_bytes,
        "modified_at": modified_at,
    }


def _normalize_woss_cache_summary(value: object) -> dict | None:
    source = value if isinstance(value, dict) else {}
    cache_id = _optional_text(source.get("cache_id") or source.get("id"))
    if not cache_id:
        return None

    artifacts = source.get("artifacts") if isinstance(source.get("artifacts"), dict) else {}
    return {
        "cache_id": cache_id,
        "source_kind": _clean_text(source.get("source_kind"), default="workspace-data-file"),
        "target_kind": _clean_text(source.get("target_kind"), default="source"),
        "imported_at": _optional_float(source.get("imported_at")),
        "artifacts": {
            "ssp_file": _safe_cache_artifact_metadata(artifacts.get("ssp_file")),
            "bathymetry_file": _safe_cache_artifact_metadata(artifacts.get("bathymetry_file")),
        },
        "location": _normalize_geo_reference(source.get("location")),
        "time_reference": _normalize_time_reference(source.get("time_reference")),
        "datasets": _normalize_string_map(source.get("datasets")),
        "notes": _clean_text(source.get("notes")),
    }


def _normalize_woss_cache_record(record: dict, existing: dict | None = None, *, allow_missing_artifacts: bool = False) -> dict:
    now = time.time()
    artifacts = record.get("artifacts") if isinstance(record.get("artifacts"), dict) else {}
    ssp_file = _normalize_rel_data_path(
        artifacts.get("ssp_file") or record.get("ssp_file"),
        "ssp_file",
        allow_missing=allow_missing_artifacts,
    )
    bathymetry_file = _normalize_rel_data_path(
        artifacts.get("bathymetry_file") or record.get("bathymetry_file"),
        "bathymetry_file",
        allow_missing=allow_missing_artifacts,
    )
    if not ssp_file and not bathymetry_file:
        raise HTTPException(status_code=400, detail="WOSS cache import requires at least one SSP or bathymetry file.")

    payload = {
        "id": _normalize_resource_name(record.get("id") or record.get("name") or f"woss_cache_{int(now)}", "WOSS cache name"),
        "name": _clean_text(record.get("name") or record.get("id") or f"woss_cache_{int(now)}"),
        "created_at": existing.get("created_at", now) if isinstance(existing, dict) else now,
        "updated_at": now,
        "imported_at": _optional_float(record.get("imported_at")) or now,
        "source_kind": _clean_text(record.get("source_kind"), default="workspace-data-file"),
        "target_kind": _clean_text(record.get("target_kind"), default="source"),
        "source_id": _optional_text(record.get("source_id")),
        "profile_id": _optional_text(record.get("profile_id")),
        "artifacts": {
            "ssp_file": ssp_file,
            "bathymetry_file": bathymetry_file,
        },
        "artifact_stats": {
            "ssp_file": _safe_cache_artifact_metadata(ssp_file),
            "bathymetry_file": _safe_cache_artifact_metadata(bathymetry_file),
        },
        "location": _normalize_geo_reference(record.get("location")),
        "time_reference": _normalize_time_reference(record.get("time_reference")),
        "datasets": _normalize_string_map(record.get("datasets")),
        "notes": _clean_text(record.get("notes")),
    }
    return payload


def _build_woss_cache_summary(cache_record: dict | None) -> dict | None:
    if not isinstance(cache_record, dict):
        return None

    artifact_stats = cache_record.get("artifact_stats") if isinstance(cache_record.get("artifact_stats"), dict) else {}
    artifacts = cache_record.get("artifacts") if isinstance(cache_record.get("artifacts"), dict) else {}
    return {
        "cache_id": _optional_text(cache_record.get("id")),
        "source_kind": _clean_text(cache_record.get("source_kind"), default="workspace-data-file"),
        "target_kind": _clean_text(cache_record.get("target_kind"), default="source"),
        "imported_at": _optional_float(cache_record.get("imported_at")),
        "artifacts": {
            "ssp_file": _safe_cache_artifact_metadata(artifact_stats.get("ssp_file") or artifacts.get("ssp_file")),
            "bathymetry_file": _safe_cache_artifact_metadata(artifact_stats.get("bathymetry_file") or artifacts.get("bathymetry_file")),
        },
        "location": _normalize_geo_reference(cache_record.get("location")),
        "time_reference": _normalize_time_reference(cache_record.get("time_reference")),
        "datasets": _normalize_string_map(cache_record.get("datasets")),
        "notes": _clean_text(cache_record.get("notes")),
    }


def _save_woss_cache_record(record: dict) -> dict:
    WOSS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    name = _normalize_resource_name(record.get("id") or record.get("name") or "", "WOSS cache name")
    path = _woss_cache_path(name)
    existing = None
    if path.exists():
        try:
            existing = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            existing = None

    payload = _normalize_woss_cache_record({**record, "id": name, "name": record.get("name") or name}, existing)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def _list_woss_cache_records() -> list[dict]:
    if not WOSS_CACHE_DIR.exists():
        return []

    records: list[dict] = []
    for path in WOSS_CACHE_DIR.glob("*.json"):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        try:
            records.append(_normalize_woss_cache_record(payload, payload, allow_missing_artifacts=True))
        except HTTPException:
            continue
    records.sort(key=lambda item: item.get("updated_at", 0), reverse=True)
    return records


def _normalize_experiment_template_bindings(value: object) -> dict:
    source = value if isinstance(value, dict) else {}
    transmission_type = _optional_text(source.get("transmission_type"))
    if transmission_type is not None:
        transmission_type = transmission_type.lower()
    return {
        "transmission_type": transmission_type,
        "environment_database_id": _optional_resource_name(source.get("environment_database_id"), "environment database id"),
        "measurement_engine_name": _optional_text(source.get("measurement_engine_name")),
    }


def _normalize_experiment_template_runtime(value: object) -> dict:
    source = value if isinstance(value, dict) else {}
    return {
        "duration": _optional_int(source.get("duration")),
        "seed": _optional_int(source.get("seed")),
        "time_step_ms": _optional_int(source.get("time_step_ms")),
        "archive_experiment": _optional_bool(source.get("archive_experiment")),
        "default_dashboard": _optional_text(source.get("default_dashboard")),
    }


def _normalize_experiment_template_summary(value: object) -> dict:
    source = value if isinstance(value, dict) else {}
    return {
        "node_count": _optional_int(source.get("node_count")),
        "topology_type": _optional_text(source.get("topology_type")),
        "transmission_type": _optional_text(source.get("transmission_type")),
    }


def _normalize_experiment_template_record(record: dict, *, existing: dict | None = None) -> dict:
    if not isinstance(record, dict):
        raise HTTPException(status_code=400, detail="Experiment template payload must be an object.")

    baseline = existing if isinstance(existing, dict) else {}
    name = _clean_text(record.get("name"), default=_clean_text(baseline.get("name")))
    if not name:
        raise HTTPException(status_code=400, detail="Experiment template name is required.")

    template_id = _normalize_resource_name(
        record.get("id") or baseline.get("id") or name,
        "experiment template name",
    )
    description = _clean_text(record.get("description"), default=_clean_text(baseline.get("description")))
    source_scenario_id = _optional_text(record.get("source_scenario_id"))
    if source_scenario_id is None:
        source_scenario_id = _optional_text(baseline.get("source_scenario_id"))
    if source_scenario_id is not None:
        source_scenario_id = _normalize_scenario_name(source_scenario_id)

    created_at = _optional_int(baseline.get("created_at")) or int(time.time())
    updated_at = int(time.time())
    bindings = _normalize_experiment_template_bindings({
        **(_normalize_experiment_template_bindings(baseline.get("bindings"))),
        **(record.get("bindings") if isinstance(record.get("bindings"), dict) else {}),
    })
    runtime = _normalize_experiment_template_runtime({
        **(_normalize_experiment_template_runtime(baseline.get("runtime"))),
        **(record.get("runtime") if isinstance(record.get("runtime"), dict) else {}),
    })
    summary = _normalize_experiment_template_summary({
        **(_normalize_experiment_template_summary(baseline.get("summary"))),
        **(record.get("summary") if isinstance(record.get("summary"), dict) else {}),
    })

    return {
        "id": template_id,
        "name": name,
        "description": description,
        "created_at": created_at,
        "updated_at": updated_at,
        "source_scenario_id": source_scenario_id,
        "tags": _normalize_string_list(record.get("tags") if "tags" in record else baseline.get("tags")),
        "bindings": bindings,
        "runtime": runtime,
        "summary": summary,
        "notes": _clean_text(record.get("notes"), default=_clean_text(baseline.get("notes"))),
    }


def _load_experiment_template(name: str) -> dict:
    path = _experiment_template_path(name)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Experiment template not found.")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to parse experiment template: {exc}") from exc
    return _normalize_experiment_template_record(payload, existing=payload)


def _save_experiment_template(record: dict, *, existing: dict | None = None) -> dict:
    normalized = _normalize_experiment_template_record(record, existing=existing)
    EXPERIMENT_TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
    _experiment_template_path(normalized["id"]).write_text(
        json.dumps(normalized, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return normalized


def _list_experiment_templates() -> list[dict]:
    if not EXPERIMENT_TEMPLATES_DIR.exists():
        return []
    templates: list[dict] = []
    for path in sorted(EXPERIMENT_TEMPLATES_DIR.glob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(payload, dict):
            try:
                templates.append(_normalize_experiment_template_record(payload, existing=payload))
            except HTTPException:
                continue
    templates.sort(key=lambda item: item.get("updated_at", 0), reverse=True)
    return templates


def _apply_experiment_template_to_scenario(template: dict, scenario: dict) -> dict:
    next_scenario = copy.deepcopy(scenario)
    bindings = template.get("bindings") if isinstance(template.get("bindings"), dict) else {}
    runtime = template.get("runtime") if isinstance(template.get("runtime"), dict) else {}
    tags = template.get("tags") if isinstance(template.get("tags"), list) else []

    transmission = next_scenario.setdefault("transmission", {})
    params = transmission.setdefault("params", {})
    transmission_type = _optional_text(bindings.get("transmission_type"))
    if transmission_type:
        transmission["type"] = transmission_type

    environment_database_id = _optional_text(bindings.get("environment_database_id"))
    if environment_database_id:
        transmission["type"] = "bellhop"
        params = _strip_environment_database_expansion(params)
        params["environment_database_id"] = environment_database_id
        transmission["params"] = params
    elif transmission.get("type") != "bellhop":
        params.pop("environment_database_id", None)

    measurement = next_scenario.setdefault("measurement", {})
    measurement_engine_name = _optional_text(bindings.get("measurement_engine_name"))
    if measurement_engine_name:
        measurement["engine_name"] = measurement_engine_name

    simulation = next_scenario.setdefault("simulation", {})
    for key in ("duration", "seed", "time_step_ms"):
        value = _optional_int(runtime.get(key))
        if value is not None:
            simulation[key] = value

    archive_experiment = _optional_bool(runtime.get("archive_experiment"))
    if archive_experiment is not None:
        next_scenario.setdefault("output", {})["archive_experiment"] = archive_experiment

    default_dashboard = _optional_text(runtime.get("default_dashboard"))
    if default_dashboard:
        next_scenario.setdefault("ui", {})["default_dashboard"] = default_dashboard

    scenario_metadata = next_scenario.setdefault("scenario_metadata", {})
    existing_tags = scenario_metadata.get("project_tags") if isinstance(scenario_metadata.get("project_tags"), list) else []
    scenario_metadata["project_tags"] = _normalize_string_list([*existing_tags, *tags])
    return next_scenario


def _normalize_geo_reference(value: object) -> dict:
    source = value if isinstance(value, dict) else {}
    return {
        "latitude_deg": _optional_float(source.get("latitude_deg")),
        "longitude_deg": _optional_float(source.get("longitude_deg")),
        "region": _optional_text(source.get("region")),
        "transect_label": _optional_text(source.get("transect_label")),
    }


def _normalize_time_reference(value: object) -> dict:
    source = value if isinstance(value, dict) else {}
    month = _optional_int(source.get("month"))
    if month is not None:
        month = min(max(month, 1), 12)
    return {
        "month": month,
        "season": _optional_text(source.get("season")),
        "label": _optional_text(source.get("label")),
        "timestamp_utc": _optional_text(source.get("timestamp_utc")),
    }


_SEASON_TO_WOA_TIME_CODE = {
    "winter": "13",
    "spring": "14",
    "summer": "15",
    "autumn": "16",
    "fall": "16",
}


def _infer_season_from_month(month: int | None) -> str | None:
    if month is None:
        return None
    if month in {12, 1, 2}:
        return "winter"
    if month in {3, 4, 5}:
        return "spring"
    if month in {6, 7, 8}:
        return "summer"
    return "autumn"


def _sanitize_coordinate_token(value: float, positive_prefix: str, negative_prefix: str) -> str:
    prefix = positive_prefix if value >= 0 else negative_prefix
    return f"{prefix}{abs(value):06.3f}".replace(".", "p")


def _download_file_if_missing(url: str, destination: Path) -> Path:
    if destination.exists() and destination.is_file():
        return destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "NS3Factory/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=180) as response, open(destination, "wb") as output:
            shutil.copyfileobj(response, output)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        if destination.exists():
            destination.unlink(missing_ok=True)
        raise HTTPException(status_code=502, detail=f"Failed to download remote dataset: {exc}") from exc
    return destination


def _fetch_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": "NS3Factory/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            payload = response.read().decode("utf-8")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise HTTPException(status_code=502, detail=f"Failed to fetch remote JSON: {exc}") from exc
    try:
        data = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=502, detail=f"Remote JSON is invalid: {exc}") from exc
    if not isinstance(data, dict):
        raise HTTPException(status_code=502, detail="Remote JSON payload must be an object.")
    return data


def _resolve_woa_time_code(month: int | None, season: str | None) -> tuple[str, str, str | None]:
    if month is not None:
        bounded_month = min(max(int(month), 1), 12)
        return f"{bounded_month:02d}", f"month-{bounded_month:02d}", _infer_season_from_month(bounded_month)
    season_key = _clean_text(season).lower()
    if season_key:
        code = _SEASON_TO_WOA_TIME_CODE.get(season_key)
        if code is None:
            raise HTTPException(status_code=400, detail="Unsupported season. Use winter/spring/summer/autumn.")
        return code, season_key, season_key
    return "00", "annual", None


def _require_scientific_stack():
    try:
        import numpy as np  # type: ignore
        from netCDF4 import Dataset  # type: ignore
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Scientific Python stack unavailable: {exc}") from exc
    return np, Dataset


def _woa23_dataset_url(parameter: str, time_code: str) -> str:
    variable_folder = "temperature" if parameter == "temperature" else "salinity"
    variable_code = "t" if parameter == "temperature" else "s"
    return (
        f"https://www.ncei.noaa.gov/data/oceans/woa/WOA23/DATA/{variable_folder}/netcdf/decav/1.00/"
        f"woa23_decav_{variable_code}{time_code}_01.nc"
    )


def _ensure_woa23_dataset(parameter: str, time_code: str) -> Path:
    if parameter not in {"temperature", "salinity"}:
        raise HTTPException(status_code=400, detail=f"Unsupported WOA parameter: {parameter}")
    variable_code = "t" if parameter == "temperature" else "s"
    destination = WOA23_REMOTE_CACHE_DIR / f"woa23_decav_{variable_code}{time_code}_01.nc"
    return _download_file_if_missing(_woa23_dataset_url(parameter, time_code), destination)


def _longitude_distance_degrees(left: float, right: float) -> float:
    delta = abs(left - right)
    return min(delta, 360.0 - delta)


def _normalize_longitude(longitude_deg: float) -> float:
    normalized = ((longitude_deg + 180.0) % 360.0) - 180.0
    if normalized == -180.0 and longitude_deg > 0:
        return 180.0
    return normalized


def _extract_woa_temperature_salinity_profile(
    temperature_path: Path,
    salinity_path: Path,
    latitude_deg: float,
    longitude_deg: float,
    depth_limit_m: float | None = None,
) -> dict:
    np, Dataset = _require_scientific_stack()
    target_lon = _normalize_longitude(longitude_deg)

    with Dataset(str(temperature_path)) as temperature_ds, Dataset(str(salinity_path)) as salinity_ds:
        latitudes = np.asarray(temperature_ds.variables["lat"][:], dtype=float)
        longitudes = np.asarray(temperature_ds.variables["lon"][:], dtype=float)
        depths = np.asarray(temperature_ds.variables["depth"][:], dtype=float)
        temperature_var = temperature_ds.variables["t_an"]
        salinity_var = salinity_ds.variables["s_an"]

        lat_index = int(np.argmin(np.abs(latitudes - latitude_deg)))
        lon_index = int(np.argmin(np.abs(longitudes - target_lon)))

        best_candidate: tuple[int, float, int, int, object, object] | None = None
        max_radius = 4
        for radius in range(max_radius + 1):
            lat_start = max(0, lat_index - radius)
            lat_end = min(len(latitudes), lat_index + radius + 1)
            lon_start = max(0, lon_index - radius)
            lon_end = min(len(longitudes), lon_index + radius + 1)
            for lat_cursor in range(lat_start, lat_end):
                for lon_cursor in range(lon_start, lon_end):
                    temperature_profile = np.ma.filled(temperature_var[0, :, lat_cursor, lon_cursor], np.nan)
                    salinity_profile = np.ma.filled(salinity_var[0, :, lat_cursor, lon_cursor], np.nan)
                    valid_mask = np.isfinite(temperature_profile) & np.isfinite(salinity_profile)
                    valid_count = int(np.count_nonzero(valid_mask))
                    if valid_count <= 0:
                        continue
                    distance = math.hypot(
                        float(latitudes[lat_cursor]) - latitude_deg,
                        _longitude_distance_degrees(float(longitudes[lon_cursor]), target_lon),
                    )
                    candidate = (valid_count, -distance, lat_cursor, lon_cursor, temperature_profile, salinity_profile)
                    if best_candidate is None or candidate[:2] > best_candidate[:2]:
                        best_candidate = candidate
            if best_candidate is not None and best_candidate[0] >= 8:
                break

        if best_candidate is None:
            raise HTTPException(status_code=404, detail="WOA profile not available near the requested coordinate.")

        _, _, lat_cursor, lon_cursor, temperature_profile, salinity_profile = best_candidate
        valid_mask = np.isfinite(temperature_profile) & np.isfinite(salinity_profile)
        depth_values = np.asarray(depths[valid_mask], dtype=float)
        temperature_values = np.asarray(temperature_profile[valid_mask], dtype=float)
        salinity_values = np.asarray(salinity_profile[valid_mask], dtype=float)
        if depth_limit_m is not None and depth_limit_m > 0:
            limited_mask = depth_values <= depth_limit_m
            if np.count_nonzero(limited_mask) >= 2:
                depth_values = depth_values[limited_mask]
                temperature_values = temperature_values[limited_mask]
                salinity_values = salinity_values[limited_mask]

        if len(depth_values) < 2:
            raise HTTPException(status_code=404, detail="WOA profile depth coverage is insufficient for Bellhop environment generation.")

        return {
            "depths_m": [float(value) for value in depth_values.tolist()],
            "temperature_c": [float(value) for value in temperature_values.tolist()],
            "salinity_psu": [float(value) for value in salinity_values.tolist()],
            "grid_latitude_deg": float(latitudes[lat_cursor]),
            "grid_longitude_deg": float(longitudes[lon_cursor]),
        }


def _mackenzie_sound_speed_mps(temperature_c: float, salinity_psu: float, depth_m: float) -> float:
    return (
        1448.96
        + 4.591 * temperature_c
        - 5.304e-2 * temperature_c ** 2
        + 2.374e-4 * temperature_c ** 3
        + 1.340 * (salinity_psu - 35.0)
        + 1.630e-2 * depth_m
        + 1.675e-7 * depth_m ** 2
        - 1.025e-2 * temperature_c * (salinity_psu - 35.0)
        - 7.139e-13 * temperature_c * depth_m ** 3
    )


def _destination_point(latitude_deg: float, longitude_deg: float, bearing_deg: float, distance_m: float) -> tuple[float, float]:
    earth_radius_m = 6371000.0
    angular_distance = distance_m / earth_radius_m
    bearing = math.radians(bearing_deg)
    latitude = math.radians(latitude_deg)
    longitude = math.radians(longitude_deg)

    destination_latitude = math.asin(
        math.sin(latitude) * math.cos(angular_distance)
        + math.cos(latitude) * math.sin(angular_distance) * math.cos(bearing)
    )
    destination_longitude = longitude + math.atan2(
        math.sin(bearing) * math.sin(angular_distance) * math.cos(latitude),
        math.cos(angular_distance) - math.sin(latitude) * math.sin(destination_latitude),
    )

    return math.degrees(destination_latitude), _normalize_longitude(math.degrees(destination_longitude))


def _sanitize_bathymetry_depths(depths_m: list[float | None]) -> list[float]:
    valid_indices = [index for index, value in enumerate(depths_m) if isinstance(value, (int, float)) and value > 0.0]
    if len(valid_indices) < 2:
        raise HTTPException(status_code=400, detail="Bathymetry sampling did not return enough valid ocean depths.")

    sanitized = [float(value) if isinstance(value, (int, float)) and value > 0.0 else math.nan for value in depths_m]
    for index, value in enumerate(sanitized):
        if math.isfinite(value):
            continue
        left_index = next((cursor for cursor in range(index - 1, -1, -1) if math.isfinite(sanitized[cursor])), None)
        right_index = next((cursor for cursor in range(index + 1, len(sanitized)) if math.isfinite(sanitized[cursor])), None)
        if left_index is not None and right_index is not None:
            span = right_index - left_index
            ratio = (index - left_index) / span if span > 0 else 0.0
            sanitized[index] = sanitized[left_index] + (sanitized[right_index] - sanitized[left_index]) * ratio
        elif left_index is not None:
            sanitized[index] = sanitized[left_index]
        elif right_index is not None:
            sanitized[index] = sanitized[right_index]
        else:
            sanitized[index] = 5.0
    return [round(max(1.0, value), 3) for value in sanitized]


def _fetch_gebco2020_bathymetry_profile(
    latitude_deg: float,
    longitude_deg: float,
    bearing_deg: float,
    range_max_m: float,
    sample_count: int,
) -> dict:
    bounded_sample_count = min(100, max(2, sample_count))
    ranges_m = [round((range_max_m * index) / (bounded_sample_count - 1), 3) for index in range(bounded_sample_count)]
    locations: list[tuple[float, float]] = []
    for range_m in ranges_m:
        locations.append(_destination_point(latitude_deg, longitude_deg, bearing_deg, range_m))

    location_query = "|".join(f"{lat:.6f},{lon:.6f}" for lat, lon in locations)
    encoded_locations = urllib.parse.quote(location_query, safe="|,.-")
    response = _fetch_json(
        f"https://api.opentopodata.org/v1/gebco2020?locations={encoded_locations}&interpolation=nearest"
    )
    if str(response.get("status") or "").upper() != "OK":
        raise HTTPException(status_code=502, detail=f"GEBCO bathymetry query failed: {response}")

    results = response.get("results") if isinstance(response.get("results"), list) else []
    if len(results) != len(ranges_m):
        raise HTTPException(status_code=502, detail="GEBCO bathymetry query returned an unexpected number of samples.")

    raw_depths: list[float | None] = []
    for item in results:
        if not isinstance(item, dict):
            raw_depths.append(None)
            continue
        elevation = _optional_float(item.get("elevation"))
        raw_depths.append(-elevation if elevation is not None and elevation < 0 else None)

    if raw_depths[0] is None:
        raise HTTPException(status_code=400, detail="The requested coordinate does not appear to be over water in GEBCO bathymetry.")

    return {
        "range_m": ranges_m,
        "depth_m": _sanitize_bathymetry_depths(raw_depths),
        "sample_count": bounded_sample_count,
    }


def _write_generated_ssp_file(stem: str, depths_m: list[float], sound_speeds_mps: list[float]) -> str:
    output_dir = ROOT / "data" / "ssp"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{stem}.csv"
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["depth_m", "sound_speed_mps"])
        for depth_m, sound_speed_mps in zip(depths_m, sound_speeds_mps):
            writer.writerow([round(depth_m, 3), round(sound_speed_mps, 3)])
    return _to_rel_path(output_path)


def _write_generated_bathymetry_file(stem: str, bathymetry: dict, description: str) -> str:
    output_dir = ROOT / "data" / "bathymetry"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{stem}.json"
    payload = {
        "description": description,
        "range_m": bathymetry.get("range_m") or [],
        "depth_m": bathymetry.get("depth_m") or [],
    }
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return _to_rel_path(output_path)


def _import_real_ocean_data_into_source(body: dict | None = None) -> dict:
    body = body or {}
    latitude_deg = _optional_float(body.get("latitude_deg"))
    longitude_deg = _optional_float(body.get("longitude_deg"))
    if latitude_deg is None or longitude_deg is None:
        raise HTTPException(status_code=400, detail="latitude_deg and longitude_deg are required for real data import.")

    if latitude_deg < -90.0 or latitude_deg > 90.0 or longitude_deg < -180.0 or longitude_deg > 180.0:
        raise HTTPException(status_code=400, detail="latitude_deg or longitude_deg is out of range.")

    requested_month = _optional_int(body.get("month"))
    requested_season = _optional_text(body.get("season"))
    time_code, time_label, inferred_season = _resolve_woa_time_code(requested_month, requested_season)
    range_max_m = _optional_float(body.get("range_max_m")) or 10000.0
    depth_max_m = _optional_float(body.get("depth_max_m"))
    bearing_deg = _optional_float(body.get("transect_bearing_deg")) or 90.0
    sample_count = _optional_int(body.get("sample_count")) or max(21, min(81, int(range_max_m // 250.0) + 1))
    sample_count = min(100, sample_count)

    temperature_dataset = _ensure_woa23_dataset("temperature", time_code)
    salinity_dataset = _ensure_woa23_dataset("salinity", time_code)
    woa_profile = _extract_woa_temperature_salinity_profile(
        temperature_dataset,
        salinity_dataset,
        latitude_deg,
        longitude_deg,
        depth_limit_m=depth_max_m,
    )

    sound_speeds_mps = [
        _mackenzie_sound_speed_mps(temperature_c, salinity_psu, depth_m)
        for depth_m, temperature_c, salinity_psu in zip(
            woa_profile["depths_m"],
            woa_profile["temperature_c"],
            woa_profile["salinity_psu"],
        )
    ]
    bathymetry = _fetch_gebco2020_bathymetry_profile(
        latitude_deg,
        longitude_deg,
        bearing_deg,
        range_max_m,
        sample_count,
    )

    source_name = _normalize_resource_name(
        body.get("source_name") or body.get("name") or body.get("source_id") or "",
        "WOSS source name",
    )
    target_kind = _clean_text(body.get("target_kind"), default="source").lower()
    profile_name = _clean_text(body.get("profile_name") or body.get("profile_id") or "profile")
    profile_id = _normalize_resource_name(profile_name, "WOSS profile name") if target_kind == "profile" else None
    stem = _normalize_resource_name(
        f"{source_name}_{profile_id or 'source'}_{time_label}_{_sanitize_coordinate_token(latitude_deg, 'n', 's')}_{_sanitize_coordinate_token(longitude_deg, 'e', 'w')}",
        "real data asset name",
    )
    ssp_file = _write_generated_ssp_file(stem, woa_profile["depths_m"], sound_speeds_mps)
    bathymetry_file = _write_generated_bathymetry_file(
        stem,
        bathymetry,
        (
            f"Imported from WOA23 {time_label} nearest profile and GEBCO2020 public API; "
            f"transect bearing {bearing_deg:.1f} deg, range {range_max_m:.0f} m"
        ),
    )

    datasets = {
        **_normalize_string_map(body.get("datasets")),
        "woa": f"2023-{time_label}-1deg",
        "gebco": "2020-public-api",
    }
    notes_parts = [
        _clean_text(body.get("notes")),
        (
            f"Auto fetched from WOA23 {time_label} nearest grid "
            f"({woa_profile['grid_latitude_deg']:.3f}, {woa_profile['grid_longitude_deg']:.3f}) "
            f"and GEBCO2020 public API; bearing={bearing_deg:.1f} deg; samples={bathymetry['sample_count']}"
        ),
    ]
    notes = " | ".join(part for part in notes_parts if part)
    time_reference = {
        "month": requested_month,
        "season": requested_season or inferred_season,
        "label": f"WOA23 {time_label} climatology",
    }
    location = {
        "latitude_deg": latitude_deg,
        "longitude_deg": longitude_deg,
        "region": _optional_text(body.get("region")),
        "transect_label": f"bearing_{bearing_deg:.1f}_range_{range_max_m:.0f}m",
    }

    result = _import_woss_cache_into_source({
        **body,
        "source_name": source_name,
        "target_kind": target_kind,
        "profile_name": profile_name if target_kind == "profile" else None,
        "source_kind": "woa23-gebco2020-auto-fetch",
        "ssp_file": ssp_file,
        "bathymetry_file": bathymetry_file,
        "location": location,
        "time_reference": time_reference,
        "datasets": datasets,
        "notes": notes,
    })
    result["generated_artifacts"] = {
        "ssp_file": ssp_file,
        "bathymetry_file": bathymetry_file,
    }
    result["real_data"] = {
        "woa_grid_latitude_deg": woa_profile["grid_latitude_deg"],
        "woa_grid_longitude_deg": woa_profile["grid_longitude_deg"],
        "ssp_depth_max_m": max(woa_profile["depths_m"]) if woa_profile.get("depths_m") else None,
        "requested_depth_limit_m": depth_max_m,
        "transect_bearing_deg": bearing_deg,
        "range_max_m": range_max_m,
        "sample_count": bathymetry["sample_count"],
        "time_code": time_code,
        "time_label": time_label,
    }
    return result


def _normalize_woss_profile_record(record: dict, *, source_defaults: dict | None = None, fallback_id: str = "profile") -> dict:
    defaults = source_defaults if isinstance(source_defaults, dict) else {}
    source_artifacts = defaults.get("artifacts") if isinstance(defaults.get("artifacts"), dict) else {}
    artifacts = record.get("artifacts") if isinstance(record.get("artifacts"), dict) else {}
    profile_id = _clean_text(record.get("id") or record.get("name") or fallback_id)
    return {
        "id": profile_id,
        "name": _clean_text(record.get("name") or profile_id),
        "description": _clean_text(record.get("description")),
        "artifacts": {
            "ssp_file": _normalize_rel_data_path(artifacts.get("ssp_file") or record.get("ssp_file") or source_artifacts.get("ssp_file"), "ssp_file"),
            "bathymetry_file": _normalize_rel_data_path(artifacts.get("bathymetry_file") or record.get("bathymetry_file") or source_artifacts.get("bathymetry_file"), "bathymetry_file"),
        },
        "location": _normalize_geo_reference(record.get("location") or defaults.get("location")),
        "time_reference": _normalize_time_reference(record.get("time_reference") or defaults.get("time_reference")),
        "datasets": {**_normalize_string_map(defaults.get("datasets")), **_normalize_string_map(record.get("datasets"))},
        "notes": _clean_text(record.get("notes")) or _clean_text(defaults.get("notes")),
        "cache": _normalize_woss_cache_summary(record.get("cache")),
    }


def _resolve_bellhop_executable(candidate: str | None = None) -> dict:
    configured = _clean_text(candidate)
    source = "request" if configured else "env"
    if not configured:
        configured = _clean_text(os.environ.get("BELLHOP_EXE"))

    def resolve_candidate(value: str) -> str:
        candidate_path = Path(value)
        if candidate_path.exists():
            return str(candidate_path)
        return shutil.which(value) or ""

    resolved = ""
    if configured:
        resolved = resolve_candidate(configured)
    else:
        workspace_candidates = (
            ROOT / "third_party" / "bellhopcuda" / "bin" / "Release" / "bellhopcxx.exe",
            ROOT / "third_party" / "bellhopcuda" / "bin" / "Debug" / "bellhopcxx.exe",
            ROOT / "third_party" / "bellhopcuda" / "bin" / "Release" / "bellhop.exe",
            ROOT / "third_party" / "bellhopcuda" / "bin" / "Debug" / "bellhop.exe",
        )
        for workspace_candidate in workspace_candidates:
            if workspace_candidate.exists():
                resolved = str(workspace_candidate)
                source = "workspace"
                break
        if not resolved:
            source = "path"
            resolved = (
                shutil.which("bellhop.exe")
                or shutil.which("bellhop")
                or shutil.which("bellhopcxx.exe")
                or shutil.which("bellhopcxx")
                or ""
            )

    return {
        "configured_path": configured or None,
        "resolved_path": resolved or None,
        "available": bool(resolved),
        "source": source,
    }


def _list_bellhop_executable_candidates() -> list[dict]:
    seen: set[str] = set()
    candidates: list[dict] = []

    def add_candidate(value: str | None, source: str) -> None:
        text = _clean_text(value)
        if not text:
            return
        candidate_path = Path(text)
        resolved = ""
        if candidate_path.exists() and candidate_path.is_file():
            resolved = str(candidate_path.resolve())
        else:
            resolved = shutil.which(text) or ""
        if not resolved or resolved in seen:
            return
        seen.add(resolved)
        path_obj = Path(resolved)
        label = path_obj.name
        if source == "workspace":
            label = f"{path_obj.name} · workspace"
        elif source == "env":
            label = f"{path_obj.name} · BELLHOP_EXE"
        elif source == "path":
            label = f"{path_obj.name} · PATH"
        candidates.append({
            "path": resolved,
            "source": source,
            "label": label,
        })

    add_candidate(os.environ.get("BELLHOP_EXE"), "env")
    for workspace_candidate in (
        ROOT / "third_party" / "bellhopcuda" / "bin" / "Release" / "bellhopcxx.exe",
        ROOT / "third_party" / "bellhopcuda" / "bin" / "Debug" / "bellhopcxx.exe",
        ROOT / "third_party" / "bellhopcuda" / "bin" / "Release" / "bellhop.exe",
        ROOT / "third_party" / "bellhopcuda" / "bin" / "Debug" / "bellhop.exe",
    ):
        add_candidate(str(workspace_candidate), "workspace")

    for command in ("bellhop.exe", "bellhop", "bellhopcxx.exe", "bellhopcxx"):
        add_candidate(command, "path")

    return candidates


def _load_ssp_profile_samples(file_path: str | None) -> list[tuple[float, float]]:
    if not file_path:
        return []
    full_path = ROOT / file_path
    if not full_path.exists() or not full_path.is_file():
        return []

    samples: list[tuple[float, float]] = []
    try:
        with open(full_path, "r", encoding="utf-8", errors="replace") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                if not isinstance(row, dict):
                    continue
                depth = _optional_float(row.get("depth_m"))
                speed = _optional_float(row.get("sound_speed_mps"))
                if depth is None or speed is None:
                    continue
                samples.append((depth, speed))
    except Exception:
        return []

    samples.sort(key=lambda item: item[0])
    return samples


def _infer_ssp_depth_extent(file_path: str | None) -> float | None:
    samples = _load_ssp_profile_samples(file_path)
    return max((depth for depth, _speed in samples), default=None)


def _smooth_series(values: list[float], window_radius: int) -> list[float]:
    if not values:
        return []
    smoothed: list[float] = []
    for index in range(len(values)):
        start = max(0, index - window_radius)
        end = min(len(values), index + window_radius + 1)
        segment = values[start:end]
        smoothed.append(sum(segment) / len(segment))
    return smoothed


def _analyze_ssp_profile(file_path: str | None) -> dict:
    samples = _load_ssp_profile_samples(file_path)
    if len(samples) < 2:
        return {}

    depths = [item[0] for item in samples]
    speeds = [item[1] for item in samples]
    max_depth = int(max(depths))
    if max_depth <= 0:
        return {}

    uniform_depths: list[float] = []
    uniform_speeds: list[float] = []
    sample_index = 0
    for depth_m in range(max_depth + 1):
        while sample_index + 1 < len(samples) and samples[sample_index + 1][0] < depth_m:
            sample_index += 1
        left_depth, left_speed = samples[sample_index]
        if sample_index + 1 < len(samples):
            right_depth, right_speed = samples[sample_index + 1]
        else:
            right_depth, right_speed = left_depth, left_speed

        if right_depth <= left_depth:
            speed = left_speed
        else:
            ratio = (depth_m - left_depth) / (right_depth - left_depth)
            speed = left_speed + ratio * (right_speed - left_speed)
        uniform_depths.append(float(depth_m))
        uniform_speeds.append(speed)

    smoothed_speeds = _smooth_series(uniform_speeds, window_radius=7)
    if not smoothed_speeds:
        return {}

    surface_sound_speed = smoothed_speeds[0]
    mld = None
    threshold = surface_sound_speed - 0.1
    for depth, speed in zip(uniform_depths, smoothed_speeds):
        if speed <= threshold:
            mld = depth
            break

    axis_search_start = int(mld or 0)
    axis_depth = None
    if axis_search_start < len(smoothed_speeds):
        axis_slice = smoothed_speeds[axis_search_start:]
        if axis_slice:
            axis_offset = min(range(len(axis_slice)), key=lambda idx: axis_slice[idx])
            axis_depth = uniform_depths[axis_search_start + axis_offset]

    gradients = [
        smoothed_speeds[index + 1] - smoothed_speeds[index]
        for index in range(len(smoothed_speeds) - 1)
    ]
    thermocline_gradient_max = min(gradients) if gradients else None

    return {
        "surface_sound_speed": round(surface_sound_speed, 3),
        "mld": round(mld, 1) if mld is not None else None,
        "axis_depth": round(axis_depth, 1) if axis_depth is not None else None,
        "bottom_depth": round(max(depths), 1),
        "thermocline_gradient_max": round(thermocline_gradient_max, 4) if thermocline_gradient_max is not None else None,
    }


def _resolve_sampling_profile(body: dict, *, build_mode: str = "bellhop") -> str:
    profile = _clean_text(body.get("sampling_profile"), default="").lower()
    if profile in {"preview", "normal", "research"}:
        return profile
    return "research" if build_mode == "bellhop" else "normal"


def _resolve_range_sampling(body: dict, *, range_max_m: float, sampling_profile: str) -> tuple[float, int]:
    explicit_step = _optional_float(body.get("range_step_m"))
    explicit_points = _optional_int(body.get("num_range_points"))

    if explicit_step is not None and explicit_step > 0:
        range_step_m = explicit_step
        num_range_points = max(2, int(round(range_max_m / range_step_m)) + 1)
        return range_step_m, num_range_points

    if explicit_points is not None and explicit_points >= 2:
        num_range_points = explicit_points
        range_step_m = range_max_m / max(1, num_range_points - 1)
        return round(range_step_m, 3), num_range_points

    if sampling_profile == "preview":
        range_step_m = 20.0 if range_max_m <= 10000.0 else 50.0
    elif sampling_profile == "normal":
        range_step_m = 10.0 if range_max_m <= 10000.0 else 20.0
    else:
        if range_max_m <= 5000.0:
            range_step_m = 5.0
        elif range_max_m <= 10000.0:
            range_step_m = 10.0
        else:
            range_step_m = 20.0

    num_range_points = max(2, int(round(range_max_m / range_step_m)) + 1)
    return range_step_m, num_range_points


def _resolve_focus_depth_band(body: dict, *, depth_limit: float, ssp_file: str | None) -> tuple[float, float, dict]:
    explicit_min = _optional_float(body.get("focus_depth_min_m"))
    explicit_max = _optional_float(body.get("focus_depth_max_m"))
    ssp_analysis = _analyze_ssp_profile(ssp_file)

    lower = explicit_min if explicit_min is not None else 1.0
    if explicit_max is not None:
        upper = explicit_max
    else:
        axis_depth = _optional_float(ssp_analysis.get("axis_depth"))
        if axis_depth is not None:
            upper = max(400.0, axis_depth + 200.0)
        else:
            upper = max(400.0, min(depth_limit, depth_limit * 0.25))

    lower = max(1.0, min(lower, depth_limit))
    upper = max(lower + 1.0, min(upper, depth_limit))
    return round(lower, 1), round(upper, 1), ssp_analysis


def _build_axis_segment(start: float, end: float, count: int, *, exponent: float = 1.0) -> list[float]:
    if count <= 0 or end <= start:
        return []
    if count == 1:
        return [round(start, 1)]
    values: list[float] = []
    for index in range(count):
        position = index / (count - 1)
        values.append(round(start + (end - start) * (position ** exponent), 1))
    return values


def _sanitize_depth_axis(values: list[float], depth_limit: float) -> list[float]:
    max_valid = max(1.0, depth_limit - max(1.0, min(10.0, depth_limit * 0.002)))
    sanitized = sorted({
        round(min(max_valid, max(1.0, value)), 1)
        for value in values
        if value is not None
    })
    return [value for value in sanitized if 0 < value < depth_limit]


def _default_depth_samples(
    depth_limit: float,
    *,
    ssp_file: str | None = None,
    sampling_profile: str = "research",
    focus_depth_min_m: float | None = None,
    focus_depth_max_m: float | None = None,
    axis_kind: str = "receiver",
) -> list[float]:
    if depth_limit <= 2.0:
        return [max(1.0, round(depth_limit * 0.5, 2))]

    profile_targets = {
        "preview": {"source": 6, "receiver": 10},
        "normal": {"source": 10, "receiver": 18},
        "research": {"source": 18, "receiver": 36},
    }
    target_count = profile_targets.get(sampling_profile, profile_targets["research"]).get(axis_kind, 18)

    band_min, band_max, _ssp_analysis = _resolve_focus_depth_band(
        {
            "focus_depth_min_m": focus_depth_min_m,
            "focus_depth_max_m": focus_depth_max_m,
        },
        depth_limit=depth_limit,
        ssp_file=ssp_file,
    )
    focus_upper = min(depth_limit, max(band_max, min(depth_limit, 600.0)))
    fine_count = max(4, int(round(target_count * (0.75 if axis_kind == "receiver" else 0.7))))
    deep_count = max(0, target_count - fine_count)

    fine_segment = _build_axis_segment(max(1.0, band_min), focus_upper, fine_count, exponent=1.0)
    deep_segment = []
    if deep_count > 0 and focus_upper < depth_limit:
        deep_segment = _build_axis_segment(focus_upper, depth_limit, deep_count + 1, exponent=2.0)[1:]

    axis = _sanitize_depth_axis(
        [1.0, band_min, focus_upper, depth_limit - 1.0, *fine_segment, *deep_segment],
        depth_limit,
    )
    if axis:
        return axis

    fallback = min(max(1.0, round(depth_limit * 0.5, 2)), max(1.0, depth_limit - 1.0))
    return [fallback]


def _resolve_sampling_depth_axes(
    body: dict,
    depth_limit: float,
    *,
    ssp_file: str | None = None,
    sampling_profile: str | None = None,
) -> tuple[list[float], list[float], tuple[float, float], dict]:
    sampling_profile = sampling_profile or _resolve_sampling_profile(body)
    focus_min, focus_max, ssp_analysis = _resolve_focus_depth_band(body, depth_limit=depth_limit, ssp_file=ssp_file)

    source_depths = _normalize_float_list(body.get("source_depths"))
    if not source_depths:
        source_depth_input = _optional_float(body.get("source_depth_m"))
        if source_depth_input is not None:
            source_depths = [source_depth_input]
        else:
            source_depths = _default_depth_samples(
                depth_limit,
                ssp_file=ssp_file,
                sampling_profile=sampling_profile,
                focus_depth_min_m=focus_min,
                focus_depth_max_m=focus_max,
                axis_kind="source",
            )

    receiver_depths = _normalize_float_list(body.get("receiver_depths"))
    if not receiver_depths:
        receiver_depths = _default_depth_samples(
            depth_limit,
            ssp_file=ssp_file,
            sampling_profile=sampling_profile,
            focus_depth_min_m=focus_min,
            focus_depth_max_m=focus_max,
            axis_kind="receiver",
        )

    return source_depths, receiver_depths, (focus_min, focus_max), ssp_analysis


def _build_environment_coverage_summary(artifacts: dict, build: dict) -> dict:
    ssp_file = _optional_text(artifacts.get("ssp_file"))
    bathymetry_file = _optional_text(artifacts.get("bathymetry_file"))
    ssp_depth_max = _infer_ssp_depth_extent(ssp_file)
    bathy_range_max, bathy_depth_max = _infer_bathymetry_extent(bathymetry_file)
    range_max = _optional_float(build.get("range_max_m"))
    depth_max = _optional_float(build.get("depth_max_m"))
    water_depth = _optional_float(build.get("water_depth_m"))

    warnings: list[str] = []
    if ssp_depth_max is not None and depth_max is not None and depth_max > ssp_depth_max:
        warnings.append(
            f"当前最大深度 {depth_max:.0f} m 已超过 SSP 覆盖深度 {ssp_depth_max:.0f} m，Bellhop 将沿用最后一个声速值继续延伸，结果更适合边界测试。"
        )
    if bathy_range_max is not None and range_max is not None and range_max > bathy_range_max:
        warnings.append(
            f"当前最大距离 {range_max:.0f} m 已超过地形文件覆盖范围 {bathy_range_max:.0f} m，超出部分不再具有真实地形约束。"
        )
    if bathy_depth_max is not None and depth_max is not None and depth_max > bathy_depth_max:
        warnings.append(
            f"当前最大深度 {depth_max:.0f} m 已超过地形文件记录的最大水深 {bathy_depth_max:.0f} m，请确认是否为刻意的边界外推测试。"
        )
    if bathy_depth_max is not None and water_depth is not None and water_depth > bathy_depth_max:
        warnings.append(
            f"当前水深记录值 {water_depth:.0f} m 已超过地形文件最大水深 {bathy_depth_max:.0f} m，建议优先以真实地形约束为准。"
        )

    if bathy_depth_max is not None and ssp_depth_max is not None:
        recommended_depth = min(bathy_depth_max, ssp_depth_max)
    else:
        recommended_depth = bathy_depth_max if bathy_depth_max is not None else ssp_depth_max

    return {
        "warnings": warnings,
        "recommendations": {
            "ssp_depth_max_m": ssp_depth_max,
            "bathymetry_range_max_m": bathy_range_max,
            "bathymetry_depth_max_m": bathy_depth_max,
            "recommended_range_max_m": bathy_range_max,
            "recommended_depth_max_m": recommended_depth,
        },
    }


def _validate_environment_build_request(
    *,
    range_max_m: float,
    depth_max_m: float,
    source_depths: list[float],
    receiver_depths: list[float],
) -> None:
    issues: list[str] = []
    if range_max_m <= 0:
        issues.append("最大距离必须大于 0。")
    if depth_max_m <= 0:
        issues.append("最大深度必须大于 0。")

    if not source_depths:
        issues.append("至少需要一个声源深度采样点。")
    invalid_sources = [depth for depth in source_depths if depth <= 0 or depth >= depth_max_m]
    if invalid_sources:
        issues.append(
            "声源深度必须位于 0 与最大深度之间，当前非法值: "
            + ", ".join(f"{depth:.0f}m" for depth in invalid_sources)
        )

    if not receiver_depths:
        issues.append("至少需要一个接收深度采样点。")
    invalid_receivers = [depth for depth in receiver_depths if depth <= 0 or depth >= depth_max_m]
    if invalid_receivers:
        issues.append(
            "接收深度必须位于 0 与最大深度之间，当前非法值: "
            + ", ".join(f"{depth:.0f}m" for depth in invalid_receivers)
        )

    if issues:
        raise HTTPException(status_code=400, detail=" ".join(issues))


def _summarize_subprocess_output(result: subprocess.CompletedProcess[str]) -> str:
    fragments: list[str] = []
    stdout = result.stdout.strip() if isinstance(result.stdout, str) else ""
    stderr = result.stderr.strip() if isinstance(result.stderr, str) else ""
    if stdout:
        fragments.append(f"STDOUT: {stdout}")
    if stderr:
        fragments.append(f"STDERR: {stderr}")
    return "\n".join(fragments) or f"process exited with code {result.returncode}"


def _tail_text_file(path: Path, *, max_lines: int = 20) -> str | None:
    if not path.exists() or not path.is_file():
        return None
    try:
        content = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return None
    if not content:
        return None
    return "\n".join(content[-max_lines:])


def _maybe_load_woss_source(name: str | None) -> dict | None:
    if not name:
        return None
    path = _woss_source_path(name)
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _normalize_woss_source_record(record: dict, existing: dict | None = None) -> dict:
    now = time.time()
    artifacts = record.get("artifacts") if isinstance(record.get("artifacts"), dict) else {}
    datasets = _normalize_string_map(record.get("datasets"))
    location = _normalize_geo_reference(record.get("location"))
    time_reference = _normalize_time_reference(record.get("time_reference"))
    cache = _normalize_woss_cache_summary(record.get("cache"))
    source_defaults = {
        "artifacts": {
            "ssp_file": artifacts.get("ssp_file") or record.get("ssp_file"),
            "bathymetry_file": artifacts.get("bathymetry_file") or record.get("bathymetry_file"),
        },
        "location": location,
        "time_reference": time_reference,
        "datasets": datasets,
        "notes": _clean_text(record.get("notes")),
    }
    raw_profiles = record.get("profiles") if isinstance(record.get("profiles"), list) else []
    profiles = [
        _normalize_woss_profile_record(item if isinstance(item, dict) else {}, source_defaults=source_defaults, fallback_id=f"profile_{index + 1}")
        for index, item in enumerate(raw_profiles)
    ]
    seen_profile_ids: set[str] = set()
    for profile in profiles:
        profile_id = _clean_text(profile.get("id"))
        if profile_id in seen_profile_ids:
            raise HTTPException(status_code=400, detail=f"Duplicate WOSS profile id: {profile_id}")
        seen_profile_ids.add(profile_id)
    return {
        "id": _clean_text(record.get("id") or record.get("name")),
        "name": _clean_text(record.get("name") or record.get("id")),
        "description": _clean_text(record.get("description")),
        "created_at": existing.get("created_at", now) if isinstance(existing, dict) else now,
        "updated_at": now,
        "provider": _clean_text(record.get("provider"), default="woss"),
        "mode": _clean_text(record.get("mode"), default="cache-import" if cache else "external-import"),
        "artifacts": {
            "ssp_file": _normalize_rel_data_path(artifacts.get("ssp_file") or record.get("ssp_file"), "ssp_file"),
            "bathymetry_file": _normalize_rel_data_path(artifacts.get("bathymetry_file") or record.get("bathymetry_file"), "bathymetry_file"),
        },
        "location": location,
        "time_reference": time_reference,
        "datasets": datasets,
        "profiles": profiles,
        "notes": _clean_text(record.get("notes")),
        "cache": cache,
    }


def _resolve_woss_source_profile(source: dict, profile_id: str | None = None) -> dict:
    resolved_profile_id = _optional_text(profile_id)
    profiles = source.get("profiles") if isinstance(source.get("profiles"), list) else []
    if not resolved_profile_id:
        return {
            "profile_id": None,
            "profile_name": None,
            "artifacts": source.get("artifacts") if isinstance(source.get("artifacts"), dict) else {},
            "location": source.get("location") if isinstance(source.get("location"), dict) else {},
            "time_reference": source.get("time_reference") if isinstance(source.get("time_reference"), dict) else {},
            "datasets": source.get("datasets") if isinstance(source.get("datasets"), dict) else {},
            "notes": source.get("notes") or "",
            "cache": source.get("cache") if isinstance(source.get("cache"), dict) else None,
        }

    for profile in profiles:
        if isinstance(profile, dict) and profile.get("id") == resolved_profile_id:
            return {
                "profile_id": profile.get("id"),
                "profile_name": profile.get("name"),
                "artifacts": profile.get("artifacts") if isinstance(profile.get("artifacts"), dict) else {},
                "location": profile.get("location") if isinstance(profile.get("location"), dict) else {},
                "time_reference": profile.get("time_reference") if isinstance(profile.get("time_reference"), dict) else {},
                "datasets": profile.get("datasets") if isinstance(profile.get("datasets"), dict) else {},
                "notes": profile.get("notes") or source.get("notes") or "",
                "cache": profile.get("cache") if isinstance(profile.get("cache"), dict) else None,
            }
    raise HTTPException(status_code=400, detail=f"WOSS profile not found: {resolved_profile_id}")


def _import_woss_cache_into_source(body: dict | None = None) -> dict:
    body = body or {}
    target_kind = _clean_text(body.get("target_kind"), default="source").lower()
    if target_kind not in {"source", "profile"}:
        raise HTTPException(status_code=400, detail="target_kind must be 'source' or 'profile'")

    source_name = _normalize_resource_name(
        body.get("source_name") or body.get("name") or body.get("source_id") or "",
        "WOSS source name",
    )
    existing_source = _maybe_load_woss_source(source_name)
    source_display_name = _clean_text(
        body.get("source_display_name") or body.get("name") or (existing_source.get("name") if isinstance(existing_source, dict) else source_name),
        default=source_name,
    )
    profile_name = _clean_text(body.get("profile_name") or body.get("profile_id"))
    profile_id = None
    if target_kind == "profile":
        if not profile_name:
            raise HTTPException(status_code=400, detail="profile_name is required when target_kind is 'profile'")
        profile_id = _normalize_resource_name(body.get("profile_id") or profile_name, "WOSS profile name")

    merged_datasets = {
        **_normalize_string_map(existing_source.get("datasets") if isinstance(existing_source, dict) else None),
        **_normalize_string_map(body.get("datasets")),
    }
    location_payload = body.get("location") or (existing_source.get("location") if isinstance(existing_source, dict) else None)
    time_payload = body.get("time_reference") or (existing_source.get("time_reference") if isinstance(existing_source, dict) else None)
    cache_name = body.get("cache_name") or f"{source_name}_{profile_id or 'source'}_{int(time.time())}"
    cache_record = _save_woss_cache_record({
        "id": cache_name,
        "name": cache_name,
        "target_kind": target_kind,
        "source_id": source_name,
        "profile_id": profile_id,
        "source_kind": body.get("source_kind") or "workspace-data-file",
        "ssp_file": body.get("ssp_file"),
        "bathymetry_file": body.get("bathymetry_file"),
        "location": location_payload,
        "time_reference": time_payload,
        "datasets": merged_datasets,
        "notes": body.get("notes"),
    })
    cache_summary = _build_woss_cache_summary(cache_record)

    existing_profiles = existing_source.get("profiles") if isinstance(existing_source, dict) and isinstance(existing_source.get("profiles"), list) else []
    existing_artifacts = existing_source.get("artifacts") if isinstance(existing_source, dict) and isinstance(existing_source.get("artifacts"), dict) else {}
    source_payload = {
        **(existing_source or {}),
        "id": source_name,
        "name": source_display_name,
        "description": _clean_text(body.get("source_description") or body.get("description")) or _clean_text(existing_source.get("description") if isinstance(existing_source, dict) else ""),
        "provider": "woss",
        "mode": "cache-import",
        "artifacts": dict(existing_artifacts),
        "location": _normalize_geo_reference(location_payload),
        "time_reference": _normalize_time_reference(time_payload),
        "datasets": merged_datasets,
        "profiles": existing_profiles,
        "notes": _clean_text(body.get("source_notes") or body.get("notes")) or _clean_text(existing_source.get("notes") if isinstance(existing_source, dict) else ""),
        "cache": existing_source.get("cache") if isinstance(existing_source, dict) else None,
    }

    if target_kind == "source":
        source_payload["artifacts"] = cache_record.get("artifacts") or {}
        source_payload["location"] = cache_record.get("location") or {}
        source_payload["time_reference"] = cache_record.get("time_reference") or {}
        source_payload["datasets"] = cache_record.get("datasets") or {}
        source_payload["cache"] = cache_summary
    else:
        next_profiles = [
            item for item in existing_profiles
            if not (isinstance(item, dict) and item.get("id") == profile_id)
        ]
        next_profiles.append({
            "id": profile_id,
            "name": profile_name or profile_id,
            "description": _clean_text(body.get("profile_description")),
            "artifacts": cache_record.get("artifacts") or {},
            "location": cache_record.get("location") or {},
            "time_reference": cache_record.get("time_reference") or {},
            "datasets": cache_record.get("datasets") or {},
            "notes": _clean_text(body.get("notes")),
            "cache": cache_summary,
        })
        source_payload["profiles"] = next_profiles
        merged_artifacts = dict(existing_artifacts)
        for artifact_key in ("ssp_file", "bathymetry_file"):
            if not merged_artifacts.get(artifact_key):
                merged_artifacts[artifact_key] = (cache_record.get("artifacts") or {}).get(artifact_key)
        source_payload["artifacts"] = merged_artifacts

    saved_source = _save_woss_source(source_payload)
    return {
        "cache": cache_record,
        "source": saved_source,
        "target_kind": target_kind,
        "profile_id": profile_id,
    }


def _save_woss_source(record: dict) -> dict:
    name = _normalize_resource_name(record.get("id") or record.get("name") or "", "WOSS source name")
    WOSS_SOURCES_DIR.mkdir(parents=True, exist_ok=True)
    path = _woss_source_path(name)
    existing = None
    if path.exists():
        try:
            existing = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            existing = None

    payload = _normalize_woss_source_record({**record, "id": name, "name": record.get("name") or name}, existing)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def _load_woss_source(name: str) -> dict:
    path = _woss_source_path(name)
    if not path.exists():
        raise HTTPException(status_code=404, detail="WOSS source not found.")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to parse WOSS source: {exc}")
    return _normalize_woss_source_record(payload, payload)


def _list_woss_sources() -> list[dict]:
    if not WOSS_SOURCES_DIR.exists():
        return []
    records: list[dict] = []
    for path in WOSS_SOURCES_DIR.glob("*.json"):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        records.append(_normalize_woss_source_record(payload, payload))
    records.sort(key=lambda item: item.get("updated_at", 0), reverse=True)
    return records


def _infer_environment_metadata(payload: dict) -> dict:
    artifacts = payload.get("artifacts") if isinstance(payload.get("artifacts"), dict) else {}
    build = payload.get("build") if isinstance(payload.get("build"), dict) else {}
    metadata = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}

    woss_source_id = _optional_text(metadata.get("woss_source_id"))
    woss_source = _maybe_load_woss_source(woss_source_id)
    if woss_source_id and woss_source is None:
        raise HTTPException(status_code=400, detail=f"WOSS source not found: {woss_source_id}")
    woss_profile_id = _optional_text(metadata.get("woss_profile_id"))
    woss_binding = _resolve_woss_source_profile(woss_source, woss_profile_id) if woss_source else None

    run_type = _clean_text(build.get("run_type"), default="A")
    build_mode = _clean_text(metadata.get("build_mode")).lower()
    if not build_mode:
        build_mode = "analytical" if run_type == "analytical" else "bellhop"
        if not artifacts.get("arr_json_file") and not artifacts.get("arr_file_path") and not artifacts.get("env_path") and run_type != "analytical":
            build_mode = "analytical"

    data_source_type = _clean_text(metadata.get("data_source_type")).lower()
    if not data_source_type:
        if woss_source_id:
            data_source_type = "woss-import"
        elif artifacts.get("ssp_file") or artifacts.get("bathymetry_file"):
            data_source_type = "manual-import"
        else:
            data_source_type = "preset"

    dataset_versions = _normalize_string_map(metadata.get("dataset_versions"))
    if woss_binding:
        dataset_versions = {**woss_binding.get("datasets", {}), **dataset_versions}

    geo_reference = _normalize_geo_reference(metadata.get("geo_reference") or (woss_binding.get("location") if woss_binding else None))
    time_reference = _normalize_time_reference(metadata.get("time_reference") or (woss_binding.get("time_reference") if woss_binding else None))
    has_real_arrivals = bool(artifacts.get("arr_json_file") or artifacts.get("arr_file_path"))
    coverage = _build_environment_coverage_summary(artifacts, build)
    recommendations_payload = metadata.get("recommendations") if isinstance(metadata.get("recommendations"), dict) else {}
    coverage_recommendations = coverage.get("recommendations") if isinstance(coverage.get("recommendations"), dict) else {}
    warnings = _merge_unique_strings(
        _normalize_string_list(metadata.get("warnings")),
        coverage.get("warnings") if isinstance(coverage.get("warnings"), list) else [],
    )

    engine_path = _optional_text(metadata.get("engine_path"))
    engine_name = _optional_text(metadata.get("engine_name"))
    if build_mode == "bellhop" and engine_path:
        engine_file = Path(engine_path).name.lower()
        if "bellhopcxx" in engine_file:
            engine_name = "bellhopcxx"
        elif engine_file in {"bellhop.exe", "bellhop"}:
            engine_name = "bellhop-fortran"
    if not engine_name:
        engine_name = "bellhop-compatible" if build_mode == "bellhop" else "analytical-grid"

    validation_status = _clean_text(metadata.get("validation_status")).lower()
    if not validation_status:
        validation_status = "validated" if artifacts.get("grid_file") else "draft"

    return {
        "schema_version": ENV_DB_SCHEMA_VERSION,
        "build_mode": build_mode,
        "sampling_profile": _clean_text(metadata.get("sampling_profile"), default=("research" if build_mode == "bellhop" else "normal")),
        "engine_name": engine_name,
        "engine_version": _optional_text(metadata.get("engine_version")),
        "engine_path": engine_path,
        "at_compatibility": _optional_text(metadata.get("at_compatibility")) or ("2024" if build_mode == "bellhop" else None),
        "arr_syntax": _optional_text(metadata.get("arr_syntax")) or ("2" if has_real_arrivals else None),
        "data_source_type": data_source_type,
        "woss_source_id": woss_source_id,
        "woss_profile_id": woss_profile_id,
        "validation_status": validation_status,
        "validated_at": _optional_float(metadata.get("validated_at")) or (time.time() if validation_status == "validated" else None),
        "has_real_arrivals": has_real_arrivals,
        "dataset_versions": dataset_versions,
        "geo_reference": geo_reference,
        "time_reference": time_reference,
        "notes": _clean_text(metadata.get("notes")),
        "ssp_analysis": metadata.get("ssp_analysis") if isinstance(metadata.get("ssp_analysis"), dict) else {},
        "warnings": warnings,
        "recommendations": {
            "ssp_depth_max_m": _optional_float(recommendations_payload.get("ssp_depth_max_m")) if recommendations_payload else None,
            "bathymetry_range_max_m": _optional_float(recommendations_payload.get("bathymetry_range_max_m")) if recommendations_payload else None,
            "bathymetry_depth_max_m": _optional_float(recommendations_payload.get("bathymetry_depth_max_m")) if recommendations_payload else None,
            "recommended_range_max_m": _optional_float(recommendations_payload.get("recommended_range_max_m")) if recommendations_payload else None,
            "recommended_depth_max_m": _optional_float(recommendations_payload.get("recommended_depth_max_m")) if recommendations_payload else None,
            **{key: value for key, value in coverage_recommendations.items() if coverage_recommendations.get(key) is not None},
        },
    }


def _normalize_environment_database_record(payload: dict, *, existing: dict | None = None) -> dict:
    artifacts = payload.get("artifacts") if isinstance(payload.get("artifacts"), dict) else {}
    build = payload.get("build") if isinstance(payload.get("build"), dict) else {}
    metadata_payload = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}
    now = time.time()
    source_depths, receiver_depths = _extract_environment_sampling_axes(artifacts, build)

    normalized = {
        "id": _clean_text(payload.get("id") or payload.get("name")),
        "name": _clean_text(payload.get("name") or payload.get("id")),
        "description": _clean_text(payload.get("description")),
        "created_at": existing.get("created_at", now) if isinstance(existing, dict) else now,
        "updated_at": payload.get("updated_at") if payload.get("updated_at") is not None else now,
        "artifacts": {
            "ssp_file": _optional_text(artifacts.get("ssp_file")),
            "bathymetry_file": _optional_text(artifacts.get("bathymetry_file")),
            "grid_file": _clean_text(artifacts.get("grid_file")),
            "arr_json_file": _optional_text(artifacts.get("arr_json_file")),
            "arr_file_path": _optional_text(artifacts.get("arr_file_path")),
            "env_path": _optional_text(artifacts.get("env_path")),
        },
        "build": {
            "frequency_hz": _optional_float(build.get("frequency_hz")),
            "range_max_m": _optional_float(build.get("range_max_m")),
            "range_step_m": _optional_float(build.get("range_step_m")),
            "num_range_points": _optional_int(build.get("num_range_points")),
            "depth_max_m": _optional_float(build.get("depth_max_m")),
            "water_depth_m": _optional_float(build.get("water_depth_m")),
            "source_depth_m": _optional_float(build.get("source_depth_m")) if len(source_depths) <= 1 else None,
            "source_depths": source_depths,
            "focus_depth_min_m": _optional_float(build.get("focus_depth_min_m")),
            "focus_depth_max_m": _optional_float(build.get("focus_depth_max_m")),
            "sound_speed_mps": _optional_float(build.get("sound_speed_mps")),
            "source_level_db": _optional_float(build.get("source_level_db")),
            "spreading_factor": _optional_float(build.get("spreading_factor")),
            "absorption_db_per_km": _optional_float(build.get("absorption_db_per_km")),
            "max_bounces": _optional_int(build.get("max_bounces")),
            "receiver_depths": receiver_depths,
            "run_type": _clean_text(build.get("run_type"), default="A"),
        },
        "metadata": metadata_payload,
    }
    if len(source_depths) == 1 and normalized["build"]["source_depth_m"] is None:
        normalized["build"]["source_depth_m"] = source_depths[0]
    normalized["metadata"] = _infer_environment_metadata(normalized)
    build_mode = _clean_text(normalized["metadata"].get("build_mode"))
    if build_mode == "bellhop":
        normalized["build"]["sound_speed_mps"] = None
        normalized["build"]["spreading_factor"] = None
        normalized["build"]["absorption_db_per_km"] = None
    elif build_mode == "analytical":
        normalized["build"]["max_bounces"] = None
    return normalized


def _build_environment_capabilities() -> dict:
    bellhop = _resolve_bellhop_executable()
    return {
        "bellhop": bellhop,
        "bellhop_candidates": _list_bellhop_executable_candidates(),
        "woss": {
            "available": True,
            "integration_mode": "upstream-manifest+cache+builder",
            "direct_run_supported": False,
            "profiles_count": len(_list_woss_sources()),
            "cache_records_count": len(_list_woss_cache_records()),
            "notes": "当前阶段支持 WOSS / WOA / GEBCO 来源元数据登记、真实数据缓存导入，并可直接驱动环境库构建；不在 Windows 主链路内直接运行 WOSS。",
        },
        "counts": {
            "environment_databases": len(_list_environment_databases()),
            "ssp_files": len(list((ROOT / "data" / "ssp").glob("*.csv"))) if (ROOT / "data" / "ssp").exists() else 0,
            "bathymetry_files": len(list((ROOT / "data" / "bathymetry").glob("*.json"))) if (ROOT / "data" / "bathymetry").exists() else 0,
        },
    }


def _infer_bathymetry_extent(file_path: str | None) -> tuple[float | None, float | None]:
    if not file_path:
        return None, None
    full_path = ROOT / file_path
    if not full_path.exists():
        return None, None
    try:
        payload = json.loads(full_path.read_text(encoding="utf-8"))
    except Exception:
        return None, None
    if not isinstance(payload, dict):
        return None, None
    ranges = _normalize_float_list(payload.get("range_m"))
    depths = _normalize_float_list(payload.get("depth_m"))
    if not ranges or len(ranges) != len(depths):
        return None, None
    return max(ranges), max(depths)


def _cleanup_bellhop_prefix(prefix: Path) -> None:
    if not prefix.parent.exists():
        return
    for candidate in prefix.parent.glob(f"{prefix.name}*"):
        if candidate.is_file():
            candidate.unlink()


def _cleanup_generated_environment_database(record: dict | None) -> None:
    if not isinstance(record, dict):
        return
    record_id = _optional_text(record.get("id"))
    if record_id:
        record_path = _environment_database_path(record_id)
        if record_path.exists():
            record_path.unlink()

    artifacts = record.get("artifacts") if isinstance(record.get("artifacts"), dict) else {}
    env_path = _optional_text(artifacts.get("env_path"))
    if env_path:
        _cleanup_bellhop_prefix(ROOT / Path(env_path).with_suffix(""))
    for key in ("grid_file", "arr_json_file", "arr_file_path"):
        rel_path = _optional_text(artifacts.get(key))
        if rel_path:
            file_path = ROOT / rel_path
            if file_path.exists():
                file_path.unlink()


def _build_environment_database_from_woss_source(source_name: str, body: dict | None = None) -> dict:
    body = body or {}
    source = _load_woss_source(_normalize_resource_name(source_name, "WOSS source name"))
    binding = _resolve_woss_source_profile(source, _optional_text(body.get("profile_id")))
    artifacts = binding.get("artifacts") if isinstance(binding.get("artifacts"), dict) else {}
    ssp_file = artifacts.get("ssp_file")
    bathymetry_file = artifacts.get("bathymetry_file")
    profile_id = binding.get("profile_id")

    build_mode = _clean_text(body.get("build_mode"), default="bellhop").lower()
    if build_mode not in {"bellhop", "analytical"}:
        raise HTTPException(status_code=400, detail="build_mode must be 'bellhop' or 'analytical'")

    database_name = _normalize_resource_name(
        body.get("name") or (f"{source['id']}_{profile_id}_{build_mode}" if profile_id else f"{source['id']}_{build_mode}"),
        "environment database name",
    )
    if not body.get("overwrite") and _environment_database_path(database_name).exists():
        raise HTTPException(status_code=409, detail=f"环境数据库 '{database_name}' 已存在。")

    inferred_range_max, inferred_depth_max = _infer_bathymetry_extent(bathymetry_file)
    range_max = _optional_float(body.get("range_max_m")) or inferred_range_max or 10000.0
    depth_max = _optional_float(body.get("depth_max_m")) or inferred_depth_max or 200.0
    water_depth = _optional_float(body.get("water_depth_m")) or inferred_depth_max or depth_max
    depth_limit = max(1.0, min(depth_max, water_depth))
    sampling_profile = _resolve_sampling_profile(body, build_mode=build_mode)
    range_step_m, num_range_points = _resolve_range_sampling(body, range_max_m=range_max, sampling_profile=sampling_profile)
    source_depths, receiver_depths, focus_depth_band, ssp_analysis = _resolve_sampling_depth_axes(
        body,
        depth_limit,
        ssp_file=ssp_file,
        sampling_profile=sampling_profile,
    )

    _validate_environment_build_request(
        range_max_m=range_max,
        depth_max_m=depth_max,
        source_depths=source_depths,
        receiver_depths=receiver_depths,
    )
    coverage = _build_environment_coverage_summary({
        "ssp_file": ssp_file,
        "bathymetry_file": bathymetry_file,
    }, {
        "range_max_m": range_max,
        "depth_max_m": depth_max,
        "water_depth_m": water_depth,
        "source_depths": source_depths,
        "receiver_depths": receiver_depths,
    })

    frequency_hz = _optional_float(body.get("frequency_hz") or body.get("freq_hz")) or 12000.0
    source_level_db = _optional_float(body.get("source_level_db")) or 190.0
    sound_speed_mps = _optional_float(body.get("sound_speed_mps")) or 1500.0
    spreading_factor = _optional_float(body.get("spreading_factor")) or 20.0
    absorption_db_per_km = _optional_float(body.get("absorption_db_per_km")) or 0.5
    max_bounces = _optional_int(body.get("max_bounces")) or 3
    run_type = _clean_text(body.get("run_type"), default="A")
    profile_suffix = f" / profile {profile_id}" if profile_id else ""
    description = _clean_text(body.get("description")) or source.get("description") or f"由 WOSS source {source['id']}{profile_suffix} 生成的环境数据库。"
    notes = _clean_text(body.get("notes")) or f"Built from WOSS source {source['id']}{profile_suffix}"

    engine_name = "analytical-grid"
    engine_version = "builtin-v1"
    engine_path = None
    at_compatibility = None
    arr_syntax = None
    grid_file = None
    arr_json_file = None
    arr_file_path = None
    env_path = None

    if build_mode == "bellhop":
        if not ssp_file:
            raise HTTPException(status_code=400, detail=f"WOSS source {source['id']} 缺少 SSP 文件绑定，无法构建 Bellhop 环境。")
        bellhop_resolution = _resolve_bellhop_executable(body.get("bellhop_exe"))
        if not bellhop_resolution.get("resolved_path"):
            raise HTTPException(status_code=400, detail="Bellhop executable not found. 请配置 BELLHOP_EXE，或先构建 bellhopcxx.exe。")
        prefix = ROOT / "data" / "bellhop" / database_name
        try:
            pipeline_result = run_bellhop_pipeline({
                "name": database_name,
                "freq_hz": frequency_hz,
                "sampling_profile": sampling_profile,
                "range_step_m": range_step_m,
                "num_range_points": num_range_points,
                "focus_depth_min_m": focus_depth_band[0],
                "focus_depth_max_m": focus_depth_band[1],
                "source_depths": source_depths,
                "receiver_depths": receiver_depths,
                "range_max_m": range_max,
                "depth_max_m": depth_max,
                "source_level_db": source_level_db,
                "ssp_file": ssp_file,
                "bathymetry_file": bathymetry_file,
                "run_type": run_type,
                "skip_run": False,
                "bellhop_exe": bellhop_resolution["resolved_path"],
            })
        except Exception:
            _cleanup_bellhop_prefix(prefix)
            raise
        grid_file = pipeline_result.get("grid_path")
        arr_json_file = pipeline_result.get("arr_json_path")
        arr_file_path = pipeline_result.get("arr_file_path")
        env_path = pipeline_result.get("env_path")
        engine_path = bellhop_resolution["resolved_path"]
        engine_file = Path(engine_path).name.lower() if engine_path else ""
        if "bellhopcxx" in engine_file:
            engine_name = "bellhopcxx"
            engine_version = _optional_text(body.get("engine_version")) or "1.5"
        elif engine_file in {"bellhop.exe", "bellhop"}:
            engine_name = "bellhop-fortran"
            engine_version = _optional_text(body.get("engine_version")) or "unknown"
        else:
            engine_name = "bellhop-compatible"
            engine_version = _optional_text(body.get("engine_version")) or "unknown"
        at_compatibility = _optional_text(body.get("at_compatibility")) or "2024"
        arr_syntax = _optional_text(body.get("arr_syntax")) or "2"
    else:
        analytical_result = generate_grid({
            "name": database_name,
            "max_range_m": range_max,
            "max_depth_m": depth_max,
            "frequency_khz": frequency_hz / 1000.0,
            "source_level_db": source_level_db,
            "sound_speed_mps": sound_speed_mps,
            "spreading_factor": spreading_factor,
        })
        grid_file = analytical_result.get("path")
        run_type = "analytical"

    return _save_environment_database({
        "id": database_name,
        "name": database_name,
        "description": description,
        "ssp_file": ssp_file,
        "bathymetry_file": bathymetry_file,
        "grid_file": grid_file,
        "arr_json_file": arr_json_file,
        "arr_file_path": arr_file_path,
        "env_path": env_path,
        "frequency_hz": frequency_hz,
        "range_max_m": range_max,
        "range_step_m": range_step_m,
        "num_range_points": num_range_points,
        "depth_max_m": depth_max,
        "water_depth_m": water_depth,
        "source_depth_m": source_depths[0] if len(source_depths) == 1 else None,
        "source_depths": source_depths,
        "focus_depth_min_m": focus_depth_band[0],
        "focus_depth_max_m": focus_depth_band[1],
        "sampling_profile": sampling_profile,
        "sound_speed_mps": sound_speed_mps,
        "source_level_db": source_level_db,
        "spreading_factor": spreading_factor,
        "absorption_db_per_km": absorption_db_per_km,
        "max_bounces": max_bounces,
        "receiver_depths": receiver_depths,
        "run_type": run_type,
        "build_mode": build_mode,
        "engine_name": engine_name,
        "engine_version": engine_version,
        "engine_path": engine_path,
        "at_compatibility": at_compatibility,
        "arr_syntax": arr_syntax,
        "data_source_type": "woss-import",
        "woss_source_id": source["id"],
        "woss_profile_id": profile_id,
        "validation_status": "validated",
        "validated_at": time.time(),
        "dataset_versions": binding.get("datasets") or {},
        "geo_reference": binding.get("location") or {},
        "time_reference": binding.get("time_reference") or {},
        "notes": notes,
        "warnings": coverage.get("warnings") or [],
        "recommendations": coverage.get("recommendations") or {},
        "ssp_analysis": ssp_analysis,
    })


def _build_environment_databases_from_woss_source(source_name: str, body: dict | None = None) -> list[dict]:
    body = body or {}
    source = _load_woss_source(_normalize_resource_name(source_name, "WOSS source name"))
    profiles = source.get("profiles") if isinstance(source.get("profiles"), list) else []
    requested_profile_ids = body.get("profile_ids") if isinstance(body.get("profile_ids"), list) else []
    cleaned_profile_ids = [_clean_text(item) for item in requested_profile_ids if _clean_text(item)]

    targets: list[str | None]
    if cleaned_profile_ids:
        targets = cleaned_profile_ids
    elif body.get("build_all_profiles"):
        targets = [profile.get("id") for profile in profiles if isinstance(profile, dict) and profile.get("id")]
    else:
        targets = []

    if not targets:
        if profiles:
            raise HTTPException(status_code=400, detail="No WOSS profiles selected for batch build.")
        targets = [None]

    build_mode = _clean_text(body.get("build_mode"), default="bellhop").lower()
    if build_mode not in {"bellhop", "analytical"}:
        raise HTTPException(status_code=400, detail="build_mode must be 'bellhop' or 'analytical'")

    name_prefix = _clean_text(body.get("name_prefix"), default=source.get("id") or "woss")
    names: list[str] = []
    for profile_id in targets:
        default_name = f"{name_prefix}_{profile_id}_{build_mode}" if profile_id else f"{name_prefix}_{build_mode}"
        database_name = _normalize_resource_name(default_name, "environment database name")
        if database_name in names:
            raise HTTPException(status_code=400, detail=f"Duplicate target database name generated: {database_name}")
        if not body.get("overwrite") and _environment_database_path(database_name).exists():
            raise HTTPException(status_code=409, detail=f"环境数据库 '{database_name}' 已存在。")
        names.append(database_name)

    built_records: list[dict] = []
    try:
        for profile_id, database_name in zip(targets, names):
            built_records.append(_build_environment_database_from_woss_source(source_name, {
                **body,
                "profile_id": profile_id,
                "name": database_name,
                "overwrite": body.get("overwrite", False),
            }))
    except Exception:
        for record in built_records:
            _cleanup_generated_environment_database(record)
        raise
    return built_records


def _load_environment_database(name: str) -> dict:
    path = _environment_database_path(name)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Environment database not found.")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to parse environment database: {exc}")
    return _annotate_environment_database_usage(_normalize_environment_database_record(payload, existing=payload))


ENV_DB_ARTIFACT_PARAM_KEYS = (
    "ssp_file",
    "bathymetry_file",
    "grid_file",
    "arr_json_file",
)

ENV_DB_BUILD_PARAM_KEYS = (
    "frequency_hz",
    "range_max_m",
    "range_step_m",
    "num_range_points",
    "depth_max_m",
    "water_depth_m",
    "source_depth_m",
    "source_depths",
    "focus_depth_min_m",
    "focus_depth_max_m",
    "sound_speed_mps",
    "source_level_db",
    "spreading_factor",
    "absorption_db_per_km",
    "max_bounces",
    "receiver_depths",
    "run_type",
)


def _is_blank_environment_param(value: object) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _stringify_environment_build_value(value: object) -> str | None:
    if value in (None, ""):
        return None
    if isinstance(value, list):
        return ",".join(str(item) for item in value)
    return str(value)


def _strip_environment_database_expansion(params: dict) -> dict:
    next_params = dict(params)
    for key in ENV_DB_ARTIFACT_PARAM_KEYS:
        next_params.pop(key, None)
    return next_params


def _resolve_environment_database_for_scenario(scenario: dict, *, compact: bool) -> dict:
    transmission = scenario.get("transmission")
    if not isinstance(transmission, dict) or transmission.get("type") != "bellhop":
        return scenario

    params = transmission.get("params")
    if not isinstance(params, dict):
        return scenario

    database_id = params.get("environment_database_id")
    if not isinstance(database_id, str) or not database_id.strip():
        return scenario

    database = _load_environment_database(
        _normalize_resource_name(database_id, "environment database id"))
    artifacts = database.get("artifacts", {})
    build = database.get("build", {}) if isinstance(database.get("build"), dict) else {}

    next_scenario = copy.deepcopy(scenario)
    next_params = _strip_environment_database_expansion(
        next_scenario["transmission"].get("params", {}))
    next_params["environment_database_id"] = database["id"]

    if not compact:
        next_params["ssp_file"] = artifacts.get("ssp_file") or ""
        next_params["bathymetry_file"] = artifacts.get("bathymetry_file") or ""
        next_params["grid_file"] = artifacts.get("grid_file") or ""
        next_params["arr_json_file"] = artifacts.get("arr_json_file") or ""
        for key in ENV_DB_BUILD_PARAM_KEYS:
            if not _is_blank_environment_param(next_params.get(key)):
                continue
            build_value = _stringify_environment_build_value(build.get(key))
            if build_value is not None:
                next_params[key] = build_value

    next_scenario["transmission"]["params"] = next_params
    return next_scenario


def _save_environment_database(record: dict) -> dict:
    name = _normalize_resource_name(record.get("id") or record.get("name") or "", "environment database name")
    ENV_DB_DIR.mkdir(parents=True, exist_ok=True)
    path = _environment_database_path(name)
    now = time.time()
    existing = None
    if path.exists():
        try:
            existing = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            existing = None

    payload = {
        "id": name,
        "name": record.get("name") or name,
        "description": (record.get("description") or "").strip(),
        "created_at": existing.get("created_at", now) if isinstance(existing, dict) else now,
        "updated_at": now,
        "artifacts": {
            "ssp_file": _normalize_rel_data_path(record.get("ssp_file"), "ssp_file"),
            "bathymetry_file": _normalize_rel_data_path(record.get("bathymetry_file"), "bathymetry_file"),
            "grid_file": _normalize_rel_data_path(record.get("grid_file"), "grid_file", required=True),
            "arr_json_file": _normalize_rel_data_path(record.get("arr_json_file"), "arr_json_file"),
            "arr_file_path": _normalize_rel_data_path(record.get("arr_file_path"), "arr_file_path"),
            "env_path": _normalize_rel_data_path(record.get("env_path"), "env_path"),
        },
        "build": {
            "frequency_hz": record.get("frequency_hz"),
            "range_max_m": record.get("range_max_m"),
            "range_step_m": record.get("range_step_m"),
            "num_range_points": record.get("num_range_points"),
            "depth_max_m": record.get("depth_max_m"),
            "water_depth_m": record.get("water_depth_m"),
            "source_depth_m": record.get("source_depth_m"),
            "source_depths": record.get("source_depths") or [],
            "focus_depth_min_m": record.get("focus_depth_min_m"),
            "focus_depth_max_m": record.get("focus_depth_max_m"),
            "sound_speed_mps": record.get("sound_speed_mps"),
            "source_level_db": record.get("source_level_db"),
            "spreading_factor": record.get("spreading_factor"),
            "absorption_db_per_km": record.get("absorption_db_per_km"),
            "max_bounces": record.get("max_bounces"),
            "receiver_depths": record.get("receiver_depths") or [],
            "run_type": record.get("run_type") or "A",
        },
        "metadata": {
            "build_mode": record.get("build_mode"),
            "sampling_profile": record.get("sampling_profile"),
            "engine_name": record.get("engine_name"),
            "engine_version": record.get("engine_version"),
            "engine_path": record.get("engine_path"),
            "at_compatibility": record.get("at_compatibility"),
            "arr_syntax": record.get("arr_syntax"),
            "data_source_type": record.get("data_source_type"),
            "woss_source_id": record.get("woss_source_id"),
            "woss_profile_id": record.get("woss_profile_id"),
            "validation_status": record.get("validation_status"),
            "validated_at": record.get("validated_at"),
            "dataset_versions": record.get("dataset_versions") or {},
            "geo_reference": record.get("geo_reference") or {},
            "time_reference": record.get("time_reference") or {},
            "notes": record.get("notes") or "",
            "ssp_analysis": record.get("ssp_analysis") or {},
            "warnings": record.get("warnings") or [],
            "recommendations": record.get("recommendations") or {},
        },
    }
    normalized = _normalize_environment_database_record(payload, existing=existing)
    path.write_text(json.dumps(normalized, ensure_ascii=False, indent=2), encoding="utf-8")
    return normalized


def _list_environment_databases() -> list[dict]:
    if not ENV_DB_DIR.exists():
        return []
    records = []
    for path in ENV_DB_DIR.glob("*.json"):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        records.append(_annotate_environment_database_usage(_normalize_environment_database_record(payload, existing=payload)))
    records.sort(key=lambda item: item.get("updated_at", 0), reverse=True)
    return records


def _collect_environment_database_references(name: str) -> dict:
    scenario_ids: list[str] = []
    user_scenario_ids: list[str] = []
    built_in_scenario_ids: list[str] = []
    template_ids: list[str] = []

    if SCENARIOS_DIR.exists():
        for path in sorted(SCENARIOS_DIR.glob("*.json")):
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(payload, dict):
                continue
            transmission = payload.get("transmission") if isinstance(payload.get("transmission"), dict) else {}
            params = transmission.get("params") if isinstance(transmission.get("params"), dict) else {}
            if _optional_text(params.get("environment_database_id")) == name:
                scenario_meta = payload.get("scenario_metadata") if isinstance(payload.get("scenario_metadata"), dict) else {}
                scenario_id = _clean_text(scenario_meta.get("scenario_id"), default=path.stem)
                scenario_ids.append(scenario_id)
                if _is_builtin_scenario_payload(path, payload):
                    built_in_scenario_ids.append(scenario_id)
                else:
                    user_scenario_ids.append(scenario_id)

    for template in _list_experiment_templates():
        bindings = template.get("bindings") if isinstance(template.get("bindings"), dict) else {}
        if _optional_text(bindings.get("environment_database_id")) == name:
            template_ids.append(_clean_text(template.get("id") or template.get("name")))

    scenario_ids = _normalize_string_list(scenario_ids)
    user_scenario_ids = _normalize_string_list(user_scenario_ids)
    built_in_scenario_ids = _normalize_string_list(built_in_scenario_ids)
    template_ids = _normalize_string_list(template_ids)
    blocking_reference_count = len(user_scenario_ids) + len(template_ids)
    non_blocking_reference_count = len(built_in_scenario_ids)
    return {
        "scenario_ids": scenario_ids,
        "user_scenario_ids": user_scenario_ids,
        "built_in_scenario_ids": built_in_scenario_ids,
        "template_ids": template_ids,
        "reference_count": len(scenario_ids) + len(template_ids),
        "blocking_reference_count": blocking_reference_count,
        "non_blocking_reference_count": non_blocking_reference_count,
        "built_in_only": bool(non_blocking_reference_count and blocking_reference_count == 0),
        "in_use": bool(scenario_ids or template_ids),
    }


def _annotate_environment_database_usage(record: dict) -> dict:
    if not isinstance(record, dict):
        return record
    next_record = copy.deepcopy(record)
    next_record["usage"] = _collect_environment_database_references(_clean_text(record.get("id") or record.get("name")))
    return next_record


def _is_builtin_scenario_payload(path: Path, payload: dict) -> bool:
    stem = path.stem.lower()
    if stem.endswith("_demo") or stem.endswith("_demo_simple"):
        return True

    scenario_meta = payload.get("scenario_metadata") if isinstance(payload.get("scenario_metadata"), dict) else {}
    project_tags = scenario_meta.get("project_tags")
    normalized_tags = {item.lower() for item in _normalize_string_list(project_tags)}
    return "demo" in normalized_tags


def _has_blocking_environment_database_references(usage: dict) -> bool:
    if not isinstance(usage, dict):
        return False
    return bool(
        (usage.get("user_scenario_ids") if isinstance(usage.get("user_scenario_ids"), list) else [])
        or (usage.get("template_ids") if isinstance(usage.get("template_ids"), list) else [])
    )


def _rewrite_builtin_scenario_environment_database_references(old_name: str, new_name: str | None) -> list[str]:
    updated_scenario_ids: list[str] = []
    if not SCENARIOS_DIR.exists():
        return updated_scenario_ids

    for path in sorted(SCENARIOS_DIR.glob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(payload, dict) or not _is_builtin_scenario_payload(path, payload):
            continue

        transmission = payload.get("transmission") if isinstance(payload.get("transmission"), dict) else {}
        params = transmission.get("params") if isinstance(transmission.get("params"), dict) else {}
        if _optional_text(params.get("environment_database_id")) != old_name:
            continue

        next_payload = copy.deepcopy(payload)
        next_transmission = next_payload.get("transmission") if isinstance(next_payload.get("transmission"), dict) else {}
        next_params = _strip_environment_database_expansion(next_transmission.get("params") if isinstance(next_transmission.get("params"), dict) else {})
        next_params.pop("environment_database_id", None)
        if new_name:
            next_params["environment_database_id"] = new_name
        next_payload["transmission"]["params"] = next_params
        path.write_text(json.dumps(next_payload, ensure_ascii=False, indent=2), encoding="utf-8")

        scenario_meta = payload.get("scenario_metadata") if isinstance(payload.get("scenario_metadata"), dict) else {}
        updated_scenario_ids.append(_clean_text(scenario_meta.get("scenario_id"), default=path.stem))

    return _normalize_string_list(updated_scenario_ids)


def _format_environment_database_reference_detail(usage: dict) -> str:
    scenario_ids = usage.get("user_scenario_ids") if isinstance(usage.get("user_scenario_ids"), list) else []
    built_in_scenario_ids = usage.get("built_in_scenario_ids") if isinstance(usage.get("built_in_scenario_ids"), list) else []
    template_ids = usage.get("template_ids") if isinstance(usage.get("template_ids"), list) else []
    details: list[str] = []
    if scenario_ids:
        details.append(f"用户场景: {', '.join(scenario_ids[:4])}{' ...' if len(scenario_ids) > 4 else ''}")
    if built_in_scenario_ids:
        details.append(f"内置示例: {', '.join(built_in_scenario_ids[:4])}{' ...' if len(built_in_scenario_ids) > 4 else ''}")
    if template_ids:
        details.append(f"模板: {', '.join(template_ids[:4])}{' ...' if len(template_ids) > 4 else ''}")
    return "；".join(details)


def _collect_woss_source_environment_references(name: str) -> list[str]:
    database_ids: list[str] = []
    if not ENV_DB_DIR.exists():
        return database_ids
    for path in sorted(ENV_DB_DIR.glob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(payload, dict):
            continue
        metadata = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}
        if _optional_text(metadata.get("woss_source_id")) == name:
            database_ids.append(_clean_text(payload.get("id") or payload.get("name") or path.stem))
    return _normalize_string_list(database_ids)


def _prepare_ascii_run_scene(name: str) -> tuple[Path, Path]:
    source_path = _scenario_path(name)
    if not source_path.exists():
        raise HTTPException(status_code=404, detail="Scenario not found.")

    payload = json.loads(source_path.read_text(encoding="utf-8"))
    payload = _resolve_environment_database_for_scenario(payload, compact=False)
    safe_id = f"run_{int(time.time() * 1000)}_{abs(hash(name)) & 0xfffffff:x}"
    payload.setdefault("scenario_metadata", {})["scenario_id"] = safe_id
    payload["scenario_metadata"]["name"] = payload["scenario_metadata"].get("name") or name
    payload.setdefault("output", {})["stats_file"] = f"results/{safe_id}_summary.csv"

    RUN_TEMP_DIR.mkdir(parents=True, exist_ok=True)
    temp_path = RUN_TEMP_DIR / f"{safe_id}.json"
    temp_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return temp_path, ROOT / payload["output"]["stats_file"]


# ── 路由 ──────────────────────────────────────────────────────────────────────
@app.get("/api/scenarios")
def list_scenarios():
    files = sorted(SCENARIOS_DIR.glob("*.json"))
    return [f.stem for f in files]


@app.get("/api/scenario/{name}")
def get_scenario(name: str):
    name = _normalize_scenario_name(name)
    return _load_scenario_payload(name)


def _derive_scenario_record(source_name: str, target_name: str, *, transform=None) -> dict:
    source_name = _normalize_scenario_name(source_name)
    target_name = _normalize_scenario_name(target_name)
    src_path = _scenario_path(source_name)
    dst_path = _scenario_path(target_name)
    if not src_path.exists():
        raise HTTPException(status_code=404, detail="Source scenario not found.")
    if dst_path.exists():
        raise HTTPException(status_code=409, detail=f"Scenario '{target_name}' already exists.")

    data = _load_scenario_payload(source_name)
    next_data = copy.deepcopy(data)
    if callable(transform):
        transformed = transform(copy.deepcopy(next_data))
        if not isinstance(transformed, dict):
            raise HTTPException(status_code=500, detail="Derived scenario transform must return an object.")
        next_data = transformed

    next_data.setdefault("scenario_metadata", {})["scenario_id"] = target_name
    next_data["scenario_metadata"]["name"] = target_name
    if isinstance(next_data.get("output"), dict):
        next_data["output"]["stats_file"] = f"results/{target_name}_summary.csv"

    compact_body = _resolve_environment_database_for_scenario(next_data, compact=True)
    dst_path.write_text(json.dumps(compact_body, ensure_ascii=False, indent=2), encoding="utf-8")
    return compact_body


def _resolve_results_csv_for_scenario(name: str) -> Path | None:
    name = _normalize_scenario_name(name)

    history_matches = sorted(
        [item for item in _run_history if item.get("scenario") == name and item.get("csv_file")],
        key=lambda item: item.get("timestamp", 0),
        reverse=True,
    )
    for item in history_matches:
        csv_name = str(item.get("csv_file") or "").strip()
        if not csv_name:
            continue
        csv_path = RESULTS_DIR / csv_name
        if csv_path.exists():
            return csv_path

    scenario_path = _scenario_path(name)
    if not scenario_path.exists():
        return None

    try:
        scenario = json.loads(scenario_path.read_text(encoding="utf-8"))
    except Exception:
        return None

    stats_file = str(scenario.get("output", {}).get("stats_file") or "").strip()
    if not stats_file:
        return None

    stats_path = ROOT / stats_file
    if stats_path.exists() and stats_path.is_file():
        return stats_path
    return None


def _resolve_events_json_for_scenario(name: str) -> Path | None:
    name = _normalize_scenario_name(name)

    history_matches = sorted(
        [item for item in _run_history if item.get("scenario") == name and item.get("event_file")],
        key=lambda item: item.get("timestamp", 0),
        reverse=True,
    )
    for item in history_matches:
        event_name = str(item.get("event_file") or "").strip()
        if not event_name:
            continue
        event_path = RESULTS_DIR / event_name
        if event_path.exists():
            return event_path

    stats_path = _resolve_results_csv_for_scenario(name)
    if stats_path is None:
        return None

    event_path = stats_path.parent / f"{stats_path.stem}_events.json"
    if event_path.exists() and event_path.is_file():
        return event_path
    return None


def _resolve_rays_json_for_scenario(name: str) -> Path | None:
    name = _normalize_scenario_name(name)

    stats_path = _resolve_results_csv_for_scenario(name)
    if stats_path is not None:
        rays_path = stats_path.parent / f"{stats_path.stem}_rays.json"
        if rays_path.exists() and rays_path.is_file():
            return rays_path

    scenario_path = _scenario_path(name)
    if not scenario_path.exists():
        return None

    try:
        scenario = json.loads(scenario_path.read_text(encoding="utf-8"))
    except Exception:
        return None

    stats_file = str(scenario.get("output", {}).get("stats_file") or "").strip()
    if stats_file:
        stats_path = ROOT / stats_file
        rays_path = stats_path.parent / f"{stats_path.stem}_rays.json"
        if rays_path.exists() and rays_path.is_file():
            return rays_path

    fallback_path = RESULTS_DIR / f"{name}_summary_rays.json"
    if fallback_path.exists() and fallback_path.is_file():
        return fallback_path
    return None


@app.patch("/api/scenario/{name}")
async def save_scenario(name: str, body: dict):
    name = _normalize_scenario_name(name)
    path = _scenario_path(name)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Scenario not found.")
    compact_body = _resolve_environment_database_for_scenario(body, compact=True)
    path.write_text(json.dumps(compact_body, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"ok": True}


@app.delete("/api/scenario/{name}")
async def delete_scenario(name: str):
    """删除场景文件。禁止删除以 demo 结尾的内置场景。"""
    name = _normalize_scenario_name(name)
    if name.endswith("_demo") or name.endswith("_demo_simple"):
        raise HTTPException(status_code=403, detail="Cannot delete built-in demo scenarios.")
    path = _scenario_path(name)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Scenario not found.")
    path.unlink()
    return {"ok": True, "deleted": name}


@app.get("/api/results")
def get_results(scenario: str = ""):
    if scenario:
        scoped = _resolve_results_csv_for_scenario(scenario)
        if scoped is None:
            return {"file": None, "rows": []}
        return {"file": scoped.name, "rows": _read_csv_results(scoped)}

    # 返回最新修改的 CSV
    csvs = sorted(RESULTS_DIR.glob("*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not csvs:
        return {"file": None, "rows": []}
    latest = csvs[0]
    return {"file": latest.name, "rows": _read_csv_results(latest)}


@app.get("/api/events")
def get_events(scenario: str = ""):
    if scenario:
        scoped = _resolve_events_json_for_scenario(scenario)
        if scoped is None:
            return {"file": None, "rows": []}
        return {"file": scoped.name, "rows": _read_json_records(scoped)}

    event_files = sorted(RESULTS_DIR.glob("*_events.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not event_files:
        return {"file": None, "rows": []}
    latest = event_files[0]
    return {"file": latest.name, "rows": _read_json_records(latest)}


@app.get("/api/data-files")
def list_data_files(kind: str = ""):
    """列出 data/ 下可用的数据文件。kind = 'grid' | 'bathymetry' | 'ssp' | 'arrivals'"""
    if kind == "ssp":
        folder = ROOT / "data" / "ssp"
        if not folder.is_dir():
            return []
        return sorted(
            str(p.relative_to(ROOT)).replace("\\", "/")
            for p in folder.glob("*.csv")
        )
    if kind == "arrivals":
        folder = ROOT / "data" / "bellhop"
        if not folder.is_dir():
            return []
        return sorted(
            str(p.relative_to(ROOT)).replace("\\", "/")
            for p in folder.glob("*_arrivals.json")
        )
    mapping = {
        "grid": ROOT / "data" / "bellhop",
        "bathymetry": ROOT / "data" / "bathymetry",
    }
    folder = mapping.get(kind)
    if not folder or not folder.is_dir():
        return []
    return sorted(
        str(p.relative_to(ROOT)).replace("\\", "/")
        for p in folder.glob("*.json")
    )


@app.get("/api/environment-databases")
def list_environment_databases():
    return _list_environment_databases()


@app.get("/api/environment-capabilities")
def get_environment_capabilities():
    return _build_environment_capabilities()


@app.get("/api/woss-sources")
def list_woss_sources():
    return _list_woss_sources()


@app.get("/api/woss-cache")
def list_woss_cache():
    return _list_woss_cache_records()


@app.get("/api/woss-source/{name}")
def get_woss_source(name: str):
    name = _normalize_resource_name(name, "WOSS source name")
    return _load_woss_source(name)


@app.delete("/api/woss-source/{name}")
def delete_woss_source(name: str):
    name = _normalize_resource_name(name, "WOSS source name")
    path = _woss_source_path(name)
    if not path.exists():
        raise HTTPException(status_code=404, detail="WOSS source not found.")
    referenced_databases = _collect_woss_source_environment_references(name)
    if referenced_databases:
        detail = ", ".join(referenced_databases[:4])
        if len(referenced_databases) > 4:
            detail += " ..."
        raise HTTPException(
            status_code=409,
            detail=f"WOSS source '{name}' 已被环境库引用，暂不允许删除。涉及环境库: {detail}",
        )
    path.unlink()
    return {"ok": True, "deleted": name}


@app.post("/api/woss-sources")
def create_woss_source(body: dict):
    name = _normalize_resource_name(body.get("name", ""), "WOSS source name")
    record = _save_woss_source({**body, "id": name})
    return {"ok": True, "source": record}


@app.post("/api/woss-cache/import")
def import_woss_cache(body: dict):
    result = _import_woss_cache_into_source(body)
    return {"ok": True, **result}


@app.post("/api/woss-cache/import-real-data")
def import_woss_real_data(body: dict):
    result = _import_real_ocean_data_into_source(body)
    return {"ok": True, **result}


@app.post("/api/woss-source/{name}/build-environment")
def build_environment_from_woss_source(name: str, body: dict):
    name = _normalize_resource_name(name, "WOSS source name")
    database = _build_environment_database_from_woss_source(name, body)
    return {"ok": True, "database": database}


@app.post("/api/woss-source/{name}/build-environments")
def build_environments_from_woss_source(name: str, body: dict):
    name = _normalize_resource_name(name, "WOSS source name")
    databases = _build_environment_databases_from_woss_source(name, body)
    return {"ok": True, "databases": databases}


@app.get("/api/environment-database/{name}")
def get_environment_database(name: str):
    name = _normalize_resource_name(name, "environment database name")
    return _load_environment_database(name)


@app.post("/api/environment-databases")
def create_environment_database(body: dict):
    name = _normalize_resource_name(body.get("name", ""), "environment database name")
    if not body.get("overwrite") and _environment_database_path(name).exists():
        raise HTTPException(status_code=409, detail=f"环境数据库 '{name}' 已存在。请改用新名称。")
    record = _save_environment_database({**body, "id": name})
    return {"ok": True, "database": _annotate_environment_database_usage(record)}


@app.patch("/api/environment-database/{name}")
def update_environment_database(name: str, body: dict):
    name = _normalize_resource_name(name, "environment database name")
    path = _environment_database_path(name)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Environment database not found.")
    existing = json.loads(path.read_text(encoding="utf-8"))
    new_name = body.get("new_name")
    new_description = body.get("description")
    usage = _collect_environment_database_references(name)
    if new_name is not None:
        new_name = _normalize_resource_name(new_name, "new environment database name")
        new_path = _environment_database_path(new_name)
        if new_name != name and new_path.exists():
            raise HTTPException(status_code=409, detail=f"环境数据库 '{new_name}' 已存在。")
        if new_name != name and _has_blocking_environment_database_references(usage):
            raise HTTPException(
                status_code=409,
                detail=f"环境数据库 '{name}' 已被场景或实验模板引用，当前仅允许修改说明，不允许重命名。{_format_environment_database_reference_detail(usage)}",
            )
        existing["id"] = new_name
        existing["name"] = new_name
        if new_name != name:
            path.unlink()
            path = new_path
    if new_description is not None:
        existing["description"] = str(new_description).strip()
    existing["updated_at"] = time.time()
    normalized = _normalize_environment_database_record(existing, existing=existing)
    path.write_text(json.dumps(normalized, ensure_ascii=False, indent=2), encoding="utf-8")
    if new_name is not None and new_name != name and usage.get("built_in_scenario_ids"):
        _rewrite_builtin_scenario_environment_database_references(name, new_name)
    return {"ok": True, "database": _load_environment_database(_clean_text(normalized.get("id") or normalized.get("name")))}


@app.delete("/api/environment-database/{name}")
def delete_environment_database(name: str):
    name = _normalize_resource_name(name, "environment database name")
    path = _environment_database_path(name)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Environment database not found.")
    usage = _collect_environment_database_references(name)
    if _has_blocking_environment_database_references(usage):
        raise HTTPException(
            status_code=409,
            detail=f"环境数据库 '{name}' 已被场景或实验模板引用，暂不允许删除。{_format_environment_database_reference_detail(usage)}",
        )
    if usage.get("built_in_scenario_ids"):
        _rewrite_builtin_scenario_environment_database_references(name, None)
    path.unlink()
    return {"ok": True, "deleted": name}


@app.post("/api/upload-ssp")
def upload_ssp(file: UploadFile = File(...), name: str = Form("")):
    """上传 SSP CSV 文件 (depth_m, sound_speed_mps)。"""
    ssp_dir = ROOT / "data" / "ssp"
    ssp_dir.mkdir(parents=True, exist_ok=True)
    fname = re.sub(r'[^a-zA-Z0-9_-]', '', name or Path(file.filename or "ssp").stem) + ".csv"
    dest = ssp_dir / fname
    content = file.file.read()
    # 基本校验：至少包含两行数据
    lines = content.decode('utf-8', errors='replace').strip().splitlines()
    data_lines = [l for l in lines if l.strip() and not l.strip().startswith('#')]
    if len(data_lines) < 2:
        raise HTTPException(status_code=400, detail="SSP 文件至少需要含标题行及一行数据")
    dest.write_bytes(content)
    return {"path": str(dest.relative_to(ROOT)).replace("\\", "/"), "lines": len(data_lines) - 1}


@app.get("/api/ssp-data")
def get_ssp_data(path: str = ""):
    """读取 SSP CSV 文件并返回 [[depth, speed], ...] 数组。"""
    if not path:
        raise HTTPException(status_code=400, detail="path is required")
    full = ROOT / path
    if not full.is_file():
        raise HTTPException(status_code=404, detail="SSP file not found")
    rows = []
    with open(full, 'r', encoding='utf-8', errors='replace') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#') or line.startswith('depth'):
                continue
            parts = line.replace(';', ',').split(',')
            if len(parts) >= 2:
                try:
                    rows.append([float(parts[0]), float(parts[1])])
                except ValueError:
                    continue
    return rows


@app.post("/api/save-ssp")
def save_ssp(body: dict):
    """保存前端编辑后的 SSP 数据到 CSV。body = { path: string, rows: [[depth, speed], ...] }"""
    path_str = body.get("path", "").strip()
    rows = body.get("rows", [])
    if not path_str:
        raise HTTPException(status_code=400, detail="path is required")
    if ".." in path_str or path_str.startswith("/") or path_str.startswith("\\"):
        raise HTTPException(status_code=400, detail="Invalid path.")
    if not isinstance(rows, list) or len(rows) < 2:
        raise HTTPException(status_code=400, detail="至少需要 2 个数据点")
    full = ROOT / path_str
    if not str(full).startswith(str(ROOT)):
        raise HTTPException(status_code=400, detail="Invalid path.")
    full.parent.mkdir(parents=True, exist_ok=True)
    lines = ["depth_m,sound_speed_mps"]
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) < 2:
            continue
        lines.append(f"{float(row[0])},{float(row[1])}")
    full.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"path": path_str, "points": len(rows)}


@app.post("/api/generate-ssp")
def generate_ssp_formula(body: dict):
    """根据标准公式生成 SSP CSV 文件。

    body 参数:
      name       — 文件名前缀 (必填)
      formula    — 公式类型: munk | isovelocity | linear_gradient | thermocline | deep_channel
      depth_max  — 最大深度 m (默认 200)
      c0         — 参考声速 m/s (默认 1500)
      step       — 深度步长 m (默认 5)
      gradient   — 声速梯度 (m/s)/m (仅 linear_gradient, 默认 -0.017)
      thermocline_depth — 温跃层深度 m (仅 thermocline, 默认 50)
      thermocline_thickness — 温跃层厚度 m (默认 30)
      surface_speed — 海面声速 (仅 thermocline, 默认 1540)
      deep_speed — 深层声速 (仅 thermocline, 默认 1500)
    """
    name = re.sub(r'[^a-zA-Z0-9_-]', '', body.get("name", "")).strip()
    if not name:
        raise HTTPException(status_code=400, detail="name is required")

    ssp_dir = ROOT / "data" / "ssp"
    ssp_dir.mkdir(parents=True, exist_ok=True)
    dest = ssp_dir / f"{name}.csv"
    if dest.exists():
        raise HTTPException(status_code=409, detail=f"File '{name}.csv' already exists")

    formula = body.get("formula", "munk")
    depth_max = float(body.get("depth_max", 200))
    c0 = float(body.get("c0", 1500))
    step = float(body.get("step", 5))

    ssp_points: list[tuple[float, float]] = []
    d = 0.0
    while d <= depth_max + 0.01:
        if formula == "munk":
            # Munk canonical profile (深海标准剖面)
            z_axis = 1300.0
            epsilon = 7.37e-3
            z_tilde = 2.0 * (d - z_axis) / z_axis
            c = c0 * (1.0 + epsilon * (z_tilde - 1.0 + _math.exp(-z_tilde)))
        elif formula == "isovelocity":
            c = c0
        elif formula == "linear_gradient":
            gradient = float(body.get("gradient", -0.017))
            c = c0 + gradient * d
        elif formula == "thermocline":
            tc_depth = float(body.get("thermocline_depth", 50))
            tc_thick = float(body.get("thermocline_thickness", 30))
            c_surface = float(body.get("surface_speed", 1540))
            c_deep = float(body.get("deep_speed", 1500))
            if d <= tc_depth:
                c = c_surface
            elif d <= tc_depth + tc_thick:
                frac = (d - tc_depth) / tc_thick
                c = c_surface + (c_deep - c_surface) * frac
            else:
                c = c_deep
        elif formula == "deep_channel":
            # SOFAR channel: min at ~1000m, increases above and below
            z_min = min(1000.0, depth_max * 0.5)
            c_min = c0
            c = c_min + 0.016 * abs(d - z_min) + 1.5e-6 * (d - z_min) ** 2
        else:
            c = c0

        ssp_points.append((round(d, 1), round(c, 2)))
        d += step

    with open(dest, 'w', encoding='utf-8', newline='') as f:
        f.write("depth_m,sound_speed_mps\n")
        for depth, speed in ssp_points:
            f.write(f"{depth},{speed}\n")

    rel = str(dest.relative_to(ROOT)).replace("\\", "/")
    return {"path": rel, "points": len(ssp_points)}


import math as _math

@app.post("/api/generate-grid")
def generate_grid(body: dict):
    """根据参数生成解析传播网格文件 (Thorp 吸收 + 球面扩展)."""
    name = re.sub(r'[^a-zA-Z0-9_-]', '', body.get("name", "")).strip()
    if not name:
        raise HTTPException(status_code=400, detail="name is required")
    dest = ROOT / "data" / "bellhop" / f"{name}.json"

    max_range = float(body.get("max_range_m", 10000))
    max_depth = float(body.get("max_depth_m", 100))
    freq_khz  = float(body.get("frequency_khz", 12.0))
    sl_db     = float(body.get("source_level_db", 190.0))
    c         = float(body.get("sound_speed_mps", 1500.0))
    k         = float(body.get("spreading_factor", 20.0))

    # Thorp 吸收 (dB/km)
    f2 = freq_khz ** 2
    alpha = 0.11 * f2 / (1 + f2) + 44 * f2 / (4100 + f2) + 2.75e-4 * f2 + 0.003

    # 生成距离/深度轴
    nr = min(max(int(max_range / 200), 8), 80)
    nd = min(max(int(max_depth / 15), 4), 20)
    ranges = [round(max_range * (i + 1) / nr, 1) for i in range(nr)]
    depths = [round(max_depth * (j + 1) / nd, 1) for j in range(nd)]

    tl_matrix = []
    delay_matrix = []
    for r in ranges:
        tl_row = []
        dl_row = []
        for _d in depths:
            r_km = r / 1000.0
            tl_val = k * _math.log10(max(r, 1.0)) + alpha * r_km
            tl_row.append(round(tl_val, 2))
            dl_row.append(round(r / c, 4))
        tl_matrix.append(tl_row)
        delay_matrix.append(dl_row)

    grid = {
        "description": f"Auto-generated analytical grid: {freq_khz}kHz, range {max_range}m, depth {max_depth}m",
        "metadata": {
            "source": "analytical",
            "frequency_khz": freq_khz,
            "sound_speed_mps": c,
            "spreading_factor": k,
        },
        "source_level_db": sl_db,
        "range_m": ranges,
        "depth_m": depths,
        "transmission_loss_db": tl_matrix,
        "delay_s": delay_matrix,
    }
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(grid, ensure_ascii=False, indent=2), encoding="utf-8")
    rel = str(dest.relative_to(ROOT)).replace("\\", "/")
    return {"path": rel}


# ── Bellhop 真实声线追踪管线 ─────────────────────────────────────────
import subprocess as _subprocess

@app.post("/api/run-bellhop")
def run_bellhop_pipeline(body: dict):
    """
    一键执行 Bellhop 声线追踪管线：
      1. 生成 .env / .bty / .ati 环境文件
      2. 调用 bellhop.exe 运行射线追踪
      3. 解析 .arr 文件为 JSON 到达数据库
      4. 同时生成兼容旧格式的 TL/delay 网格

    请求参数：
      name              — 输出文件名前缀（必需）
      bellhop_exe       — bellhop.exe 路径（可选，默认从 BELLHOP_EXE 环境变量）
    freq_hz           — 频率 Hz（默认 12000）
    sampling_profile  — 采样档位 preview | normal | research（默认 research）
    range_step_m      — 距离步长 m（可选，不传时按采样档位自动推导）
    num_range_points  — 距离轴点数（可选，优先级低于 range_step_m）
    source_depths     — 声源深度列表（可选，未提供时按当前深度范围自动生成）
    source_depth_m    — 单个声源深度（可选，仅作为 source_depths 的兼容简写）
    receiver_depths   — 接收深度列表（可选，未提供时按当前深度范围自动生成）
    focus_depth_min_m — 重点加密深度带下界（可选）
    focus_depth_max_m — 重点加密深度带上界（可选）
      range_max_m       — 最大距离 m（默认 10000）
      depth_max_m       — 最大深度 m（默认 200）
      source_level_db   — 声源级 dB（默认 190）
      ssp               — 声速剖面 [[depth,speed],...] （可选，默认 Munk）
      bathymetry_file   — 海底地形 JSON 路径（可选）
      ssp_file          — SSP CSV 文件路径（可选）
      run_type          — Bellhop 运行类型（默认 "A"=到达）
      skip_run          — 跳过运行，只解析已有 .arr（默认 false）
    """
    name = re.sub(r'[^a-zA-Z0-9_-]', '', body.get("name", "")).strip()
    if not name:
        raise HTTPException(status_code=400, detail="name is required")

    freq_hz = float(body.get("freq_hz", 12000))
    range_max = float(body.get("range_max_m", 10000))
    depth_max = float(body.get("depth_max_m", 200))
    source_level = float(body.get("source_level_db", 190))
    run_type = body.get("run_type", "A")
    skip_run = body.get("skip_run", False)
    ssp_file = body.get("ssp_file")
    bathy_file = body.get("bathymetry_file")
    sampling_profile = _resolve_sampling_profile(body)
    range_step_m, num_range_points = _resolve_range_sampling(body, range_max_m=range_max, sampling_profile=sampling_profile)
    source_depths, receiver_depths, focus_depth_band, ssp_analysis = _resolve_sampling_depth_axes(
        body,
        depth_max,
        ssp_file=ssp_file,
        sampling_profile=sampling_profile,
    )

    _validate_environment_build_request(
        range_max_m=range_max,
        depth_max_m=depth_max,
        source_depths=source_depths,
        receiver_depths=receiver_depths,
    )
    coverage = _build_environment_coverage_summary({
        "ssp_file": ssp_file,
        "bathymetry_file": bathy_file,
    }, {
        "range_max_m": range_max,
        "depth_max_m": depth_max,
        "range_step_m": range_step_m,
        "num_range_points": num_range_points,
        "source_depths": source_depths,
        "receiver_depths": receiver_depths,
    })

    bellhop_dir = ROOT / "data" / "bellhop"
    bellhop_dir.mkdir(parents=True, exist_ok=True)
    prefix = bellhop_dir / name

    # Step 1: 生成环境文件
    tools_dir = ROOT / "tools"
    env_builder = tools_dir / "bellhop_env_builder.py"

    sd_str = ",".join(str(d) for d in source_depths)
    rd_str = ",".join(str(d) for d in receiver_depths)
    env_cmd = [
        sys.executable, str(env_builder),
        "--output-prefix", str(prefix),
        "--title", f"NS3_Factory: {name}",
        "--freq", str(freq_hz),
        "--source-depths", sd_str,
        "--receiver-depths", rd_str,
        "--range-max", str(range_max),
        "--depth-max", str(depth_max),
        "--num-range-points", str(num_range_points),
        "--run-type", run_type,
    ]

    # SSP
    ssp_data = body.get("ssp")
    if ssp_file:
        env_cmd.extend(["--ssp-file", str(ROOT / ssp_file)])
    elif ssp_data:
        ssp_csv_path = bellhop_dir / f"{name}_input_ssp.csv"
        with open(ssp_csv_path, 'w', encoding='utf-8') as f:
            f.write("depth_m,sound_speed_mps\n")
            for row in ssp_data:
                f.write(f"{row[0]},{row[1]}\n")
        env_cmd.extend(["--ssp-file", str(ssp_csv_path)])
    else:
        env_cmd.extend(["--ssp-type", "munk"])

    # Bathymetry
    if bathy_file:
        env_cmd.extend(["--bathymetry-file", str(ROOT / bathy_file)])

    try:
        result = _subprocess.run(
            env_cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            raise HTTPException(
                status_code=500,
                detail=f"env_builder failed: {_summarize_subprocess_output(result)}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"env_builder error: {e}")

    # Step 2: 运行 Bellhop 或仅返回环境文件
    arr_file_path = str(prefix) + ".arr"
    arr_json_path = str(prefix) + "_arrivals.json"
    grid_path = str(prefix) + "_grid.json"

    def rel(p):
        return str(Path(p).relative_to(ROOT)).replace("\\", "/")

    if skip_run:
        # 仅生成环境文件，不调用 bellhop_runner（无 .arr 可解析）
        response = {
            "env_only": True,
            "warnings": coverage.get("warnings") or [],
            "recommendations": coverage.get("recommendations") or {},
            "sampling_profile": sampling_profile,
            "range_step_m": range_step_m,
            "num_range_points": num_range_points,
            "source_depths": source_depths,
            "receiver_depths": receiver_depths,
            "focus_depth_min_m": focus_depth_band[0],
            "focus_depth_max_m": focus_depth_band[1],
            "ssp_analysis": ssp_analysis,
        }
        for ext in (".env", ".bty", ".ati"):
            p = str(prefix) + ext
            if Path(p).exists():
                response[ext.lstrip(".")] = rel(p)
        return response

    # 完整管线：运行 Bellhop + 解析 .arr
    bellhop_resolution = _resolve_bellhop_executable(body.get("bellhop_exe"))
    bellhop_exe = bellhop_resolution.get("resolved_path")
    if not bellhop_exe:
        raise HTTPException(
            status_code=400,
            detail="Bellhop executable not found. 请配置 BELLHOP_EXE，或在 third_party/bellhopcuda/bin/Release 下提供 bellhopcxx.exe。",
        )

    runner = tools_dir / "bellhop_runner.py"
    runner_cmd = [
        sys.executable, str(runner),
        "--env-prefix", str(prefix),
        "--source-level", str(source_level),
        "--output-json", arr_json_path,
        "--output-grid", grid_path,
        "--bellhop-exe", bellhop_exe,
    ]

    try:
        result = _subprocess.run(
            runner_cmd, capture_output=True, text=True, timeout=600)
        if result.returncode != 0:
            prt_tail = _tail_text_file(Path(str(prefix) + ".prt"))
            detail = _summarize_subprocess_output(result)
            if prt_tail:
                detail = f"{detail}\nPRT: {prt_tail}"
            raise HTTPException(
                status_code=500,
                detail=f"bellhop pipeline failed: {detail}")
    except HTTPException:
        raise
    except _subprocess.TimeoutExpired:
        raise HTTPException(status_code=504, detail="Bellhop timed out")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"pipeline error: {e}")

    response = {
        "arr_json_path": rel(arr_json_path),
        "grid_path": rel(grid_path),
        "warnings": coverage.get("warnings") or [],
        "recommendations": coverage.get("recommendations") or {},
        "sampling_profile": sampling_profile,
        "range_step_m": range_step_m,
        "num_range_points": num_range_points,
        "source_depths": source_depths,
        "receiver_depths": receiver_depths,
        "focus_depth_min_m": focus_depth_band[0],
        "focus_depth_max_m": focus_depth_band[1],
        "ssp_analysis": ssp_analysis,
    }
    if Path(arr_file_path).exists():
        response["arr_file_path"] = rel(arr_file_path)
    env_path = str(prefix) + ".env"
    if Path(env_path).exists():
        response["env_path"] = rel(env_path)

    return response


@app.post("/api/generate-bathymetry")
def generate_bathymetry(body: dict):
    """根据参数生成海底地形文件（支持平坦、山脊、斜坡、海沟四种预设）."""
    name = re.sub(r'[^a-zA-Z0-9_-]', '', body.get("name", "")).strip()
    if not name:
        raise HTTPException(status_code=400, detail="name is required")
    dest = ROOT / "data" / "bathymetry" / f"{name}.json"
    if dest.exists():
        raise HTTPException(status_code=409, detail="File already exists")

    max_range = float(body.get("max_range_m", 10000))
    base_depth = float(body.get("base_depth_m", 100))
    profile = body.get("profile", "flat")  # flat | ridge | slope | trench
    feature_range = float(body.get("feature_range_m", max_range / 2))
    feature_height = float(body.get("feature_height_m", base_depth * 0.75))

    n = 20
    ranges = [round(max_range * i / (n - 1), 1) for i in range(n)]
    depths = []

    for r in ranges:
        if profile == "ridge":
            sigma = max_range * 0.06
            d = base_depth - feature_height * _math.exp(-((r - feature_range) ** 2) / (2 * sigma ** 2))
            depths.append(round(max(d, 1.0), 1))
        elif profile == "slope":
            d = base_depth + (r / max_range) * feature_height
            depths.append(round(d, 1))
        elif profile == "trench":
            sigma = max_range * 0.06
            d = base_depth + feature_height * _math.exp(-((r - feature_range) ** 2) / (2 * sigma ** 2))
            depths.append(round(d, 1))
        else:  # flat
            depths.append(round(base_depth, 1))

    data = {
        "description": f"Auto-generated {profile} bathymetry: range {max_range}m, base depth {base_depth}m",
        "range_m": ranges,
        "depth_m": depths,
    }
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    rel = str(dest.relative_to(ROOT)).replace("\\", "/")
    return {"path": rel}


@app.post("/api/import-bathymetry")
async def import_bathymetry(
    file: UploadFile = File(...),
    name: str = Form(""),
):
    """导入真实海底地形数据集文件（CSV/TXT/JSON）。

    支持的格式：
    - CSV / TXT:  两列，第一列 range (m)，第二列 depth (m)。支持逗号/制表符/空格分隔。
                  允许标题行（自动跳过非数字行）。
    - JSON:       GEBCO/ETOPO 风格：{ "range_m": [...], "depth_m": [...] }
                  或简单二维数组 [[range, depth], ...]

    name 为空时使用上传文件名。
    导入后写入 data/bathymetry/<name>.json 并返回路径。
    """
    raw_name = re.sub(r'[^a-zA-Z0-9_-]', '', name) if name.strip() else ""
    if not raw_name:
        raw_name = re.sub(r'[^a-zA-Z0-9_-]', '', Path(file.filename or "imported").stem)
    if not raw_name:
        raw_name = "imported"

    dest = ROOT / "data" / "bathymetry" / f"{raw_name}.json"
    if dest.exists():
        raise HTTPException(status_code=409, detail=f"File '{raw_name}.json' already exists")

    content = (await file.read()).decode("utf-8", errors="replace").strip()
    ranges: list[float] = []
    depths: list[float] = []

    # 尝试 JSON 解析
    try:
        parsed = json.loads(content)
        if isinstance(parsed, dict):
            # { "range_m": [...], "depth_m": [...] }
            if "range_m" in parsed and "depth_m" in parsed:
                ranges = [float(x) for x in parsed["range_m"]]
                depths = [float(x) for x in parsed["depth_m"]]
            elif "data" in parsed and isinstance(parsed["data"], list):
                for row in parsed["data"]:
                    if isinstance(row, (list, tuple)) and len(row) >= 2:
                        ranges.append(float(row[0]))
                        depths.append(float(row[1]))
        elif isinstance(parsed, list):
            # [[range, depth], ...]
            for row in parsed:
                if isinstance(row, (list, tuple)) and len(row) >= 2:
                    ranges.append(float(row[0]))
                    depths.append(float(row[1]))
    except (json.JSONDecodeError, ValueError):
        pass

    # 如果 JSON 解析失败或结果为空，按 CSV/TXT 逐行解析
    if not ranges:
        import re as _re_import
        for line in content.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = _re_import.split(r'[,\t\s]+', line)
            if len(parts) < 2:
                continue
            try:
                r_val = float(parts[0])
                d_val = float(parts[1])
                ranges.append(r_val)
                depths.append(d_val)
            except ValueError:
                continue  # skip header or malformed lines

    if len(ranges) < 2:
        raise HTTPException(status_code=400, detail="无法解析足够的 (range, depth) 数据点，至少需要 2 个。")

    if len(ranges) != len(depths):
        raise HTTPException(status_code=400, detail="range 和 depth 数量不匹配。")

    data = {
        "description": f"Imported from {file.filename or 'upload'} ({len(ranges)} points)",
        "range_m": [round(x, 2) for x in ranges],
        "depth_m": [round(x, 2) for x in depths],
    }
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    rel = str(dest.relative_to(ROOT)).replace("\\", "/")
    return {"path": rel, "points": len(ranges)}


@app.post("/api/generate-scenario")
def generate_scenario(body: dict):
    """根据高层参数自动生成网络场景骨架。

    该接口不再自动生成海底地形文件或传播网格文件；
    场景创建完成后，环境数据库由独立环境库工作流绑定。

    body 支持的参数:
      name            — 场景名称 (必填)
      purpose         — 场景用途 ("nlos_test" | "los_baseline" | "general")
      node_count      — UUV/节点数量 (默认 4)
      topology_type   — 拓扑类型 ("p2p" | "star" | "full_mesh")
      terrain_type    — 地形类型 ("flat" | "ridge" | "slope" | "trench")
      water_depth_m   — 水深 (默认 100)
      area_range_m    — 场景水平范围 (默认 6000)
      node_depth_m    — 节点深度 (默认 30)
      nlos_ratio      — 期望的 NLOS 比率 0-1 (默认 0.3)
    """
    name = re.sub(r'[^a-zA-Z0-9_-]', '', body.get("name", "")).strip()
    if not name:
        raise HTTPException(status_code=400, detail="场景名称不能为空")
    dest = SCENARIOS_DIR / f"{name}.json"
    if dest.exists():
        raise HTTPException(status_code=409, detail=f"场景 '{name}' 已存在")

    purpose = body.get("purpose", "nlos_test")
    node_count = max(2, min(int(body.get("node_count", 4)), 20))
    topology_type = body.get("topology_type", "full_mesh")
    terrain_type = body.get("terrain_type", "ridge")
    water_depth = float(body.get("water_depth_m", 100))
    area_range = float(body.get("area_range_m", 6000))
    node_depth = float(body.get("node_depth_m", 30))
    nlos_ratio = max(0.0, min(float(body.get("nlos_ratio", 0.3)), 1.0))

    if terrain_type == "flat":
        feature_height = 0.0
        feature_range = area_range / 2
    elif terrain_type == "ridge":
        feature_height = water_depth * 0.75
        feature_range = area_range * (0.3 + 0.2 * nlos_ratio)
    elif terrain_type == "slope":
        feature_height = water_depth * 0.5
        feature_range = area_range / 2
    else:  # trench
        feature_height = water_depth * 0.6
        feature_range = area_range * 0.5

    preview_ranges = [round(area_range * i / 19, 1) for i in range(20)]
    preview_depths: list[float] = []
    for r in preview_ranges:
        if terrain_type == "ridge":
            sigma = area_range * 0.06
            d = water_depth - feature_height * _math.exp(-((r - feature_range) ** 2) / (2 * sigma ** 2))
            preview_depths.append(round(max(d, 1.0), 1))
        elif terrain_type == "slope":
            d = water_depth + (r / area_range) * feature_height
            preview_depths.append(round(d, 1))
        elif terrain_type == "trench":
            sigma = area_range * 0.06
            d = water_depth + feature_height * _math.exp(-((r - feature_range) ** 2) / (2 * sigma ** 2))
            preview_depths.append(round(d, 1))
        else:
            preview_depths.append(round(water_depth, 1))

    # ── 1. 自动布局节点 ──
    # 策略: 节点 0 在左端, 其余按距离分布; 部分穿过概念性障碍区 → 自然产生 NLOS
    nodes = []
    # 找概念障碍峰, 用其位置来分割 LOS/NLOS 节点
    min_depth_idx = preview_depths.index(min(preview_depths))
    obstacle_range = preview_ranges[min_depth_idx] if min_depth_idx > 0 else area_range * 0.4

    # 节点 0 始终在左侧近端
    node0_role = "sink" if topology_type == "star" else "sensor"
    nodes.append({
        "id": 0, "role": node0_role,
        "position": [0, 0, -node_depth],
        "mobility": {"model": "static"},
        "comment": "源节点 / UUV-0"
    })

    # 根据 nlos_ratio 决定有多少个节点放在障碍后面
    n_others = node_count - 1
    n_nlos = max(1, round(n_others * nlos_ratio))
    n_los = n_others - n_nlos

    # LOS 节点: 放在障碍物之前
    for i in range(n_los):
        frac = (i + 1) / (n_los + 1)
        x = round(obstacle_range * frac * 0.8, 1)
        y_offset = round((i - n_los / 2) * 150, 1)
        nodes.append({
            "id": i + 1, "role": "sensor",
            "position": [x, y_offset, -node_depth],
            "mobility": {"model": "static"},
            "comment": f"LOS UUV-{i + 1}"
        })

    # NLOS 节点: 放在障碍物另一侧
    for j in range(n_nlos):
        frac = (j + 1) / (n_nlos + 1)
        x = round(obstacle_range + (area_range - obstacle_range) * frac, 1)
        y_offset = round((j - n_nlos / 2) * 150, 1)
        nodes.append({
            "id": n_los + j + 1, "role": "sensor",
            "position": [x, y_offset, -node_depth],
            "mobility": {"model": "static"},
            "comment": f"NLOS UUV-{n_los + j + 1}"
        })

    # ── 2. 构建拓扑 pairs ──
    node_ids = [n["id"] for n in nodes]
    if topology_type == "full_mesh":
        pairs = [[node_ids[i], node_ids[j]] for i in range(len(node_ids)) for j in range(i + 1, len(node_ids))]
        logical = "full_mesh"
    elif topology_type == "star":
        pairs = [[0, nid] for nid in node_ids if nid != 0]
        logical = "center_sink"
    else:  # p2p
        pairs = [[0, nid] for nid in node_ids if nid != 0]
        logical = "direct_pair"

    deploy_type = "star" if topology_type == "star" else "p2p"

    # ── 3. 组装完整场景 JSON ──
    nlos_threshold = round(-15 - 10 * nlos_ratio, 1)

    scenario = {
        "simulation": {"duration": 100, "scheduler": "virtual", "seed": int(time.time()) % 100000000},
        "scenario_metadata": {
            "scenario_id": name,
            "name": name,
            "version": "1.0.0",
            "project_tags": [purpose, "wizard-generated", f"terrain-{terrain_type}", f"topology-{topology_type}"],
            "description": f"Wizard auto-generated scene skeleton: {node_count} UUVs, conceptual {terrain_type} obstacle, ~{int(nlos_ratio * 100)}% NLOS. 请在环境库页面绑定环境数据库后再运行。"
        },
        "nodes": nodes,
        "topology": {
            "deployment_type": deploy_type,
            "logical_type": logical,
            "pairs": pairs,
            **({"center": 0} if topology_type == "star" else {}),
        },
        "environment": {"boundary": {"surface": "calm", "bottom": "sand"}},
        "noise": {"composition": [{"type": "ambient_constant", "value_db": 50}]},
        "transmission": {
            "type": "bellhop",
            "params": {
                "water_depth_m": str(water_depth),
                "max_bounces": "3",
                "sound_speed_mps": "1500",
                "source_level_db": "190",
                "spreading_factor": "20",
                "absorption_db_per_km": "0.5",
                "bottom_reflection_loss_db": "3.0",
                "surface_reflection_loss_db": "1.0",
                "nlos_threshold_db": str(nlos_threshold),
                "terrain_hint": terrain_type,
                "environment_binding_required": "true",
            }
        },
        "measurement": {
            "engine_name": "default_measurement_engine",
            "outputs": ["first_arrival_delay", "multipath_profile", "received_level", "pseudo_range"],
        },
        "output": {"trace": "ascii", "stats_file": f"results/{name}_summary.csv", "archive_experiment": False},
        "ui": {"theme": "ocean_tech", "enable_3d_view": False, "default_dashboard": "studio"},
    }

    SCENARIOS_DIR.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(scenario, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"ok": True, "name": name, "scenario": scenario}


@app.get("/api/bathymetry")
def get_bathymetry(path: str = ""):
    """返回指定海底地形 JSON 文件内容。path 相对于项目根目录。"""
    if not path:
        raise HTTPException(status_code=400, detail="Missing 'path' query parameter.")
    # 安全校验：禁止路径遍历
    if ".." in path or path.startswith("/") or path.startswith("\\"):
        raise HTTPException(status_code=400, detail="Invalid path.")
    full = ROOT / path
    if not full.exists() or not full.is_file():
        raise HTTPException(status_code=404, detail=f"Bathymetry file not found: {path}")
    try:
        data = json.loads(full.read_text(encoding="utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to parse bathymetry file: {exc}")
    return data


@app.get("/api/environment-preview-rays")
def get_environment_preview_rays(
    arr_json_file: str = "",
    tx_x: float = 0.0,
    tx_y: float = 0.0,
    tx_z: float = 0.0,
    rx_x: float = 0.0,
    rx_y: float = 0.0,
    rx_z: float = 0.0,
    mode: str = "interpolate",
):
    """按当前链路坐标从环境库 arrivals 文件查询最近邻或插值多径预览。"""
    if not arr_json_file:
        raise HTTPException(status_code=400, detail="arr_json_file is required")
    return _query_arrivals_preview(
        arr_json_file=arr_json_file,
        tx_x=tx_x,
        tx_y=tx_y,
        tx_z=tx_z,
        rx_x=rx_x,
        rx_y=rx_y,
        rx_z=rx_z,
        mode=mode,
    )


@app.get("/api/rays")
def get_rays(scenario: str = ""):
    """返回仿真生成的逐条声线 JSON 数据。"""
    if scenario:
        scoped = _resolve_rays_json_for_scenario(scenario)
        if scoped is None:
            return []
        rays_path = scoped
    else:
        rays_files = sorted(RESULTS_DIR.glob("*_rays.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not rays_files:
            return []
        rays_path = rays_files[0]

    try:
        data = json.loads(rays_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to parse rays file: {exc}")
    return data


@app.post("/api/scenario/derive")
def derive_scenario(body: dict):
    """从已有场景派生新场景：复制 JSON, 更新 scenario_id / output.stats_file。"""
    source = _normalize_scenario_name(body.get("source", ""))
    name = _normalize_scenario_name(body.get("name", ""))
    _derive_scenario_record(source, name)
    return {"ok": True, "name": name}


@app.get("/api/components")
def get_components():
    """返回前端模型库组件注册表（组件驱动架构，第一版为静态字典）。"""
    return [
        {
            "id": "topology",
            "title": "拓扑与场景模板",
            "eyebrow": "Factory · Structure",
            "assets": [
                {
                    "id": "topology-star",
                    "name": "Star Template",
                    "kind": "topology",
                    "summary": "中心式拓扑模板，适合 broadcast / many-to-one。",
                    "parameters": ["center node", "radius", "fanout"],
                    "replaceableScopes": ["SceneTemplate", "TopologyStructure"],
                },
                {
                    "id": "topology-p2p",
                    "name": "P2P Template",
                    "kind": "topology",
                    "summary": "点对点结构模板，适合 one-to-one 通信。",
                    "parameters": ["pair count", "link distance"],
                    "replaceableScopes": ["SceneTemplate", "ScenarioVariant"],
                },
                {
                    "id": "topology-blank",
                    "name": "Blank Template",
                    "kind": "topology",
                    "summary": "空白场景模板，从零手动配置节点与链路。",
                    "parameters": ["manual nodes", "manual edges"],
                    "replaceableScopes": ["SceneTemplate"],
                },
            ],
        },
        {
            "id": "nodes",
            "title": "节点模型库",
            "eyebrow": "Factory · Node Model",
            "assets": [
                {
                    "id": "node-sensor-v1",
                    "name": "Sensor.Localization.V1",
                    "kind": "node-model",
                    "summary": "标准传感节点模型，支持定位量测与移动。",
                    "parameters": ["application", "measurement", "mobility"],
                    "replaceableScopes": ["NodeBaseType", "NodeComposition", "NodeProductModel"],
                },
                {
                    "id": "node-sink-core",
                    "name": "Sink.Aggregator.Core",
                    "kind": "node-base",
                    "summary": "汇聚中心底座，适合中心式广播与汇聚调度。",
                    "parameters": ["uplink capacity", "broadcast window"],
                    "replaceableScopes": ["NodeBaseType", "NodeProductModel"],
                },
                {
                    "id": "node-hil",
                    "name": "Node.HIL",
                    "kind": "node-base",
                    "summary": "半实物接口节点，桥接真实硬件与仿真环境。",
                    "parameters": ["bridge adapter", "sync mode"],
                    "replaceableScopes": ["NodeBaseType", "NodeProductModel"],
                },
            ],
        },
        {
            "id": "links",
            "title": "链路画像库",
            "eyebrow": "Factory · Link Profile",
            "assets": [
                {
                    "id": "link-simple-edge",
                    "name": "Simple.Edge.Profile",
                    "kind": "link-profile",
                    "summary": "快速评估链路，基于几何距离计算，适合演示与大规模拓扑。",
                    "parameters": ["delay", "path loss"],
                    "replaceableScopes": ["LinkProfile", "NoiseModel"],
                },
                {
                    "id": "link-bellhop-edge",
                    "name": "Bellhop.Edge.Profile",
                    "kind": "link-profile",
                    "summary": "按边挂载 Bellhop 传播模型的链路画像（第二阶段）。",
                    "parameters": ["propagation model", "noise model", "edge binding"],
                    "replaceableScopes": ["LinkProfile", "PropagationModel"],
                },
                {
                    "id": "link-ssp-ray-edge",
                    "name": "SSP.Ray.Profile",
                    "kind": "link-profile",
                    "summary": "SSP 等梯度声线弧长模型，适合定位算法数据生成。",
                    "parameters": ["c0", "tau", "source level"],
                    "replaceableScopes": ["LinkProfile", "PropagationModel"],
                },
            ],
        },
        {
            "id": "protocols",
            "title": "协议与通信技术库",
            "eyebrow": "Factory · Technique",
            "assets": [
                {
                    "id": "mac-aloha",
                    "name": "MAC.Aloha",
                    "kind": "mac-protocol",
                    "summary": "竞争式接入协议，适合轻量 P2P 片段与快速试验。",
                    "parameters": ["backoff", "retry"],
                    "replaceableScopes": ["MacProtocol", "NodeComposition"],
                },
                {
                    "id": "mac-polling",
                    "name": "MAC.Polling",
                    "kind": "mac-protocol",
                    "summary": "轮询调度协议，用于中心式控制与回传。",
                    "parameters": ["slot", "order", "timeout"],
                    "replaceableScopes": ["MacProtocol", "NodeComposition"],
                },
                {
                    "id": "mac-tdma",
                    "name": "MAC.TDMA",
                    "kind": "mac-protocol",
                    "summary": "时分多址协议，适合多节点确定性调度。",
                    "parameters": ["slot count", "frame period"],
                    "replaceableScopes": ["MacProtocol", "NodeComposition"],
                },
                {
                    "id": "tech-broadcast",
                    "name": "Center.Broadcast",
                    "kind": "communication-technique",
                    "summary": "中心节点 1 对多下发，适用于 star 结构。",
                    "parameters": ["fanout", "frame size"],
                    "replaceableScopes": ["CommunicationTechnique", "SceneTemplate"],
                },
                {
                    "id": "tech-many-to-one",
                    "name": "Many.To.One",
                    "kind": "communication-technique",
                    "summary": "多节点向汇聚中心回传，适用于数据上行。",
                    "parameters": ["uplink concurrency", "aggregation window"],
                    "replaceableScopes": ["CommunicationTechnique", "MacProtocol"],
                },
                {
                    "id": "routing-static",
                    "name": "Routing.Static",
                    "kind": "routing-protocol",
                    "summary": "静态路由，适合拓扑固定的简单场景。",
                    "parameters": ["route table"],
                    "replaceableScopes": ["RoutingProtocol", "NodeComposition"],
                },
                {
                    "id": "routing-flooding",
                    "name": "Routing.Flooding",
                    "kind": "routing-protocol",
                    "summary": "泛洪路由，无需路由表，适合稀疏网络。",
                    "parameters": ["ttl"],
                    "replaceableScopes": ["RoutingProtocol", "NodeComposition"],
                },
            ],
        },
        {
            "id": "noise-models",
            "title": "噪声模型库",
            "eyebrow": "Factory · Noise Model",
            "assets": [
                {
                    "id": "noise-ambient-constant",
                    "name": "高斯白噪声",
                    "kind": "noise-model",
                    "summary": "加性高斯白噪声 (AWGN)，频谱均匀、恒定功率，设为 0 dB 即理想无噪声。",
                    "parameters": ["value_db"],
                    "defaults": {"type": "ambient_constant", "value_db": 52},
                    "replaceableScopes": ["NoiseModel"],
                },
                {
                    "id": "noise-wenz",
                    "name": "Wenz 经验谱",
                    "kind": "noise-model",
                    "summary": "Wenz (1962) 海洋环境噪声经验模型，根据航运、风速、热噪声三分量计算噪声谱级。",
                    "parameters": ["shipping_factor", "wind_speed_mps", "center_frequency_hz"],
                    "defaults": {"type": "wenz", "shipping_factor": 5, "wind_speed_mps": 8.0, "center_frequency_hz": 12000},
                    "replaceableScopes": ["NoiseModel", "EnvironmentProfile"],
                },
            ],
        },
    ]


@app.get("/api/node-templates")
def get_node_templates():
    return [*BUILTIN_NODE_TEMPLATES, *_load_custom_node_templates()]


@app.post("/api/node-templates")
def create_node_template(body: dict):
    custom_templates = _load_custom_node_templates()
    existing_ids = {item["id"] for item in BUILTIN_NODE_TEMPLATES} | {item.get("id") for item in custom_templates}
    template = _normalize_node_template(body)
    if template["id"] in existing_ids:
        raise HTTPException(status_code=409, detail=f"Node template '{template['id']}' already exists.")
    custom_templates.append(template)
    _save_custom_node_templates(custom_templates)
    return template


@app.patch("/api/node-templates/{template_id}")
def update_node_template(template_id: str, body: dict):
    template_id = _normalize_resource_name(template_id, "template id")
    if any(item["id"] == template_id for item in BUILTIN_NODE_TEMPLATES):
        raise HTTPException(status_code=403, detail="Built-in templates cannot be modified.")

    custom_templates = _load_custom_node_templates()
    for index, item in enumerate(custom_templates):
        if item.get("id") == template_id:
            merged = {**item, **body, "config": body.get("config", item.get("config", {}))}
            custom_templates[index] = _normalize_node_template(merged, existing_id=template_id)
            _save_custom_node_templates(custom_templates)
            return custom_templates[index]
    raise HTTPException(status_code=404, detail=f"Node template '{template_id}' not found.")


@app.delete("/api/node-templates/{template_id}")
def delete_node_template(template_id: str):
    template_id = _normalize_resource_name(template_id, "template id")
    if any(item["id"] == template_id for item in BUILTIN_NODE_TEMPLATES):
        raise HTTPException(status_code=403, detail="Built-in templates cannot be deleted.")

    custom_templates = _load_custom_node_templates()
    next_templates = [item for item in custom_templates if item.get("id") != template_id]
    if len(next_templates) == len(custom_templates):
        raise HTTPException(status_code=404, detail=f"Node template '{template_id}' not found.")
    _save_custom_node_templates(next_templates)
    return {"ok": True}


@app.get("/api/experiment-templates")
def list_experiment_templates():
    return _list_experiment_templates()


@app.get("/api/experiment-template/{template_id}")
def get_experiment_template(template_id: str):
    template_id = _normalize_resource_name(template_id, "experiment template name")
    return _load_experiment_template(template_id)


@app.post("/api/experiment-templates")
def create_experiment_template(body: dict):
    template = _normalize_experiment_template_record(body)
    if _experiment_template_path(template["id"]).exists():
        raise HTTPException(status_code=409, detail=f"Experiment template '{template['id']}' already exists.")
    saved = _save_experiment_template(template)
    return {"ok": True, "template": saved}


@app.patch("/api/experiment-template/{template_id}")
def update_experiment_template(template_id: str, body: dict):
    template_id = _normalize_resource_name(template_id, "experiment template name")
    existing = _load_experiment_template(template_id)
    saved = _save_experiment_template({**existing, **body, "id": template_id}, existing=existing)
    return {"ok": True, "template": saved}


@app.delete("/api/experiment-template/{template_id}")
def delete_experiment_template(template_id: str):
    template_id = _normalize_resource_name(template_id, "experiment template name")
    path = _experiment_template_path(template_id)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Experiment template not found.")
    path.unlink()
    return {"ok": True}


@app.post("/api/experiment-template/{template_id}/apply")
def apply_experiment_template(template_id: str, body: dict | None = None):
    template_id = _normalize_resource_name(template_id, "experiment template name")
    payload = body or {}
    scenario_name = _normalize_scenario_name(payload.get("scenario_name") or "")
    template = _load_experiment_template(template_id)
    scenario = _load_scenario_payload(scenario_name)
    updated = _apply_experiment_template_to_scenario(template, scenario)
    compact_body = _resolve_environment_database_for_scenario(updated, compact=True)
    _scenario_path(scenario_name).write_text(json.dumps(compact_body, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"ok": True, "template": template, "scenario_name": scenario_name, "scenario": compact_body}


@app.post("/api/experiment-template/{template_id}/derive")
def derive_experiment_template(template_id: str, body: dict | None = None):
    template_id = _normalize_resource_name(template_id, "experiment template name")
    payload = body or {}
    template = _load_experiment_template(template_id)
    source_name = _normalize_scenario_name(payload.get("source_scenario_name") or template.get("source_scenario_id") or "")
    target_name = _normalize_scenario_name(payload.get("name") or "")

    derived = _derive_scenario_record(
        source_name,
        target_name,
        transform=lambda scenario: _apply_experiment_template_to_scenario(template, scenario),
    )
    return {
        "ok": True,
        "template": template,
        "source_scenario_name": source_name,
        "scenario_name": target_name,
        "scenario": derived,
    }


@app.get("/api/history")
def get_history():
    """返回本进程周期内的仿真历史记录，最新在前。"""
    return list(reversed(_run_history))


@app.get("/api/experiment-archives")
def list_experiment_archives():
    return [_compact_experiment_archive_manifest(item) for item in _list_experiment_archive_manifests()]


@app.get("/api/experiment-archive/{archive_id}")
def get_experiment_archive(archive_id: str):
    normalized = _normalize_experiment_archive_id(archive_id)
    return _build_experiment_archive_detail(_read_experiment_archive_manifest(normalized))


@app.post("/api/experiment-report")
def generate_experiment_report(body: dict | None = None):
    archive_ids = (body or {}).get("archive_ids")
    if not isinstance(archive_ids, list):
        raise HTTPException(status_code=400, detail="archive_ids must be an array.")
    normalized_ids = [str(item).strip() for item in archive_ids if str(item).strip()]
    return _build_experiment_report(normalized_ids)


@app.get("/api/status")
def get_status():
    return _run_state


@app.post("/api/run")
def run_simulation(body: dict | None = None):
    """
    启动仿真进程，通过 SSE 实时推送 stdout/stderr 日志。
    body: { "scenario": "star_monitoring_demo_simple" }
    """
    scenario_name = _normalize_scenario_name((body or {}).get("scenario", "star_monitoring_demo_simple"))
    if not _scenario_path(scenario_name).exists():
        raise HTTPException(status_code=404, detail="Scenario not found.")

    if _run_state["phase"] == "running":
        raise HTTPException(status_code=409, detail="仿真进程已在运行中，请等待当前仿真完成。")

    if not EXE_PATH.exists():
        raise HTTPException(
            status_code=503,
            detail=f"Executable not found: {EXE_PATH}. Please build the C++ project first.",
        )

    async def event_stream() -> AsyncGenerator[str, None]:
        _run_state["phase"] = "running"
        _run_state["scenario"] = scenario_name
        _run_state["started_at"] = time.time()
        _run_state["ended_at"] = None
        _run_state["exit_code"] = None
        recent_logs: list[str] = []
        temp_scene_path: Path | None = None
        expected_csv_path: Path | None = None
        scenario_payload: dict = {}

        yield f"data: {json.dumps({'type': 'start', 'scenario': scenario_name})}\n\n"

        try:
            scenario_payload = _load_scenario_payload(scenario_name)
            temp_scene_path, expected_csv_path = _prepare_ascii_run_scene(scenario_name)
        except Exception as exc:
            _run_state["phase"] = "error"
            _run_state["ended_at"] = time.time()
            _run_state["exit_code"] = -1
            message = str(exc) if isinstance(exc, HTTPException) else f"运行前检查失败: {exc}"
            yield f"data: {json.dumps({'type': 'error', 'exit_code': -1, 'message': message})}\n\n"
            return

        scenario_json = str(temp_scene_path)

        # Windows 下 asyncio.create_subprocess_exec 与 uvicorn --reload 存在
        # 管道句柄继承问题（子进程 EOF 永不触发）。
        # 改用 run_in_executor + Popen 逐行读取，再通过 asyncio.Queue 传入主协程，
        # 实现真正的实时推流同时规避 Windows 平台兼容问题。
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue[str | None] = asyncio.Queue()
        proc_holder: list[subprocess.Popen] = []
        exit_code_holder: list[int] = []
        WIN_FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)

        def _run_and_enqueue() -> None:
            try:
                proc = subprocess.Popen(
                    [str(EXE_PATH), scenario_json],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    cwd=str(ROOT),
                    creationflags=WIN_FLAGS,
                )
                proc_holder.append(proc)
                for raw_line in proc.stdout:
                    line = _strip_ansi(raw_line.decode("utf-8", errors="replace")).rstrip()
                    if line:
                        recent_logs.append(line)
                        if len(recent_logs) > 20:
                            recent_logs.pop(0)
                        loop.call_soon_threadsafe(queue.put_nowait, line)
                proc.wait()
                exit_code_holder.append(proc.returncode)
            except Exception as exc:
                loop.call_soon_threadsafe(queue.put_nowait, f"[ERROR] 启动失败: {exc}")
                exit_code_holder.append(-1)
            finally:
                loop.call_soon_threadsafe(queue.put_nowait, None)  # 哨兵，通知主协程结束

        exit_code = -1
        try:
            future = loop.run_in_executor(None, _run_and_enqueue)
            while True:
                line = await queue.get()
                if line is None:
                    break
                yield f"data: {json.dumps({'type': 'log', 'message': line})}\n\n"
            await future
            exit_code = exit_code_holder[0] if exit_code_holder else -1

        except asyncio.CancelledError:
            if proc_holder:
                proc_holder[0].terminate()
            _run_state["phase"] = "idle"
            _run_state["ended_at"] = time.time()
            if temp_scene_path is not None:
                try:
                    temp_scene_path.unlink(missing_ok=True)
                except OSError:
                    pass
            yield f"data: {json.dumps({'type': 'cancelled'})}\n\n"
            return

        finally:
            # 任何意外退出都不留下 "running" 脏状态
            if _run_state["phase"] == "running":
                _run_state["phase"] = "idle"
                _run_state["ended_at"] = time.time()

        _run_state["exit_code"] = exit_code
        _run_state["ended_at"] = time.time()
        archive_manifest = None
        archive_error = None

        if exit_code == 0:
            _run_state["phase"] = "done"
            if expected_csv_path is not None and expected_csv_path.exists():
                csv_file = expected_csv_path
            else:
                csvs = sorted(RESULTS_DIR.glob("*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
                csv_file = csvs[0] if csvs else None
            results = _read_csv_results(csv_file) if csv_file else []
            event_file = None
            if csv_file:
                candidate = csv_file.parent / f"{csv_file.stem}_events.json"
                if candidate.exists():
                    event_file = candidate
            events = _read_json_records(event_file) if event_file else []
            try:
                archive_manifest = _build_experiment_archive(
                    scenario_name=scenario_name,
                    scenario_payload=scenario_payload,
                    resolved_scene_path=temp_scene_path,
                    exit_code=0,
                    ended_at=_run_state["ended_at"],
                    results=results,
                    events=events,
                    recent_logs=recent_logs,
                    csv_file=csv_file,
                    event_file=event_file,
                )
            except Exception as exc:
                archive_error = str(exc)
            _run_history.append({
                "timestamp": _run_state["ended_at"],
                "scenario": scenario_name,
                "exit_code": 0,
                "csv_file": csv_file.name if csv_file else None,
                "event_file": event_file.name if event_file else None,
                "rows": len(results),
                "event_rows": len(events),
                "archive_id": archive_manifest.get("id") if archive_manifest else None,
                "archived": bool(archive_manifest),
                "archive_error": archive_error,
            })
            _save_history()
            yield f"data: {json.dumps({'type': 'done', 'exit_code': 0, 'results': results, 'events': events, 'archive_id': archive_manifest.get('id') if archive_manifest else None, 'archive_error': archive_error})}\n\n"
        else:
            _run_state["phase"] = "error"
            try:
                archive_manifest = _build_experiment_archive(
                    scenario_name=scenario_name,
                    scenario_payload=scenario_payload,
                    resolved_scene_path=temp_scene_path,
                    exit_code=exit_code,
                    ended_at=_run_state["ended_at"],
                    results=[],
                    events=[],
                    recent_logs=recent_logs,
                    csv_file=None,
                    event_file=None,
                )
            except Exception as exc:
                archive_error = str(exc)
            _run_history.append({
                "timestamp": _run_state["ended_at"],
                "scenario": scenario_name,
                "exit_code": exit_code,
                "csv_file": None,
                "event_file": None,
                "rows": 0,
                "event_rows": 0,
                "archive_id": archive_manifest.get("id") if archive_manifest else None,
                "archived": bool(archive_manifest),
                "archive_error": archive_error,
            })
            _save_history()
            message = recent_logs[-1] if recent_logs else f"仿真进程异常退出，exit_code={exit_code}。"
            yield f"data: {json.dumps({'type': 'error', 'exit_code': exit_code, 'message': message, 'archive_id': archive_manifest.get('id') if archive_manifest else None, 'archive_error': archive_error})}\n\n"

        if temp_scene_path is not None:
            try:
                temp_scene_path.unlink(missing_ok=True)
            except OSError:
                pass

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


# ── 本地入口 ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
