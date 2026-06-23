#!/usr/bin/env python3
"""Native NS3Factory packet-level evaluation helpers for the DRR-RAFO paper.

The current NS3Factory binary does not expose a DRR-RAFO MAC protocol. These
helpers therefore execute only the native protocols that exist in the binary
and mark the unavailable DRR-RAFO variants explicitly in the run manifest.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import shutil
import statistics
import subprocess
import time
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parents[2]
EXPERIMENT_ROOT = ROOT / "experiments" / "rc_mac_closed_loop"
DEFAULT_OUTPUT = ROOT / "codex_runs" / "2026-06-18_native_ns3_drr_rafo_complete_eval"
DEFAULT_MIRROR = EXPERIMENT_ROOT / "results" / "paper_figures_native_ns3_ieee"
DEFAULT_NS3_ROOT = Path(r"D:\Desktop\NS3_Factory")
DEFAULT_NS3_EXE = DEFAULT_NS3_ROOT / "build-vs" / "bin" / "Release" / "ns3_factory_demo.exe"
DEFAULT_SCENARIO_ROOT = DEFAULT_NS3_ROOT / "scenarios" / "rc_mac_validation"
DEFAULT_NS3_NATIVE_SCENE_ROOT = DEFAULT_NS3_ROOT / "scenarios" / "rc_mac_native_drr_rafo_eval"
DEFAULT_NS3_NATIVE_RESULT_ROOT = DEFAULT_NS3_ROOT / "results" / "rc_mac_native_drr_rafo_eval"

SCENARIOS = {
    "aligned_benign": {"case_name": "VAL-01", "case_no": "01", "label": "aligned"},
    "compound_mismatch": {"case_name": "VAL-04", "case_no": "04", "label": "compound"},
    "heavy_tail_stress": {"case_name": "VAL-06", "case_no": "06", "label": "stress"},
}

ALL_SCHEDULERS = [
    "nominal",
    "fixed_guard",
    "link_level_guard",
    "tail_only",
    "covariance_only",
    "full_drr_rafo",
]

SCHEDULERS = {
    "nominal": {
        "label": "Nominal native no-MAC",
        "native_protocol": "no_mac",
        "supported": True,
        "evidence_scope": "native_ns3_scheduler_execution",
        "notes": "NS3Factory PassiveMacScheduler; no DRR-RAFO state.",
    },
    "fixed_guard": {
        "label": "Native TDMA fixed guard",
        "native_protocol": "tdma",
        "supported": True,
        "slot_duration_s": 2.6,
        "guard_s": 0.08,
        "evidence_scope": "native_ns3_scheduler_execution",
        "notes": "NS3Factory TdmaScheduler with static slot and guard parameters.",
    },
    "link_level_guard": {
        "label": "Link-level residual guard",
        "native_protocol": "",
        "supported": False,
        "evidence_scope": "native_ns3_scheduler_unavailable",
        "notes": "NS3Factory has no link-level residual-guard protocol enum or state input.",
    },
    "tail_only": {
        "label": "Tail-only residual guard",
        "native_protocol": "",
        "supported": False,
        "evidence_scope": "native_ns3_scheduler_unavailable",
        "notes": "NS3Factory has no pair-tail residual history interface.",
    },
    "covariance_only": {
        "label": "Covariance-only risk proxy",
        "native_protocol": "",
        "supported": False,
        "evidence_scope": "native_ns3_scheduler_unavailable",
        "notes": "NS3Factory has no covariance-risk MAC scheduler interface.",
    },
    "full_drr_rafo": {
        "label": "Full DRR-RAFO",
        "native_protocol": "",
        "supported": False,
        "evidence_scope": "native_ns3_scheduler_unavailable",
        "notes": "DRR-RAFO is not registered in NS3Factory BuildMacScheduler.",
    },
}

EVENT_FIELDS = [
    "scenario_name",
    "case_name",
    "seed",
    "run_id",
    "scheduler_id",
    "scheduler_name",
    "native_protocol",
    "evidence_scope",
    "event_index",
    "packet_id",
    "time_s",
    "tx_time_s",
    "rx_time_s",
    "tx_id",
    "rx_id",
    "event_code",
    "event_layer",
    "reason",
    "failure_reason",
    "sequence",
    "packet_size",
    "delay_s",
    "snr_db",
    "received_level_db",
    "within_range",
    "is_nlos",
]

MATRIX_FIELDS = [
    "scenario_name",
    "case_name",
    "seed",
    "run_id",
    "scheduler_id",
    "scheduler_name",
    "native_protocol",
    "evidence_scope",
    "native_run_status",
    "tx_packets",
    "rx_packets",
    "delivered_packets",
    "pdr",
    "packet_loss_ratio",
    "collision_drops",
    "timing_collision_drops",
    "same_receiver_collision_drops",
    "half_duplex_conflict_drops",
    "route_drops",
    "timeout_drops",
    "queue_drops",
    "channel_drops",
    "mac_deferred_events",
    "unknown_drops",
    "mean_packet_delay",
    "median_packet_delay",
    "p95_packet_delay",
    "p99_packet_delay",
    "throughput_bps",
    "goodput_bps",
    "frame_length_mean",
    "update_interval_mean",
    "guard_overhead_mean",
    "channel_utilization",
    "runtime_mean_ms",
    "runtime_p95_ms",
    "number_of_events",
    "native_ns3_packet_success_available",
    "notes",
]

SUMMARY_FIELDS = [
    "scenario_name",
    "case_name",
    "scheduler_id",
    "scheduler_name",
    "native_protocol",
    "native_run_status",
    "number_of_runs",
    "number_of_events",
    "tx_packets_sum",
    "rx_packets_sum",
    "pdr_mean",
    "pdr_std",
    "pdr_ci95",
    "packet_loss_ratio_mean",
    "mean_packet_delay_mean",
    "p95_packet_delay_mean",
    "collision_drops_mean",
    "route_drops_mean",
    "mac_deferred_events_mean",
    "goodput_bps_mean",
    "frame_length_mean_mean",
    "guard_overhead_mean_mean",
    "runtime_mean_ms_mean",
    "notes",
]


@dataclass
class RunRecord:
    scenario_name: str
    case_name: str
    seed: int
    run_id: str
    scheduler_id: str
    scheduler_name: str
    native_protocol: str
    evidence_scope: str
    status: str
    scene_file_repo: str = ""
    scene_file_ns3: str = ""
    summary_file_repo: str = ""
    events_file_repo: str = ""
    elapsed_wall_ms: float = math.nan
    return_code: int | str = ""
    notes: str = ""


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_csv(path: Path, rows: Iterable[dict[str, object]], fields: list[str]) -> None:
    ensure_dir(path.parent)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in fields})


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def safe_float(value: object, default: float = math.nan) -> float:
    try:
        if value is None or value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def safe_int(value: object, default: int = 0) -> int:
    try:
        if value is None or value == "":
            return default
        return int(float(value))
    except (TypeError, ValueError):
        return default


def pct(values: list[float], fraction: float) -> float:
    clean = sorted(v for v in values if math.isfinite(v))
    if not clean:
        return math.nan
    if len(clean) == 1:
        return clean[0]
    index = (len(clean) - 1) * fraction
    lo = math.floor(index)
    hi = math.ceil(index)
    if lo == hi:
        return clean[int(index)]
    return clean[lo] * (hi - index) + clean[hi] * (index - lo)


def mean(values: Iterable[float]) -> float:
    clean = [v for v in values if math.isfinite(v)]
    return statistics.fmean(clean) if clean else math.nan


def std(values: Iterable[float]) -> float:
    clean = [v for v in values if math.isfinite(v)]
    return statistics.stdev(clean) if len(clean) > 1 else 0.0


def ci95(values: Iterable[float]) -> float:
    clean = [v for v in values if math.isfinite(v)]
    if len(clean) <= 1:
        return 0.0
    return 1.96 * statistics.stdev(clean) / math.sqrt(len(clean))


def compact_float(value: float | int | str) -> str:
    if isinstance(value, str):
        return value
    if not isinstance(value, (float, int)) or not math.isfinite(float(value)):
        return ""
    return f"{float(value):.10g}"


def scenario_source(case_no: str, seed_index: int) -> Path:
    seed = 2026061800 + (int(case_no) - 1) * 10 + seed_index
    return DEFAULT_SCENARIO_ROOT / f"rcmac_val_{case_no}_seed_{seed}.json"


def node_destination(node_ids: list[int], node_id: int) -> int:
    ordered = sorted(node_ids)
    idx = ordered.index(node_id)
    return ordered[(idx + 1) % len(ordered)]


def prepare_scene(
    source: Path,
    ns3_scene_path: Path,
    repo_scene_path: Path,
    scenario_name: str,
    scheduler_id: str,
    duration_s: float,
    period_s: float,
    packet_size: int,
) -> tuple[int, str]:
    with source.open("r", encoding="utf-8") as handle:
        scene = json.load(handle)

    scheduler = SCHEDULERS[scheduler_id]
    metadata = scene["scenario_metadata"]
    base_id = metadata["scenario_id"]
    seed = int(scene["simulation"]["seed"])
    run_id = f"{base_id}_{scheduler_id}_native"
    node_ids = [int(node["id"]) for node in scene["nodes"]]

    scene["simulation"]["duration"] = duration_s
    scene["simulation"]["time_step_ms"] = 1000
    metadata["scenario_id"] = run_id
    metadata["name"] = run_id
    tags = list(metadata.get("project_tags", []))
    for tag in ("native_ns3_packet_eval", scheduler_id, scenario_name):
        if tag not in tags:
            tags.append(tag)
    metadata["project_tags"] = tags
    metadata["description"] = (
        f"Native NS3Factory packet-evaluation clone of {base_id}; "
        f"scenario={scenario_name}; scheduler={scheduler_id}; "
        f"protocol={scheduler['native_protocol']}."
    )

    for node in scene["nodes"]:
        node_id = int(node["id"])
        dest = node_destination(node_ids, node_id)
        node["application"] = {
            "type": "cbr",
            "period_seconds": str(period_s),
            "packet_size": str(packet_size),
            "destination_ids": str(dest),
        }
        node["routing"] = {"protocol": "static", "max_hops": "2"}
        mac = {"protocol": scheduler["native_protocol"]}
        if scheduler_id == "fixed_guard":
            mac.update(
                {
                    "slot_duration_s": str(scheduler["slot_duration_s"]),
                    "guard_s": str(scheduler["guard_s"]),
                }
            )
        node["mac"] = mac

    scene["output"]["stats_file"] = f"results/rc_mac_native_drr_rafo_eval/{run_id}_summary.csv"

    ensure_dir(ns3_scene_path.parent)
    ensure_dir(repo_scene_path.parent)
    with ns3_scene_path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(scene, handle, indent=2)
        handle.write("\n")
    with repo_scene_path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(scene, handle, indent=2)
        handle.write("\n")

    return seed, run_id


def run_native_eval(args: argparse.Namespace) -> None:
    output = args.output.resolve()
    raw_dir = ensure_dir(output / "raw_ns3factory_runs")
    scene_dir = ensure_dir(output / "ns3_scenarios")
    tables_dir = ensure_dir(output / "tables")
    ensure_dir(output)
    ensure_dir(DEFAULT_NS3_NATIVE_SCENE_ROOT)
    ensure_dir(DEFAULT_NS3_NATIVE_RESULT_ROOT)

    records: list[RunRecord] = []
    selected_scenarios = args.scenarios or list(SCENARIOS)
    selected_schedulers = args.schedulers or ALL_SCHEDULERS
    seed_indices = list(range(1, args.seeds + 1))

    for scenario_name in selected_scenarios:
        scenario = SCENARIOS[scenario_name]
        for seed_index in seed_indices:
            source = scenario_source(scenario["case_no"], seed_index)
            for scheduler_id in selected_schedulers:
                scheduler = SCHEDULERS[scheduler_id]
                seed = 2026061800 + (int(scenario["case_no"]) - 1) * 10 + seed_index
                base_id = f"rcmac_val_{scenario['case_no']}_seed_{seed}"
                run_id = f"{base_id}_{scheduler_id}_native"
                run_raw_dir = ensure_dir(raw_dir / run_id)

                if not scheduler["supported"]:
                    records.append(
                        RunRecord(
                            scenario_name=scenario_name,
                            case_name=scenario["case_name"],
                            seed=seed,
                            run_id=run_id,
                            scheduler_id=scheduler_id,
                            scheduler_name=scheduler["label"],
                            native_protocol=scheduler["native_protocol"],
                            evidence_scope=scheduler["evidence_scope"],
                            status="unsupported_native_scheduler",
                            notes=scheduler["notes"],
                        )
                    )
                    continue

                ns3_scene = DEFAULT_NS3_NATIVE_SCENE_ROOT / f"{run_id}.json"
                repo_scene = scene_dir / f"{run_id}.json"
                seed, run_id = prepare_scene(
                    source=source,
                    ns3_scene_path=ns3_scene,
                    repo_scene_path=repo_scene,
                    scenario_name=scenario_name,
                    scheduler_id=scheduler_id,
                    duration_s=args.duration,
                    period_s=args.period,
                    packet_size=args.packet_size,
                )

                stdout_file = run_raw_dir / "stdout.log"
                stderr_file = run_raw_dir / "stderr.log"
                t0 = time.perf_counter()
                proc = subprocess.run(
                    [str(args.ns3_exe), str(ns3_scene)],
                    cwd=str(args.ns3_root),
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                )
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                stdout_file.write_text(proc.stdout, encoding="utf-8", newline="\n")
                stderr_file.write_text(proc.stderr, encoding="utf-8", newline="\n")

                external_summary = DEFAULT_NS3_NATIVE_RESULT_ROOT / f"{run_id}_summary.csv"
                external_events = DEFAULT_NS3_NATIVE_RESULT_ROOT / f"{run_id}_summary_events.json"
                repo_summary = run_raw_dir / external_summary.name
                repo_events = run_raw_dir / external_events.name
                if external_summary.exists():
                    shutil.copy2(external_summary, repo_summary)
                if external_events.exists():
                    shutil.copy2(external_events, repo_events)

                status = "executed" if proc.returncode == 0 and repo_events.exists() else "failed"
                notes = scheduler["notes"]
                if proc.returncode != 0:
                    notes = f"{notes} NS3Factory return code {proc.returncode}."
                elif not repo_events.exists():
                    notes = f"{notes} Events file missing after NS3Factory execution."

                records.append(
                    RunRecord(
                        scenario_name=scenario_name,
                        case_name=scenario["case_name"],
                        seed=seed,
                        run_id=run_id,
                        scheduler_id=scheduler_id,
                        scheduler_name=scheduler["label"],
                        native_protocol=scheduler["native_protocol"],
                        evidence_scope=scheduler["evidence_scope"],
                        status=status,
                        scene_file_repo=str(repo_scene.relative_to(ROOT)),
                        scene_file_ns3=str(ns3_scene),
                        summary_file_repo=str(repo_summary.relative_to(ROOT)) if repo_summary.exists() else "",
                        events_file_repo=str(repo_events.relative_to(ROOT)) if repo_events.exists() else "",
                        elapsed_wall_ms=elapsed_ms,
                        return_code=proc.returncode,
                        notes=notes,
                    )
                )

    manifest_rows = [record.__dict__ for record in records]
    write_csv(
        tables_dir / "native_run_manifest.csv",
        manifest_rows,
        [
            "scenario_name",
            "case_name",
            "seed",
            "run_id",
            "scheduler_id",
            "scheduler_name",
            "native_protocol",
            "evidence_scope",
            "status",
            "scene_file_repo",
            "scene_file_ns3",
            "summary_file_repo",
            "events_file_repo",
            "elapsed_wall_ms",
            "return_code",
            "notes",
        ],
    )
    (output / "native_execution_manifest.json").write_text(
        json.dumps(
            {
                "output_dir": str(output),
                "ns3_root": str(args.ns3_root),
                "ns3_exe": str(args.ns3_exe),
                "duration_s": args.duration,
                "period_s": args.period,
                "packet_size": args.packet_size,
                "selected_scenarios": selected_scenarios,
                "selected_schedulers": selected_schedulers,
                "runs": manifest_rows,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def classify_failure(event_code: str, reason: str, event_layer: str, within_range: str) -> str:
    code = (event_code or "").lower()
    reason_l = (reason or "").lower()
    layer = (event_layer or "").lower()
    if code == "rx":
        return ""
    if code == "tx":
        return ""
    if "route" in code or "route" in layer:
        return reason_l or "route_drop"
    if "mac" in code or "mac" in layer:
        return reason_l or "mac_deferred"
    if within_range in {"0", "false", "False"}:
        return "out_of_range"
    if "collision" in reason_l:
        return reason_l
    if "drop" in code or "drop" in reason_l:
        return reason_l or code
    return reason_l or code or "unknown"


def extract_events(args: argparse.Namespace) -> None:
    output = args.output.resolve()
    manifest = read_csv(output / "tables" / "native_run_manifest.csv")
    rows: list[dict[str, object]] = []
    for run in manifest:
        if run.get("status") != "executed" or not run.get("events_file_repo"):
            continue
        events_path = ROOT / run["events_file_repo"]
        if not events_path.exists():
            continue
        with events_path.open("r", encoding="utf-8-sig") as handle:
            events = json.load(handle)
        for index, event in enumerate(events):
            event_code = str(event.get("eventCode", ""))
            reason = str(event.get("reason", ""))
            tx_id = str(event.get("tx_id", ""))
            rx_id = str(event.get("rx_id", ""))
            sequence = str(event.get("sequence", ""))
            packet_id = f"{run['run_id']}:{tx_id}:{rx_id}:{sequence}"
            failure = classify_failure(
                event_code,
                reason,
                str(event.get("event_layer", "")),
                str(event.get("within_range", "")),
            )
            rows.append(
                {
                    "scenario_name": run["scenario_name"],
                    "case_name": run["case_name"],
                    "seed": run["seed"],
                    "run_id": run["run_id"],
                    "scheduler_id": run["scheduler_id"],
                    "scheduler_name": run["scheduler_name"],
                    "native_protocol": run["native_protocol"],
                    "evidence_scope": run["evidence_scope"],
                    "event_index": index,
                    "packet_id": packet_id,
                    "time_s": event.get("time_s", ""),
                    "tx_time_s": event.get("tx_time_s", ""),
                    "rx_time_s": event.get("rx_time_s", ""),
                    "tx_id": tx_id,
                    "rx_id": rx_id,
                    "event_code": event_code,
                    "event_layer": event.get("event_layer", ""),
                    "reason": reason,
                    "failure_reason": failure,
                    "sequence": sequence,
                    "packet_size": event.get("packet_size", ""),
                    "delay_s": event.get("delay_s", ""),
                    "snr_db": event.get("snr_db", ""),
                    "received_level_db": event.get("received_level_db", ""),
                    "within_range": event.get("within_range", ""),
                    "is_nlos": event.get("is_nlos", ""),
                }
            )
    write_csv(output / "tables" / "native_packet_event_log_normalized.csv", rows, EVENT_FIELDS)


def build_matrix(args: argparse.Namespace) -> None:
    output = args.output.resolve()
    manifest = read_csv(output / "tables" / "native_run_manifest.csv")
    events_path = output / "tables" / "native_packet_event_log_normalized.csv"
    events = read_csv(events_path) if events_path.exists() else []
    by_run: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in events:
        by_run[row["run_id"]].append(row)

    rows: list[dict[str, object]] = []
    for run in manifest:
        scheduler = SCHEDULERS[run["scheduler_id"]]
        run_events = by_run.get(run["run_id"], [])
        tx_events = [e for e in run_events if e["event_code"].lower() == "tx"]
        rx_events = [e for e in run_events if e["event_code"].lower() == "rx"]
        fail_events = [e for e in run_events if e.get("failure_reason")]
        tx_count = len(tx_events)
        rx_count = len(rx_events)
        delays = [safe_float(e.get("delay_s")) for e in rx_events]
        packet_sizes = [safe_float(e.get("packet_size"), 0.0) for e in tx_events]
        rx_sizes = [safe_float(e.get("packet_size"), 0.0) for e in rx_events]
        duration = max([safe_float(e.get("time_s"), 0.0) for e in run_events] + [args.duration])
        reason_counter = Counter(e.get("failure_reason", "") for e in fail_events)
        mac_deferred = sum(
            count
            for reason, count in reason_counter.items()
            if "mac" in reason or "tdma" in reason or "wait" in reason
        )
        slot_duration = safe_float(scheduler.get("slot_duration_s"), math.nan)
        guard = safe_float(scheduler.get("guard_s"), 0.0)
        frame = slot_duration * args.node_count if math.isfinite(slot_duration) else math.nan
        guard_total = guard * args.node_count if run["scheduler_id"] == "fixed_guard" else 0.0
        tx_airtime = sum(size * 8.0 / args.bitrate_bps for size in packet_sizes)
        row = {
            "scenario_name": run["scenario_name"],
            "case_name": run["case_name"],
            "seed": run["seed"],
            "run_id": run["run_id"],
            "scheduler_id": run["scheduler_id"],
            "scheduler_name": run["scheduler_name"],
            "native_protocol": run["native_protocol"],
            "evidence_scope": run["evidence_scope"],
            "native_run_status": run["status"],
            "tx_packets": tx_count,
            "rx_packets": rx_count,
            "delivered_packets": rx_count,
            "pdr": rx_count / tx_count if tx_count else math.nan,
            "packet_loss_ratio": 1.0 - rx_count / tx_count if tx_count else math.nan,
            "collision_drops": sum(c for r, c in reason_counter.items() if "collision" in r),
            "timing_collision_drops": sum(c for r, c in reason_counter.items() if "timing" in r),
            "same_receiver_collision_drops": sum(c for r, c in reason_counter.items() if "receiver" in r),
            "half_duplex_conflict_drops": sum(c for r, c in reason_counter.items() if "duplex" in r),
            "route_drops": sum(c for r, c in reason_counter.items() if "route" in r or "hop" in r),
            "timeout_drops": sum(c for r, c in reason_counter.items() if "timeout" in r),
            "queue_drops": sum(c for r, c in reason_counter.items() if "queue" in r),
            "channel_drops": sum(c for r, c in reason_counter.items() if "range" in r or "channel" in r or "nlos" in r),
            "mac_deferred_events": mac_deferred,
            "unknown_drops": sum(c for r, c in reason_counter.items() if r == "unknown"),
            "mean_packet_delay": mean(delays),
            "median_packet_delay": statistics.median([d for d in delays if math.isfinite(d)]) if delays else math.nan,
            "p95_packet_delay": pct(delays, 0.95),
            "p99_packet_delay": pct(delays, 0.99),
            "throughput_bps": sum(packet_sizes) * 8.0 / duration if duration > 0 else math.nan,
            "goodput_bps": sum(rx_sizes) * 8.0 / duration if duration > 0 else math.nan,
            "frame_length_mean": frame,
            "update_interval_mean": safe_float(args.period),
            "guard_overhead_mean": guard_total,
            "channel_utilization": tx_airtime / duration if duration > 0 else math.nan,
            "runtime_mean_ms": safe_float(run.get("elapsed_wall_ms")),
            "runtime_p95_ms": safe_float(run.get("elapsed_wall_ms")),
            "number_of_events": len(run_events),
            "native_ns3_packet_success_available": bool(tx_events or rx_events),
            "notes": run["notes"],
        }
        rows.append({k: compact_float(v) for k, v in row.items()})

    write_csv(output / "tables" / "native_packet_outcome_matrix.csv", rows, MATRIX_FIELDS)
    summary = summarize_matrix(rows)
    write_csv(output / "tables" / "native_packet_outcome_summary_by_scenario.csv", summary, SUMMARY_FIELDS)
    drop_rows = summarize_drops(events)
    write_csv(
        output / "tables" / "native_drop_reason_summary.csv",
        drop_rows,
        ["scenario_name", "scheduler_id", "failure_reason", "drop_count"],
    )


def summarize_matrix(rows: list[dict[str, str]]) -> list[dict[str, object]]:
    grouped: dict[tuple[str, str, str], list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        grouped[(row["scenario_name"], row["case_name"], row["scheduler_id"])].append(row)
    out: list[dict[str, object]] = []
    for (scenario, case_name, scheduler_id), group in sorted(grouped.items()):
        scheduler = SCHEDULERS[scheduler_id]
        statuses = sorted(set(row.get("native_run_status", "") for row in group))
        vals = {key: [safe_float(row.get(key)) for row in group] for key in MATRIX_FIELDS}
        out.append(
            {
                "scenario_name": scenario,
                "case_name": case_name,
                "scheduler_id": scheduler_id,
                "scheduler_name": scheduler["label"],
                "native_protocol": scheduler["native_protocol"],
                "native_run_status": "|".join(statuses),
                "number_of_runs": len(group),
                "number_of_events": sum(safe_int(row.get("number_of_events")) for row in group),
                "tx_packets_sum": sum(safe_int(row.get("tx_packets")) for row in group),
                "rx_packets_sum": sum(safe_int(row.get("rx_packets")) for row in group),
                "pdr_mean": mean(vals["pdr"]),
                "pdr_std": std(vals["pdr"]),
                "pdr_ci95": ci95(vals["pdr"]),
                "packet_loss_ratio_mean": mean(vals["packet_loss_ratio"]),
                "mean_packet_delay_mean": mean(vals["mean_packet_delay"]),
                "p95_packet_delay_mean": mean(vals["p95_packet_delay"]),
                "collision_drops_mean": mean(vals["collision_drops"]),
                "route_drops_mean": mean(vals["route_drops"]),
                "mac_deferred_events_mean": mean(vals["mac_deferred_events"]),
                "goodput_bps_mean": mean(vals["goodput_bps"]),
                "frame_length_mean_mean": mean(vals["frame_length_mean"]),
                "guard_overhead_mean_mean": mean(vals["guard_overhead_mean"]),
                "runtime_mean_ms_mean": mean(vals["runtime_mean_ms"]),
                "notes": scheduler["notes"],
            }
        )
    return [{k: compact_float(v) for k, v in row.items()} for row in out]


def summarize_drops(events: list[dict[str, str]]) -> list[dict[str, object]]:
    counts: Counter[tuple[str, str, str]] = Counter()
    for event in events:
        reason = event.get("failure_reason", "")
        if not reason:
            continue
        counts[(event["scenario_name"], event["scheduler_id"], reason)] += 1
    return [
        {
            "scenario_name": scenario,
            "scheduler_id": scheduler,
            "failure_reason": reason,
            "drop_count": count,
        }
        for (scenario, scheduler, reason), count in sorted(counts.items())
    ]


def build_docs(output: Path) -> None:
    tables = output / "tables"
    summary_path = tables / "native_packet_outcome_summary_by_scenario.csv"
    manifest_path = tables / "native_run_manifest.csv"
    summary = read_csv(summary_path) if summary_path.exists() else []
    manifest = read_csv(manifest_path) if manifest_path.exists() else []
    executed = [row for row in manifest if row.get("status") == "executed"]
    unsupported = [row for row in manifest if row.get("status") == "unsupported_native_scheduler"]
    failed = [row for row in manifest if row.get("status") == "failed"]
    link_report = build_link_level_report()

    write_text(output / "link_level_baseline_repair_report.md", link_report)
    write_text(output / "native_scheduler_interface.md", native_scheduler_interface_text())
    write_text(output / "native_no_leakage_report.md", no_leakage_text())
    write_text(output / "native_same_scenario_fairness_report.md", fairness_text(summary))
    write_text(output / "native_figure_caption_plan.md", figure_caption_text())
    write_text(output / "native_figure_quality_check.md", figure_quality_text(output))
    write_text(output / "link_quality_routing_literature_map.md", literature_map_text())
    write_text(output / "link_quality_routing_related_work_plan.md", related_work_plan_text())
    write_text(output / "ns3factory_upgrade_backport_plan.md", backport_plan_text())
    write_text(output / "native_ns3_integration_summary.md", integration_summary_text(executed, unsupported, failed))
    write_text(output / "implementation_patch_summary.md", patch_summary_text())
    write_text(output / "paper_RC_FTM_PDM_directed_risk_reframed_v4_native_packet_eval.md", manuscript_v4_text(summary))
    write_text(output / "native_complete_quality_gate_report.md", quality_gate_text(executed, unsupported, failed))
    write_text(output / "README.md", readme_text(output, executed, unsupported, failed))


def write_text(path: Path, text: str) -> None:
    ensure_dir(path.parent)
    path.write_text(text.rstrip() + "\n", encoding="utf-8", newline="\n")


def build_link_level_report() -> str:
    previous_summary = ROOT / "codex_runs" / "2026-06-18_packet_level_matrix_final_eval" / "tables" / "packet_outcome_summary_by_scenario.csv"
    new_summary = EXPERIMENT_ROOT / "results" / "ns3_replay_scheduler_comparison" / "summary.csv"
    old_rows = read_csv(previous_summary) if previous_summary.exists() else []
    new_rows = read_csv(new_summary) if new_summary.exists() else []
    old_link = [r for r in old_rows if r.get("scheduler_id") == "link_level_guard"]
    new_link = [r for r in new_rows if r.get("scheme") == "link_level" and r.get("comparison") == "full_scheduler"]
    lines = [
        "# Link-level baseline repair report",
        "",
        "## Diagnosis",
        "",
        "The previous packet matrix builder mapped `link_level_guard` to the replay scheme `link_level`, but `run_ns3_replay_scheduler_comparison.py` did not include `link_level` in `SCHEMES`. The builder therefore could not find cycle-level metrics for that baseline. Packet outcomes fell back to residual-only defaults, while frame length, guard overhead, utilization, and runtime aggregates became missing or NaN.",
        "",
        "## Repair",
        "",
        "`link_level` has been added to `SCHEMES`, and `experiments/rc_mac_closed_loop/results/ns3_replay_scheduler_comparison/cycle_metrics.csv` was regenerated. The regenerated manifest reports `cycle_metrics=20160`, including 3360 `link_level` cycle rows.",
        "",
        "## Before and after evidence",
        "",
        "| source | link-level rows | frame/guard/util status |",
        "|---|---:|---|",
        f"| previous packet summary | {len(old_link)} scenario summaries | `link_level_guard` summaries existed, but metric values inherited missing cycle fields |",
        f"| regenerated replay cycle metrics | {len(new_link)} grouped summaries | `link_level` frame length, guard overhead, utilization, delay, and compute time are present |",
        "",
        "Representative regenerated link-level full-scheduler rows:",
        "",
        "| case | topology | frame length mean (s) | guard overhead mean (s) | channel utilization | mean packet delay (s) |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for row in new_link[:8]:
        lines.append(
            "| {case} | {topology} | {frame} | {guard} | {util} | {delay} |".format(
                case=row.get("validation_case", ""),
                topology=row.get("topology", ""),
                frame=row.get("frame_length_s_mean", ""),
                guard=row.get("guard_overhead_s_mean", ""),
                util=row.get("channel_utilization_mean", ""),
                delay=row.get("mean_packet_delay_s_mean", ""),
            )
        )
    lines.extend(
        [
            "",
            "## Remaining boundary",
            "",
            "This repair fixes the replay-derived link-level baseline. It does not by itself make link-level residual guard a native NS3Factory MAC scheduler; native integration still requires a C++ scheduler API and protocol registration.",
        ]
    )
    return "\n".join(lines)


def native_scheduler_interface_text() -> str:
    return """# Native scheduler interface

