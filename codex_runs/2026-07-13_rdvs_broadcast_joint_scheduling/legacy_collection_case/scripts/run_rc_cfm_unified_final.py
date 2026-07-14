#!/usr/bin/env python3
"""Build the unified RC-CFM evidence matrix and final paper figures."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import shutil
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_DIR = Path(__file__).resolve().parent
for path in (PROJECT_ROOT, SCRIPT_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from cascade_packet_evaluator import BellhopEvidenceGrid, evaluate_packet_frames
from collection_frame_model import (
    METHODS,
    CollectionSchedule,
    build_collection_schedule,
    control_overhead_s,
    exact_rdvs_schedule,
)
from mechanism_fair_cascade import (
    CASE_BY_ID,
    HISTORY_LIMIT,
    MECHANISM_CASES,
    PACKET_DURATION_S,
    PACKET_SIZE_BYTES,
    nominal_links,
    residual_trace,
    source_snr_bounds,
)


RUN_ROOT = PROJECT_ROOT / "codex_runs" / "2026-07-13_rc_cfm_unified_final"
SOURCE_DIR = RUN_ROOT / "source_inputs"
FIGURE_DIR = RUN_ROOT / "figures"
SUPPORT_DIR = RUN_ROOT / "supporting_figures"
DATA_DIR = RUN_ROOT / "data"
REPORT_DIR = RUN_ROOT / "reports"
ARRIVALS_JSON = SOURCE_DIR / "bellhop" / "woa23_april_18n150e_native_arrivals.json"

NODE_COUNTS = [5, 10, 15, 20, 25, 30, 35, 40, 45, 50]
FIXED_NODE_COUNT = 12
SEEDS = [8101, 8201, 8301, 8401, 8501]
EPSILON_VALUES = [0.005, 0.01, 0.02, 0.03, 0.05, 0.08, 0.10]
RISK_LIMIT = 0.02
SCALE_FRAMES = 24
ENV_FRAMES = 60
CALIBRATION_FRAMES = 48
ABLATION_FRAMES = 60
REFRESH_FRAMES = 4
FIXED_TDMA_GUARD_S = 0.010
VARIANTS = (
    "full",
    "no differential residual",
    "no variable slot",
    "no residual-aware order",
    "no receive-window extension",
)

COLORS = {
    "ALOHA": "#0072BD",
    "Fixed-TDMA": "#EDB120",
    "Det-VS": "#77AC30",
    "NSPP-MAC": "#A23E9A",
    "RDVS-MAC": "#D95319",
}
MARKERS = {
    "ALOHA": "D",
    "Fixed-TDMA": "o",
    "Det-VS": "s",
    "NSPP-MAC": "P",
    "RDVS-MAC": "^",
}
FIGURE_STEMS = {
    3: "fig3_epsilon_calibration",
    4: "fig4_network_scale_reliable_throughput",
    5: "fig5_network_scale_receiver_side_overlap",
    6: "fig6_network_scale_update_interval",
    7: "fig7_network_scale_interruption_rate",
    8: "fig8_environment_reliable_throughput",
    9: "fig9_environment_receiver_side_overlap",
    10: "fig10_environment_update_interval",
    11: "fig11_environment_interruption_rate",
    12: "fig12_slot_schedule_ablation",
    13: "fig13_order_optimality_runtime",
    14: "fig14_dynamic_resilience",
}
METRICS = (
    "mean_pairwise_overlap_probability",
    "packet_interruption_rate",
    "original_delivery",
    "update_interval_s",
    "reliable_throughput_bps",
    "frame_interrupted",
    "collision_drop_rate",
    "low_sinr_drop_rate",
    "per_drop_rate",
    "capture_success_rate",
    "mean_state_age_frames",
    "p95_state_age_frames",
    "scheduler_runtime_ms",
    "predicted_completion_s",
)


def configure_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "DejaVu Serif"],
            "font.size": 7.0,
            "axes.linewidth": 0.65,
            "xtick.direction": "in",
            "ytick.direction": "in",
            "xtick.top": True,
            "ytick.right": True,
            "legend.fancybox": False,
            "legend.framealpha": 0.92,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


def ensure_dirs() -> None:
    for directory in (FIGURE_DIR, SUPPORT_DIR, DATA_DIR, REPORT_DIR):
        directory.mkdir(parents=True, exist_ok=True)
    if not ARRIVALS_JSON.exists():
        raise FileNotFoundError(f"Missing immutable Bellhop input: {ARRIVALS_JSON}")


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def save_figure(fig: plt.Figure, stem: str, supporting: bool = False) -> None:
    directory = SUPPORT_DIR if supporting else FIGURE_DIR
    for suffix in ("pdf", "svg", "png"):
        kwargs: dict[str, Any] = {"bbox_inches": "tight", "pad_inches": 0.02}
        if suffix == "png":
            kwargs["dpi"] = 600
        fig.savefig(directory / f"{stem}.{suffix}", **kwargs)
    plt.close(fig)


def window_extensions(links, case) -> np.ndarray:
    spreads = np.asarray([link.multipath_spread_s for link in links], dtype=float)
    common = float(np.quantile(spreads, 0.75))
    controlled = float(case.multipath_excess_delay_spread)
    return np.maximum(0.0, spreads - common) + controlled


def schedule_packet_duration(links) -> float:
    spreads = np.asarray([link.multipath_spread_s for link in links], dtype=float)
    return float(PACKET_DURATION_S + np.quantile(spreads, 0.75))


def aggregate_frame_rows(frame_rows: list[dict[str, Any]]) -> dict[str, float]:
    return {
        metric: float(np.mean([float(row[metric]) for row in frame_rows]))
        for metric in METRICS
    }


def evaluate_fixed_calibration_case(
    *,
    grid: BellhopEvidenceGrid,
    case,
    node_count: int,
    seed: int,
    frames: int,
    epsilon: float,
) -> dict[str, Any]:
    """Batch-settle held-out frames under one calibration schedule."""

    links, tau = nominal_links(grid, node_count)
    trace = residual_trace(case, links, HISTORY_LIMIT + frames, seed)
    history = trace[:HISTORY_LIMIT]
    truth = trace[HISTORY_LIMIT:]
    extensions = window_extensions(links, case)
    duration = schedule_packet_duration(links)
    decision = build_collection_schedule(
        method="RDVS-MAC",
        history=history,
        tau_s=tau,
        packet_duration_s=duration,
        epsilon=epsilon,
        window_extension_s=extensions,
        fixed_guard_s=FIXED_TDMA_GUARD_S,
        seed=seed,
    )
    metrics, _ = evaluate_packet_frames(
        method="RDVS-MAC",
        starts_for_frame=lambda _frame: decision.starts_s,
        true_residuals_s=truth,
        nominal_delays_s=tau,
        links=links,
        condition=case.evaluator_condition(),
        evidence_snr_bounds_db=source_snr_bounds(),
        packet_duration_s=PACKET_DURATION_S,
        packet_size_bytes=PACKET_SIZE_BYTES,
        control_overhead_s=control_overhead_s("RDVS-MAC", node_count),
        seed=seed,
        collect_event_rows=False,
    )
    return {
        "case": case.case_id,
        "case_label": case.label,
        "method": "RDVS-MAC",
        "node_count": node_count,
        "seed": seed,
        "frames": frames,
        "epsilon": epsilon,
        "variant": "full",
        **metrics.__dict__,
        "mean_state_age_frames": 0.0,
        "p95_state_age_frames": 0.0,
        "scheduler_runtime_ms": decision.runtime_ms,
        "predicted_completion_s": decision.predicted_completion_s,
    }


def evaluate_case(
    *,
    grid: BellhopEvidenceGrid,
    case,
    method: str,
    node_count: int,
    seed: int,
    frames: int,
    epsilon: float,
    variant: str = "full",
    feedback: bool = True,
    stale_after_frame: int | None = None,
    collect_frames: bool = False,
    refresh_frames: int = REFRESH_FRAMES,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    links, tau = nominal_links(grid, node_count)
    trace = residual_trace(case, links, HISTORY_LIMIT + frames, seed)
    history = trace[:HISTORY_LIMIT].copy()
    truth = trace[HISTORY_LIMIT:]
    extensions = window_extensions(links, case)
    duration = schedule_packet_duration(links)
    state_age = np.zeros(node_count, dtype=int)
    last_observed = history[-1].copy()
    rows: list[dict[str, Any]] = []
    decision: CollectionSchedule | None = None
    for frame_index, residual in enumerate(truth):
        if decision is None or frame_index % refresh_frames == 0:
            decision = build_collection_schedule(
                method=method,
                history=history,
                tau_s=tau,
                packet_duration_s=duration,
                epsilon=epsilon,
                window_extension_s=extensions,
                fixed_guard_s=FIXED_TDMA_GUARD_S,
                seed=seed + 101 * frame_index,
                variant=variant,
            )
        metrics, events = evaluate_packet_frames(
            method=method,
            starts_for_frame=lambda _frame, starts=decision.starts_s: starts,
            true_residuals_s=residual.reshape(1, -1),
            nominal_delays_s=tau,
            links=links,
            condition=case.evaluator_condition(),
            evidence_snr_bounds_db=source_snr_bounds(),
            packet_duration_s=PACKET_DURATION_S,
            packet_size_bytes=PACKET_SIZE_BYTES,
            control_overhead_s=control_overhead_s(method, node_count),
            seed=seed + frame_index * 17,
            collect_event_rows=True,
        )
        delivered = np.zeros(node_count, dtype=bool)
        for event in events:
            delivered[int(event["tx_id"]) - 1] = bool(event["success"])
        stale = stale_after_frame is not None and frame_index >= stale_after_frame
        if feedback and not stale:
            observed = np.where(delivered, residual, last_observed)
            state_age = np.where(delivered, 0, state_age + 1)
            last_observed = observed.copy()
            history = np.vstack([history, observed.reshape(1, -1)])[-HISTORY_LIMIT:]
        elif stale:
            state_age += 1
        else:
            history = np.vstack([history, residual.reshape(1, -1)])[-HISTORY_LIMIT:]
            state_age[:] = 0
        rows.append(
            {
                "case": case.case_id,
                "method": method,
                "node_count": node_count,
                "seed": seed,
                "frame_index": frame_index,
                "epsilon": epsilon,
                "variant": variant,
                **metrics.__dict__,
                "mean_state_age_frames": float(np.mean(state_age)),
                "p95_state_age_frames": float(np.quantile(state_age, 0.95)),
                "scheduler_runtime_ms": decision.runtime_ms,
                "predicted_completion_s": decision.predicted_completion_s,
            }
        )
    summary = {
        "case": case.case_id,
        "case_label": case.label,
        "method": method,
        "node_count": node_count,
        "seed": seed,
        "frames": frames,
        "epsilon": epsilon,
        "variant": variant,
        **aggregate_frame_rows(rows),
    }
    return summary, rows if collect_frames else []


def summarize_runs(rows: list[dict[str, Any]], group_keys: list[str]) -> list[dict[str, Any]]:
    groups: dict[tuple[Any, ...], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[tuple(row[key] for key in group_keys)].append(row)
    output: list[dict[str, Any]] = []
    for key, subset in groups.items():
        item = dict(zip(group_keys, key))
        for metric in METRICS:
            values = np.asarray([float(row[metric]) for row in subset])
            item[metric] = float(np.mean(values))
            item[f"{metric}_ci95"] = (
                float(2.776 * np.std(values, ddof=1) / math.sqrt(len(values)))
                if len(values) == 5
                else float(1.96 * np.std(values, ddof=1) / math.sqrt(len(values)))
                if len(values) > 1
                else 0.0
            )
        output.append(item)
    return output


def run_calibration(grid: BellhopEvidenceGrid, seeds: list[int], frames: int) -> float:
    runs: list[dict[str, Any]] = []
    for epsilon in EPSILON_VALUES:
        for case_index, case in enumerate(MECHANISM_CASES):
            for seed in seeds:
                row = evaluate_fixed_calibration_case(
                    grid=grid,
                    case=case,
                    node_count=FIXED_NODE_COUNT,
                    seed=seed + 97 * case_index,
                    frames=frames,
                    epsilon=epsilon,
                )
                runs.append(row)
        print(f"[RC-CFM] Fig.3 epsilon={epsilon:.3f}", flush=True)
    by_case = summarize_runs(runs, ["epsilon", "case", "method"])
    pareto: list[dict[str, Any]] = []
    for epsilon in EPSILON_VALUES:
        selected = [row for row in by_case if float(row["epsilon"]) == epsilon]
        raw = [row for row in runs if float(row["epsilon"]) == epsilon]
        pareto.append(
            {
                "epsilon": epsilon,
                "average_update_interval_s": float(np.mean([row["update_interval_s"] for row in raw])),
                "worst_case_mean_pairwise_overlap_probability": max(row["mean_pairwise_overlap_probability"] for row in selected),
                "average_reliable_throughput_bps": float(np.mean([row["reliable_throughput_bps"] for row in raw])),
            }
        )
    feasible = [row for row in pareto if row["worst_case_mean_pairwise_overlap_probability"] <= RISK_LIMIT]
    epsilon_star = float(min(feasible, key=lambda row: row["average_update_interval_s"])["epsilon"]) if feasible else float(min(pareto, key=lambda row: row["worst_case_mean_pairwise_overlap_probability"])["epsilon"])
    write_csv(DATA_DIR / "fig3_calibration_runs.csv", runs)
    write_csv(DATA_DIR / "fig3_calibration_by_case.csv", by_case)
    write_csv(DATA_DIR / "fig3_calibration_pareto.csv", pareto)
    fig, ax = plt.subplots(figsize=(3.48, 2.36))
    x = [row["average_update_interval_s"] for row in pareto]
    y = [row["worst_case_mean_pairwise_overlap_probability"] for row in pareto]
    ax.plot(x, y, color=COLORS["RDVS-MAC"], marker="o", linewidth=1.25, markersize=3.8)
    for row in pareto:
        ax.annotate(f'{row["epsilon"]:.3f}'.rstrip("0"), (row["average_update_interval_s"], row["worst_case_mean_pairwise_overlap_probability"]), xytext=(3, 3), textcoords="offset points", fontsize=5.3)
    chosen = next(row for row in pareto if row["epsilon"] == epsilon_star)
    ax.scatter([chosen["average_update_interval_s"]], [chosen["worst_case_mean_pairwise_overlap_probability"]], marker="*", s=58, color=COLORS["RDVS-MAC"], edgecolor="black", linewidth=0.45, zorder=5, label=rf"$\epsilon^\star={epsilon_star:.3f}$")
    ax.set_xlabel("Average collection interval (s)")
    ax.set_ylabel("Worst-case pairwise overlap")
    ax.grid(True, color="#D0D0D0", linewidth=0.4, alpha=0.7)
    ax.legend(loc="best", fontsize=5.4)
    fig.tight_layout(pad=0.32)
    save_figure(fig, FIGURE_STEMS[3])
    return epsilon_star


def plot_metric(summary: list[dict[str, Any]], *, x_key: str, x_values: list[Any], metric: str, ylabel: str, stem: str, scale: float = 1.0, log_y: bool = False, legend_loc: str = "best") -> None:
    lookup = {(row[x_key], row["method"]): row for row in summary}
    fig, ax = plt.subplots(figsize=(3.48, 2.28))
    x = np.arange(len(x_values)) if x_key == "case" else np.asarray(x_values)
    for method in METHODS:
        values = [float(lookup[(value, method)][metric]) * scale for value in x_values]
        errors = [float(lookup[(value, method)][f"{metric}_ci95"]) * scale for value in x_values]
        ax.errorbar(x, values, yerr=errors, color=COLORS[method], marker=MARKERS[method], linewidth=1.38 if method == "RDVS-MAC" else 1.12, markersize=4.1 if method == "RDVS-MAC" else 3.6, capsize=1.3, label=method)
    if x_key == "case":
        ax.set_xticks(x)
        ax.set_xticklabels(x_values)
        ax.set_xlabel("Propagation mechanism")
    else:
        ax.set_xticks(x_values)
        ax.set_xlabel("Node number")
    if log_y:
        ax.set_yscale("log")
    ax.set_ylabel(ylabel)
    ax.grid(True, color="#D0D0D0", linewidth=0.4, alpha=0.7)
    ax.legend(loc=legend_loc, fontsize=5.0, ncol=2, handlelength=1.25, columnspacing=0.55, borderpad=0.25)
    fig.tight_layout(pad=0.28)
    save_figure(fig, stem)


def run_main_matrix(grid: BellhopEvidenceGrid, seeds: list[int], scale_frames: int, env_frames: int, epsilon: float) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    scale_runs: list[dict[str, Any]] = []
    for node_count in NODE_COUNTS:
        for case_index, case in enumerate(MECHANISM_CASES):
            for method in METHODS:
                for seed in seeds:
                    row, _ = evaluate_case(grid=grid, case=case, method=method, node_count=node_count, seed=seed + 101 * case_index, frames=scale_frames, epsilon=epsilon, feedback=False)
                    row["replicate_id"] = seed
                    scale_runs.append(row)
        print(f"[RC-CFM] scale N={node_count}", flush=True)
    scale_case_summary = summarize_runs(scale_runs, ["node_count", "case", "method"])
    scale_summary = summarize_runs(scale_case_summary, ["node_count", "method"])
    env_runs: list[dict[str, Any]] = []
    for case_index, case in enumerate(MECHANISM_CASES):
        for method in METHODS:
            for seed in seeds:
                row, _ = evaluate_case(grid=grid, case=case, method=method, node_count=FIXED_NODE_COUNT, seed=seed + 211 * case_index, frames=env_frames, epsilon=epsilon, feedback=False)
                row["replicate_id"] = seed
                env_runs.append(row)
        print(f"[RC-CFM] environment {case.case_id}", flush=True)
    env_summary = summarize_runs(env_runs, ["case", "method"])
    write_csv(DATA_DIR / "network_scale_runs.csv", scale_runs)
    write_csv(DATA_DIR / "network_scale_by_case.csv", scale_case_summary)
    write_csv(DATA_DIR / "network_scale_summary.csv", scale_summary)
    write_csv(DATA_DIR / "environment_runs.csv", env_runs)
    write_csv(DATA_DIR / "environment_summary.csv", env_summary)
    specs = [
        (4, "reliable_throughput_bps", "Reliable throughput (kb/s)", 0.001, False, "upper right"),
        (5, "mean_pairwise_overlap_probability", "Mean pairwise overlap", 1.0, True, "upper left"),
        (6, "update_interval_s", "Collection interval (s)", 1.0, False, "upper left"),
        (7, "packet_interruption_rate", "Packet interruption rate", 1.0, False, "upper left"),
    ]
    for number, metric, ylabel, scale, log_y, loc in specs:
        plot_metric(scale_summary, x_key="node_count", x_values=NODE_COUNTS, metric=metric, ylabel=ylabel, stem=FIGURE_STEMS[number], scale=scale, log_y=log_y, legend_loc=loc)
    for number, metric, ylabel, scale, log_y, loc in [(8, *specs[0][1:]), (9, *specs[1][1:]), (10, *specs[2][1:]), (11, *specs[3][1:])]:
        plot_metric(env_summary, x_key="case", x_values=[case.case_id for case in MECHANISM_CASES], metric=metric, ylabel=ylabel, stem=FIGURE_STEMS[number], scale=scale, log_y=log_y, legend_loc=loc)
    return scale_summary, env_summary


def run_ablation(grid: BellhopEvidenceGrid, seeds: list[int], frames: int, epsilon: float) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    for variant in VARIANTS:
        for case_index, case in enumerate(MECHANISM_CASES):
            for seed in seeds:
                row, _ = evaluate_case(grid=grid, case=case, method="RDVS-MAC", node_count=FIXED_NODE_COUNT, seed=seed + 307 * case_index, frames=frames, epsilon=epsilon, variant=variant, feedback=False)
                row["replicate_id"] = seed
                runs.append(row)
        print(f"[RC-CFM] ablation {variant}", flush=True)
    relative: list[dict[str, Any]] = []
    lookup = {(row["case"], row["replicate_id"], row["variant"]): row for row in runs}
    for case in [item.case_id for item in MECHANISM_CASES]:
        for seed in seeds:
            full = lookup[(case, seed, "full")]
            for variant in VARIANTS[1:]:
                row = lookup[(case, seed, variant)]
                relative.append({"case": case, "seed": seed, "variant": variant, "overlap_ratio_to_full": row["mean_pairwise_overlap_probability"] / max(full["mean_pairwise_overlap_probability"], 1e-9), "collection_interval_change_pct": 100.0 * (row["update_interval_s"] / full["update_interval_s"] - 1.0), "throughput_change_pct": 100.0 * (row["reliable_throughput_bps"] / full["reliable_throughput_bps"] - 1.0)})
    summary: list[dict[str, Any]] = []
    for variant in VARIANTS[1:]:
        subset = [row for row in relative if row["variant"] == variant]
        item: dict[str, Any] = {"variant": variant}
        for metric in ("overlap_ratio_to_full", "collection_interval_change_pct", "throughput_change_pct"):
            values = np.asarray([np.mean([row[metric] for row in subset if row["seed"] == seed]) for seed in seeds])
            item[metric] = float(np.mean(values))
            item[f"{metric}_ci95"] = float(2.776 * np.std(values, ddof=1) / math.sqrt(len(values))) if len(values) == 5 else 0.0
        summary.append(item)
    write_csv(DATA_DIR / "fig12_ablation_runs.csv", runs)
    write_csv(DATA_DIR / "fig12_ablation_relative.csv", relative)
    write_csv(DATA_DIR / "fig12_ablation_summary.csv", summary)
    labels = ["No DR", "No VS", "No RO", "No RW"]
    colors = ["#4D4D4D", "#77AC30", "#0072BD", "#A23E9A"]
    fig, axes = plt.subplots(1, 3, figsize=(7.15, 2.35))
    for axis, metric, ylabel, reference in zip(axes, ("overlap_ratio_to_full", "collection_interval_change_pct", "throughput_change_pct"), ("Overlap ratio to full", "Collection-interval change (%)", "Throughput change (%)"), (1.0, 0.0, 0.0)):
        values = [row[metric] for row in summary]
        errors = [row[f"{metric}_ci95"] for row in summary]
        axis.bar(np.arange(4), values, yerr=errors, color=colors, edgecolor="black", linewidth=0.45, capsize=2.0)
        axis.axhline(reference, color="0.30", linewidth=0.75, linestyle="--")
        axis.set_xticks(np.arange(4))
        axis.set_xticklabels(labels)
        axis.set_ylabel(ylabel)
        axis.grid(True, axis="y", color="#D0D0D0", linewidth=0.4, alpha=0.7)
    fig.tight_layout(pad=0.35, w_pad=0.75)
    save_figure(fig, FIGURE_STEMS[12])
    return summary


def run_order_validation(grid: BellhopEvidenceGrid, epsilon: float, quick: bool) -> list[dict[str, Any]]:
    case = CASE_BY_ID["E4"]
    exact_nodes = [5, 6] if quick else [5, 6, 7]
    runtime_nodes = [5, 10, 20] if quick else NODE_COUNTS
    validation_seeds = [17101] if quick else [17101, 17201, 17301]
    rows: list[dict[str, Any]] = []
    for node_count in sorted(set(exact_nodes + runtime_nodes)):
        links, tau = nominal_links(grid, node_count)
        extensions = window_extensions(links, case)
        duration = schedule_packet_duration(links)
        for seed in validation_seeds:
            history = residual_trace(case, links, HISTORY_LIMIT, seed)
            heuristic = build_collection_schedule(method="RDVS-MAC", history=history, tau_s=tau, packet_duration_s=duration, epsilon=epsilon, window_extension_s=extensions, fixed_guard_s=FIXED_TDMA_GUARD_S, seed=seed)
            item = {"node_count": node_count, "seed": seed, "heuristic_completion_s": heuristic.predicted_completion_s, "heuristic_runtime_ms": heuristic.runtime_ms, "heuristic_candidate_count": heuristic.candidate_count, "exact_completion_s": "", "exact_runtime_ms": "", "optimality_gap_pct": ""}
            if node_count in exact_nodes:
                exact = exact_rdvs_schedule(history=history, tau_s=tau, packet_duration_s=duration, epsilon=epsilon, window_extension_s=extensions)
                item.update({"exact_completion_s": exact.predicted_completion_s, "exact_runtime_ms": exact.runtime_ms, "optimality_gap_pct": 100.0 * (heuristic.predicted_completion_s / exact.predicted_completion_s - 1.0)})
            rows.append(item)
        print(f"[RC-CFM] order validation N={node_count}", flush=True)
    write_csv(DATA_DIR / "fig13_order_optimality_runtime.csv", rows)
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.35))
    for node_count in exact_nodes:
        subset = [row for row in rows if row["node_count"] == node_count]
        values = [float(row["optimality_gap_pct"]) for row in subset]
        axes[0].errorbar(node_count, np.mean(values), yerr=1.96 * np.std(values, ddof=1) / math.sqrt(len(values)) if len(values) > 1 else 0.0, color=COLORS["RDVS-MAC"], marker=MARKERS["RDVS-MAC"], capsize=2.0)
    axes[0].set_xlabel("Node number")
    axes[0].set_ylabel("Optimality gap (%)")
    axes[0].set_ylim(bottom=0.0)
    axes[0].grid(True, color="#D0D0D0", linewidth=0.4, alpha=0.7)
    heuristic_x = []
    heuristic_y = []
    exact_x = []
    exact_y = []
    for node_count in runtime_nodes:
        subset = [row for row in rows if row["node_count"] == node_count]
        heuristic_x.append(node_count)
        heuristic_y.append(np.mean([float(row["heuristic_runtime_ms"]) for row in subset]))
    for node_count in exact_nodes:
        subset = [row for row in rows if row["node_count"] == node_count]
        exact_values = [float(row["exact_runtime_ms"]) for row in subset if row["exact_runtime_ms"] != ""]
        if exact_values:
            exact_x.append(node_count)
            exact_y.append(np.mean(exact_values))
    axes[1].plot(heuristic_x, heuristic_y, color=COLORS["RDVS-MAC"], marker=MARKERS["RDVS-MAC"], label="RDVS heuristic")
    if exact_x:
        axes[1].plot(exact_x, exact_y, color="#4D4D4D", marker="o", linestyle="--", label="Exact enumeration")
    axes[1].set_yscale("log")
    axes[1].set_xlabel("Node number")
    axes[1].set_ylabel("Scheduler runtime (ms)")
    axes[1].grid(True, color="#D0D0D0", linewidth=0.4, alpha=0.7)
    axes[1].legend(loc="best", fontsize=5.4)
    fig.tight_layout(pad=0.35, w_pad=0.8)
    save_figure(fig, FIGURE_STEMS[13])
    return rows


def run_dynamic(grid: BellhopEvidenceGrid, seeds: list[int], epsilon: float, frames_per_case: int) -> list[dict[str, Any]]:
    methods = ["Fixed-TDMA", "Det-VS", "NSPP-MAC", "RDVS-MAC"]
    rows: list[dict[str, Any]] = []
    for method in methods:
        for seed in seeds:
            links, tau = nominal_links(grid, FIXED_NODE_COUNT)
            initial_case = MECHANISM_CASES[0]
            history = residual_trace(initial_case, links, HISTORY_LIMIT, seed).copy()
            last_observed = history[-1].copy()
            state_age = np.zeros(FIXED_NODE_COUNT, dtype=int)
            state_age_s = np.zeros(FIXED_NODE_COUNT, dtype=float)
            duration = schedule_packet_duration(links)
            offset = 0
            for case_index, case in enumerate(MECHANISM_CASES):
                truth = residual_trace(
                    case, links, frames_per_case, seed + 401 * case_index
                )
                extensions = window_extensions(links, case)
                decision: CollectionSchedule | None = None
                for frame_index, residual in enumerate(truth):
                    sequence_frame = offset + frame_index
                    if decision is None or frame_index % REFRESH_FRAMES == 0:
                        decision = build_collection_schedule(
                            method=method,
                            history=history,
                            tau_s=tau,
                            packet_duration_s=duration,
                            epsilon=epsilon,
                            window_extension_s=extensions,
                            fixed_guard_s=FIXED_TDMA_GUARD_S,
                            seed=seed + 101 * sequence_frame,
                        )
                    metrics, events = evaluate_packet_frames(
                        method=method,
                        starts_for_frame=lambda _frame, starts=decision.starts_s: starts,
                        true_residuals_s=residual.reshape(1, -1),
                        nominal_delays_s=tau,
                        links=links,
                        condition=case.evaluator_condition(),
                        evidence_snr_bounds_db=source_snr_bounds(),
                        packet_duration_s=PACKET_DURATION_S,
                        packet_size_bytes=PACKET_SIZE_BYTES,
                        control_overhead_s=control_overhead_s(method, FIXED_NODE_COUNT),
                        seed=seed + 17 * sequence_frame,
                        collect_event_rows=True,
                    )
                    delivered = np.zeros(FIXED_NODE_COUNT, dtype=bool)
                    for event in events:
                        delivered[int(event["tx_id"]) - 1] = bool(event["success"])
                    observed = np.where(delivered, residual, last_observed)
                    state_age = np.where(delivered, 0, state_age + 1)
                    interval_s = float(metrics.update_interval_s)
                    state_age_s = np.where(
                        delivered, interval_s, state_age_s + interval_s
                    )
                    last_observed = observed.copy()
                    history = np.vstack([history, observed.reshape(1, -1)])[-HISTORY_LIMIT:]
                    rows.append(
                        {
                            "case": case.case_id,
                            "method": method,
                            "node_count": FIXED_NODE_COUNT,
                            "seed": seed,
                            "frame_index": frame_index,
                            "sequence_frame": sequence_frame,
                            "epsilon": epsilon,
                            "variant": "full",
                            **metrics.__dict__,
                            "mean_state_age_frames": float(np.mean(state_age)),
                            "p95_state_age_frames": float(np.quantile(state_age, 0.95)),
                            "mean_state_age_s": float(np.mean(state_age_s)),
                            "p95_state_age_s": float(np.quantile(state_age_s, 0.95)),
                            "scheduler_runtime_ms": decision.runtime_ms,
                            "predicted_completion_s": decision.predicted_completion_s,
                        }
                    )
                offset += frames_per_case
        print(f"[RC-CFM] dynamic {method}", flush=True)
    write_csv(DATA_DIR / "fig14_dynamic_frames.csv", rows)
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.35))
    window = 5
    for method in methods:
        per_frame = []
        for frame in sorted({int(row["sequence_frame"]) for row in rows}):
            subset = [row for row in rows if row["method"] == method and int(row["sequence_frame"]) == frame]
            per_frame.append((frame, np.mean([float(row["packet_interruption_rate"]) for row in subset]), np.mean([float(row["mean_state_age_s"]) for row in subset])))
        x = np.asarray([value[0] for value in per_frame])
        interrupt = np.asarray([value[1] for value in per_frame])
        aoi = np.asarray([value[2] for value in per_frame])
        rolling = np.convolve(interrupt, np.ones(window) / window, mode="same")
        axes[0].plot(x, rolling, color=COLORS[method], marker=MARKERS[method], markevery=max(1, len(x) // 8), linewidth=1.1, markersize=3.2, label=method)
        axes[1].plot(x, aoi, color=COLORS[method], marker=MARKERS[method], markevery=max(1, len(x) // 8), linewidth=1.1, markersize=3.2)
        miss_runs: list[float] = []
        for seed in seeds:
            sequence = [row for row in rows if row["method"] == method and row["seed"] == seed]
            current = 0.0
            for row in sequence:
                flag = float(row["packet_interruption_rate"]) > 0
                if flag:
                    current += float(row["update_interval_s"])
                elif current:
                    miss_runs.append(current)
                    current = 0.0
            if current:
                miss_runs.append(current)
        support = np.linspace(0.0, max(miss_runs + [1.0]), 80)
        ccdf = [np.mean(np.asarray(miss_runs) >= value) if miss_runs else 0.0 for value in support]
        axes[2].plot(support, ccdf, color=COLORS[method], linewidth=1.1, label=method)
    for boundary in range(frames_per_case, frames_per_case * len(MECHANISM_CASES), frames_per_case):
        axes[0].axvline(boundary - 0.5, color="0.65", linewidth=0.5)
        axes[1].axvline(boundary - 0.5, color="0.65", linewidth=0.5)
    axes[0].set_xlabel("E1-E6 sequence frame")
    axes[0].set_ylabel("Rolling interruption")
    axes[1].set_xlabel("E1-E6 sequence frame")
    axes[1].set_ylabel("Mean state age (s)")
    axes[2].set_xlabel("Interruption-burst duration (s)")
    axes[2].set_ylabel("CCDF")
    axes[0].legend(loc="upper left", fontsize=4.9, ncol=2)
    for axis in axes:
        axis.grid(True, color="#D0D0D0", linewidth=0.4, alpha=0.7)
    fig.tight_layout(pad=0.35, w_pad=0.7)
    save_figure(fig, FIGURE_STEMS[14])
    return rows


def run_e7(grid: BellhopEvidenceGrid, seeds: list[int], epsilon: float, quick: bool) -> list[dict[str, Any]]:
    blackout_lengths = [0, 15, 30] if quick else [0, 15, 30, 45, 60]
    case = CASE_BY_ID["E5"]
    rows: list[dict[str, Any]] = []
    for method in METHODS:
        for blackout in blackout_lengths:
            for seed in seeds:
                frames = max(24, blackout + 12)
                fresh, _ = evaluate_case(grid=grid, case=case, method=method, node_count=FIXED_NODE_COUNT, seed=seed, frames=frames, epsilon=epsilon, feedback=True)
                stale, _ = evaluate_case(grid=grid, case=case, method=method, node_count=FIXED_NODE_COUNT, seed=seed, frames=frames, epsilon=epsilon, feedback=True, stale_after_frame=max(0, frames - blackout) if blackout else None)
                rows.append({"method": method, "blackout_frames": blackout, "seed": seed, "incremental_overlap_pp": 100.0 * (stale["mean_pairwise_overlap_probability"] - fresh["mean_pairwise_overlap_probability"]), "incremental_interruption_pp": 100.0 * (stale["packet_interruption_rate"] - fresh["packet_interruption_rate"])})
    write_csv(DATA_DIR / "fig_e7_control_state_fairness.csv", rows)
    fig, ax = plt.subplots(figsize=(3.48, 2.28))
    for method in METHODS:
        values = [np.mean([row["incremental_interruption_pp"] for row in rows if row["method"] == method and row["blackout_frames"] == length]) for length in blackout_lengths]
        ax.plot(blackout_lengths, values, color=COLORS[method], marker=MARKERS[method], linewidth=1.15, markersize=3.7, label=method)
    ax.set_xlabel("Control-state blackout (frames)")
    ax.set_ylabel("Incremental interruption (pp)")
    ax.grid(True, color="#D0D0D0", linewidth=0.4, alpha=0.7)
    ax.legend(loc="best", fontsize=4.9, ncol=2)
    fig.tight_layout(pad=0.3)
    save_figure(fig, "fig_e7_control_state_fairness", supporting=True)
    return rows


def write_reports(epsilon: float, scale: list[dict[str, Any]], environment: list[dict[str, Any]], ablation: list[dict[str, Any]], order_rows: list[dict[str, Any]]) -> None:
    env_lookup = {(row["case"], row["method"]): row for row in environment}
    conclusions = []
    for case in [item.case_id for item in MECHANISM_CASES]:
        ranked = sorted(METHODS, key=lambda method: env_lookup[(case, method)]["reliable_throughput_bps"], reverse=True)
        conclusions.append(f"- {case} throughput order: {' > '.join(ranked)}")
    max_gap = max(float(row["optimality_gap_pct"]) for row in order_rows if row["optimality_gap_pct"] != "")
    hashes = []
    for source in sorted(SOURCE_DIR.rglob("*")):
        if source.is_file():
            hashes.append({"file": str(source.relative_to(RUN_ROOT)).replace("\\", "/"), "sha256": hashlib.sha256(source.read_bytes()).hexdigest()})
    write_csv(REPORT_DIR / "source_hash_manifest.csv", hashes)
    report = [
        "# RC-CFM Unified Experiment Report",
        "",
        f"- selected epsilon: {epsilon:.3f}",
        "- scenario: one-hop periodic state collection with one temporary coordinator",
        "- methods: " + ", ".join(METHODS),
        "- scheduler interface: one fresh member-state packet per one-hop collection frame",
        "- Det-VS baseline: deterministic propagation-aware variable-slot scheduling with nominal delays only",
        "- packet settlement: Bellhop arrivals, receiver windows, EESM-SINR, capture, length-scaled PER, and half duplex",
        f"- maximum small-network heuristic optimality gap: {max_gap:.3f}%",
        "",
        "## Environment Conclusions",
        "",
        *conclusions,
        "",
        "## Ablation Means",
        "",
        *[f"- {row['variant']}: overlap x{row['overlap_ratio_to_full']:.3f}, interval {row['collection_interval_change_pct']:+.2f}%, throughput {row['throughput_change_pct']:+.2f}%" for row in ablation],
    ]
    (REPORT_DIR / "unified_experiment_report.md").write_text("\n".join(report) + "\n", encoding="utf-8")


def sync_pdfs() -> None:
    target = Path(r"D:\Desktop\12.16下载论文\MAC\inferpaper\image")
    target.mkdir(parents=True, exist_ok=True)
    for number in range(3, 15):
        shutil.copy2(FIGURE_DIR / f"{FIGURE_STEMS[number]}.pdf", target / f"{FIGURE_STEMS[number]}.pdf")
    shutil.copy2(SUPPORT_DIR / "fig_e7_control_state_fairness.pdf", target / "fig_e7_control_state_fairness.pdf")


def run(quick: bool) -> None:
    configure_style()
    ensure_dirs()
    grid = BellhopEvidenceGrid(ARRIVALS_JSON)
    seeds = SEEDS[:1] if quick else SEEDS
    epsilon = run_calibration(grid, seeds, 12 if quick else CALIBRATION_FRAMES)
    scale, environment = run_main_matrix(grid, seeds, 8 if quick else SCALE_FRAMES, 12 if quick else ENV_FRAMES, epsilon)
    ablation = run_ablation(grid, seeds, 12 if quick else ABLATION_FRAMES, epsilon)
    order_rows = run_order_validation(grid, epsilon, quick)
    run_dynamic(grid, seeds, epsilon, 4 if quick else 12)
    run_e7(grid, seeds, epsilon, quick)
    write_reports(epsilon, scale, environment, ablation, order_rows)
    (RUN_ROOT / "experiment_manifest.json").write_text(json.dumps({"model": "RC-CFM", "methods": METHODS, "epsilon_star": epsilon, "seeds": seeds, "quick": quick, "figures": FIGURE_STEMS}, indent=2) + "\n", encoding="utf-8")
    sync_pdfs()
    print(f"[RC-CFM] complete: {RUN_ROOT}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    run(args.quick)


if __name__ == "__main__":
    main()
