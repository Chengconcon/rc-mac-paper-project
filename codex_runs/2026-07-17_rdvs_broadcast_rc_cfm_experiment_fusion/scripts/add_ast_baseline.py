#!/usr/bin/env python3
"""Add the frozen AST-TDMA scheduling-core rows without rerunning other methods."""

from __future__ import annotations

import csv
from pathlib import Path

from abmac_experiment_core import STANDARD_METRICS, load_config, summarize, write_csv
from run_mechanism_aligned_experiments import RAW, SUMMARY, run_jobs


def read_rows(path: Path) -> list[dict[str, object]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def replace_method(path: Path, new_rows: list[dict[str, object]], method: str) -> list[dict[str, object]]:
    rows = [row for row in read_rows(path) if row["method"] != method]
    rows.extend(new_rows)
    return rows


def main() -> None:
    config = load_config()
    method = "AST-TDMA scheduling core"
    seeds = [int(seed) for seed in config["evaluation_seeds"]]
    common = {
        "method": method,
        "alpha": 0.05,
        "parameters": {},
        "candidate_id": "frozen",
        "partition": "independent evaluation",
    }

    mechanism_jobs = [
        {
            **common,
            "condition": condition,
            "node_count": int(config["severity_node_count"]),
            "seed": seed,
        }
        for condition in config["mechanism_conditions"]
        for seed in seeds
    ]
    mechanism_new = run_jobs(mechanism_jobs, "ast-fig4", 8)
    mechanism = replace_method(RAW / "fig4_mechanism_runs.csv", mechanism_new, method)
    write_csv(RAW / "fig4_mechanism_runs.csv", mechanism)
    write_csv(
        SUMMARY / "fig4_mechanism_summary.csv",
        summarize(mechanism, ("condition", "method"), STANDARD_METRICS),
    )

    load_jobs = []
    for load, period in config["traffic_load_periods_s"].items():
        for seed in seeds:
            load_jobs.append({
                **common,
                "condition": "Composite Representative",
                "node_count": int(config["severity_node_count"]),
                "seed": seed,
                "traffic_load": load,
                "parameters": {
                    "traffic_generation_period_s": float(period),
                    "aloha_attempt_period_s": float(period),
                },
                "partition": "independent supplementary evaluation",
            })
    load_new = run_jobs(load_jobs, "ast-load", 8)
    loads = replace_method(RAW / "supp_traffic_load_runs.csv", load_new, method)
    write_csv(RAW / "supp_traffic_load_runs.csv", loads)
    write_csv(
        SUMMARY / "supp_traffic_load_summary.csv",
        summarize(loads, ("traffic_load", "method"), STANDARD_METRICS),
    )


if __name__ == "__main__":
    main()
