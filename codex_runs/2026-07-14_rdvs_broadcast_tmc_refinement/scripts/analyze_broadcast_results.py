#!/usr/bin/env python3
"""Analyze refined broadcast evidence and generate paper tables/reports."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

RUN_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RUN_ROOT / "scripts"))

from broadcast_transition_model import (  # noqa: E402
    BellhopArrivalDatabase,
    formation_geometry,
    generate_link_residuals,
    materialize_directed_links,
)
from run_broadcast_experiment_matrix import control_overhead_s  # noqa: E402


def paired_bootstrap(
    values: Iterable[float], seed: int, resamples: int = 10000
) -> tuple[float, float]:
    array = np.asarray(tuple(values), dtype=float)
    rng = np.random.default_rng(seed)
    means = np.mean(rng.choice(array, (resamples, len(array)), replace=True), axis=1)
    return float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        raise ValueError(f"No rows for {path}")
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def tex_escape(value: object) -> str:
    return str(value).replace("_", r"\_").replace("%", r"\%")


def write_tex_table(
    path: Path,
    headers: list[str],
    rows: list[list[object]],
    alignment: str,
) -> None:
    lines = [
        r"\begin{tabular}{" + alignment + "}",
        r"\hline",
        " & ".join(headers) + r" \\",
        r"\hline",
    ]
    lines.extend(" & ".join(tex_escape(value) for value in row) + r" \\" for row in rows)
    lines.extend([r"\hline", r"\end{tabular}", ""])
    path.write_text("\n".join(lines), encoding="utf-8")


def calibration_report(
    summary: pd.DataFrame, selected: dict[str, float]
) -> None:
    lines = ["# Matched Risk Calibration", ""]
    for method, epsilon in selected.items():
        row = summary[
            (summary["method"] == method) & (summary["epsilon"] == epsilon)
        ].iloc[0]
        lines.append(
            f"- {method}: epsilon={epsilon:.3f}, worst-regime transition-risk "
            f"UCB95={100*row['worst_case_transition_violation_ucb95']:.2f}%, "
            f"mean receiver overlap={100*row['mean_receiver_overlap_rate']:.3f}%, "
            f"mean cycle={row['mean_cycle_length_s']:.3f} s."
        )
    lines.extend(
        [
            "",
            "The two selected empirical tail indices differ because a Gaussian fit and "
            "an empirical quantile do not map the same nominal index to the same held-out risk.",
        ]
    )
    (RUN_ROOT / "reports" / "risk_calibration_report.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )


def paired_environment_findings(environment: pd.DataFrame) -> pd.DataFrame:
    metrics = {
        "cycle_length_s": "cycle",
        "receiver_overlap_rate": "overlap",
        "aggregate_delivered_reception_goodput_bps": "goodput",
        "all_destination_broadcast_success_ratio": "all_destination_success",
    }
    rows = []
    for regime in sorted(environment["regime"].unique()):
        target = environment[
            (environment["regime"] == regime)
            & (environment["method"] == "RDVS-MAC")
        ].set_index("seed")
        for baseline in (
            "Fixed-TDMA",
            "AB-style Det.",
            "Marginal-Guard",
            "Gaussian-Differential",
        ):
            other = environment[
                (environment["regime"] == regime)
                & (environment["method"] == baseline)
            ].set_index("seed")
            for metric, label in metrics.items():
                diff = target[metric] - other[metric]
                low, high = paired_bootstrap(
                    diff.values, 31000 + len(rows) * 17
                )
                relative = 100.0 * diff / np.maximum(np.abs(other[metric]), 1e-12)
                rel_low, rel_high = paired_bootstrap(
                    relative.values, 32000 + len(rows) * 19
                )
                rows.append(
                    {
                        "regime": regime,
                        "baseline": baseline,
                        "metric": label,
                        "sample_count": len(diff),
                        "paired_mean_difference": float(diff.mean()),
                        "paired_ci95_low": low,
                        "paired_ci95_high": high,
                        "paired_relative_difference_pct": float(relative.mean()),
                        "paired_relative_ci95_low_pct": rel_low,
                        "paired_relative_ci95_high_pct": rel_high,
                    }
                )
    return pd.DataFrame(rows)


def common_receiver_decomposition(
    config: dict[str, object], selected_empirical: float
) -> pd.DataFrame:
    database = BellhopArrivalDatabase(
        RUN_ROOT
        / "source_inputs"
        / "bellhop"
        / "woa23_april_18n150e_native_arrivals.json"
    )
    node_count = int(config["environment_node_count"])
    _, nominal, windows, _ = materialize_directed_links(
        database, formation_geometry(node_count)
    )
    rows = []
    epsilon = selected_empirical
    tail = max(epsilon / 2.0, 1e-6)
    for regime in config["residual_model_regimes"]:
        for seed in config["core_seeds"]:
            history = generate_link_residuals(
                regime, int(config["history_frames"]), nominal, windows, int(seed)
            )
            centers = np.zeros((node_count, node_count), dtype=float)
            for tx in range(node_count):
                for rx in range(node_count):
                    if tx != rx:
                        centers[tx, rx] = float(
                            np.median(history[:, tx, rx][np.isfinite(history[:, tx, rx])])
                        )
            centered = history - centers.reshape(1, node_count, node_count)
            paired_values = []
            marginal_values = []
            for left in range(node_count):
                for right in range(node_count):
                    if left == right:
                        continue
                    for receiver in range(node_count):
                        if receiver in (left, right):
                            continue
                        left_values = centered[:, left, receiver]
                        right_values = centered[:, right, receiver]
                        paired = left_values - right_values
                        paired_values.append(
                            float(np.quantile(paired[np.isfinite(paired)], 1.0 - epsilon))
                        )
                        marginal_values.append(
                            float(
                                np.quantile(
                                    left_values[np.isfinite(left_values)], 1.0 - tail
                                )
                                + np.quantile(
                                    -right_values[np.isfinite(right_values)], 1.0 - tail
                                )
                            )
                        )
            rows.append(
                {
                    "regime": regime,
                    "seed": seed,
                    "mean_empirical_paired_margin_s": float(np.mean(paired_values)),
                    "mean_independent_marginal_margin_s": float(
                        np.mean(marginal_values)
                    ),
                    "marginal_excess_s": float(
                        np.mean(marginal_values) - np.mean(paired_values)
                    ),
                }
            )
    return pd.DataFrame(rows)


def order_decomposition(cross: pd.DataFrame) -> pd.DataFrame:
    pivot = cross.pivot_table(
        index=["regime", "seed"],
        columns="order_type",
        values="empirical_reevaluated_cycle_s",
    ).reset_index()
    denominator = pivot["empirical optimal"]
    pivot["G_geom"] = (
        pivot["fixed nominal"] - pivot["deterministic optimal"]
    ) / denominator
    pivot["G_residual_order"] = (
        pivot["deterministic optimal"] - pivot["empirical optimal"]
    ) / denominator
    pivot["G_gaussian_to_empirical_order"] = (
        pivot["Gaussian optimal"] - pivot["empirical optimal"]
    ) / denominator
    return pivot


def dynamic_recovery(dynamic: pd.DataFrame, phase_length: int) -> pd.DataFrame:
    rows = []
    recovery_start = 3 * phase_length
    for (method, seed), group in dynamic.groupby(["method", "seed"]):
        group = group.sort_values("frame_index").copy()
        baseline = group[
            (group["frame_index"] >= phase_length - 20)
            & (group["frame_index"] < phase_length)
        ]["receiver_failure_rate"].mean()
        group["rolling_failure"] = (
            group["receiver_failure_rate"].rolling(5, min_periods=5).mean()
        )
        candidates = group[
            (group["frame_index"] >= recovery_start)
            & (group["rolling_failure"] <= baseline + 0.05)
            & (group["fallback_rate"] <= 0.10)
        ]
        recovery_cycles = (
            int(candidates.iloc[0]["frame_index"] - recovery_start + 1)
            if len(candidates)
            else np.nan
        )
        rows.append(
            {
                "method": method,
                "seed": seed,
                "stable_reference_failure_rate": baseline,
                "recovery_cycles": recovery_cycles,
                "recovered_within_phase": int(np.isfinite(recovery_cycles)),
            }
        )
    return pd.DataFrame(rows)


def control_sensitivity(
    scale_summary: pd.DataFrame, config: dict[str, object]
) -> pd.DataFrame:
    rows = []
    rdvs = scale_summary[scale_summary["method"] == "RDVS-MAC"]
    for _, row in rdvs.iterrows():
        node_count = int(row["node_count"])
        cycle = float(row["mean_cycle_length_s"])
        for update_period in (1, 2, 4, 8):
            altered = dict(config)
            altered["schedule_update_period"] = update_period
            overhead = control_overhead_s(node_count, altered)
            rows.append(
                {
                    "node_count": node_count,
                    "schedule_update_period": update_period,
                    "control_overhead_s": overhead,
                    "control_overhead_ratio": overhead / cycle,
                }
            )
    return pd.DataFrame(rows)


def write_environment_table() -> None:
    rows = [
        ["E1", "stable low residual", "low", "low", "low", "none"],
        ["E2", "receiver-common mismatch", "moderate", "low", "low", "common mode"],
        ["E3", "independent Gaussian residual", "moderate", "low", "moderate", "stationary"],
        ["E4", "late-ray Markov switching", "high", "moderate", "moderate", "mixture shift"],
        ["E5", "stratified slow drift", "moderate", "low", "periodic", "slow drift"],
        ["E6", "persistent NLOS and bursts", "high", "high", "high", "heavy-tail shift"],
    ]
    write_csv(
        RUN_ROOT / "data" / "environmental_residual_conditions.csv",
        [
            {
                "condition": row[0],
                "mechanism": row[1],
                "sound_speed_profile_mismatch": row[2],
                "nlos_probability": row[3],
                "multipath_excess_delay_spread": row[4],
                "residual_distribution_shift": row[5],
            }
            for row in rows
        ],
    )
    write_tex_table(
        RUN_ROOT / "tables" / "table_environmental_residual_conditions.tex",
        ["Case", "Residual mechanism", "SSP", "NLOS", "Multipath", "Shift"],
        rows,
        "llllll",
    )


def main() -> None:
    config = json.loads(
        (RUN_ROOT / "configs" / "broadcast_experiment.json").read_text(
            encoding="utf-8"
        )
    )
    selected = json.loads(
        (RUN_ROOT / "data" / "selected_risk_parameters.json").read_text(
            encoding="utf-8"
        )
    )
    calibration = pd.read_csv(RUN_ROOT / "data" / "fig3_calibration_summary.csv")
    environment = pd.read_csv(RUN_ROOT / "data" / "fig4_environment_runs.csv")
    cross = pd.read_csv(RUN_ROOT / "data" / "fig6_cross_order_runs.csv")
    dynamic = pd.read_csv(RUN_ROOT / "data" / "fig8_dynamic_frames.csv")
    scale_summary = pd.read_csv(RUN_ROOT / "data" / "fig7_scale_summary.csv")

    calibration_report(calibration, selected)
    paired = paired_environment_findings(environment)
    paired.to_csv(
        RUN_ROOT / "data" / "paired_environment_findings.csv", index=False
    )
    common = common_receiver_decomposition(config, selected["RDVS-MAC"])
    common.to_csv(
        RUN_ROOT / "data" / "fig5_common_receiver_decomposition.csv", index=False
    )
    orders = order_decomposition(cross)
    orders.to_csv(
        RUN_ROOT / "data" / "fig6_order_gain_decomposition.csv", index=False
    )
    recovery = dynamic_recovery(dynamic, int(config["dynamic_phase_cycles"]))
    recovery.to_csv(RUN_ROOT / "data" / "fig8_recovery_summary.csv", index=False)
    control = control_sensitivity(scale_summary, config)
    control.to_csv(
        RUN_ROOT / "data" / "control_overhead_sensitivity.csv", index=False
    )
    write_environment_table()

    order_summary = orders.groupby("regime")[
        ["G_geom", "G_residual_order", "G_gaussian_to_empirical_order"]
    ].mean()
    lines = [
        "# Geometry and Residual Order Value",
        "",
        "All orders are re-evaluated on the same empirical transition-cost matrix.",
        "",
    ]
    for regime, row in order_summary.iterrows():
        lines.append(
            f"- {regime}: geometry gain={100*row['G_geom']:.2f}%, "
            f"residual-order gain={100*row['G_residual_order']:.2f}%, "
            f"Gaussian-to-empirical order gap={100*row['G_gaussian_to_empirical_order']:.2f}%."
        )
    (RUN_ROOT / "reports" / "order_value_decomposition_report.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )

    recovery_summary = recovery.groupby("method").agg(
        mean_recovery_cycles=("recovery_cycles", "mean"),
        recovery_probability=("recovered_within_phase", "mean"),
    )
    dynamic_lines = [
        "# Observable-History Dynamic Adaptation",
        "",
        "Each environmental phase lasts 60 cycles, exceeding the 48-cycle history window. "
        "Residuals enter history only after successful decoding or detectable preamble.",
        "",
    ]
    for method, row in recovery_summary.iterrows():
        dynamic_lines.append(
            f"- {method}: recovery probability={100*row['recovery_probability']:.1f}%, "
            f"mean recovery={row['mean_recovery_cycles']:.1f} cycles among recovered seeds."
        )
    (RUN_ROOT / "reports" / "dynamic_mobility_report.md").write_text(
        "\n".join(dynamic_lines) + "\n", encoding="utf-8"
    )

    env_summary = pd.read_csv(RUN_ROOT / "data" / "fig4_environment_summary.csv")
    table_rows = []
    for _, row in env_summary.iterrows():
        table_rows.append(
            [
                row["regime"],
                row["method"],
                f"{row['mean_cycle_length_s']:.2f}",
                f"{100*row['mean_receiver_overlap_rate']:.2f}",
                f"{100*row['mean_broadcast_reception_ratio']:.2f}",
                f"{row['mean_aggregate_delivered_reception_goodput_bps']/1000:.2f}",
            ]
        )
    write_tex_table(
        RUN_ROOT / "tables" / "table_full_algorithm_metrics.tex",
        ["Case", "Method", "Cycle (s)", "Overlap (%)", "BRR (%)", "Goodput (kb/s)"],
        table_rows,
        "llrrrr",
    )
    calibration_rows = []
    for method, epsilon in selected.items():
        row = calibration[
            (calibration["method"] == method)
            & (calibration["epsilon"] == epsilon)
        ].iloc[0]
        calibration_rows.append(
            [
                method,
                f"{epsilon:.3f}",
                f"{100*row['worst_case_transition_violation_ucb95']:.2f}",
                f"{100*row['mean_receiver_overlap_rate']:.3f}",
                f"{row['mean_cycle_length_s']:.2f}",
            ]
        )
    write_tex_table(
        RUN_ROOT / "tables" / "table_risk_calibration.tex",
        ["Model", "Tail index", "Risk UCB (%)", "Overlap (%)", "Cycle (s)"],
        calibration_rows,
        "lrrrr",
    )
    write_tex_table(
        RUN_ROOT / "tables" / "table_order_gain_decomposition.tex",
        ["Case", "Geometry gain (%)", "Residual-order gain (%)", "Gauss-emp. gap (%)"],
        [
            [
                regime,
                f"{100*row['G_geom']:.2f}",
                f"{100*row['G_residual_order']:.2f}",
                f"{100*row['G_gaussian_to_empirical_order']:.2f}",
            ]
            for regime, row in order_summary.iterrows()
        ],
        "lrrr",
    )
    print("[analysis] complete")


if __name__ == "__main__":
    main()
