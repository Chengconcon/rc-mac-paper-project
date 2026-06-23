#!/usr/bin/env python3
"""环境库专项回归脚本。

检查内容：
1. 环境数据库 JSON 是否满足当前 schema 约定。
2. WOSS source JSON 是否可解析且引用的资产文件存在。
3. Bellhop 能力探测接口的返回结构是否完整。
4. 若本地已检测到 Bellhop 引擎，则执行一次真实 Bellhop 管线回归。

该脚本不要求 Bellhop 一定已安装；若未安装，会输出 warning，但不会因缺少 bellhop.exe 直接失败。
"""

from __future__ import annotations

import json
import csv
import subprocess
import sys
import tempfile
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.main import EXE_PATH, _build_environment_capabilities, _build_environment_database_from_woss_source, _build_environment_databases_from_woss_source, _cleanup_generated_environment_database, _import_real_ocean_data_into_source, _import_woss_cache_into_source, _list_environment_databases, _list_woss_cache_records, _list_woss_sources, _prepare_ascii_run_scene  # noqa: E402


def validate_environment_databases() -> list[str]:
    errors: list[str] = []
    records = _list_environment_databases()
    if not records:
        errors.append("未找到任何环境数据库记录。")
        return errors

    has_validated_bellhop = False
    has_woss_backed_bellhop = False

    for record in records:
        record_id = record.get("id") or "<unknown>"
        artifacts = record.get("artifacts") or {}
        build = record.get("build") or {}
        metadata = record.get("metadata") or {}

        if not artifacts.get("grid_file"):
            errors.append(f"环境库 {record_id} 缺少 artifacts.grid_file")
        if "receiver_depths" not in build:
            errors.append(f"环境库 {record_id} 缺少 build.receiver_depths")
        if metadata.get("schema_version") != 2:
            errors.append(f"环境库 {record_id} schema_version 不是 2")
        if not metadata.get("build_mode"):
            errors.append(f"环境库 {record_id} 缺少 metadata.build_mode")
        if not metadata.get("engine_name"):
            errors.append(f"环境库 {record_id} 缺少 metadata.engine_name")
        if not metadata.get("validation_status"):
            errors.append(f"环境库 {record_id} 缺少 metadata.validation_status")

        if metadata.get("build_mode") == "bellhop" and metadata.get("has_real_arrivals"):
            has_validated_bellhop = True
            if metadata.get("data_source_type") == "woss-import":
                has_woss_backed_bellhop = True

    if not has_validated_bellhop:
        errors.append("环境库中缺少带真实 arrivals 的 Bellhop 记录。")
    if not has_woss_backed_bellhop:
        errors.append("环境库中缺少绑定 WOSS source 的真实 Bellhop 记录。")
    return errors


def validate_woss_sources() -> list[str]:
    errors: list[str] = []
    records = _list_woss_sources()
    for record in records:
        record_id = record.get("id") or "<unknown>"
        if record.get("provider") != "woss":
            errors.append(f"WOSS source {record_id} provider 不是 woss")
        if not isinstance(record.get("datasets"), dict):
            errors.append(f"WOSS source {record_id} datasets 不是对象")
        artifacts = record.get("artifacts") or {}
        for key in ("ssp_file", "bathymetry_file"):
            path = artifacts.get(key)
            if path and not (ROOT / path).exists():
                errors.append(f"WOSS source {record_id} 引用的 {key} 不存在: {path}")
        profiles = record.get("profiles") if isinstance(record.get("profiles"), list) else []
        for profile in profiles:
            profile_id = profile.get("id") or "<unknown>"
            profile_artifacts = profile.get("artifacts") or {}
            for key in ("ssp_file", "bathymetry_file"):
                path = profile_artifacts.get(key)
                if path and not (ROOT / path).exists():
                    errors.append(f"WOSS source {record_id} profile {profile_id} 引用的 {key} 不存在: {path}")
    return errors


