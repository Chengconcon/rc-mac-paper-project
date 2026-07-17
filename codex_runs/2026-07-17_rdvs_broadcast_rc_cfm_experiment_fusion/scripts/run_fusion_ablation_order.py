#!/usr/bin/env python3
"""Run module ablation and conditional order-value experiments."""

from __future__ import annotations

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import Any

import numpy as np

from abmac_experiment_core import (
    LinkSnapshot,
    RUN_ROOT,
    link_snapshot,
    load_config,
    load_database,
    method_control_overhead_s,
    summarize,
    write_csv,
)
from broadcast_schedule_builder import ScheduleState, build_schedule
from broadcast_scheduler import solve_exact_held_karp, solve_heuristic, starts_for_cycle
from broadcast_transition_model import transition_cost_matrix
from mechanism_aligned_core import (
    build_order_schedule,
    condition_trace,
    evaluate_schedule_static,
)


RAW = RUN_ROOT / "data" / "raw"
SUMMARY = RUN_ROOT / "data" / "summary"
_DATABASE = None
_LINKS: dict[int, LinkSnapshot] = {}


def context(node_count: int) -> LinkSnapshot:
    global _DATABASE
    if _DATABASE is None:
        _DATABASE = load_database()
    if node_count not in _LINKS:
        _LINKS[node_count] = link_snapshot(_DATABASE, node_count)
    return _LINKS[node_count]


def uniform_slot_schedule(full: ScheduleState, control_s: float) -> ScheduleState:
    node_count = len(full.order)
    slot = float(max(full.edge_allocations_s))
    costs = np.full((node_count, node_count), slot, dtype=float)
    np.fill_diagonal(costs, np.inf)
    starts, allocations, frame = starts_for_cycle(full.order, costs, control_s)
    return ScheduleState(
        "w/o variable slot",
        full.order,
        starts,
        frame,
        allocations,
        0.0,
        full.residual_centers_s,
        full.fallback_count,
        full.minimum_sample_count,
        costs,
    )


def worker(job: dict[str, Any]) -> dict[str, Any]:
    config = load_config()
    config.update(job["parameters"])
    node_count = int(job["node_count"])
    seed = int(job["seed"])
    condition = str(job["condition"])
    alpha = float(job["alpha"])
    variant = str(job["variant"])
    links = context(node_count)
    history = condition_trace(
        condition, int(config["history_frames"]), links, seed + 1100003
    )
    control = method_control_overhead_s("RDVS-MAC", node_count, config)
    full = build_schedule(
        "RDVS-MAC",
        history,
        links.nominal_s,
        links.windows_s,
        alpha,
        config,
        control_overhead_s=control,
    )
    if variant == "Full RDVS-MAC":
        schedule = full
    elif variant == "w/o empirical tail":
        schedule = build_schedule(
            "NSPP-style Gaussian scheduler",
            history,
            links.nominal_s,
            links.windows_s,
            alpha,
            config,
            control_overhead_s=control,
        )
    elif variant == "w/o variable slot":
        schedule = uniform_slot_schedule(full, control)
    elif variant == "w/o residual-aware order":
        schedule = build_order_schedule("Geometry", history, links, alpha, config)
    elif variant == "Fixed-ID order":
        schedule = build_order_schedule("Fixed-ID", history, links, alpha, config)
    elif variant == "w/o multipath receive window":
        planning_links = LinkSnapshot(
            links.nominal_s,
            np.zeros_like(links.windows_s),
            links.powers_db,
        )
        schedule = build_schedule(
            "RDVS-MAC",
            history,
            planning_links.nominal_s,
            planning_links.windows_s,
            alpha,
            config,
            control_overhead_s=control,
        )
    else:
        raise ValueError(f"Unknown ablation variant: {variant}")
    row = evaluate_schedule_static(
        label=variant,
        condition=condition,
        node_count=node_count,
        seed=seed,
        alpha=alpha,
        links=links,
        schedule=schedule,
        base_config=config,
        duration_s=float(config["evaluation_duration_s"]),
    )
    row["variant"] = variant
    row["partition"] = "independent evaluation"
    return row


