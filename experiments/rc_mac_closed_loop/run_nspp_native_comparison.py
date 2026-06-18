#!/usr/bin/env python3
"""Run NSPP-MAC-like native star-topology comparison experiments."""

from __future__ import annotations

import argparse
from pathlib import Path

import utils_metrics as u
from baselines import nspp_mac_like_chance_scheduler as nspp


DEFAULT_CONFIG = Path(__file__).parent / "configs" / "nspp_native_comparison.yaml"
DEFAULT_OUTPUT = Path(__file__).parent / "results" / "nspp_native_comparison"

SUMMARY_METRICS = [
    "collision_probability",
    "analytical_collision_probability",
    "empirical_collision_probability",
    "empirical_any_trial_collision_probability",
    "collision_probability_gap",
    "average_inter_reception_interval_s",
    "mean_end_to_end_latency_s",
    "effective_throughput_packets_s",
    "frame_length_s",
    "update_interval_s",
    "guard_overhead_s",
    "computation_time_ms",
    "order_count_evaluated",
    "best_order_objective",
]


def summarize(rows: list[dict[str, object]], keys: list[str]) -> list[dict[str, object]]:
    groups: dict[tuple[str, ...], list[dict[str, object]]] = {}
    for row in rows:
        key = tuple(str(row.get(k, "")) for k in keys)
        groups.setdefault(key, []).append(row)
    out: list[dict[str, object]] = []
    for key, vals in sorted(groups.items()):
        row: dict[str, object] = {k: key[i] for i, k in enumerate(keys)}
        row["seed_count"] = len({str(v.get("seed", "")) for v in vals})
        row["run_count"] = len(vals)
        row["milp_available"] = nspp.SCIPY_MILP_AVAILABLE
        row["greedy_fallback_count"] = sum(1 for v in vals if "greedy" in str(v.get("solver", "")).lower())
        for label_key in ("order_strategy", "position_perturbation_mode", "monte_carlo_trials"):
            labels = sorted({str(v.get(label_key, "")) for v in vals if str(v.get(label_key, "")) != ""})
            row[label_key] = ";".join(labels)
        for metric in SUMMARY_METRICS:
            series = [float(v[metric]) for v in vals if metric in v and str(v[metric]) != ""]
            row[f"{metric}_mean"] = u.mean(series)
            row[f"{metric}_p95"] = u.quantile(series, 0.95)
        out.append(row)
    return out


def eval_row(cfg: dict, *, experiment_group: str, node_count: int, scheme: str, seed: int, eta: float | None = None, payload_tx_s: float | None = None, offered_load_lambda: float | None = None) -> dict[str, object]:
    row = nspp.evaluate_native_star(
        node_count=node_count,
        scheme=scheme,
        seed=seed,
        eta=eta if eta is not None else 0.93,
        payload_tx_s=payload_tx_s if payload_tx_s is not None else float(cfg["payload_tx_s"]),
        offered_load_lambda=offered_load_lambda if offered_load_lambda is not None else float(cfg["offered_load_lambda"]),
        simulation_duration_s=float(cfg["simulation_duration_s"]),
        sound_speed_mps=float(cfg["sound_speed_mps"]),
        topology_radius_m=float(cfg["topology_radius_m"]),
        position_sigma_m=float(cfg["position_sigma_m"]),
        fixed_guard_s=float(cfg["fixed_guard_s"]),
        monte_carlo_trials=int(cfg.get("monte_carlo_trials", 200)),
        position_perturbation_mode=str(cfg.get("position_perturbation_mode", "gaussian_2d")),
    )
    row["experiment_group"] = experiment_group
    return row


def run_node_scale(cfg: dict) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for node_count in cfg["node_scale"]:
        for scheme in cfg["node_scale_schemes"]:
            for seed in cfg["seeds"]:
                rows.append(eval_row(cfg, experiment_group="node_scale", node_count=int(node_count), scheme=str(scheme), seed=int(seed)))
    return rows


def run_eta_sweep(cfg: dict) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    node_count = int(cfg["eta_node_count"])
    for eta in cfg["eta_sweep"]:
        scheme = f"NSPPChance-eta{int(round(float(eta) * 100)):03d}"
        for seed in cfg["seeds"]:
            rows.append(eval_row(cfg, experiment_group="eta_sweep", node_count=node_count, scheme=scheme, seed=int(seed), eta=float(eta)))
    for scheme in ("Nominal-NonFixed", "Full RC-MAC restricted"):
        for seed in cfg["seeds"]:
            rows.append(eval_row(cfg, experiment_group="eta_sweep", node_count=node_count, scheme=scheme, seed=int(seed)))
    return rows


