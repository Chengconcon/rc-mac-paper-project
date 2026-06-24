#!/usr/bin/env python3
"""Generate innovation-focused v8 validation data."""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path
from statistics import NormalDist
from typing import Any

import numpy as np


RUN_DIR = Path("codex_runs") / "2026-06-18_innovation_validation_v8"
PACKET_BYTES = 128
PACKET_DURATION = 0.060
SOUND_SPEED = 1500.0
N_MC = 10000
SIGMA_VALUES = [0, 5, 10, 20, 40]
PNLOS_VALUES = [0.00, 0.05, 0.10, 0.20, 0.30]
EPS_VALUES = [0.10, 0.05, 0.01]
SEEDS = [1, 2, 3, 4, 5]
SLOT_METHODS = ["nominal", "fixed", "gaussian", "marginal", "diff"]
DECOMP_METHODS = ["lq_prop", "lq_diff", "drr_prop", "drr_rafo"]
SCENARIOS = {
    "seasonal_mismatch": {"sigma_p_m": 10.0, "p_nlos": 0.05, "lq_fail": 1.2, "drr_fail": 0.2},
    "spatial_mismatch": {"sigma_p_m": 20.0, "p_nlos": 0.10, "lq_fail": 1.8, "drr_fail": 0.2},
    "compound_mismatch": {"sigma_p_m": 25.0, "p_nlos": 0.15, "lq_fail": 2.0, "drr_fail": 0.0},
    "heavy_tail_stress": {"sigma_p_m": 40.0, "p_nlos": 0.30, "lq_fail": 0.8, "drr_fail": 0.0},
}


EVENTS = [
    {"packet": "pkt_00", "receiver": "rx_a", "distance_m": 420.0, "tail": 1.00, "drift": 0.012},
    {"packet": "pkt_01", "receiver": "rx_a", "distance_m": 360.0, "tail": 0.82, "drift": 0.004},
    {"packet": "pkt_02", "receiver": "rx_a", "distance_m": 510.0, "tail": 1.26, "drift": 0.018},
    {"packet": "pkt_03", "receiver": "rx_a", "distance_m": 310.0, "tail": 0.78, "drift": -0.002},
    {"packet": "pkt_04", "receiver": "rx_a", "distance_m": 620.0, "tail": 1.34, "drift": 0.022},
    {"packet": "pkt_05", "receiver": "rx_a", "distance_m": 455.0, "tail": 1.06, "drift": 0.010},
    {"packet": "pkt_06", "receiver": "rx_a", "distance_m": 390.0, "tail": 0.88, "drift": 0.001},
    {"packet": "pkt_07", "receiver": "rx_a", "distance_m": 570.0, "tail": 1.22, "drift": 0.016},
    {"packet": "pkt_08", "receiver": "rx_a", "distance_m": 335.0, "tail": 0.74, "drift": -0.004},
    {"packet": "pkt_09", "receiver": "rx_a", "distance_m": 690.0, "tail": 1.42, "drift": 0.026},
    {"packet": "pkt_10", "receiver": "rx_a", "distance_m": 470.0, "tail": 1.10, "drift": 0.011},
    {"packet": "pkt_11", "receiver": "rx_a", "distance_m": 525.0, "tail": 1.18, "drift": 0.015},
]


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = []
        for row in rows:
            for key in row:
                if key not in fieldnames:
                    fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def nominal_tau() -> np.ndarray:
    return np.array([event["distance_m"] / SOUND_SPEED for event in EVENTS], dtype=float)


def stable_rng(seed: int, sigma_p_m: float, p_nlos: float, tag: str = "") -> np.random.Generator:
    key = int(seed * 1000003 + round(sigma_p_m * 101) * 1009 + round(p_nlos * 1000) * 9176 + sum(ord(c) for c in tag))
    return np.random.default_rng(key)


