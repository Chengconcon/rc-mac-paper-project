#!/usr/bin/env python3
"""Run the RC-CFM-style broadcast matrix with block-level checkpoints."""

from __future__ import annotations

import argparse
import csv
import os
from pathlib import Path
from typing import Any

from abmac_experiment_core import STANDARD_METRICS, load_config, summarize, write_csv
from mechanism_aligned_core import MAIN_METHODS
from run_mechanism_aligned_experiments import (
    RAW,
    SUMMARY,
    _alpha_jobs,
    _method_parameters,
    read_operating,
    run_jobs,
)


def read_rows(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def run_scale(workers: int) -> None:
    config = load_config()
    operating = read_operating()
    seeds = [int(seed) for seed in config["evaluation_seeds"]]
    raw_path = RAW / "network_scale_runs.csv"
    rows = read_rows(raw_path)
    completed = {int(float(row["node_count"])) for row in rows}
    for node_count in [int(value) for value in config["scale_node_counts"]]:
        if node_count in completed:
            print(f"[scale] N={node_count} already complete", flush=True)
            continue
        jobs: list[dict[str, Any]] = []
        for method in MAIN_METHODS:
            alpha, parameters = _method_parameters(method, operating, config)
            for seed in seeds:
                jobs.append(
                    {
                        "method": method,
                        "condition": str(config["formal_scale_condition"]),
                        "node_count": node_count,
                        "seed": seed,
                        "alpha": alpha,
                        "parameters": parameters,
                        "candidate_id": "frozen",
                        "partition": "independent evaluation",
                    }
                )
        block = run_jobs(jobs, f"scale-N{node_count}", workers)
        rows.extend(block)
        write_csv(raw_path, rows)
        write_csv(
            SUMMARY / "network_scale_summary.csv",
            summarize(rows, ("node_count", "method"), STANDARD_METRICS),
        )
        print(f"[scale] checkpoint N={node_count}, rows={len(rows)}", flush=True)


def run_environment(workers: int) -> None:
    config = load_config()
    operating = read_operating()
    seeds = [int(seed) for seed in config["evaluation_seeds"]]
    raw_path = RAW / "environment_runs.csv"
    rows = read_rows(raw_path)
    completed = {str(row["condition"]) for row in rows}
    for condition in [str(value) for value in config["mechanism_conditions"]]:
        if condition in completed:
            print(f"[environment] {condition} already complete", flush=True)
            continue
        jobs: list[dict[str, Any]] = []
        for method in MAIN_METHODS:
            alpha, parameters = _method_parameters(method, operating, config)
            for seed in seeds:
                jobs.append(
                    {
                        "method": method,
                        "condition": condition,
                        "node_count": int(config["severity_node_count"]),
                        "seed": seed,
                        "alpha": alpha,
                        "parameters": parameters,
                        "candidate_id": "frozen",
                        "partition": "independent evaluation",
                    }
                )
        block = run_jobs(jobs, f"environment-{condition}", workers)
        rows.extend(block)
        write_csv(raw_path, rows)
        write_csv(
            SUMMARY / "environment_summary.csv",
            summarize(rows, ("condition", "method"), STANDARD_METRICS),
        )
        print(f"[environment] checkpoint {condition}, rows={len(rows)}", flush=True)


def run_pareto(workers: int) -> None:
    config = load_config()
    seeds = [int(seed) for seed in config["evaluation_seeds"]]
    jobs = _alpha_jobs(
        config,
        seeds,
        ("NSPP-style Gaussian scheduler", "RDVS-MAC"),
        "independent evaluation",
    )
    rows = run_jobs(jobs, "pareto", workers)
    write_csv(RAW / "fig3_calibration_runs.csv", rows)
    write_csv(
        SUMMARY / "fig3_calibration_summary.csv",
        summarize(rows, ("method", "alpha"), STANDARD_METRICS),
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--stage", choices=("scale", "environment", "pareto", "all"), default="all"
    )
    parser.add_argument(
        "--workers", type=int, default=max(1, min(8, (os.cpu_count() or 4) - 1))
    )
    args = parser.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    SUMMARY.mkdir(parents=True, exist_ok=True)
    if args.stage in {"scale", "all"}:
        run_scale(args.workers)
    if args.stage in {"environment", "all"}:
        run_environment(args.workers)
    if args.stage in {"pareto", "all"}:
        run_pareto(args.workers)


if __name__ == "__main__":
    main()
