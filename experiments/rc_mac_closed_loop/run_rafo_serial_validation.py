#!/usr/bin/env python3
"""Validate residual-aware slot separation in a full-conflict serial frame."""

from __future__ import annotations

import argparse
import math
import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import residual_aware_frame_organizer as rafo
import utils_metrics as u


SCHEMES = [
    ("Serial-Nominal", "nominal"),
    ("Serial-FixedGuard", "fixed"),
    ("Serial-GaussianGuard", "gaussian"),
    ("Serial-RCGuard-Tail", "tail"),
    ("Serial-RCGuard-Cov", "cov"),
    ("Serial-RCGuard-Full", "full"),
]

RESIDUAL_SCENARIOS = [
    "benign_correlated",
    "same_direction_correlated",
    "opposite_direction_tail",
    "bursty_nlos_tail",
    "heavy_tailed_mismatch",
]


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "font.size": 8,
            "axes.labelsize": 8,
            "axes.titlesize": 8,
            "legend.fontsize": 6.8,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "axes.linewidth": 0.7,
            "lines.linewidth": 1.05,
            "lines.markersize": 3.8,
            "figure.dpi": 300,
            "savefig.dpi": 300,
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
        }
    )


def opportunities() -> list[rafo.TransmissionOpportunity]:
    delays = [0.820, 0.856, 0.832, 0.884, 0.846]
    return [
        rafo.TransmissionOpportunity(f"U{i+1}->G", f"U{i+1}", "G", f"flow{i+1}", delays[i], 0.044, 1.0, "serial_local")
        for i in range(5)
    ]


def laplace(rng: random.Random, scale: float) -> float:
    x = rng.random() - 0.5
    return -scale * math.copysign(math.log(1.0 - 2.0 * abs(x)), x)


def residual_series(scenario: str, opp_ids: list[str], cycles: int, seed: int) -> dict[str, list[float]]:
    rng = random.Random(seed)
    common = [rng.gauss(0.0, 0.0045) for _ in range(cycles)]
    slow = [0.003 * math.sin(2.0 * math.pi * t / 41.0) for t in range(cycles)]
    histories = {opp_id: [] for opp_id in opp_ids}
    for t in range(cycles):
        for idx, opp_id in enumerate(opp_ids):
            sign = 1.0 if idx % 2 == 0 else -1.0
            link_bias = (idx - 2.0) * 0.0008
            if scenario == "benign_correlated":
                value = 0.70 * common[t] + rng.gauss(0.0, 0.0016)
            elif scenario == "same_direction_correlated":
                value = common[t] + slow[t] + link_bias * 0.25 + rng.gauss(0.0, 0.0018)
            elif scenario == "opposite_direction_tail":
                tail = 0.020 + rng.random() * 0.016 if (t + idx) % 17 == 0 and idx >= 2 else 0.0
                value = sign * 0.85 * common[t] + link_bias + rng.gauss(0.0, 0.0024) + tail
            elif scenario == "bursty_nlos_tail":
                burst = 0.026 + rng.random() * 0.020 if t % 19 in {0, 1} and idx in {1, 3} else 0.0
                value = 0.45 * common[t] + rng.gauss(0.0, 0.0026) + burst
            elif scenario == "heavy_tailed_mismatch":
                value = slow[t] * sign + link_bias + laplace(rng, 0.0055)
            else:
                raise ValueError(scenario)
            histories[opp_id].append(value)
    return histories