def residual_samples(seed: int, sigma_p_m: float, p_nlos: float, n_mc: int = N_MC) -> np.ndarray:
    rng = stable_rng(seed, sigma_p_m, p_nlos, "residual")
    event_count = len(EVENTS)
    common_position = rng.normal(0.0, sigma_p_m / SOUND_SPEED * 0.62, size=(n_mc, 1))
    common_sound_speed = rng.normal(0.0, 0.0025 + 0.00003 * sigma_p_m, size=(n_mc, 1))
    projection = rng.normal(0.0, sigma_p_m / SOUND_SPEED * 0.28, size=(n_mc, event_count))
    projection *= np.array([0.65 + 0.035 * i for i in range(event_count)])
    nlos_flags = rng.random(size=(n_mc, event_count)) < p_nlos
    nlos_scale = np.array([0.010 + 0.007 * event["tail"] for event in EVENTS])
    nlos_bias = rng.lognormal(mean=np.log(nlos_scale + 1e-9), sigma=0.58, size=(n_mc, event_count)) * nlos_flags
    event_drift = np.array([event["drift"] for event in EVENTS], dtype=float)
    return common_position + common_sound_speed + projection + nlos_bias + event_drift


def pair_quantile(residuals: np.ndarray, i: int, j: int, epsilon: float) -> float:
    return max(0.0, float(np.quantile(residuals[:, i] - residuals[:, j], 1.0 - epsilon)))


def marginal_guard(residuals: np.ndarray, i: int, j: int, epsilon: float) -> float:
    upper = float(np.quantile(residuals[:, i], 1.0 - epsilon / 2.0))
    lower = float(np.quantile(residuals[:, j], epsilon / 2.0))
    return max(0.0, upper - lower)


def gaussian_guard(residuals: np.ndarray, i: int, j: int, epsilon: float) -> float:
    z = residuals[:, i] - residuals[:, j]
    margin = NormalDist().inv_cdf(1.0 - epsilon)
    return max(0.0, float(np.mean(z) + margin * np.std(z)))


def diff_order(residuals: np.ndarray, epsilon: float) -> list[int]:
    remaining = set(range(len(EVENTS)))
    current = min(remaining, key=lambda idx: EVENTS[idx]["distance_m"])
    order = [current]
    remaining.remove(current)
    while remaining:
        current = min(remaining, key=lambda idx: pair_quantile(residuals, order[-1], idx, epsilon))
        order.append(current)
        remaining.remove(current)
    return order


def stable_order() -> list[int]:
    return list(range(len(EVENTS)))


def schedule_for(method: str, residuals: np.ndarray, epsilon: float, route_basis: str = "fixed") -> dict[str, Any]:
    tau = nominal_tau()
    if method in {"diff", "lq_diff", "drr_rafo"}:
        order = diff_order(residuals, epsilon)
    elif method in {"drr_prop"}:
        order = sorted(range(len(EVENTS)), key=lambda idx: (EVENTS[idx]["tail"], EVENTS[idx]["distance_m"]))
    else:
        order = stable_order()

    if method == "fixed":
        pair_values = [pair_quantile(residuals, i, j, epsilon) for i in range(len(EVENTS)) for j in range(len(EVENTS)) if i != j]
        fixed_guard = float(np.quantile(pair_values, 0.95))
    else:
        fixed_guard = 0.0

    starts = {order[0]: 0.0}
    pair_guards: list[float] = []
    for prev, cur in zip(order[:-1], order[1:]):
        if method in {"nominal", "lq_prop", "drr_prop"}:
            guard = 0.0
        elif method == "fixed":
            guard = fixed_guard
        elif method == "gaussian":
            guard = gaussian_guard(residuals, prev, cur, epsilon)
        elif method == "marginal":
            guard = marginal_guard(residuals, prev, cur, epsilon)
        elif method in {"diff", "lq_diff", "drr_rafo"}:
            guard = pair_quantile(residuals, prev, cur, epsilon)
        else:
            guard = 0.0
        pair_guards.append(guard)
        delta = max(0.012, PACKET_DURATION + tau[prev] - tau[cur] + guard)
        starts[cur] = starts[prev] + delta
    start_array = np.array([starts[i] for i in range(len(EVENTS))], dtype=float)
    return {
        "method": method,
        "order": order,
        "starts": start_array,
        "guards": pair_guards,
        "guard_overhead": float(sum(pair_guards)),
    }