def validate_woss_cache_records() -> list[str]:
    errors: list[str] = []
    records = _list_woss_cache_records()
    for record in records:
        record_id = record.get("id") or "<unknown>"
        artifacts = record.get("artifacts") if isinstance(record.get("artifacts"), dict) else {}
        artifact_stats = record.get("artifact_stats") if isinstance(record.get("artifact_stats"), dict) else {}
        if not artifacts.get("ssp_file") and not artifacts.get("bathymetry_file"):
            errors.append(f"WOSS cache {record_id} 未绑定任何 SSP/地形文件。")
        for key in ("ssp_file", "bathymetry_file"):
            rel_path = artifacts.get(key)
            if rel_path and not (ROOT / rel_path).exists():
                print(f"[env-regression] warning: WOSS cache {record_id} 引用的 {key} 不存在，视为可清理历史缓存: {rel_path}")
            if rel_path and not isinstance(artifact_stats.get(key), dict):
                errors.append(f"WOSS cache {record_id} 缺少 {key} 的 artifact_stats。")
    return errors


def _cleanup_generated_environment_database(record: dict | None) -> None:
    if not isinstance(record, dict):
        return
    record_id = record.get("id")
    if isinstance(record_id, str) and record_id:
        record_path = ROOT / "data" / "env_databases" / f"{record_id}.json"
        if record_path.exists():
            record_path.unlink()

    artifacts = record.get("artifacts") if isinstance(record.get("artifacts"), dict) else {}
    env_path = artifacts.get("env_path")
    if isinstance(env_path, str) and env_path:
        env_file = ROOT / env_path
        stem = env_file.with_suffix("")
        if stem.parent.exists():
            for candidate in stem.parent.glob(f"{stem.name}*"):
                if candidate.is_file():
                    candidate.unlink()

    for key in ("grid_file", "arr_json_file", "arr_file_path"):
        rel_path = artifacts.get(key)
        if isinstance(rel_path, str) and rel_path:
            file_path = ROOT / rel_path
            if file_path.exists():
                file_path.unlink()


def validate_woss_source_environment_build(capabilities: dict) -> list[str]:
    records = _list_woss_sources()
    if not records:
        return ["未找到任何 WOSS source，无法验证直接构建流程。"]

    source = next((record for record in records if record.get("id") == "scs_demo"), records[0])
    source_id = source.get("id") or "<unknown>"
    profiles = source.get("profiles") if isinstance(source.get("profiles"), list) else []
    selected_profile_id = profiles[0].get("id") if profiles else None
    bellhop_ready = bool(capabilities.get("bellhop", {}).get("resolved_path"))
    selected_artifacts = (profiles[0].get("artifacts") if profiles else source.get("artifacts")) or {}
    can_use_bellhop = bellhop_ready and bool(selected_artifacts.get("ssp_file"))
    build_mode = "bellhop" if can_use_bellhop else "analytical"
    build_name = f"_regression_woss_build_{int(time.time())}"
    database: dict | None = None

    try:
        database = _build_environment_database_from_woss_source(source_id, {
            "name": build_name,
            "profile_id": selected_profile_id,
            "build_mode": build_mode,
            "frequency_hz": 12000,
            "range_max_m": 5000,
            "depth_max_m": 120,
            "water_depth_m": 100,
            "source_depth_m": 30,
            "source_level_db": 190,
            "sound_speed_mps": 1500,
            "spreading_factor": 20,
            "absorption_db_per_km": 0.5,
            "max_bounces": 3,
            "receiver_depths": [10, 30, 50, 70, 90],
            "run_type": "A" if build_mode == "bellhop" else "analytical",
            "notes": "environment_library_regression temporary build",
        })
    except Exception as exc:
        return [f"WOSS source 直接构建环境库失败: {exc}"]

    errors: list[str] = []
    try:
        artifacts = database.get("artifacts") if isinstance(database.get("artifacts"), dict) else {}
        metadata = database.get("metadata") if isinstance(database.get("metadata"), dict) else {}
        if not artifacts.get("grid_file"):
            errors.append("WOSS source 直接构建后缺少 grid_file。")
        if metadata.get("woss_source_id") != source_id:
            errors.append("WOSS source 直接构建后的 woss_source_id 不匹配。")
        if metadata.get("woss_profile_id") != selected_profile_id:
            errors.append("WOSS source 直接构建后的 woss_profile_id 不匹配。")
        if metadata.get("build_mode") != build_mode:
            errors.append("WOSS source 直接构建后的 build_mode 不匹配。")
        if build_mode == "bellhop" and not artifacts.get("arr_json_file"):
            errors.append("WOSS source 直建 Bellhop 环境库未生成 arrivals JSON。")
        if build_mode == "bellhop" and metadata.get("engine_name") not in {"bellhopcxx", "bellhop-fortran", "bellhop-compatible"}:
            errors.append("WOSS source 直建 Bellhop 环境库缺少有效 engine_name。")
        print("[env-regression] WOSS source 直建环境库:", database.get("id"), metadata.get("build_mode"), metadata.get("woss_profile_id"))
    finally:
        _cleanup_generated_environment_database(database)

    return errors