The target native integration should add a schedule-producing adapter, not a
post-hoc replay scorer:

```text
NativeSchedulerAdapter.plan_frame(
    scenario_id,
    frame_start_s,
    ready_packets,
    pair_residual_history,
    mobility_state,
    link_quality_state,
    route_state
) -> FrameSchedule
```

`FrameSchedule` should contain explicit slots, guard intervals, relay decisions,
packet admission decisions, and a scheduler trace id. NS3Factory would then
consume the schedule inside the packet event loop before each transmission
attempt. The current binary cannot consume such a schedule; `MacTransmitRequest`
contains only local ready-node and peer information, and `BuildMacScheduler`
registers only `aloha`, `csma`, `tdma`, `polling`, and `no_mac`.

Minimum C++ backport points:

1. Add `drr_rafo` to `MacProtocolType`, schema enum, parser, and `MacProtocolName`.
2. Add a residual/risk state container owned by the simulation loop.
3. Add `FrameSchedule` and `NativeSchedulerAdapter` types in `protocol/`.
4. Call `plan_frame` before `MacScheduler::Evaluate` when a new frame opens.
5. Emit scheduler decision events with frame id, slot id, guard, risk score,
   relay id, and reason fields.
6. Add replay-compatibility tests proving that native event-loop decisions do
   not read future residuals.