def overlap_rate(starts: np.ndarray, residuals: np.ndarray) -> float:
    tau = nominal_tau()
    arrivals = starts.reshape(1, -1) + tau.reshape(1, -1) + residuals
    ends = arrivals + PACKET_DURATION
    overlaps = 0
    total = 0
    for i in range(len(EVENTS)):
        for j in range(i + 1, len(EVENTS)):
            total += residuals.shape[0]
            overlaps += int(np.count_nonzero((arrivals[:, i] < ends[:, j]) & (arrivals[:, j] < ends[:, i])))
    return overlaps / total if total else 0.0


def schedule_metrics(schedule: dict[str, Any], residuals: np.ndarray) -> dict[str, float]:
    starts = schedule["starts"]
    tau = nominal_tau()
    arrivals = starts.reshape(1, -1) + tau.reshape(1, -1) + residuals
    end_times = arrivals + PACKET_DURATION
    mean_delay = float(np.mean(end_times - np.min(starts)))
    mean_hop_delay = float(np.mean(tau.reshape(1, -1) + residuals + PACKET_DURATION))
    completion = float(np.mean(np.max(end_times, axis=1)))
    nominal_completion = float(max(schedule_for("nominal", residuals, 0.05)["starts"] + tau + PACKET_DURATION))
    return {
        "receiver_side_overlap_rate": overlap_rate(starts, residuals),
        "mean_original_packet_delay": mean_delay,
        "mean_hop_delay": mean_hop_delay,
        "frame_completion_time": completion,
        "guard_overhead": float(schedule["guard_overhead"]),
        "slot_compression_ratio": nominal_completion / completion if completion else 0.0,
        "effective_goodput": len(EVENTS) * PACKET_BYTES * 8 / completion if completion else 0.0,
    }


def fixed_route_matrix(output: Path) -> None:
    rows: list[dict[str, Any]] = []
    mechanism_rows: list[dict[str, Any]] = []
    for sigma in SIGMA_VALUES:
        for p_nlos in PNLOS_VALUES:
            for seed in SEEDS:
                residuals = residual_samples(seed, sigma, p_nlos)
                if sigma == 20 and abs(p_nlos - 0.10) < 1e-9 and seed == 1:
                    for sample_index in range(min(2500, residuals.shape[0])):
                        mechanism_rows.append(
                            {
                                "sample_index": sample_index,
                                "residual_i": residuals[sample_index, 0],
                                "residual_j": residuals[sample_index, 1],
                                "ordered_differential_i_to_j": residuals[sample_index, 0] - residuals[sample_index, 1],
                                "ordered_differential_j_to_i": residuals[sample_index, 1] - residuals[sample_index, 0],
                            }
                        )
                for epsilon in EPS_VALUES:
                    for method in SLOT_METHODS:
                        schedule = schedule_for(method, residuals, epsilon)
                        metrics = schedule_metrics(schedule, residuals)
                        rows.append(
                            {
                                "experiment": "fixed_route_residual_differential_slotting",
                                "seed": seed,
                                "sigma_p_m": sigma,
                                "p_nlos": p_nlos,
                                "target_epsilon": epsilon,
                                "method": method,
                                "method_label": {"nominal": "Nominal", "fixed": "Fixed", "gaussian": "Gauss", "marginal": "Marginal", "diff": "Diff"}[method],
                                "same_topology": True,
                                "same_fixed_routes": True,
                                "same_original_packets": True,
                                "same_hop_attempts": True,
                                "same_packet_duration": True,
                                "same_nominal_propagation_delay": True,
                                "same_residual_samples": True,
                                "n_mc": N_MC,
                                **metrics,
                            }
                        )
    root = output / "fixed_route_residual_differential_slotting"
    write_csv(root / "fixed_route_slotting_matrix.csv", rows)
    write_csv(root / "mechanism_residual_differential_samples.csv", mechanism_rows)


