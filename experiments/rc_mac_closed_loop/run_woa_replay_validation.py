#!/usr/bin/env python3
"""Prepare WOA replay validation and record dependency status.

Without external WOA fields, Bellhop arrivals, and NS-3 packet outcomes, this
script can only run a synthetic smoke proxy. The manifest makes that boundary
explicit.
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import utils_metrics as u


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path(__file__).parent / "configs" / "woa_replay_validation.yaml")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent / "results" / "woa_replay_validation")
    parser.add_argument("--smoke", action="store_true", help="Run synthetic mismatch proxy for pipeline validation only.")
    args = parser.parse_args()

    cfg = u.read_config(args.config)
    deps = {
        "bellhop_executable": shutil.which("bellhop") or "",
        "ns3_executable": shutil.which("ns3") or shutil.which("ns3.exe") or "",
        "woa_data_dir": "",
    }
    outputs: list[Path] = []
    notes = [
        "True WOA replay requires WOA fields, Bellhop arrivals, and NS-3 packet outcomes.",
        "Synthetic smoke proxy is not WOA/Bellhop/NS-3 evidence.",
    ]
    status = "blocked_missing_external_replay_dependencies"
    if args.smoke:
        all_samples: list[dict[str, object]] = []
        seed = int(cfg["seed"])
        for ti, topo in enumerate(cfg["topologies"][:1]):
            for mi, model in enumerate(cfg["trace_groups"]):
                links, samples = u.generate_residual_samples(
                    topo["name"],
                    int(topo["node_count"]),
                    model,
                    int(cfg["smoke_cycles"]),
                    seed + ti * 100 + mi,
                    packet_failure_rate=0.08 if "compound" in model else 0.0,
                )
                all_samples.extend(samples)
        outputs.append(args.output_dir / "synthetic_woa_proxy_residual_samples.csv")
        outputs.append(args.output_dir / "synthetic_woa_proxy_residual_characteristics.csv")
        u.write_csv(outputs[0], all_samples)
        u.write_csv(outputs[1], u.residual_characteristics(all_samples))
        status = "synthetic_smoke_completed_real_replay_blocked"
    dep_path = args.output_dir / "dependency_status.json"
    manifest_path = args.output_dir / "manifest.json"
    outputs.extend([dep_path])
    u.write_json(dep_path, {"dependencies": deps, "expectations": cfg["dependency_expectations"]})
    u.write_json(manifest_path, u.manifest_payload("woa_replay_validation", args.config, outputs, status, notes))
    print(f"wrote {manifest_path}")


if __name__ == "__main__":
    main()