"""


def no_leakage_text() -> str:
    return """# Native no-leakage report

The native subset executed here uses NS3Factory scene files, the NS3Factory
packet event loop, and event JSON emitted by the binary. The adapter does not
inject replay packet outcomes or future residual labels into the event log.

The unsupported DRR-RAFO variants are marked as `native_ns3_scheduler_unavailable`
instead of being substituted by replay-only outcomes. Therefore the generated
native matrix is a native built-in MAC subset, not a complete native DRR-RAFO
evaluation.

Remaining leakage risk for the future C++ backport is the residual history
boundary. The native adapter must restrict pair residual estimates to samples
available before `frame_start_s`.
"""


def fairness_text(summary: list[dict[str, str]]) -> str:
    lines = [
        "# Native same-scenario fairness report",
        "",
        "Executed native rows use identical base scene JSONs within each scenario and seed, with only the native MAC configuration changed between `nominal` and `fixed_guard`.",
        "",
        "| scenario | scheduler | runs | tx packets | rx packets | PDR mean | goodput mean (bps) |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for row in summary:
        if row.get("scheduler_id") not in {"nominal", "fixed_guard"}:
            continue
        lines.append(
            f"| {row.get('scenario_name','')} | {row.get('scheduler_id','')} | {row.get('number_of_runs','')} | {row.get('tx_packets_sum','')} | {row.get('rx_packets_sum','')} | {row.get('pdr_mean','')} | {row.get('goodput_bps_mean','')} |"
        )
    lines.extend(
        [
            "",
            "Fairness limitation: unsupported DRR-RAFO variants are not compared as native results. Their prior replay-derived packet matrix remains a separate evidence scope.",
        ]
    )
    return "\n".join(lines)


def figure_caption_text() -> str:
    return """# Native figure caption plan