def validate_woss_source_batch_build(capabilities: dict) -> list[str]:
    records = _list_woss_sources()
    if not records:
        return ["未找到任何 WOSS source，无法验证批量构建流程。"]

    source = next((record for record in records if record.get("id") == "scs_demo"), records[0])
    source_id = source.get("id") or "<unknown>"
    profiles = source.get("profiles") if isinstance(source.get("profiles"), list) else []
    if not profiles:
        return [f"WOSS source {source_id} 未配置 profiles，无法验证批量建库。"]

    bellhop_ready = bool(capabilities.get("bellhop", {}).get("resolved_path"))
    can_use_bellhop = bellhop_ready and all(bool((profile.get("artifacts") or {}).get("ssp_file")) for profile in profiles)
    build_mode = "bellhop" if can_use_bellhop else "analytical"
    name_prefix = f"_regression_woss_batch_{int(time.time())}"
    databases: list[dict] = []

    try:
        databases = _build_environment_databases_from_woss_source(source_id, {
            "build_all_profiles": True,
            "name_prefix": name_prefix,
            "build_mode": build_mode,
            "frequency_hz": 12000,
            "range_max_m": 5000,
            "depth_max_m": 120,
            "water_depth_m": 100,
            "source_depth_m": 30,
            "source_level_db": 190,
            "sound_speed_mps": 1500,
            "spreading_factor": 20,
            "absorption_db_per_km": 0.5,
            "max_bounces": 3,
            "receiver_depths": [10, 30, 50, 70, 90],
            "run_type": "A" if build_mode == "bellhop" else "analytical",
            "notes": "environment_library_regression temporary batch build",
        })
    except Exception as exc:
        return [f"WOSS source 批量构建环境库失败: {exc}"]

    errors: list[str] = []
    try:
        expected_profile_ids = {profile.get("id") for profile in profiles if profile.get("id")}
        built_profile_ids = {
            (database.get("metadata") or {}).get("woss_profile_id")
            for database in databases
            if isinstance(database.get("metadata"), dict)
        }
        if len(databases) != len(expected_profile_ids):
            errors.append("WOSS source 批量建库数量与 profiles 数量不一致。")
        if built_profile_ids != expected_profile_ids:
            errors.append("WOSS source 批量建库后的 profile 覆盖不完整。")
        for database in databases:
            artifacts = database.get("artifacts") if isinstance(database.get("artifacts"), dict) else {}
            if not artifacts.get("grid_file"):
                errors.append(f"WOSS 批量建库记录 {database.get('id')} 缺少 grid_file。")
            if build_mode == "bellhop" and not artifacts.get("arr_json_file"):
                errors.append(f"WOSS 批量建库记录 {database.get('id')} 缺少 arrivals JSON。")
        print("[env-regression] WOSS source 批量建库:", len(databases), "profiles")
    finally:
        for database in databases:
            _cleanup_generated_environment_database(database)

    return errors


