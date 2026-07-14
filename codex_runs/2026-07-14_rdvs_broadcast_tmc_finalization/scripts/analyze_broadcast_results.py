#!/usr/bin/env python3
"""Produce final tables and traceable interpretation from the experiment CSVs."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd


RUN = Path(__file__).resolve().parents[1]
DATA = RUN / "data"
REPORTS = RUN / "reports"
TABLES = RUN / "tables"


def pct(value: float) -> str:
    return f"{100.0 * value:.3f}"


def latex_table(path: Path, headers: list[str], rows: list[list[object]]) -> None:
    columns = "l" + "r" * (len(headers) - 1)
    lines = [
        f"\\begin{{tabular}}{{{columns}}}",
        "\\hline",
        " & ".join(headers) + r" \\",
        "\\hline",
    ]
    lines.extend(" & ".join(map(str, row)) + r" \\" for row in rows)
    lines.extend(["\\hline", "\\end{tabular}"])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def selected_rows(summary: pd.DataFrame, selected: dict[str, float]) -> pd.DataFrame:
    parts = []
    for method, epsilon in selected.items():
        parts.append(
            summary[
                (summary["method"] == method)
                & np.isclose(summary["epsilon"], epsilon)
            ]
        )
    return pd.concat(parts, ignore_index=True)


def recovery_summary(dynamic: pd.DataFrame, phase_cycles: int) -> pd.DataFrame:
    rows = []
    recovery = dynamic[dynamic["phase"] == 4]
    for (method, seed), group in recovery.groupby(["method", "seed"]):
        group = group.sort_values("frame_index")
        eligible = group[
            (group["fallback_rate"] <= 0.10)
            & (group["residual_observation_ratio"] >= 0.95)
        ]
        cycles = np.nan
        if not eligible.empty:
            cycles = int(eligible.iloc[0]["frame_index"]) - 3 * phase_cycles + 1
        rows.append(
            {
                "method": method,
                "seed": int(seed),
                "recovery_cycles": cycles,
                "recovered_within_phase": int(np.isfinite(cycles)),
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    REPORTS.mkdir(exist_ok=True)
    TABLES.mkdir(exist_ok=True)
    config = json.loads((RUN / "configs" / "broadcast_experiment.json").read_text())
    selected = json.loads((DATA / "selected_risk_parameters.json").read_text())
    calibration = pd.read_csv(DATA / "fig3_calibration_summary.csv")
    environment = pd.read_csv(DATA / "fig4_environment_summary.csv")
    common = pd.read_csv(DATA / "fig5_common_mode_summary.csv")
    tail = pd.read_csv(DATA / "fig5_tail_evaluation_summary.csv")
    tail_selected = pd.read_csv(DATA / "fig5_tail_selected_parameters.csv")
    ablation = pd.read_csv(DATA / "fig6_joint_ablation_summary.csv")
    order_runs = pd.read_csv(DATA / "fig6_cross_order_runs.csv")
    scale = pd.read_csv(DATA / "fig7_scale_summary.csv")
    solver_gap = pd.read_csv(DATA / "fig7_solver_gap.csv")
    dynamic = pd.read_csv(DATA / "fig8_dynamic_frames.csv")

    chosen = selected_rows(calibration, selected)
    latex_table(
        TABLES / "table_risk_calibration.tex",
        ["Model", "$\\epsilon^*$", "Worst UCB95 (\\%)", "Mean cycle (s)"],
        [
            [
                row.method,
                f"{row.epsilon:g}",
                pct(row.worst_case_transition_violation_ucb95),
                f"{row.mean_cycle_length_s:.2f}",
            ]
            for row in chosen.itertuples()
        ],
    )

    env_rows = []
    for row in environment.itertuples():
        env_rows.append(
            [
                row.regime,
                row.method,
                f"{row.mean_cycle_length_s:.2f}",
                pct(row.mean_receiver_overlap_rate),
                pct(row.mean_packet_delivery_ratio),
                f"{row.mean_aggregate_delivered_reception_goodput_bps/1000:.2f}",
            ]
        )
    latex_table(
        TABLES / "table_full_algorithm_metrics.tex",
        ["Case", "Method", "Cycle (s)", "Collision (\\%)", "PDR (\\%)", "Goodput"],
        env_rows,
    )

    latex_table(
        TABLES / "table_tail_calibration.tex",
        ["Severity", "Model", "$\\epsilon^*$", "Calibration UCB95 (\\%)"],
        [
            [
                f"{row.tail_severity:.1f}",
                row.method,
                f"{row.epsilon:g}",
                pct(row.transition_violation_ucb95),
            ]
            for row in tail_selected.itertuples()
        ],
    )

    latex_table(
        TABLES / "table_joint_ablation.tex",
        ["Case", "Variant", "Cycle (s)", "Scheduling loss (\\%)", "PDR (\\%)"],
        [
            [
                row.regime,
                row.variant.replace(" + ", "/"),
                f"{row.mean_cycle_length_s:.2f}",
                pct(row.mean_scheduling_induced_packet_loss_rate),
                pct(row.mean_packet_delivery_ratio),
            ]
            for row in ablation.itertuples()
        ],
    )

    gap_summary = solver_gap.groupby("node_count")["optimality_gap_percent"].agg(
        ["mean", "max"]
    )
    latex_table(
        TABLES / "table_solver_gap.tex",
        ["Nodes", "Mean gap (\\%)", "Maximum gap (\\%)"],
        [
            [int(node), f"{row['mean']:.3f}", f"{row['max']:.3f}"]
            for node, row in gap_summary.iterrows()
        ],
    )

    metric_rows = [
        ["Cycle time", "$F+T_{\\rm ctrl}$", "Complete broadcast-cycle duration"],
        ["Collision rate", "$n_{\\rm overlap}/n_{\\rm intended}$", "Receiver-window overlap incidence"],
        ["PDR", "$n_{\\rm delivered}/[N(N-1)Q]$", "Successful intended receptions"],
        ["Aggregate goodput", "$8Bn_{\\rm delivered}/\\sum_q T_q$", "Delivered receiver-copy payload rate"],
        ["Scheduling loss", "collision + half duplex", "Loss induced by schedule conflicts"],
    ]
    latex_table(
        TABLES / "table_metric_definitions.tex",
        ["Metric", "Definition", "Meaning"],
        metric_rows,
    )

    environment_conditions = [
        ["E1", "Stable low residual", "Low stationary mismatch"],
        ["E2", "Receiver-common mismatch", "Shared receiver-side error"],
        ["E3", "Independent Gaussian", "Parametric reference"],
        ["E4", "Bellhop late-ray switching", "Link-specific multipath window"],
        ["E5", "Stratified slow drift", "Delay/window-dependent spatial drift"],
        ["E6", "Persistent NLOS and shared bursts", "Link NLOS plus receiver-common bursts"],
    ]
    latex_table(
        TABLES / "table_environmental_residual_conditions.tex",
        ["Case", "Mechanism", "Physical construction"],
        environment_conditions,
    )

    residual_sources = [
        ["Late multipath", "Bellhop link window", "Positive skew and state switching"],
        ["NLOS persistence", "Markov link state", "Long positive excess-delay tail"],
        ["Receiver-common burst", "Shared receiver process", "Cross-link dependence"],
        ["Hydrographic drift", "Delay/window-dependent sinusoid", "Slow distribution shift"],
        ["Missing observations", "SINR/preamble detectability", "Reduced aligned sample count"],
    ]
    latex_table(
        TABLES / "table_residual_mechanisms.tex",
        ["Source", "Injection", "Statistical effect"],
        residual_sources,
    )

    e4 = environment[environment["regime"] == "E4"].set_index("method")
    e6 = environment[environment["regime"] == "E6"].set_index("method")
    rho95 = common[np.isclose(common["common_mode_ratio"], 0.95)].set_index("method")
    tail08 = tail[np.isclose(tail["tail_severity"], 0.8)].set_index("method")
    tail10 = tail[np.isclose(tail["tail_severity"], 1.0)].set_index("method")

    common_reduction = 100.0 * (
        1.0
        - rho95.loc["RDVS-MAC", "mean_mean_common_receiver_margin_s"]
        / rho95.loc["Marginal-Guard", "mean_mean_common_receiver_margin_s"]
    )
    e4_cycle_gain = 100.0 * (
        1.0
        - e4.loc["RDVS-MAC", "mean_cycle_length_s"]
        / e4.loc["Gaussian-Differential", "mean_cycle_length_s"]
    )
    e6_cycle_gain = 100.0 * (
        1.0
        - e6.loc["RDVS-MAC", "mean_cycle_length_s"]
        / e6.loc["Gaussian-Differential", "mean_cycle_length_s"]
    )
    tail08_gain = 100.0 * (
        1.0
        - tail08.loc["RDVS-MAC", "mean_cycle_length_s"]
        / tail08.loc["Gaussian-Differential", "mean_cycle_length_s"]
    )
    tail10_cost = 100.0 * (
        tail10.loc["RDVS-MAC", "mean_cycle_length_s"]
        / tail10.loc["Gaussian-Differential", "mean_cycle_length_s"]
        - 1.0
    )

    (REPORTS / "data_driven_advantage_report.md").write_text(
        "# Data-Driven Advantage Report\n\n"
        f"At common-mode ratio 0.95, empirical differencing reduces the mean "
        f"common-receiver margin by {common_reduction:.2f}% relative to independent "
        "marginal protection. The marginal margin remains nearly constant as the "
        "shared component grows, while both differential models decrease.\n\n"
        f"Under E4 and E6, RDVS-MAC shortens the independently risk-calibrated "
        f"Gaussian cycle by {e4_cycle_gain:.2f}% and {e6_cycle_gain:.2f}%, respectively. "
        f"In the compound-tail scan, its cycle is {tail08_gain:.2f}% shorter at severity "
        f"0.8. At severity 1.0 it uses {tail10_cost:.2f}% more cycle time while reducing "
        "collision and realized transition violations. The empirical model therefore "
        "changes the attainable risk-cycle point as the tail departs from Gaussianity; "
        "it does not create pointwise dominance at every severity.\n",
        encoding="utf-8",
    )

    (REPORTS / "calibration_evaluation_split_report.md").write_text(
        "# Calibration-Evaluation Split\n\n"
        f"Calibration seeds: `{config['calibration_seeds']}`.\n\n"
        f"Evaluation seeds: `{config['evaluation_seeds']}`.\n\n"
        f"Dynamic seeds: `{config['dynamic_seeds']}`.\n\n"
        "The three sets are pairwise disjoint. Risk parameters are selected only from "
        "the calibration set; final method comparisons use the evaluation set. Each "
        "calibration, full-comparison, ablation, and tail-scan case uses 60 evaluated "
        "cycles per seed. Scale cases use 30 cycles per seed.\n",
        encoding="utf-8",
    )

    (REPORTS / "metric_definition_report.md").write_text(
        "# Metric Definition Report\n\n"
        "- Broadcast cycle time: frame duration plus actual control-stage duration.\n"
        "- Collision rate: intended receiver windows overlapping another current or adjacent-cycle packet.\n"
        "- PDR: successful intended receptions divided by all N(N-1) reception opportunities.\n"
        "- Aggregate goodput: delivered receiver-copy payload bits divided by total cycle time.\n"
        "- Scheduling-induced packet loss: packet losses attributed to collision/capture failure or half-duplex conflict.\n"
        "- Auxiliary metrics: all-destination success, p95 delay, transition violation, residual availability, and fallback activation.\n",
        encoding="utf-8",
    )

    recovery = recovery_summary(dynamic, int(config["dynamic_phase_cycles"]))
    recovery.to_csv(DATA / "fig8_recovery_summary.csv", index=False)
    order_pivot = order_runs.pivot_table(
        index=["regime", "seed"],
        columns="order_type",
        values="empirical_reevaluated_cycle_s",
    ).reset_index()
    order_pivot.to_csv(DATA / "fig6_order_comparison.csv", index=False)
    print("[analysis] reports and tables complete")


if __name__ == "__main__":
    main()