- `fig_native_packet_pdr_by_scenario`: Native built-in MAC packet delivery ratio by validation scenario.
- `fig_native_drop_reason_breakdown`: Native event failure/defer reason counts.
- `fig_native_packet_delay_percentiles`: Native packet delay percentiles from NS3Factory `rx` events.
- `fig_native_timing_collision_vs_pdr_tradeoff`: Native defer/drop pressure versus PDR.
- `fig_native_guard_overhead_frame_length`: TDMA guard/frame parameter footprint.
- `fig_native_route_switch_packet_outcome`: Route/drop outcome counts by scenario and native MAC.
- `fig_native_runtime_eval`: Wall-clock runtime for native NS3Factory executions.

Each figure is exported as SVG, PDF, and PNG in both the run directory and the
paper figure mirror. Captions must state that the plots are a native built-in
MAC subset because DRR-RAFO is not yet registered as a native NS3Factory MAC.
"""


def figure_quality_text(output: Path) -> str:
    names = [
        "fig_native_packet_pdr_by_scenario",
        "fig_native_drop_reason_breakdown",
        "fig_native_packet_delay_percentiles",
        "fig_native_timing_collision_vs_pdr_tradeoff",
        "fig_native_guard_overhead_frame_length",
        "fig_native_route_switch_packet_outcome",
        "fig_native_runtime_eval",
    ]
    lines = [
        "# Native figure quality check",
        "",
        "| figure | svg | pdf | png | status |",
        "|---|---:|---:|---:|---|",
    ]
    for name in names:
        flags = []
        status = "manuscript_ready_subset"
        for ext in ("svg", "pdf", "png"):
            path = output / "figures" / f"{name}.{ext}"
            flags.append("yes" if path.exists() and path.stat().st_size > 0 else "no")
            if not path.exists() or path.stat().st_size == 0:
                status = "missing"
        lines.append(f"| {name} | {flags[0]} | {flags[1]} | {flags[2]} | {status} |")
    lines.extend(
        [
            "",
            "Style target: single IEEE-style figures, serif fonts, restrained colors, compact legends, and no multi-panel grid unless required by layout.",
        ]
    )
    return "\n".join(lines)


def literature_map_text() -> str:
    return """# Link-quality-to-routing literature map