def run_ablation(workers: int) -> list[dict[str, Any]]:
    config = load_config()
    operating = json.loads(
        (SUMMARY / "selected_operating_points.json").read_text(encoding="utf-8")
    )
    selected = dict(operating["rdvs_selected"])
    alpha = float(selected.pop("alpha"))
    variants = (
        "Full RDVS-MAC",
        "w/o empirical tail",
        "w/o variable slot",
        "w/o residual-aware order",
        "w/o multipath receive window",
        "Fixed-ID order",
    )
    jobs = [
        {
            "condition": condition,
            "variant": variant,
            "node_count": int(config["ablation_node_count"]),
            "seed": int(seed),
            "alpha": alpha,
            "parameters": selected,
        }
        for condition in config["mechanism_conditions"]
        for variant in variants
        for seed in config["evaluation_seeds"]
    ]
    rows: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=workers) as executor:
        pending = [executor.submit(worker, job) for job in jobs]
        checkpoint = max(1, len(jobs) // 12)
        for completed, future in enumerate(as_completed(pending), 1):
            rows.append(future.result())
            if completed % checkpoint == 0 or completed == len(jobs):
                print(f"[ablation] {completed}/{len(jobs)}", flush=True)
    rows.sort(key=lambda row: (row["condition"], row["variant"], row["seed"]))
    write_csv(RAW / "fig12_ablation_runs.csv", rows)
    metrics = (
        "data_frame_length_s",
        "all_member_throughput_packets_per_s_per_node",
        "average_aoi_s",
        "scheduling_conflict_rate",
        "packet_delivery_ratio",
    )
    write_csv(
        SUMMARY / "fig12_ablation_summary.csv",
        summarize(rows, ("condition", "variant"), metrics),
    )
    order_rows = [
        row
        for row in rows
        if row["variant"]
        in {"Full RDVS-MAC", "w/o residual-aware order", "Fixed-ID order"}
    ]
    write_csv(RAW / "fig13_order_condition_runs.csv", order_rows)
    write_csv(
        SUMMARY / "fig13_order_condition_summary.csv",
        summarize(order_rows, ("condition", "variant"), metrics),
    )
    return rows


def run_solver_boundary() -> None:
    config = load_config()
    operating = json.loads(
        (SUMMARY / "selected_operating_points.json").read_text(encoding="utf-8")
    )
    selected = dict(operating["rdvs_selected"])
    alpha = float(selected.pop("alpha"))
    database = load_database()
    rows: list[dict[str, Any]] = []
    for condition in ("E4", "E6"):
        for node_count in (5, 6, 7, 8):
            links = link_snapshot(database, node_count)
            control = method_control_overhead_s("RDVS-MAC", node_count, {**config, **selected})
            for seed in config["evaluation_seeds"]:
                history = condition_trace(
                    condition,
                    int(selected["history_frames"]),
                    links,
                    int(seed) + 1100003,
                )
                costs = transition_cost_matrix(
                    history,
                    links.nominal_s,
                    links.windows_s,
                    float(config["packet_duration_s"]),
                    float(config["switch_time_s"]),
                    alpha,
                    min_samples=int(selected["minimum_transition_samples"]),
                    fallback_margin_s=float(selected["fallback_margin_s"]),
                ).costs_s
                exact = solve_exact_held_karp(costs, control)
                heuristic = solve_heuristic(
                    costs,
                    links.nominal_s,
                    candidate_limit=int(config["heuristic_candidate_limit"]),
                    max_local_rounds=int(config["heuristic_local_rounds"]),
                    control_overhead_s=control,
                )
                rows.append(
                    {
                        "condition": condition,
                        "node_count": node_count,
                        "seed": int(seed),
                        "exact_runtime_ms": exact.runtime_ms,
                        "heuristic_runtime_ms": heuristic.runtime_ms,
                        "exact_frame_length_s": exact.cycle_length_s,
                        "heuristic_frame_length_s": heuristic.cycle_length_s,
                        "optimality_gap_percent": 100.0
                        * (heuristic.cycle_length_s - exact.cycle_length_s)
                        / exact.cycle_length_s,
                    }
                )
            print(f"[solver-gap] {condition} N={node_count}", flush=True)
    write_csv(RAW / "fig13_solver_gap_runs.csv", rows)
    write_csv(
        SUMMARY / "fig13_solver_gap_summary.csv",
        summarize(
            rows,
            ("condition", "node_count"),
            (
                "exact_runtime_ms",
                "heuristic_runtime_ms",
                "optimality_gap_percent",
            ),
        ),
    )

    runtime_rows: list[dict[str, Any]] = []
    for node_count in config["scale_node_counts"]:
        links = link_snapshot(database, int(node_count))
        control = method_control_overhead_s("RDVS-MAC", int(node_count), {**config, **selected})
        for seed in config["evaluation_seeds"]:
            history = condition_trace(
                "E4",
                int(selected["history_frames"]),
                links,
                int(seed) + 1100003,
            )
            costs = transition_cost_matrix(
                history,
                links.nominal_s,
                links.windows_s,
                float(config["packet_duration_s"]),
                float(config["switch_time_s"]),
                alpha,
                min_samples=int(selected["minimum_transition_samples"]),
                fallback_margin_s=float(selected["fallback_margin_s"]),
            ).costs_s
            heuristic = solve_heuristic(
                costs,
                links.nominal_s,
                candidate_limit=int(config["heuristic_candidate_limit"]),
                max_local_rounds=int(config["heuristic_local_rounds"]),
                control_overhead_s=control,
            )
            runtime_rows.append(
                {
                    "node_count": int(node_count),
                    "seed": int(seed),
                    "runtime_ms": heuristic.runtime_ms,
                    "frame_length_s": heuristic.cycle_length_s,
                }
            )
        print(f"[solver-runtime] N={node_count}", flush=True)
    write_csv(RAW / "fig13_solver_runtime_runs.csv", runtime_rows)
    write_csv(
        SUMMARY / "fig13_solver_runtime_summary.csv",
        summarize(runtime_rows, ("node_count",), ("runtime_ms", "frame_length_s")),
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--stage", choices=("ablation", "solver", "all"), default="all"
    )
    parser.add_argument(
        "--workers", type=int, default=max(1, min(8, (os.cpu_count() or 4) - 1))
    )
    args = parser.parse_args()
    if args.stage in {"ablation", "all"}:
        run_ablation(args.workers)
    if args.stage in {"solver", "all"}:
        run_solver_boundary()


if __name__ == "__main__":
    main()