def run(args: argparse.Namespace) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    opps = opportunities()
    opp_map = {o.opp_id: o for o in opps}
    opp_ids = [o.opp_id for o in opps]
    graph = rafo.ConflictGraph.from_opportunities(opps, complete=True)
    frame = rafo.CandidateFrame.serial(opp_ids, label="fixed_serial_order")
    rows: list[dict[str, object]] = []
    risk_rows: list[dict[str, object]] = []
    for si, scenario in enumerate(RESIDUAL_SCENARIOS):
        histories = residual_series(scenario, opp_ids, args.cycles, args.seed + 1000 * si)
        for cycle in range(args.window, args.cycles):
            window_hist = {opp_id: vals[cycle - args.window : cycle] for opp_id, vals in histories.items()}
            matrix = rafo.ResidualRiskMatrix.from_histories(window_hist, q_min_s=args.q_min_s)
            residuals = {opp_id: histories[opp_id][cycle] for opp_id in opp_ids}
            for scheme, policy in SCHEMES:
                ev = rafo.evaluate_frame(opp_map, frame, matrix, graph, residuals, policy, fixed_guard_s=args.fixed_guard_s)
                rows.append(
                    {
                        "experiment": "rafo_serial_validation",
                        "scenario": scenario,
                        "scheme": scheme,
                        "cycle": cycle,
                        "transmission_order": "|".join(opp_ids),
                        "complete_conflict_graph": 1,
                        "spatial_reuse_enabled": 0,
                        "timing_collision_rate": ev.timing_collision_rate,
                        "frame_length_s": ev.frame_length_s,
                        "mean_packet_delay_s": ev.mean_packet_delay_s,
                        "p95_packet_delay_s": ev.p95_packet_delay_s,
                        "guard_overhead_s": ev.guard_overhead_s,
                        "mean_guard_s": ev.mean_guard_s,
                        "residual_risk_cost": ev.residual_risk_cost,
                    }
                )
            if cycle == args.window:
                for key, risk in sorted(matrix.pair_risks.items()):
                    risk_rows.append(
                        {
                            "scenario": scenario,
                            "opp_i": key[0],
                            "opp_j": key[1],
                            "q_tail_ij": risk.q_tail_ij,
                            "q_cov_ij": risk.q_cov_ij,
                            "rho_ij": risk.rho_ij,
                            "risk_cost_ij": risk.risk_cost_ij,
                            "recommended_guard_ij": risk.recommended_guard_ij,
                            "residual_pair_type": risk.residual_pair_type,
                            "sample_count": risk.sample_count,
                            "burst_ratio": risk.burst_ratio,
                        }
                    )
    summary = rafo.summarize_rows(
        rows,
        ["scenario", "scheme"],
        [
            "timing_collision_rate",
            "frame_length_s",
            "mean_packet_delay_s",
            "p95_packet_delay_s",
            "guard_overhead_s",
            "mean_guard_s",
            "residual_risk_cost",
        ],
    )
    args.output_dir.mkdir(parents=True, exist_ok=True)
    u.write_csv(args.output_dir / "serial_validation_cycle_metrics.csv", rows)
    u.write_csv(args.output_dir / "serial_validation_summary.csv", summary)
    u.write_csv(args.output_dir / "serial_validation_pair_risk_snapshot.csv", risk_rows)
    plot(summary, args.output_dir)
    return rows, summary


def plot(summary: list[dict[str, object]], output_dir: Path) -> None:
    style()
    scheme_order = [s for s, _ in SCHEMES]
    rows = []
    for scheme in scheme_order:
        vals = [r for r in summary if r["scheme"] == scheme]
        rows.append(
            {
                "scheme": scheme,
                "mean_delay": rafo.mean(float(v["mean_packet_delay_s_mean"]) for v in vals),
                "collision": rafo.mean(float(v["timing_collision_rate_mean"]) for v in vals),
                "guard": rafo.mean(float(v["mean_guard_s_mean"]) for v in vals),
            }
        )
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    colors = ["#0072BD", "#D95319", "#7E2F8E", "#77AC30", "#4DBEEE", "#A2142F"]
    markers = ["o", "s", "^", "D", "v", "P"]
    for idx, row in enumerate(rows):
        ax.plot(row["mean_delay"], row["collision"], marker=markers[idx], color=colors[idx], markerfacecolor="white", linestyle="None", label=row["scheme"].replace("Serial-", ""))
    ordered = sorted(rows, key=lambda r: r["mean_delay"])
    ax.plot([r["mean_delay"] for r in ordered], [r["collision"] for r in ordered], color="0.55", linewidth=0.7, linestyle="--")
    ax.set_xlabel("mean packet delay (s)")
    ax.set_ylabel("timing collision rate")
    ax.legend(frameon=True, edgecolor="0.2", fancybox=False, loc="best")
    fig.tight_layout(pad=0.55)
    fig.savefig(output_dir / "fig_rafo_serial_slot_optimization.svg", bbox_inches="tight")
    fig.savefig(output_dir / "fig_rafo_serial_slot_optimization.pdf", bbox_inches="tight")
    plt.close(fig)
    u.write_csv(output_dir / "fig_rafo_serial_slot_optimization_source.csv", rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent / "results" / "rafo_serial_validation")
    parser.add_argument("--cycles", type=int, default=120)
    parser.add_argument("--window", type=int, default=24)
    parser.add_argument("--seed", type=int, default=20260618)
    parser.add_argument("--fixed-guard-s", type=float, default=0.012)
    parser.add_argument("--q-min-s", type=float, default=0.0015)
    args = parser.parse_args()
    _, summary = run(args)
    print(f"wrote {args.output_dir / 'serial_validation_summary.csv'} ({len(summary)} rows)")


if __name__ == "__main__":
    main()