This scan is used only to position the route/relay decision pathway. It does
not provide direct experimental comparison claims.

| theme | representative source | role for this paper |
|---|---|---|
| Geographic/depth forwarding | Yan et al., DBR, https://doi.org/10.1007/978-3-540-79549-0_7 | Shows routing decisions driven by depth progress, not pair-specific timing residual risk. |
| Vector-based forwarding | Xie et al., VBF, https://doi.org/10.1007/11502593_14 | Establishes location/geographic forwarding under sparse underwater links. |
| Opportunistic pressure routing | Noh et al., HydroCast, https://doi.org/10.1109/TMC.2015.2410764 | Connects local progress and opportunistic relay choice; useful contrast to MAC-time guard decisions. |
| Channel-aware routing | Basagni et al., CARP, https://doi.org/10.1109/INFCOMW.2012.6193515 | Direct precedent for feeding channel quality into relay selection. |
| Energy/channel-aware routing extension | Basagni et al., E-CARP, https://doi.org/10.1016/j.comcom.2015.04.018 | Shows residual energy and channel quality as routing inputs, distinct from frame-level timing risk. |
| Survey context | Coutinho et al., survey on geographic/opportunistic routing, https://pmc.ncbi.nlm.nih.gov/articles/PMC4813989/ | Broad taxonomy for why link quality, void avoidance, and relay selection are treated together. |