def validate_woss_cache_import_flow(capabilities: dict) -> list[str]:
    errors: list[str] = []
    bellhop_ready = bool(capabilities.get("bellhop", {}).get("resolved_path"))
    source_name = f"_regression_woss_cache_{int(time.time())}"
    source_result: dict | None = None
    profile_result: dict | None = None
    database: dict | None = None
    cache_paths: list[Path] = []

    try:
        source_result = _import_woss_cache_into_source({
            "source_name": source_name,
            "source_display_name": source_name,
            "target_kind": "source",
            "ssp_file": "data/ssp/example_ssp.csv",
            "bathymetry_file": "data/bathymetry/gebco_test.json",
            "location": {"latitude_deg": 18.2, "longitude_deg": 114.3, "region": "南海北部"},
            "time_reference": {"month": 4, "season": "spring", "label": "regression source import"},
            "datasets": {"woa": "2023", "gebco": "2025"},
            "notes": "environment_library_regression temporary source cache import",
        })
        source_cache = (source_result.get("source") or {}).get("cache") if isinstance(source_result.get("source"), dict) else None
        if not isinstance(source_cache, dict):
            errors.append("WOSS source 缓存导入后未回写 source.cache。")
        elif source_cache.get("cache_id") != (source_result.get("cache") or {}).get("id"):
            errors.append("WOSS source 缓存导入后的 cache_id 与 cache 记录不一致。")
        if isinstance(source_result.get("cache"), dict):
            cache_paths.append(ROOT / "data" / "woss_cache" / f"{source_result['cache']['id']}.json")

        profile_result = _import_woss_cache_into_source({
            "source_name": source_name,
            "source_display_name": source_name,
            "target_kind": "profile",
            "profile_name": "aug_cached",
            "profile_description": "temporary regression cached profile",
            "ssp_file": "data/ssp/wenyue_800.csv",
            "bathymetry_file": "data/bathymetry/gebco_test.json",
            "location": {"latitude_deg": 18.2, "longitude_deg": 114.3, "region": "南海北部"},
            "time_reference": {"month": 8, "season": "summer", "label": "regression profile import"},
            "datasets": {"woa": "2023-aug", "gebco": "2025"},
            "notes": "environment_library_regression temporary profile cache import",
        })
        if isinstance(profile_result.get("cache"), dict):
            cache_paths.append(ROOT / "data" / "woss_cache" / f"{profile_result['cache']['id']}.json")

        source = profile_result.get("source") if isinstance(profile_result.get("source"), dict) else {}
        profile_id = profile_result.get("profile_id")
        imported_profile = next(
            (
                item for item in (source.get("profiles") or [])
                if isinstance(item, dict) and item.get("id") == profile_id
            ),
            None,
        )
        if imported_profile is None:
            errors.append("WOSS profile 缓存导入后未写入目标 profile。")
        else:
            cache_summary = imported_profile.get("cache") if isinstance(imported_profile.get("cache"), dict) else None
            if not cache_summary:
                errors.append("WOSS profile 缓存导入后未写入 profile.cache。")
            elif cache_summary.get("cache_id") != (profile_result.get("cache") or {}).get("id"):
                errors.append("WOSS profile 缓存导入后的 cache_id 与 cache 记录不一致。")

        build_mode = "bellhop" if bellhop_ready else "analytical"
        database = _build_environment_database_from_woss_source(source_name, {
            "name": f"{source_name}_{build_mode}",
            "profile_id": profile_id,
            "build_mode": build_mode,
            "frequency_hz": 12000,
            "range_max_m": 5000,
            "depth_max_m": 120,
            "water_depth_m": 100,
            "source_depth_m": 30,
            "source_level_db": 190,
            "sound_speed_mps": 1500,
            "spreading_factor": 20,
            "absorption_db_per_km": 0.5,
            "max_bounces": 3,
            "receiver_depths": [10, 30, 50, 70, 90],
            "run_type": "A" if build_mode == "bellhop" else "analytical",
            "notes": "environment_library_regression temporary cache-backed build",
            "overwrite": True,
        })

        metadata = database.get("metadata") if isinstance(database.get("metadata"), dict) else {}
        artifacts = database.get("artifacts") if isinstance(database.get("artifacts"), dict) else {}
        if metadata.get("woss_source_id") != source_name:
            errors.append("缓存导入后的 WOSS source 建库 metadata.woss_source_id 不匹配。")
        if metadata.get("woss_profile_id") != profile_id:
            errors.append("缓存导入后的 WOSS source 建库 metadata.woss_profile_id 不匹配。")
        if build_mode == "bellhop" and not artifacts.get("arr_json_file"):
            errors.append("缓存导入后的 WOSS source Bellhop 建库未生成 arrivals JSON。")
        print("[env-regression] WOSS cache import flow:", source_name, profile_id, build_mode)
    except Exception as exc:
        return [f"WOSS cache import flow failed: {exc}"]
    finally:
        _cleanup_generated_environment_database(database)
        source_path = ROOT / "data" / "woss_sources" / f"{source_name}.json"
        if source_path.exists():
            source_path.unlink()
        for cache_path in cache_paths:
            if cache_path.exists():
                cache_path.unlink()

    return errors