def run_packet_duration_sweep(cfg: dict) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    node_count = int(cfg["packet_duration_node_count"])
    schemes = ["Modified-TDMA", "NSPPChance-eta093", "Full RC-MAC restricted"]
    for payload in cfg["packet_duration_sweep"]:
        for scheme in schemes:
            for seed in cfg["seeds"]:
                rows.append(eval_row(cfg, experiment_group="packet_duration_sweep", node_count=node_count, scheme=scheme, seed=int(seed), payload_tx_s=float(payload)))
    return rows


def run_traffic_load_sweep(cfg: dict) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    node_count = int(cfg["traffic_load_node_count"])
    schemes = ["Modified-TDMA", "NSPPChance-eta093", "Full RC-MAC restricted"]
    for lam in cfg["traffic_load_sweep"]:
        for scheme in schemes:
            for seed in cfg["seeds"]:
                rows.append(eval_row(cfg, experiment_group="traffic_load_sweep", node_count=node_count, scheme=scheme, seed=int(seed), offered_load_lambda=float(lam)))
    return rows


def run_order_search_sweep(cfg: dict) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for node_count in cfg.get("order_search_node_scale", [9, 16]):
        for seed in cfg["seeds"]:
            rows.append(
                eval_row(
                    cfg,
                    experiment_group="order_search_sweep",
                    node_count=int(node_count),
                    scheme="NSPPChance-OrderSearch-eta093",
                    seed=int(seed),
                    eta=0.93,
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

    node_rows = run_node_scale(cfg)
    eta_rows = run_eta_sweep(cfg)
    duration_rows = run_packet_duration_sweep(cfg)
    traffic_rows = run_traffic_load_sweep(cfg)
    order_rows = run_order_search_sweep(cfg)
    all_rows = node_rows + eta_rows + duration_rows + traffic_rows + order_rows

    outputs = [
        args.output_dir / "nspp_native_cycle_metrics.csv",
        args.output_dir / "nspp_node_scale_summary.csv",
        args.output_dir / "nspp_eta_sweep_summary.csv",
        args.output_dir / "nspp_packet_duration_summary.csv",
        args.output_dir / "nspp_traffic_load_summary.csv",
        args.output_dir / "nspp_order_search_summary.csv",
        args.output_dir / "nspp_native_manifest.json",
    ]
    u.write_csv(outputs[0], all_rows)
    u.write_csv(outputs[1], summarize(node_rows, ["experiment_group", "node_count", "scheme", "payload_tx_s", "offered_load_lambda"]))
    u.write_csv(outputs[2], summarize(eta_rows, ["experiment_group", "node_count", "scheme", "eta"]))
    u.write_csv(outputs[3], summarize(duration_rows, ["experiment_group", "node_count", "scheme", "payload_tx_s"]))
    u.write_csv(outputs[4], summarize(traffic_rows, ["experiment_group", "node_count", "scheme", "offered_load_lambda"]))
    u.write_csv(outputs[5], summarize(order_rows, ["experiment_group", "node_count", "scheme", "eta"]))
    u.write_json(
        outputs[6],
        u.manifest_payload(
            "nspp_native_comparison",
            args.config,
            outputs[:-1],
            "completed",
            [
                f"scipy_milp_available={nspp.SCIPY_MILP_AVAILABLE}",
                "optimizer_boundary=scipy.optimize.milp-backed fixed-order chance scheduler; not full ordering MILP",
                f"monte_carlo_trials={cfg.get('monte_carlo_trials', 200)}",
                f"position_perturbation_mode={cfg.get('position_perturbation_mode', 'gaussian_2d')}",
                f"node_scale={cfg['node_scale']}",
                f"node_scale_deferred={cfg.get('node_scale_deferred', [])}",
                f"order_search_node_scale={cfg.get('order_search_node_scale', [9, 16])}",
                "256-node sweep deferred in this first run to avoid long runtime; script/config can enable it.",
                "Baseline is NSPP-MAC-like chance scheduler, not original NSPP-MAC reproduction.",
            ],
        ),
    )
    print(f"wrote {outputs[6]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
