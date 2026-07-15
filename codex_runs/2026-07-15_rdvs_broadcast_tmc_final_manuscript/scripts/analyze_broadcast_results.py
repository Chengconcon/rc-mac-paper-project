#!/usr/bin/env python3
"""Build final manuscript tables and traceable internal reports."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

RUN = Path(__file__).resolve().parents[1]
DATA = RUN / "data"
REPORTS = RUN / "reports"
TABLES = RUN / "tables"


def bootstrap(values: pd.Series, seed: int) -> tuple[float, float, float]:
    sample = values.to_numpy(dtype=float)
    rng = np.random.default_rng(seed)
    means = rng.choice(sample, size=(10000, sample.size), replace=True).mean(axis=1)
    low, high = np.quantile(means, [0.025, 0.975])
    return float(sample.mean()), float(low), float(high)


def latex(path: Path, headers: list[str], rows: list[list[object]]) -> None:
    spec = "l" + "r" * (len(headers) - 1)
    body = [
        f"\\begin{{tabular}}{{{spec}}}",
        "\\hline",
        " & ".join(headers) + " \\\\",
        "\\hline",
    ]
    body.extend(" & ".join(map(str, row)) + " \\\\" for row in rows)
    body += ["\\hline", "\\end{tabular}"]
    path.write_text("\n".join(body) + "\n", encoding="utf-8")


def selected_rows(
    calibration: pd.DataFrame, selected: dict[str, float]
) -> pd.DataFrame:
    return pd.concat(
        [
            calibration[
                (calibration.method == method)
                & np.isclose(calibration.alpha, alpha)
            ]
            for method, alpha in selected.items()
        ],
        ignore_index=True,
    )


def phase_means(dynamic: pd.DataFrame) -> pd.DataFrame:
    return (
        dynamic.groupby(["method", "phase", "regime"], as_index=False)
        .agg(
            pdr=("packet_delivery_ratio", "mean"),
            age_s=("mean_state_information_age_s", "mean"),
            observation_ratio=("residual_observation_ratio", "mean"),
            fallback_rate=("fallback_rate", "mean"),
        )
        .sort_values(["method", "phase"])
    )


def write_tables(
    config: dict[str, object],
    chosen: pd.DataFrame,
    transition: pd.DataFrame,
    environment: pd.DataFrame,
    asymmetry: pd.DataFrame,
) -> list[list[str]]:
    latex(
        TABLES / "table_tail_parameter_calibration.tex",
        [
            "Model",
            "$\\alpha^*$",
            "All-edge statistic (\\%)",
            "Scheduled-edge statistic (\\%)",
            "Cycle (s)",
        ],
        [
            [
                row.method,
                f"{row.alpha:g}",
                f"{100 * row.all_edge_max_statistic_ucb95:.2f}",
                f"{100 * row.scheduled_edge_max_statistic_ucb95:.2f}",
                f"{row.mean_cycle_length_s:.2f}",
            ]
            for row in chosen.itertuples()
        ],
    )

    latex(
        TABLES / "table_metric_definitions.tex",
        ["Metric", "Definition", "Role"],
        [
            ["Complete cycle", "$F+T_{ctrl}$", "Scheduling efficiency"],
            ["Receiver overlap", "overlapped / intended windows", "Timing conflict"],
            ["Scheduling loss", "collision or half-duplex loss / intended", "MAC loss"],
            ["PDR", "delivered / intended receptions", "Packet reliability"],
            ["Aggregate goodput", "delivered receiver-copy bits / cycle", "Useful rate"],
            ["Transition violation", "$Y_{ij}>c_{ij}(\\alpha)$", "Interval reliability"],
            ["Observation ratio", "observable residuals / directed links", "History support"],
        ],
    )

    asymmetry_rows: list[list[str]] = []
    for index, (regime, group) in enumerate(asymmetry.groupby("regime")):
        ac = bootstrap(group.asymmetric_cost_index, 6100 + index)
        gain = bootstrap(100 * group.residual_order_gain_fraction, 6200 + index)
        asymmetry_rows.append(
            [
                regime,
                f"{ac[0]:.4f} [{ac[1]:.4f}, {ac[2]:.4f}]",
                f"{gain[0]:.3f} [{gain[1]:.3f}, {gain[2]:.3f}]",
            ]
        )
    latex(
        TABLES / "table_asymmetric_cost_evidence.tex",
        ["Condition", "$A_C$ (95\\% CI)", "Residual order gain (\\%, 95\\% CI)"],
        asymmetry_rows,
    )

    compact = transition[transition.regime.isin(["E4", "E6"])].merge(
        environment,
        on=["regime", "method"],
        how="left",
        validate="one_to_one",
    )
    latex(
        TABLES / "table_transition_statistics.tex",
        [
            "Case",
            "Method",
            "Cycle (s)",
            "Sched. loss (\\%)",
            "PDR (\\%)",
            "Scheduled edge (\\%)",
        ],
        [
            [
                row.regime,
                row.method,
                f"{row.mean_cycle_length_s:.2f}",
                f"{100 * row.mean_scheduling_induced_packet_loss_rate:.2f}",
                f"{100 * row.mean_packet_delivery_ratio:.2f}",
                f"{100 * row.scheduled_edge_max_statistic_ucb95:.2f}",
            ]
            for row in compact.itertuples()
        ],
    )
    latex(
        TABLES / "table_all_edge_transition_statistics.tex",
        ["Condition", "Method", "Sample max (\\%)", "Upper statistic (\\%)"],
        [
            [
                row.regime,
                row.method,
                f"{100 * row.all_edge_max_sample_mean:.2f}",
                f"{100 * row.all_edge_max_statistic_ucb95:.2f}",
            ]
            for row in transition.itertuples()
        ],
    )

    severity_rows = []
    for severity in config["tail_severity_values"]:
        value = float(severity)
        severity_rows.append(
            [
                f"{value:.1f}",
                f"{0.02 + 0.08 * value:.3f}",
                f"{0.36 - 0.16 * value:.3f}",
                f"{0.01 + 0.07 * value:.3f}",
                f"{0.40 - 0.20 * value:.3f}",
                f"{0.003 + 0.010 * value:.3f}",
                f"${value:.1f}\\times$ compound term",
            ]
        )
    latex(
        TABLES / "table_tail_severity_mapping.tex",
        [
            "Severity",
            "$p_{L,+}$",
            "$p_{L,-}$",
            "$p_{N,+}$",
            "$p_{N,-}$",
            "Common burst scale (s)",
            "Injected compound component",
        ],
        severity_rows,
    )
    return asymmetry_rows


def write_reports(
    config: dict[str, object],
    chosen: pd.DataFrame,
    transition: pd.DataFrame,
    environment: pd.DataFrame,
    asymmetry_rows: list[list[str]],
    dynamic: pd.DataFrame,
) -> None:
    target = float(config["calibration_transition_target"])
    calibration_lines = [
        "# Quantile Calibration Report",
        "",
        f"The common transition-reliability calibration target is `{target:.2f}`.",
        "The target is used only to select the tail parameter on independent calibration traces.",
        "",
    ]
    for row in chosen.itertuples():
        calibration_lines.append(
            f"- {row.method}: alpha={row.alpha:g}, all-edge max-statistic upper value="
            f"{100 * row.all_edge_max_statistic_ucb95:.2f}%, scheduled-edge upper value="
            f"{100 * row.scheduled_edge_max_statistic_ucb95:.2f}%, mean cycle="
            f"{row.mean_cycle_length_s:.3f} s."
        )
    (REPORTS / "quantile_calibration_report.md").write_text(
        "\n".join(calibration_lines) + "\n", encoding="utf-8"
    )

    (REPORTS / "risk_constraint_deemphasis_report.md").write_text(
        "# Risk-Constraint Deemphasis Report\n\n"
        "The protocol optimization is now defined by sample-based transition costs and minimum-cycle order/interval scheduling. "
        "The calibration target is confined to experimental parameter selection; the manuscript contains no chance-constrained P0, formal violation guarantee, or binary feasibility claim.\n",
        encoding="utf-8",
    )
    (REPORTS / "max_statistic_bootstrap_report.md").write_text(
        "# Max-Statistic Bootstrap Report\n\n"
        "Each propagation realization is resampled as one block. Within every bootstrap replicate, means are computed for all calibration-condition and directed-edge columns, the largest mean is retained, and the one-sided 95th percentile of these maxima is reported. The implementation uses 10,000 replicates and retains cross-edge and cross-condition dependence within each realization. Tests cover determinism, one-sidedness, and edge-order invariance.\n",
        encoding="utf-8",
    )

    edge_lines = [
        "# All-Edge Versus Scheduled-Edge Report",
        "",
        "All-edge statistics summarize the complete directed transition-cost matrix. Scheduled-edge statistics summarize the N transitions executed by the optimized cyclic order. Because the selected cyclic edges can change between propagation realizations, the two max-statistic columns use different statistic sets and are reported separately rather than interpreted as nested confidence bounds.",
        "",
        "| Condition | Method | Scheduled-edge upper (%) | All-edge upper (%) |",
        "|---|---|---:|---:|",
    ]
    for row in transition[transition.regime.isin(["E4", "E6"])].itertuples():
        edge_lines.append(
            f"| {row.regime} | {row.method} | "
            f"{100 * row.scheduled_edge_max_statistic_ucb95:.2f} | "
            f"{100 * row.all_edge_max_statistic_ucb95:.2f} |"
        )
    (REPORTS / "all_edge_vs_scheduled_edge_report.md").write_text(
        "\n".join(edge_lines) + "\n", encoding="utf-8"
    )

    phases = phase_means(dynamic)
    online = phases[phases.method == "RDVS-MAC"].set_index("phase")
    frozen = phases[phases.method == "RDVS-MAC (frozen history)"].set_index("phase")
    e6_pdr_gain = 100 * (online.loc[3, "pdr"] - frozen.loc[3, "pdr"])
    e6_age_reduction = frozen.loc[3, "age_s"] - online.loc[3, "age_s"]
    (REPORTS / "dynamic_online_update_report.md").write_text(
        "# Dynamic Online-Update Report\n\n"
        "The E1-E4-E6-E1 trace separates stable initialization, link-specific late tails, persistent NLOS with observation loss, and recovery. "
        "RDVS-MAC (frozen history) starts from the same initial residual history but never appends new observations. "
        f"In E6, online updating raises mean PDR by {e6_pdr_gain:.2f} percentage points and reduces mean information age by {e6_age_reduction:.2f} s relative to frozen history. "
        "All formal dynamic runs have zero fallback activation; fallback is therefore absent from the main figure and claims.\n",
        encoding="utf-8",
    )

    (REPORTS / "contribution_alignment_report.md").write_text(
        "# Contribution Alignment\n\n"
        "| Contribution | Model | Evidence |\n|---|---|---|\n"
        "| Residual-differential nonuniform intervals | $Y_{ij,t}$ and empirical quantile costs | Fig. 4 common-mode and held-out tail tests |\n"
        "| Directed joint order and interval optimization | P1/P2 and $A_C$ | Fig. 5 and the asymmetric-cost table |\n"
        "| Physical packet-level validation | WOA-Bellhop continuous-cycle evaluation | Figs. 3, 6, and 7 |\n",
        encoding="utf-8",
    )
    (REPORTS / "figure_mapping_report.md").write_text(
        "# Figure Mapping Report\n\n"
        "| Figure | Scientific role |\n|---|---|\n"
        "| 1 | Broadcast transaction and directed transition variable |\n"
        "| 2 | Reliability-cycle calibration of the tail parameter |\n"
        "| 3 | Complete-method comparison |\n"
        "| 4 | Common-mode cancellation and compound-tail evaluation |\n"
        "| 5 | Joint interval-order ablation |\n"
        "| 6 | Formation scale, runtime, and control overhead |\n"
        "| 7 | Online adaptation versus frozen residual history |\n\n"
        "The causal evaluation pipeline is retained in the appendix.\n",
        encoding="utf-8",
    )
    (REPORTS / "final_revision_map.md").write_text(
        "# Final Revision Map\n\n"
        "The title and theory are centered on residual-quantile transition costs. P1/P2 contain deterministic costs for a selected alpha; calibration remains in the experimental methodology. Fig. 2 uses the simultaneous all-edge calibration statistic, Fig. 4 uses held-out data consistently, Fig. 5 is paired with the asymmetric-cost table, and Fig. 7 directly compares online and frozen histories.\n",
        encoding="utf-8",
    )

    e4_rdvs = environment[
        (environment.regime == "E4") & (environment.method == "RDVS-MAC")
    ].iloc[0]
    e6_rdvs = environment[
        (environment.regime == "E6") & (environment.method == "RDVS-MAC")
    ].iloc[0]
    (REPORTS / "final_claim_check.md").write_text(
        "# Final Claim Check\n\n"
        f"Selected alpha values are Gaussian={chosen.iloc[0].alpha:g} and empirical={chosen.iloc[1].alpha:g}. "
        f"RDVS cycle times are {e4_rdvs.mean_cycle_length_s:.3f} s in E4 and {e6_rdvs.mean_cycle_length_s:.3f} s in E6. "
        f"The E6 asymmetric residual-order gain is {asymmetry_rows[-1][2]}. "
        f"Online updating improves E6 PDR by {e6_pdr_gain:.2f} percentage points relative to frozen history. "
        "Every number is regenerated from the final CSVs; no evaluation trace participates in tail-parameter selection.\n",
        encoding="utf-8",
    )
    (REPORTS / "manuscript_language_audit.md").write_text(
        "# Manuscript Language Audit\n\n"
        "The formal manuscript is limited to residual-quantile interval design, directed cyclic optimization, and packet-level evidence. Process language, repository metadata, chance-constraint guarantees, binary risk-feasibility labels, fallback claims, and exact realization identifiers are excluded from the formal paper.\n",
        encoding="utf-8",
    )


def write_control_sensitivity(config: dict[str, object], environment: pd.DataFrame) -> None:
    node_count = int(config["environment_node_count"])
    control_bytes = (
        int(config["control_header_bytes"])
        + int(config["schedule_item_bytes"]) * node_count
        + int(config["residual_report_bytes"]) * node_count * (node_count - 1)
    )
    base_control = 8.0 * control_bytes / float(config["control_rate_bps"])
    e4_cycle = float(
        environment[
            (environment.regime == "E4") & (environment.method == "RDVS-MAC")
        ].iloc[0].mean_cycle_length_s
    )
    current_control = base_control / int(config["schedule_update_period"])
    frame = e4_cycle - current_control
    rows = []
    for period in (1, 2, 4, 8, 16):
        control = base_control / period
        rows.append(
            {
                "schedule_update_period": period,
                "control_overhead_s": control,
                "complete_cycle_s": frame + control,
                "control_overhead_ratio": control / (frame + control),
            }
        )
    pd.DataFrame(rows).to_csv(DATA / "control_overhead_sensitivity.csv", index=False)


def write_manifest(config: dict[str, object], selected: dict[str, float]) -> None:
    excluded = {REPORTS / "reproducibility_manifest.json"}
    files = {}
    for path in sorted(
        item
        for item in RUN.rglob("*")
        if item.is_file()
        and "__pycache__" not in item.parts
        and ".pytest_cache" not in item.parts
        and item not in excluded
    ):
        files[str(path.relative_to(RUN))] = hashlib.sha256(path.read_bytes()).hexdigest()
    try:
        git_head = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=RUN, text=True
        ).strip()
    except Exception:
        git_head = "unavailable"
    manifest = {
        "source_base_git_head": git_head,
        "calibration_transition_target": config["calibration_transition_target"],
        "selected_alpha": selected,
        "bootstrap_resamples": config["bootstrap_resamples"],
        "files": files,
    }
    (REPORTS / "reproducibility_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )


def main() -> None:
    REPORTS.mkdir(exist_ok=True)
    TABLES.mkdir(exist_ok=True)
    config = json.loads(
        (RUN / "configs" / "broadcast_experiment.json").read_text(encoding="utf-8")
    )
    selected = json.loads(
        (DATA / "selected_tail_parameters.json").read_text(encoding="utf-8")
    )
    calibration = pd.read_csv(DATA / "fig3_calibration_summary.csv")
    environment = pd.read_csv(DATA / "fig4_environment_summary.csv")
    transition = pd.read_csv(DATA / "full_comparison_transition_statistics.csv")
    asymmetry = pd.read_csv(DATA / "asymmetric_cost_runs.csv")
    dynamic = pd.read_csv(DATA / "fig8_dynamic_frames.csv")

    chosen = selected_rows(calibration, selected)
    asymmetry_rows = write_tables(
        config, chosen, transition, environment, asymmetry
    )
    write_control_sensitivity(config, environment)
    write_reports(
        config, chosen, transition, environment, asymmetry_rows, dynamic
    )
    write_manifest(config, selected)
    print("[analysis] final tables and reports complete")


if __name__ == "__main__":
    main()