def validate_real_data_import_flow(capabilities: dict) -> list[str]:
    errors: list[str] = []
    bellhop_ready = bool(capabilities.get("bellhop", {}).get("resolved_path"))
    source_name = f"_regression_realdata_{int(time.time())}"
    result: dict | None = None
    database: dict | None = None
    generated_paths: list[Path] = []
    cache_path: Path | None = None
    source_path = ROOT / "data" / "woss_sources" / f"{source_name}.json"

    try:
        result = _import_real_ocean_data_into_source({
            "source_name": source_name,
            "target_kind": "profile",
            "profile_name": "apr_realdata",
            "source_description": "environment_library_regression temporary real-data source",
            "profile_description": "environment_library_regression temporary real-data profile",
            "latitude_deg": 18.0,
            "longitude_deg": 114.0,
            "region": "south_china_sea",
            "month": 4,
            "season": "spring",
            "range_max_m": 4000,
            "transect_bearing_deg": 90,
            "notes": "environment_library_regression temporary real-data import",
        })
    except Exception as exc:
        detail = getattr(exc, "detail", str(exc))
        status_code = getattr(exc, "status_code", None)
        detail_text = str(detail)
        if status_code == 502 and (
            "Failed to download remote dataset" in detail_text
            or "Failed to fetch remote JSON" in detail_text
            or "GEBCO bathymetry query failed" in detail_text
        ):
            print("[env-regression] warning: 在线真实数据回归因网络不可用被跳过:", detail_text)
            return []
        return [f"真实数据自动导入失败: {detail_text}"]

    try:
        generated = result.get("generated_artifacts") if isinstance(result, dict) else {}
        source = result.get("source") if isinstance(result, dict) else {}
        cache = result.get("cache") if isinstance(result, dict) else {}
        profile_id = result.get("profile_id") if isinstance(result, dict) else None
        real_data = result.get("real_data") if isinstance(result, dict) else {}

        for key in ("ssp_file", "bathymetry_file"):
            rel_path = generated.get(key) if isinstance(generated, dict) else None
            if not isinstance(rel_path, str) or not rel_path:
                errors.append(f"真实数据自动导入缺少 {key}。")
                continue
            file_path = ROOT / rel_path
            generated_paths.append(file_path)
            if not file_path.exists():
                errors.append(f"真实数据自动导入生成的 {key} 不存在: {rel_path}")

        if isinstance(cache, dict) and cache.get("id"):
            cache_path = ROOT / "data" / "woss_cache" / f"{cache['id']}.json"
            if not cache_path.exists():
                errors.append("真实数据自动导入后未生成 cache 记录文件。")

        profiles = source.get("profiles") if isinstance(source, dict) and isinstance(source.get("profiles"), list) else []
        imported_profile = next(
            (item for item in profiles if isinstance(item, dict) and item.get("id") == profile_id),
            None,
        )
        if imported_profile is None:
            errors.append("真实数据自动导入后未写入目标 profile。")
        if not isinstance(real_data, dict) or not real_data.get("time_label"):
            errors.append("真实数据自动导入缺少 real_data.time_label。")
        imported_ssp_depth_max = real_data.get("ssp_depth_max_m") if isinstance(real_data, dict) else None
        if not isinstance(imported_ssp_depth_max, (int, float)) or imported_ssp_depth_max <= 300:
            errors.append("真实数据自动导入未保留完整 WOA 深度覆盖，ssp_depth_max_m 异常偏浅。")

        build_mode = "bellhop" if bellhop_ready else "analytical"
        database = _build_environment_database_from_woss_source(source_name, {
            "name": f"{source_name}_{build_mode}",
            "profile_id": profile_id,
            "build_mode": build_mode,
            "frequency_hz": 12000,
            "range_max_m": 4000,
            "depth_max_m": 300,
            "water_depth_m": 120,
            "source_depth_m": 30,
            "source_level_db": 190,
            "sound_speed_mps": 1500,
            "spreading_factor": 20,
            "absorption_db_per_km": 0.5,
            "max_bounces": 3,
            "receiver_depths": [10, 30, 50, 70, 90],
            "run_type": "A" if build_mode == "bellhop" else "analytical",
            "notes": "environment_library_regression temporary real-data build",
            "overwrite": True,
        })

        metadata = database.get("metadata") if isinstance(database.get("metadata"), dict) else {}
        artifacts = database.get("artifacts") if isinstance(database.get("artifacts"), dict) else {}
        if metadata.get("woss_source_id") != source_name:
            errors.append("真实数据导入后的环境库 metadata.woss_source_id 不匹配。")
        if metadata.get("woss_profile_id") != profile_id:
            errors.append("真实数据导入后的环境库 metadata.woss_profile_id 不匹配。")
        if build_mode == "bellhop" and not artifacts.get("arr_json_file"):
            errors.append("真实数据导入后的 Bellhop 环境库未生成 arrivals JSON。")
        print("[env-regression] real-data import flow:", source_name, profile_id, build_mode, real_data.get("time_label"))
    except Exception as exc:
        return [f"真实数据导入闭环验证失败: {exc}"]
    finally:
        _cleanup_generated_environment_database(database)
        if source_path.exists():
            source_path.unlink()
        if cache_path and cache_path.exists():
            cache_path.unlink()
        for path in generated_paths:
            if path.exists():
                path.unlink()

    return errors


