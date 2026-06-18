#!/usr/bin/env python3
"""Run controlled-residual RC-MAC mechanism validation smoke experiments."""

from __future__ import annotations

import argparse
from pathlib import Path

import utils_metrics as u


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path(__file__).parent / "configs" / "mechanism_validation.yaml")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent / "results" / "mechanism_validation")
    parser.add_argument("--smoke", action="store_true", help="Run a reduced but complete controlled-residual loop.")
    args = parser.parse_args()

    cfg = u.read_config(args.config)
    cycles = int(cfg["smoke_cycles"] if args.smoke else cfg["cycles"])
    topologies = cfg["topologies"][:1] if args.smoke else cfg["topologies"]
    residual_models = cfg["residual_models"][:4] if args.smoke else cfg["residual_models"]
    schemes = cfg["schemes"] if not args.smoke else [
        "nominal",
        "fixed_guard",
        "link_level",
        "tail_only",
        "covariance_only",
        "full_rc_mac_max_tail",
        "full_rc_mac_percentile_tail",
        "full_rc_mac_hybrid_tail",
    ]
    comparisons = cfg["comparisons"]

    all_samples: list[dict[str, object]] = []
    all_cycles: list[dict[str, object]] = []
    seed = int(cfg["seed"])
    for ti, topo in enumerate(topologies):
        topology = topo["name"]
        node_count = int(topo["node_count"])
        for mi, model in enumerate(residual_models):
            links, samples = u.generate_residual_samples(topology, node_count, model, cycles, seed + ti * 100 + mi)
            all_samples.extend(samples)
            for scheme in schemes:
                for comparison in comparisons:
                    all_cycles.extend(
                        u.evaluate_closed_loop(
                            samples,
                            links,
                            topology,
                            node_count,
                            model,
                            scheme,
                            comparison,
                            int(cfg["window"]),
                            cfg,
                        )
                    )

    summary = u.aggregate_cycle_rows(all_cycles)
    residual_summary = u.residual_characteristics(all_samples)
    outputs = [
        args.output_dir / "residual_samples.csv",
        args.output_dir / "cycle_metrics.csv",
        args.output_dir / "summary.csv",
        args.output_dir / "residual_characteristics.csv",
        args.output_dir / "manifest.json",
    ]
    u.write_csv(outputs[0], all_samples)
    u.write_csv(outputs[1], all_cycles)
    u.write_csv(outputs[2], summary)
    u.write_csv(outputs[3], residual_summary)
    u.write_json(
        outputs[4],
        u.manifest_payload(
            "mechanism_validation",
            args.config,
            outputs[:-1],
            "smoke_completed" if args.smoke else "completed",
            [
                "Controlled residual diagnostics; no WOA/Bellhop/NS-3 claim.",
                "cycle k guards use only residual observations from t < k.",
                f"rows: residual_samples={len(all_samples)}, cycle_metrics={len(all_cycles)}, summary={len(summary)}",
            ],
        ),
    )
    root_manifest = Path(__file__).parent / "results" / "manifest.json"
    u.write_json(
        root_manifest,
        {
            "latest_completed": "mechanism_validation",
            "latest_manifest": str(outputs[4]),
            "status": "smoke_completed" if args.smoke else "completed",
        },
    )
    print(f"wrote {outputs[4]}")


if __name__ == "__main__":
    main()