Positioning statement: DRR-RAFO can be described as a MAC-scheduler-side use of
pair-directed residual risk and link-quality state. The literature above uses
link or channel quality primarily for routing and relay selection; this paper
should not imply that those works solve the same frame guard allocation problem.
"""


def related_work_plan_text() -> str:
    return """# Related-work insertion plan

Add a short paragraph in related work after underwater routing protocols:

1. Introduce DBR/VBF/HydroCast as geographic or opportunistic forwarding
   baselines for underwater acoustic networks.
2. Introduce CARP and E-CARP as channel-aware routing examples that let link
   quality influence next-hop selection.
3. State the distinction: those methods improve route or relay choice, while
   DRR-RAFO uses pair-directed residual risk to allocate frame guards and
   schedule packet attempts.
4. Avoid direct superiority claims over AS-MAC, AB-MAC, CARP, HydroCast, DBR,
   or VBF unless a matched implementation and traffic model is run.
"""


def backport_plan_text() -> str:
    return """# NS3Factory upgrade backport plan

Target: make DRR-RAFO a real native NS3Factory MAC scheduler.

1. Schema and config
   - Add `drr_rafo` to `schemas/scene.schema.json`.
   - Add parser support in `src/config/config_loader.cpp`.
   - Add `MacProtocolType::kDrrRafo` in `include/ns3_factory/config/scene_config.h`.

2. Scheduler API
   - Add `FrameSchedule`, `ScheduledPacket`, `GuardDecision`, and
     `SchedulerTraceRecord` structures.
   - Add `NativeSchedulerAdapter.plan_frame(...) -> FrameSchedule`.
   - Persist pair residual history and link-quality state in the simulation
     loop, not in a post-processing script.

3. Event-loop integration
   - At frame boundaries, call `plan_frame` with only historical state.
   - Convert the returned slot into `MacTransmitDecision`.
   - Emit `scheduler_plan`, `slot_admit`, `slot_defer`, and `risk_guard`
     events to `_events.json`.

4. Tests
   - Unit-test schema parsing.
   - Unit-test no-future-residual access.
   - Compare native DRR-RAFO decisions against the replay adapter on a fixed
     trace for deterministic equivalence.
   - Add an end-to-end smoke scene with `mac.protocol=drr_rafo`.

5. Deliverable boundary
   - This repository now contains the adapter, native built-in subset evidence,
     and exact backport plan. The C++ NS3Factory project still needs the
     protocol implementation before `integrated_complete` can be claimed.
"""


def integration_summary_text(executed: list[dict[str, str]], unsupported: list[dict[str, str]], failed: list[dict[str, str]]) -> str:
    return f"""# Native NS3 integration summary

Executed native NS3Factory runs: {len(executed)}

Unsupported native scheduler rows: {len(unsupported)}

Failed native runs: {len(failed)}

The native event path is active for `nominal` and `fixed_guard` through the
existing NS3Factory `no_mac` and `tdma` schedulers. DRR-RAFO is not integrated
into the C++ packet event loop because the current NS3Factory scheduler factory
does not register a `drr_rafo`, `link_level`, `tail_only`, or `covariance_only`
MAC protocol.

Evidence scope labels:

- `native_ns3_scheduler_execution`: real NS3Factory packet event loop for
  built-in native MAC schedulers.
- `native_ns3_scheduler_unavailable`: required scheduler absent from native
  NS3Factory binary; no packet outcomes claimed.
"""


def patch_summary_text() -> str:
    return """# Implementation patch summary

- Repaired replay comparison generation by adding `link_level` to
  `run_ns3_replay_scheduler_comparison.py`.
- Added native NS3Factory evaluation tooling:
  - `run_native_ns3_drr_rafo_eval.py`
  - `extract_native_ns3_packet_events.py`
  - `build_native_packet_outcome_matrix.py`
  - `plot_native_ns3_packet_results_ieee.py`
  - shared helper `native_ns3_eval_tools.py`