def validate_bellhop_pipeline(capabilities: dict) -> list[str]:
    errors: list[str] = []
    bellhop = capabilities.get("bellhop") if isinstance(capabilities, dict) else {}
    resolved_path = bellhop.get("resolved_path") if isinstance(bellhop, dict) else None
    if not resolved_path:
        return errors

    env_prefix = ROOT / "data" / "bellhop" / "test_bellhop"
    env_file = env_prefix.with_suffix(".env")
    runner = ROOT / "tools" / "bellhop_runner.py"
    if not env_file.exists():
        return [f"Bellhop 回归缺少测试环境文件: {env_file}"]
    if not runner.exists():
        return [f"Bellhop 回归缺少 runner 脚本: {runner}"]

    with tempfile.TemporaryDirectory(prefix="ns3_factory_bellhop_") as temp_dir:
        output_json = Path(temp_dir) / "arrivals.json"
        output_grid = Path(temp_dir) / "grid.json"
        command = [
            sys.executable,
            str(runner),
            "--env-prefix",
            str(env_prefix),
            "--source-level",
            "190",
            "--output-json",
            str(output_json),
            "--output-grid",
            str(output_grid),
            "--bellhop-exe",
            str(resolved_path),
        ]

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=600,
                cwd=ROOT,
            )
        except subprocess.TimeoutExpired:
            return ["Bellhop 真实链路回归超时。"]

        if result.returncode != 0:
            stdout = (result.stdout or "").strip()
            stderr = (result.stderr or "").strip()
            errors.append(
                "Bellhop 真实链路回归失败: "
                + (stderr or stdout or f"return code {result.returncode}")
            )
            return errors

        if not output_json.exists():
            errors.append("Bellhop 真实链路未生成 arrivals JSON。")
            return errors
        if not output_grid.exists():
            errors.append("Bellhop 真实链路未生成 grid JSON。")
            return errors

        try:
            arrivals = json.loads(output_json.read_text(encoding="utf-8"))
            grid = json.loads(output_grid.read_text(encoding="utf-8"))
        except Exception as exc:
            return [f"Bellhop 回归产物解析失败: {exc}"]

        ranges = arrivals.get("ranges_m") if isinstance(arrivals, dict) else None
        receiver_depths = arrivals.get("receiver_depths_m") if isinstance(arrivals, dict) else None
        arrival_cube = arrivals.get("arrivals") if isinstance(arrivals, dict) else None
        if not isinstance(ranges, list) or len(ranges) < 10:
            errors.append("Bellhop arrivals JSON 的 ranges_m 异常。")
        if not isinstance(receiver_depths, list) or not receiver_depths:
            errors.append("Bellhop arrivals JSON 的 receiver_depths_m 异常。")
        if not isinstance(arrival_cube, list) or not arrival_cube:
            errors.append("Bellhop arrivals JSON 的 arrivals 为空。")
        else:
            total_components = sum(
                len(components)
                for sd in arrival_cube
                for rd in sd
                for components in rd
            )
            if total_components <= 0:
                errors.append("Bellhop arrivals JSON 未包含任何到达分量。")
            else:
                print("[env-regression] Bellhop 真链路到达分量:", total_components)

        if not isinstance(grid, dict) or not isinstance(grid.get("delay_s"), list):
            errors.append("Bellhop grid JSON 缺少 delay_s 网格。")
        else:
            print("[env-regression] Bellhop 真链路网格行数:", len(grid.get("delay_s") or []))

    return errors


