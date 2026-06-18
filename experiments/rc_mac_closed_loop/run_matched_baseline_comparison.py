#!/usr/bin/env python3
"""Run first-pass matched AS/AB/Gaussian baseline comparisons."""

from __future__ import annotations

import argparse
from pathlib import Path

import utils_metrics as u
from baselines import ab_mac_like_adaptive_variable_slot as abvar
from baselines import as_mac_like_sequence_slot as asseq
from baselines import nspp_like_gaussian_guard as gaussian
from baselines import nspp_mac_like_chance_scheduler as nspp_chance


DEFAULT_CONFIG = Path(__file__).parent / "configs" / "matched_baseline_comparison.yaml"
DEFAULT_OUTPUT = Path(__file__).parent / "results" / "matched_baseline_comparison"

SUMMARY_METRICS = [
    "timing_collision_rate",
    "cross_frame_timing_collision_rate",
    "packet_failure_rate",
    "frame_length_s",
    "update_interval_s",
    "mean_packet_delay_s",
    "p95_packet_delay_s",
    "guard_overhead_s",
    "mean_guard_s",
    "channel_utilization",
    "infeasible_frame",
    "computation_time_ms",
]


def reverse_link(link: str) -> str:
    a, b = link.split("->")
    return f"{b}->{a}"


def make_bidirectional_chain(links: list[str], samples: list[dict[str, object]]) -> tuple[list[str], list[dict[str, object]]]:
    out_links = list(links)
    for link in links:
        rev = reverse_link(link)
        if rev not in out_links:
            out_links.append(rev)
    out_rows = list(samples)
    link_index = {link: idx for idx, link in enumerate(links)}
    for row in samples:
        link = str(row["link_id"])
        rev = reverse_link(link)
        idx = link_index.get(link, 0)
        clone = dict(row)
        clone["link_id"] = rev
        clone["delay_residual_s"] = float(row["delay_residual_s"]) * (0.92 + 0.01 * (idx % 3)) + 0.0004 * ((idx % 2) - 0.5)
        out_rows.append(clone)
    return out_links, out_rows


def annotate(rows: list[dict[str, object]], **meta: object) -> list[dict[str, object]]:
    for row in rows:
        row.update(meta)
    return rows


def summarize(rows: list[dict[str, object]], group_keys: list[str]) -> list[dict[str, object]]:
    groups: dict[tuple[str, ...], list[dict[str, object]]] = {}
    for row in rows:
        key = tuple(str(row.get(k, "")) for k in group_keys)
        groups.setdefault(key, []).append(row)
    out: list[dict[str, object]] = []
    for key, vals in sorted(groups.items()):
        row: dict[str, object] = {k: key[i] for i, k in enumerate(group_keys)}
        row["seed_count"] = len({str(v.get("seed", "")) for v in vals})
        row["cycle_count"] = len(vals)
        for metric in SUMMARY_METRICS:
            series = [float(v[metric]) for v in vals if metric in v]
            row[f"{metric}_mean"] = u.mean(series)
            row[f"{metric}_p95"] = u.quantile(series, 0.95)
        out.append(row)
    return out


def full_rc_restricted(
    samples: list[dict[str, object]],
    links: list[str],
    topology: str,
    node_count: int,
    residual_model: str,
    comparison: str,
    window: int,
    cfg: dict,
    candidate_count: int,
    traffic_load: str,
) -> list[dict[str, object]]:
    rows = u.evaluate_closed_loop(
        samples,
        links,
        topology,
        node_count,
        residual_model,
        "full_rc_mac_max_tail",
        comparison,
        window,
        cfg,
        candidate_count=candidate_count,
        traffic_load=traffic_load,
    )
    for row in rows:
        row["scheme"] = "Full RC-MAC restricted"
        row["baseline_family"] = "RC-MAC restricted matched input"
        row["native_context"] = "matched_restricted"
        row["matched_protocol_claim"] = "reference_algorithm"
        row["uses_empirical_differential_residual_guard"] = 1
    return rows