- Generated native run manifest, normalized event log, outcome matrix, summary
  tables, figures, and quality-gate documentation.
- Kept unsupported DRR-RAFO native schedulers explicit instead of substituting
  replay-derived outcomes.
"""


def quality_gate_text(executed: list[dict[str, str]], unsupported: list[dict[str, str]], failed: list[dict[str, str]]) -> str:
    native_status = "not_integrated" if unsupported else "integrated_complete"
    packet_status = "partial" if executed and unsupported else ("complete" if executed else "incomplete")
    figure_status = "manuscript_ready" if executed else "debug"
    manuscript_status = "native_packet_eval_integrated" if executed else "replay_packet_eval"
    backport_status = "documented"
    blockers = []
    if unsupported:
        blockers.append("DRR-RAFO and residual-aware variants are not registered in NS3Factory BuildMacScheduler.")
    if failed:
        blockers.append("At least one native NS3Factory execution failed; inspect raw stderr logs.")
    if not blockers:
        blockers.append("No current blocker for the executed native subset.")
    return f"""# Native complete quality gate report

| gate | status |
|---|---|
| native_ns3_scheduler_status | {native_status} |
| packet_level_eval_status | {packet_status} |
| figure_quality_status | {figure_status} |
| manuscript_status | {manuscript_status} |
| backport_status | {backport_status} |

Executed native NS3Factory runs: {len(executed)}

Unsupported native scheduler records: {len(unsupported)}

Failed native runs: {len(failed)}

Blockers:

{chr(10).join(f'- {item}' for item in blockers)}

Decision: this round is a native built-in MAC subset plus a concrete backport
plan. It is not a complete native DRR-RAFO integration and should not be
presented as such.
"""


def manuscript_v4_text(summary: list[dict[str, str]]) -> str:
    lines = [
        "# RC-FTM/PDM with Directed Residual-Risk-Aware Frame Optimization: Native Packet-Evaluation Update",
        "",
        "## Claim boundary",
        "",
        "This revision separates three evidence scopes: analytical scheduler design, replay-derived packet-attempt matrix evaluation, and native NS3Factory packet-event execution. The new native execution is a built-in MAC subset because the current NS3Factory binary has no native DRR-RAFO scheduler. Therefore the paper can claim that the native event path has been exercised for the available `no_mac` and `tdma` MACs, while DRR-RAFO remains a documented backport target.",
        "",
        "## Native subset results",
        "",
        "| scenario | native MAC | runs | tx packets | rx packets | PDR mean | mean delay (s) | goodput (bps) |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summary:
        if row.get("scheduler_id") not in {"nominal", "fixed_guard"}:
            continue
        lines.append(
            f"| {row.get('scenario_name','')} | {row.get('native_protocol','')} | {row.get('number_of_runs','')} | {row.get('tx_packets_sum','')} | {row.get('rx_packets_sum','')} | {row.get('pdr_mean','')} | {row.get('mean_packet_delay_mean','')} | {row.get('goodput_bps_mean','')} |"
        )
    lines.extend(
        [
            "",
            "## How this changes the manuscript",
            "",
            "The results section should now state that native NS3Factory packet events are available for a subset of built-in MAC configurations. The DRR-RAFO packet-level advantages remain supported by the replay-derived packet-attempt matrix from the previous round, not by a completed native DRR-RAFO implementation. The native subset is still useful because it verifies the extraction, aggregation, and IEEE figure pipeline against real NS3Factory `_events.json` records.",
            "",
            "## Backport-ready integration path",
            "",
            "To upgrade this into a complete native DRR-RAFO result, NS3Factory must accept a `drr_rafo` MAC protocol and a frame-schedule object generated before packet attempts. The adapter must expose `plan_frame(...) -> FrameSchedule`, restrict residual history to pre-frame observations, and emit scheduler decision events.",
            "",
            "## Text to avoid",
            "",
            "- Do not claim direct superiority over AS-MAC, AB-MAC, CARP, DBR, VBF, or HydroCast without matched implementations.",
            "- Do not call replay-derived packet outcomes native NS3Factory outcomes.",
            "- Do not describe the native subset as field validation.",
        ]
    )
    return "\n".join(lines)


def readme_text(output: Path, executed: list[dict[str, str]], unsupported: list[dict[str, str]], failed: list[dict[str, str]]) -> str:
    return f"""# Native NS3 DRR-RAFO complete-eval run

This directory is generated for the prompt in `inferpaper/提示词.md`.

Main outputs:

- `tables/native_run_manifest.csv`
- `tables/native_packet_event_log_normalized.csv`
- `tables/native_packet_outcome_matrix.csv`
- `tables/native_packet_outcome_summary_by_scenario.csv`
- `figures/*.svg`, `figures/*.pdf`, `figures/*.png`
- `paper_RC_FTM_PDM_directed_risk_reframed_v4_native_packet_eval.md`
- `native_complete_quality_gate_report.md`

Status summary:

- Executed native NS3Factory runs: {len(executed)}
- Unsupported native scheduler records: {len(unsupported)}
- Failed native runs: {len(failed)}

