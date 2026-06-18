#!/usr/bin/env python3
"""Run reusable variable-slot structure ablation smoke experiments."""

from __future__ import annotations

import argparse
from pathlib import Path

import utils_metrics as u


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path(__file__).parent / "configs" / "structure_ablation.yaml")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent / "results" / "structure_ablation")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()

    cfg = u.read_config(args.config)
    cycles = int(cfg["smoke_cycles"] if args.smoke else cfg["cycles"])
    all_cycles: list[dict[str, object]] = []
    all_samples: list[dict[str, object]] = []
    for ti, topo in enumerate(cfg["topologies"][:1] if args.smoke else cfg["topologies"]):
        for mi, model in enumerate(cfg["residual_models"][:1] if args.smoke else cfg["residual_models"]):
            links, samples = u.generate_residual_samples(topo["name"], int(topo["node_count"]), model, cycles, int(cfg["seed"]) + ti * 100 + mi)
            all_samples.extend(samples)
            for scheme in cfg["schemes"]:
                for comparison in cfg["comparisons"]:
                    all_cycles.extend(
                        u.evaluate_closed_loop(samples, links, topo["name"], int(topo["node_count"]), model, scheme, comparison, int(cfg["window"]), cfg)
                    )
    outputs = [
        args.output_dir / "cycle_metrics.csv",
        args.output_dir / "summary.csv",
        args.output_dir / "residual_samples.csv",
        args.output_dir / "manifest.json",
    ]
    u.write_csv(outputs[0], all_cycles)
    u.write_csv(outputs[1], u.aggregate_cycle_rows(all_cycles))
    u.write_csv(outputs[2], all_samples)
    u.write_json(outputs[3], u.manifest_payload("structure_ablation", args.config, outputs[:-1], "smoke_completed" if args.smoke else "completed", ["Controlled residual structure ablation scaffold."]))
    print(f"wrote {outputs[3]}")


if __name__ == "__main__":
    main()
