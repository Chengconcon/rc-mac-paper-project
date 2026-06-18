#!/usr/bin/env python3
"""Run scalability/runtime smoke sweep for the RC-MAC closed-loop scaffold."""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import utils_metrics as u


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path(__file__).parent / "configs" / "scalability_runtime.yaml")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent / "results" / "scalability_runtime")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()

    cfg = u.read_config(args.config)
    node_counts = cfg["node_counts"][:2] if args.smoke else cfg["node_counts"]
    topology_names = cfg["topology_names"][:2] if args.smoke else cfg["topology_names"]
    loads = cfg["traffic_loads"][:2] if args.smoke else cfg["traffic_loads"]
    candidates = cfg["candidate_counts"][:2] if args.smoke else cfg["candidate_counts"]
    windows = cfg["window_values"][:2] if args.smoke else cfg["window_values"]
    rows: list[dict[str, object]] = []
    seed = int(cfg["seed"])
    for n in node_counts:
        for topology in topology_names:
            for load in loads:
                for candidate_count in candidates:
                    for window in windows:
                        cycles = max(int(cfg["smoke_cycles"] if args.smoke else cfg["cycles"]), window + 2)
                        links, samples = u.generate_residual_samples(topology, int(n), cfg["residual_model"], cycles, seed + int(n) + candidate_count + window)
                        start = time.perf_counter()
                        cycle_rows = u.evaluate_closed_loop(
                            samples,
                            links,
                            topology,
                            int(n),
                            cfg["residual_model"],
                            "full_rc_mac_max_tail",
                            "full_scheduler",
                            int(window),
                            cfg,
                            candidate_count=int(candidate_count),
                            traffic_load=load,
                        )
                        elapsed_ms = (time.perf_counter() - start) * 1000.0
                        summary = u.aggregate_cycle_rows(cycle_rows)[0]
                        rows.append(
                            {
                                "node_count": n,
                                "topology": topology,
                                "traffic_load": load,
                                "candidate_count": candidate_count,
                                "window": window,
                                "cycle_count": summary["cycle_count"],
                                "computation_time_ms_total": elapsed_ms,
                                "computation_time_ms_mean": summary["computation_time_ms_mean"],
                                "candidate_generation_time_ms_mean": summary["candidate_generation_time_ms_mean"],
                                "guard_construction_time_ms_mean": summary["guard_construction_time_ms_mean"],
                                "rc_ftm_solve_time_ms_mean": summary["rc_ftm_solve_time_ms_mean"],
                                "rc_pdm_evaluation_time_ms_mean": summary["rc_pdm_evaluation_time_ms_mean"],
                                "infeasible_frame_rate": summary["infeasible_frame_mean"],
                                "frame_length_s_mean": summary["frame_length_s_mean"],
                                "update_interval_s_mean": summary["update_interval_s_mean"],
                                "timing_collision_rate_mean": summary["timing_collision_rate_mean"],
                                "mean_packet_delay_s_mean": summary["mean_packet_delay_s_mean"],
                            }
                        )
    outputs = [args.output_dir / "runtime_summary.csv", args.output_dir / "manifest.json"]
    u.write_csv(outputs[0], rows)
    u.write_json(outputs[1], u.manifest_payload("scalability_runtime", args.config, outputs[:1], "smoke_completed" if args.smoke else "completed", ["Synthetic controlled-residual runtime scaffold."]))
    print(f"wrote {outputs[1]}")


if __name__ == "__main__":
    main()