The native subset executes the NS3Factory packet event loop for built-in
`no_mac` and `tdma` schedulers. DRR-RAFO remains a backport target and is not
claimed as native-complete in this run.
"""


def plot_figures(args: argparse.Namespace) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    output = args.output.resolve()
    figure_dir = ensure_dir(output / "figures")
    mirror = ensure_dir(args.mirror.resolve())
    summary_path = output / "tables" / "native_packet_outcome_summary_by_scenario.csv"
    matrix_path = output / "tables" / "native_packet_outcome_matrix.csv"
    drops_path = output / "tables" / "native_drop_reason_summary.csv"
    summary = read_csv(summary_path) if summary_path.exists() else []
    matrix = read_csv(matrix_path) if matrix_path.exists() else []
    drops = read_csv(drops_path) if drops_path.exists() else []

    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "font.size": 8,
            "axes.labelsize": 8,
            "legend.fontsize": 6.2,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "axes.linewidth": 0.7,
            "lines.linewidth": 1.05,
            "lines.markersize": 4.0,
            "figure.dpi": 300,
            "savefig.dpi": 300,
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
        }
    )

    scenarios = [s for s in SCENARIOS if any(r.get("scenario_name") == s for r in summary)]
    schedulers = [s for s in ("nominal", "fixed_guard") if any(r.get("scheduler_id") == s for r in summary)]
    labels = {"nominal": "No-MAC", "fixed_guard": "TDMA"}
    colors = {"nominal": "#0072BD", "fixed_guard": "#D95319"}
    markers = {"nominal": "o", "fixed_guard": "^"}

    def save(fig, name: str) -> None:
        for ext in ("svg", "pdf", "png"):
            path = figure_dir / f"{name}.{ext}"
            fig.savefig(path, bbox_inches="tight")
            shutil.copy2(path, mirror / path.name)
        plt.close(fig)

    def row(scenario: str, scheduler: str) -> dict[str, str]:
        return next((r for r in summary if r.get("scenario_name") == scenario and r.get("scheduler_id") == scheduler), {})

    fig, ax = plt.subplots(figsize=(3.45, 2.2))
    for scheduler in schedulers:
        ax.plot(
            range(len(scenarios)),
            [safe_float(row(s, scheduler).get("pdr_mean")) for s in scenarios],
            marker=markers[scheduler],
            color=colors[scheduler],
            markerfacecolor="white",
            label=labels[scheduler],
        )
    ax.set_xticks(range(len(scenarios)), [SCENARIOS[s]["label"] for s in scenarios], rotation=15)
    ax.set_ylabel("packet delivery ratio")
    ax.set_ylim(0.0, 1.05)
    ax.grid(True, axis="y", linewidth=0.35, alpha=0.35)
    ax.legend(frameon=True, fancybox=False, edgecolor="0.2")
    save(fig, "fig_native_packet_pdr_by_scenario")

    fig, ax = plt.subplots(figsize=(3.45, 2.2))
    names = []
    vals = []
    for drop in drops:
        names.append(f"{drop.get('scheduler_id','')}\n{drop.get('failure_reason','')[:16]}")
        vals.append(safe_float(drop.get("drop_count"), 0.0))
    if not vals:
        names = ["native subset"]
        vals = [0.0]
    ax.bar(range(len(vals)), vals, color="#7E2F8E", edgecolor="0.2", linewidth=0.35, width=0.6)
    ax.set_xticks(range(len(vals)), names, rotation=20, ha="right")
    ax.set_ylabel("events")
    ax.grid(True, axis="y", linewidth=0.35, alpha=0.35)
    save(fig, "fig_native_drop_reason_breakdown")

    fig, ax = plt.subplots(figsize=(3.45, 2.2))
    for scheduler in schedulers:
        ax.plot(
            range(len(scenarios)),
            [safe_float(row(s, scheduler).get("p95_packet_delay_mean")) for s in scenarios],
            marker=markers[scheduler],
            color=colors[scheduler],
            markerfacecolor="white",
            label=labels[scheduler],
        )
    ax.set_xticks(range(len(scenarios)), [SCENARIOS[s]["label"] for s in scenarios], rotation=15)
    ax.set_ylabel("p95 delay (s)")
    ax.grid(True, axis="y", linewidth=0.35, alpha=0.35)
    ax.legend(frameon=True, fancybox=False, edgecolor="0.2")
    save(fig, "fig_native_packet_delay_percentiles")

    fig, ax = plt.subplots(figsize=(3.45, 2.2))
    for scheduler in schedulers:
        rows = [r for r in summary if r.get("scheduler_id") == scheduler]
        x = [safe_float(r.get("mac_deferred_events_mean"), 0.0) for r in rows]
        y = [safe_float(r.get("pdr_mean")) for r in rows]
        ax.plot(x, y, linestyle="None", marker=markers[scheduler], color=colors[scheduler], markerfacecolor="white", label=labels[scheduler])
    ax.set_xlabel("MAC defer events/run")
    ax.set_ylabel("packet delivery ratio")
    ax.set_ylim(0.0, 1.05)
    ax.grid(True, linewidth=0.35, alpha=0.35)
    ax.legend(frameon=True, fancybox=False, edgecolor="0.2")
    save(fig, "fig_native_timing_collision_vs_pdr_tradeoff")

    fig, ax = plt.subplots(figsize=(3.45, 2.2))
    for scheduler in schedulers:
        rows = [r for r in summary if r.get("scheduler_id") == scheduler]
        ax.plot(
            [safe_float(r.get("frame_length_mean_mean"), 0.0) for r in rows],
            [safe_float(r.get("guard_overhead_mean_mean"), 0.0) for r in rows],
            linestyle="None",
            marker=markers[scheduler],
            color=colors[scheduler],
            markerfacecolor="white",
            label=labels[scheduler],
        )
    ax.set_xlabel("frame length (s)")
    ax.set_ylabel("guard overhead (s)")
    ax.grid(True, linewidth=0.35, alpha=0.35)
    ax.legend(frameon=True, fancybox=False, edgecolor="0.2")
    save(fig, "fig_native_guard_overhead_frame_length")

    fig, ax = plt.subplots(figsize=(3.45, 2.2))
    x_positions = []
    heights = []
    tick_labels = []
    for idx, scenario in enumerate(scenarios):
        for jdx, scheduler in enumerate(schedulers):
            r = row(scenario, scheduler)
            x_positions.append(idx * (len(schedulers) + 1) + jdx)
            heights.append(safe_float(r.get("route_drops_mean"), 0.0))
            tick_labels.append(f"{SCENARIOS[scenario]['label']}\n{labels[scheduler]}")
    ax.bar(x_positions, heights, color="#77AC30", edgecolor="0.2", linewidth=0.35, width=0.6)
    ax.set_xticks(x_positions, tick_labels, rotation=20, ha="right")
    ax.set_ylabel("route/drop events per run")
    ax.grid(True, axis="y", linewidth=0.35, alpha=0.35)
    save(fig, "fig_native_route_switch_packet_outcome")

    fig, ax = plt.subplots(figsize=(3.45, 2.2))
    for scheduler in schedulers:
        ax.plot(
            range(len(scenarios)),
            [safe_float(row(s, scheduler).get("runtime_mean_ms_mean")) for s in scenarios],
            marker=markers[scheduler],
            color=colors[scheduler],
            markerfacecolor="white",
            label=labels[scheduler],
        )
    ax.set_xticks(range(len(scenarios)), [SCENARIOS[s]["label"] for s in scenarios], rotation=15)
    ax.set_ylabel("wall runtime (ms)")
    ax.grid(True, axis="y", linewidth=0.35, alpha=0.35)
    ax.legend(frameon=True, fancybox=False, edgecolor="0.2")
    save(fig, "fig_native_runtime_eval")


def add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)


def run_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run native NS3Factory packet subset.")
    add_common(parser)
    parser.add_argument("--ns3-root", type=Path, default=DEFAULT_NS3_ROOT)
    parser.add_argument("--ns3-exe", type=Path, default=DEFAULT_NS3_EXE)
    parser.add_argument("--duration", type=float, default=300.0)
    parser.add_argument("--period", type=float, default=15.0)
    parser.add_argument("--packet-size", type=int, default=128)
    parser.add_argument("--seeds", type=int, default=3)
    parser.add_argument("--scenarios", nargs="*", choices=list(SCENARIOS), default=list(SCENARIOS))
    parser.add_argument("--schedulers", nargs="*", choices=ALL_SCHEDULERS, default=ALL_SCHEDULERS)
    return parser


def matrix_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build native packet matrix.")
    add_common(parser)
    parser.add_argument("--duration", type=float, default=300.0)
    parser.add_argument("--period", type=float, default=15.0)
    parser.add_argument("--node-count", type=int, default=8)
    parser.add_argument("--bitrate-bps", type=float, default=3070.0)
    return parser


def plot_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Plot native packet figures.")
    add_common(parser)
    parser.add_argument("--mirror", type=Path, default=DEFAULT_MIRROR)
    return parser


def docs_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate native evaluation docs.")
    add_common(parser)
    return parser