def validate_runtime_environment_database_scenario() -> list[str]:
    errors: list[str] = []
    if not EXE_PATH.exists():
        return [f"运行时回归缺少仿真可执行文件: {EXE_PATH}"]

    base_scenario_name = "bellhop_env_db_runtime_regression"
    databases = _list_environment_databases()
    candidate_database = next(
        (
            database for database in databases
            if isinstance(database.get("metadata"), dict)
            and database["metadata"].get("build_mode") == "bellhop"
            and bool(database["metadata"].get("has_real_arrivals"))
        ),
        None,
    )
    if not isinstance(candidate_database, dict):
        return ["运行时回归未找到可用的 Bellhop 环境库。"]

    source_scenario_path = ROOT / "scenarios" / f"{base_scenario_name}.json"
    if not source_scenario_path.exists():
        return [f"运行时回归缺少基础场景文件: {source_scenario_path}"]

    scenario_name = f"_runtime_envdb_regression_{int(time.time())}"
    generated_scenario_path = ROOT / "scenarios" / f"{scenario_name}.json"
    temp_scene_path: Path | None = None
    expected_csv_path: Path | None = None
    generated_rays_path: Path | None = None
    generated_events_path: Path | None = None

    try:
        scenario_payload = json.loads(source_scenario_path.read_text(encoding="utf-8"))
        scenario_payload.setdefault("scenario_metadata", {})["scenario_id"] = scenario_name
        scenario_payload["scenario_metadata"]["name"] = scenario_name
        scenario_payload.setdefault("transmission", {}).setdefault("params", {})["environment_database_id"] = candidate_database.get("id")
        scenario_payload.setdefault("output", {})["stats_file"] = f"results/{scenario_name}_summary.csv"
        generated_scenario_path.write_text(json.dumps(scenario_payload, ensure_ascii=False, indent=2), encoding="utf-8")

        temp_scene_path, expected_csv_path = _prepare_ascii_run_scene(scenario_name)
    except Exception as exc:
        return [f"运行时回归场景准备失败: {exc}"]

    stdout = ""
    stderr = ""
    try:
        result = subprocess.run(
            [str(EXE_PATH), str(temp_scene_path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=300,
            cwd=ROOT,
        )
        stdout = result.stdout or ""
        stderr = result.stderr or ""
        if result.returncode != 0:
            return [
                "运行时 Bellhop 环境库回归失败: "
                + ((stderr or stdout).strip() or f"return code {result.returncode}")
            ]

        if expected_csv_path is None or not expected_csv_path.exists():
            return ["运行时回归未生成 summary CSV。"]

        generated_rays_path = expected_csv_path.parent / f"{expected_csv_path.stem}_rays.json"
        generated_events_path = expected_csv_path.parent / f"{expected_csv_path.stem}_events.json"

        with expected_csv_path.open("r", encoding="utf-8", newline="") as fp:
            reader = csv.reader(fp)
            header = next(reader, None)
            rows = sum(1 for _ in reader)
        if header is None or rows <= 0:
            errors.append("运行时回归 summary CSV 为空。")
        else:
            print("[env-regression] 运行时回归 CSV 行数:", rows)

        if generated_rays_path is None or not generated_rays_path.exists():
            errors.append("运行时回归未生成 rays JSON。")
        else:
            rays = json.loads(generated_rays_path.read_text(encoding="utf-8"))
            if not isinstance(rays, list) or not rays:
                errors.append("运行时回归 rays JSON 为空。")
            else:
                print("[env-regression] 运行时回归 rays 链路数:", len(rays))
        if generated_events_path is None or not generated_events_path.exists():
            errors.append("运行时回归未生成 events JSON。")
    except subprocess.TimeoutExpired:
        errors.append("运行时 Bellhop 环境库回归超时。")
    finally:
        for cleanup_path in [generated_scenario_path, temp_scene_path, expected_csv_path, generated_rays_path, generated_events_path]:
            if cleanup_path and cleanup_path.exists():
                cleanup_path.unlink()

    return errors


def main() -> int:
    env_errors = validate_environment_databases()
    woss_errors = validate_woss_sources()
    woss_cache_errors = validate_woss_cache_records()
    capabilities = _build_environment_capabilities()

    print("[env-regression] 环境数据库数量:", len(_list_environment_databases()))
    print("[env-regression] WOSS source 数量:", len(_list_woss_sources()))
    print("[env-regression] WOSS cache 数量:", len(_list_woss_cache_records()))
    print("[env-regression] Bellhop 可用:", capabilities.get("bellhop", {}).get("available"))
    if capabilities.get("bellhop", {}).get("resolved_path"):
        print("[env-regression] Bellhop 路径:", capabilities["bellhop"]["resolved_path"])
    else:
        print("[env-regression] warning: 当前未检测到 bellhop.exe，Bellhop 真实链路验收需外部部署后再跑。")

    bellhop_errors = validate_bellhop_pipeline(capabilities)
    woss_build_errors = validate_woss_source_environment_build(capabilities)
    woss_batch_errors = validate_woss_source_batch_build(capabilities)
    woss_cache_flow_errors = validate_woss_cache_import_flow(capabilities)
    real_data_flow_errors = validate_real_data_import_flow(capabilities)
    runtime_errors = validate_runtime_environment_database_scenario()
    all_errors = env_errors + woss_errors + woss_cache_errors + bellhop_errors + woss_build_errors + woss_batch_errors + woss_cache_flow_errors + real_data_flow_errors + runtime_errors
    if all_errors:
        print("[env-regression] 失败项:")
        for item in all_errors:
            print("  -", item)
        return 1

    print("[env-regression] PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())