def run_native_as(cfg: dict) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    node_count = int(cfg["node_count"])
    for residual in cfg["residual_models"]:
        for seed in cfg["seeds"]:
            links, samples = u.generate_residual_samples("chain", node_count, residual, int(cfg["cycles"]), int(seed))
            links, samples = make_bidirectional_chain(links, samples)
            for comparison in cfg["comparisons"]:
                for scheme in asseq.schemes():
                    rows.extend(
                        annotate(
                            asseq.evaluate(
                                samples,
                                links,
                                "chain",
                                node_count,
                                residual,
                                scheme,
                                comparison,
                                int(cfg["window"]),
                                cfg,
                                candidate_count=int(cfg["candidate_count"]),
                                traffic_load=str(cfg["traffic_load"]),
                            ),
                            experiment="native_asmac_style",
                            scenario_family="native_as_chain_bidirectional",
                            seed=seed,
                        )
                    )
                rows.extend(
                    annotate(
                        full_rc_restricted(
                            samples,
                            links,
                            "chain",
                            node_count,
                            residual,
                            comparison,
                            int(cfg["window"]),
                            cfg,
                            int(cfg["candidate_count"]),
                            str(cfg["traffic_load"]),
                        ),
                        experiment="native_asmac_style",
                        scenario_family="native_as_chain_bidirectional",
                        seed=seed,
                    )
                )
    return rows


def run_native_ab(cfg: dict) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    node_count = int(cfg["node_count"])
    for residual in cfg["residual_models"]:
        for seed in cfg["seeds"]:
            links, samples = u.generate_residual_samples("local_cluster", node_count, residual, int(cfg["cycles"]), int(seed))
            for comparison in cfg["comparisons"]:
                for scheme in abvar.schemes():
                    rows.extend(
                        annotate(
                            abvar.evaluate(
                                samples,
                                links,
                                "local_cluster",
                                node_count,
                                residual,
                                scheme,
                                comparison,
                                int(cfg["window"]),
                                cfg,
                                candidate_count=int(cfg["candidate_count"]),
                                traffic_load=str(cfg["traffic_load"]),
                            ),
                            experiment="native_abmac_style",
                            scenario_family="native_ab_local_cluster_formation",
                            seed=seed,
                        )
                    )
                rows.extend(
                    annotate(
                        full_rc_restricted(
                            samples,
                            links,
                            "local_cluster",
                            node_count,
                            residual,
                            comparison,
                            int(cfg["window"]),
                            cfg,
                            int(cfg["candidate_count"]),
                            str(cfg["traffic_load"]),
                        ),
                        experiment="native_abmac_style",
                        scenario_family="native_ab_local_cluster_formation",
                        seed=seed,
                    )
                )
    return rows


def rename_standard(rows: list[dict[str, object]], label: str, family: str) -> list[dict[str, object]]:
    for row in rows:
        row["scheme"] = label
        row["baseline_family"] = family
        row["matched_protocol_claim"] = "matched_timing_scheme"
    return rows