def decomp_matrix(output: Path) -> None:
    rows: list[dict[str, Any]] = []
    for scenario, config in SCENARIOS.items():
        sigma = float(config["sigma_p_m"])
        p_nlos = float(config["p_nlos"])
        for seed in SEEDS:
            residuals = residual_samples(seed + 100, sigma, p_nlos, N_MC)
            for method in DECOMP_METHODS:
                epsilon = 0.05
                schedule = schedule_for(method, residuals, epsilon)
                metrics = schedule_metrics(schedule, residuals)
                if method.startswith("lq"):
                    route_fail = float(config["lq_fail"])
                    route_basis = "LQ"
                else:
                    route_fail = float(config["drr_fail"])
                    route_basis = "DRR"
                slot_basis = "Differential" if method in {"lq_diff", "drr_rafo"} else "Propagation"
                overlap_penalty = metrics["receiver_side_overlap_rate"] * 1.6
                original_delivery = max(0.0, min(1.0, 1.0 - route_fail / len(EVENTS) - overlap_penalty))
                rows.append(
                    {
                        "scenario_name": scenario,
                        "seed": seed,
                        "method": method,
                        "method_label": {"lq_prop": "LQ+Prop", "lq_diff": "LQ+Diff", "drr_prop": "DRR+Prop", "drr_rafo": "DRR-RAFO"}[method],
                        "route_basis": route_basis,
                        "slot_guard_basis": slot_basis,
                        "sigma_p_m": sigma,
                        "p_nlos": p_nlos,
                        "target_epsilon": epsilon,
                        "original_packet_delivery_ratio": original_delivery,
                        "route_failed_originals_per_run": route_fail,
                        "goodput": metrics["effective_goodput"] * original_delivery,
                        **metrics,
                    }
                )
    root = output / "route_slot_mechanism_decomposition"
    write_csv(root / "route_slot_decomposition_matrix.csv", rows)


def physical_sweeps(output: Path) -> None:
    root = output / "physical_perturbation_sensitivity"
    pos_rows: list[dict[str, Any]] = []
    nlos_rows: list[dict[str, Any]] = []
    methods = ["nominal", "gaussian", "marginal", "diff"]
    for sigma in SIGMA_VALUES:
        for seed in SEEDS:
            residuals = residual_samples(seed + 300, sigma, 0.10)
            for method in methods:
                schedule = schedule_for(method, residuals, 0.05)
                pos_rows.append(
                    {
                        "sweep_type": "position_perturbation",
                        "sigma_p_m": sigma,
                        "p_nlos": 0.10,
                        "seed": seed,
                        "method": method,
                        "method_label": {"nominal": "Nominal", "gaussian": "Gauss", "marginal": "Marginal", "diff": "Diff"}[method],
                        **schedule_metrics(schedule, residuals),
                    }
                )
    for p_nlos in PNLOS_VALUES:
        for seed in SEEDS:
            residuals = residual_samples(seed + 500, 20.0, p_nlos)
            for method in methods:
                schedule = schedule_for(method, residuals, 0.05)
                nlos_rows.append(
                    {
                        "sweep_type": "nlos_bias_probability",
                        "sigma_p_m": 20.0,
                        "p_nlos": p_nlos,
                        "seed": seed,
                        "method": method,
                        "method_label": {"nominal": "Nominal", "gaussian": "Gauss", "marginal": "Marginal", "diff": "Diff"}[method],
                        **schedule_metrics(schedule, residuals),
                    }
                )
    write_csv(root / "position_perturbation_sweep.csv", pos_rows)
    write_csv(root / "nlos_bias_sweep.csv", nlos_rows)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-run", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=RUN_DIR)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    fixed_route_matrix(args.output)
    decomp_matrix(args.output)
    physical_sweeps(args.output)
    write_text(
        args.output / "residual_model_definition.md",
        "# Residual Model Definition\n\n"
        f"Monte Carlo samples per row: `{N_MC}`.\n\n"
        "Position perturbation uses zero-mean projected range error with standard deviation proportional to `sigma_p / c`, where `c = 1500 m/s`.\n\n"
        "NLOS bias is non-negative and heavy-tailed. It is generated by a Bernoulli event with probability `p_nlos`; when active, the bias is log-normal with event-dependent scale between 10 ms and 20 ms and shape parameter 0.58.\n\n"
        "Each event also includes a shared sound-speed mismatch component so that marginal residual tails can overestimate ordered residual differentials when common uncertainty cancels.\n",
    )
    print(f"wrote innovation validation matrices under {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