def run_unified(cfg: dict) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    node_count = int(cfg["node_count"])
    standard = [
        ("Nominal", "nominal", "nominal_no_guard"),
        ("Fixed", "fixed_guard", "fixed_guard"),
        ("Link-level", "link_level", "link_level_guard"),
        ("Full RC-MAC", "full_rc_mac_max_tail", "RC-MAC"),
    ]
    for topology in cfg["topologies"]:
        for residual in cfg["residual_models"]:
            for seed in cfg["seeds"]:
                links, samples = u.generate_residual_samples(topology, node_count, residual, int(cfg["cycles"]), int(seed))
                for comparison in cfg["comparisons"]:
                    for label, scheme, family in standard:
                        rows.extend(
                            annotate(
                                rename_standard(
                                    u.evaluate_closed_loop(
                                        samples,
                                        links,
                                        topology,
                                        node_count,
                                        residual,
                                        scheme,
                                        comparison,
                                        int(cfg["window"]),
                                        cfg,
                                        candidate_count=int(cfg["candidate_count"]),
                                        traffic_load=str(cfg["traffic_load"]),
                                    ),
                                    label,
                                    family,
                                ),
                                experiment="unified_peer_mobile",
                                scenario_family="unified_peer_mobile",
                                seed=seed,
                            )
                        )
                    rows.extend(
                        annotate(
                            gaussian.evaluate(
                                samples,
                                links,
                                topology,
                                node_count,
                                residual,
                                "Gaussian-2sigma",
                                comparison,
                                int(cfg["window"]),
                                cfg,
                                candidate_count=int(cfg["candidate_count"]),
                                traffic_load=str(cfg["traffic_load"]),
                            ),
                            experiment="unified_peer_mobile",
                            scenario_family="unified_peer_mobile",
                            seed=seed,
                        )
                    )
                    if topology == "chain":
                        rows.extend(
                            annotate(
                                asseq.evaluate(
                                    samples,
                                    links,
                                    topology,
                                    node_count,
                                    residual,
                                    "ASSeq-RCGuard",
                                    comparison,
                                    int(cfg["window"]),
                                    cfg,
                                    candidate_count=int(cfg["candidate_count"]),
                                    traffic_load=str(cfg["traffic_load"]),
                                ),
                                experiment="unified_peer_mobile",
                                scenario_family="unified_peer_mobile",
                                seed=seed,
                            )
                        )
                    if topology == "local_cluster":
                        rows.extend(
                            annotate(
                                abvar.evaluate(
                                    samples,
                                    links,
                                    topology,
                                    node_count,
                                    residual,
                                    "ABVar-RCGuard",
                                    comparison,
                                    int(cfg["window"]),
                                    cfg,
                                    candidate_count=int(cfg["candidate_count"]),
                                    traffic_load=str(cfg["traffic_load"]),
                                ),
                                experiment="unified_peer_mobile",
                                scenario_family="unified_peer_mobile",
                                seed=seed,
                            )
                        )
    return rows


def run_unified_with_nspp(cfg: dict) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    node_count = int(cfg["node_count"])
    schemes = cfg.get("nspp_chance_schemes", ["NSPPChance-eta092", "NSPPChance-eta093", "NSPPChance-eta099"])
    modes = cfg.get("nspp_adaptation_modes", ["star_restricted", "pairwise_conflict_adapted"])
    for topology in cfg["topologies"]:
        for residual in cfg["residual_models"]:
            for seed in cfg["seeds"]:
                links, samples = u.generate_residual_samples(topology, node_count, residual, int(cfg["cycles"]), int(seed))
                for comparison in cfg["comparisons"]:
                    rows.extend(
                        annotate(
                            rename_standard(
                                u.evaluate_closed_loop(
                                    samples,
                                    links,
                                    topology,
                                    node_count,
                                    residual,
                                    "full_rc_mac_max_tail",
                                    comparison,
                                    int(cfg["window"]),
                                    cfg,
                                    candidate_count=int(cfg["candidate_count"]),
                                    traffic_load=str(cfg["traffic_load"]),
                                ),
                                "Full RC-MAC",
                                "RC-MAC",
                            ),
                            experiment="unified_with_nspp",
                            scenario_family="unified_peer_mobile",
                            adaptation_mode="native_rc_mac",
                            seed=seed,
                        )
                    )
                    for scheme in schemes:
                        for mode in modes:
                            rows.extend(
                                annotate(
                                    nspp_chance.evaluate_peer_adapted(
                                        samples,
                                        links,
                                        topology,
                                        node_count,
                                        residual,
                                        str(scheme),
                                        comparison,
                                        int(cfg["window"]),
                                        cfg,
                                        adaptation_mode=str(mode),
                                        candidate_count=int(cfg["candidate_count"]),
                                        traffic_load=str(cfg["traffic_load"]),
                                    ),
                                    experiment="unified_with_nspp",
                                    scenario_family="unified_peer_mobile",
                                    seed=seed,
                                )
                            )
    return rows


def run_stress_transfer(cfg: dict) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    node_count = int(cfg["node_count"])
    for topology, transfer_scheme in [("mesh", "ASSeq-RCGuard"), ("chain", "ABVar-RCGuard"), ("local_cluster", "ABVar-RCGuard")]:
        for residual in cfg["residual_models"]:
            for seed in cfg["seeds"]:
                links, samples = u.generate_residual_samples(topology, node_count, residual, int(cfg["cycles"]), int(seed))
                for comparison in cfg["comparisons"]:
                    if transfer_scheme.startswith("ASSeq"):
                        rows.extend(
                            annotate(
                                asseq.evaluate(samples, links, topology, node_count, residual, transfer_scheme, comparison, int(cfg["window"]), cfg, int(cfg["candidate_count"]), str(cfg["traffic_load"])),
                                experiment="stress_transfer",
                                scenario_family="as_like_chain_to_mesh",
                                transfer_context="out_of_native_context",
                                seed=seed,
                            )
                        )
                    else:
                        rows.extend(
                            annotate(
                                abvar.evaluate(samples, links, topology, node_count, residual, transfer_scheme, comparison, int(cfg["window"]), cfg, int(cfg["candidate_count"]), str(cfg["traffic_load"])),
                                experiment="stress_transfer",
                                scenario_family="ab_like_formation_to_peer",
                                transfer_context="out_of_native_context" if topology != "local_cluster" else "native_reference",
                                seed=seed,
                            )
                        )
                    rows.extend(
                        annotate(
                            full_rc_restricted(samples, links, topology, node_count, residual, comparison, int(cfg["window"]), cfg, int(cfg["candidate_count"]), str(cfg["traffic_load"])),
                            experiment="stress_transfer",
                            scenario_family="full_rc_mac_all_contexts",
                            transfer_context="all_contexts",
                            seed=seed,
                        )
                    )
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    cfg = u.read_config(args.config)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    native_as_rows = run_native_as(cfg)
    native_ab_rows = run_native_ab(cfg)
    unified_rows = run_unified(cfg)
    unified_nspp_rows = run_unified_with_nspp(cfg)
    stress_rows = run_stress_transfer(cfg)

    native_group = ["experiment", "scenario_family", "topology", "node_count", "residual_model", "scheme", "comparison", "traffic_load", "candidate_count", "window"]
    unified_group = native_group
    unified_nspp_group = ["experiment", "scenario_family", "adaptation_mode", "topology", "node_count", "residual_model", "scheme", "comparison", "traffic_load", "candidate_count", "window"]
    stress_group = ["experiment", "scenario_family", "transfer_context", "topology", "node_count", "residual_model", "scheme", "comparison", "traffic_load", "candidate_count", "window"]

    outputs = [
        args.output_dir / "native_asmac_style_summary.csv",
        args.output_dir / "native_abmac_style_summary.csv",
        args.output_dir / "unified_peer_mobile_summary.csv",
        args.output_dir / "unified_with_nspp_summary.csv",
        args.output_dir / "stress_transfer_summary.csv",
        args.output_dir / "matched_baseline_cycle_metrics.csv",
        args.output_dir / "matched_baseline_manifest.json",
    ]
    u.write_csv(outputs[0], summarize(native_as_rows, native_group))
    u.write_csv(outputs[1], summarize(native_ab_rows, native_group))
    u.write_csv(outputs[2], summarize(unified_rows, unified_group))
    u.write_csv(outputs[3], summarize(unified_nspp_rows, unified_nspp_group))
    u.write_csv(outputs[4], summarize(stress_rows, stress_group))
    u.write_csv(outputs[5], native_as_rows + native_ab_rows + unified_rows + unified_nspp_rows + stress_rows)
    u.write_json(
        outputs[6],
        u.manifest_payload(
            "matched_baseline_comparison",
            args.config,
            outputs[:-1],
            "completed",
            [
                "ASSeq baselines are AS-MAC-like sequence-slot timing models, not full AS-MAC reproductions.",
                "ABVar baselines are AB-MAC-like deterministic variable-slot timing models, not full AB-MAC reproductions.",
                "Gaussian baseline shares candidate frame, traffic, and residual traces with RC-MAC.",
                "NSPPChance rows include star_restricted and pairwise_conflict_adapted modes; neither is an original NSPP-MAC reproduction.",
                f"seeds={cfg['seeds']}",
                f"residual_models={cfg['residual_models']}",
            ],
        ),
    )
    print(f"wrote {outputs[6]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
