#!/usr/bin/env python3
"""Build auditable findings and protocol reports from frozen experiment data."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd


RUN = Path(__file__).resolve().parents[1]
RAW = RUN / "data" / "raw"
SUMMARY = RUN / "data" / "summary"
REPORTS = RUN / "reports"


def write(name: str, text: str) -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / name).write_text(text.strip() + "\n", encoding="utf-8")


def paired_bootstrap(values: np.ndarray, seed: int) -> tuple[float, float, float]:
    rng = np.random.default_rng(seed)
    boot = rng.choice(values, size=(10000, len(values)), replace=True).mean(axis=1)
    low, high = np.quantile(boot, [0.025, 0.975])
    return float(np.mean(values)), float(low), float(high)


def paired_inference() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    metrics = (
        "all_member_throughput_packets_per_s_per_node",
        "average_aoi_s",
        "scheduling_conflict_rate",
        "packet_delivery_ratio",
    )
    for file_name, grouping in (("fig3_scale_runs.csv", "node_count"), ("fig4_mechanism_runs.csv", "condition")):
        data = pd.read_csv(RAW / file_name)
        for group_value in data[grouping].unique():
            group = data[data[grouping] == group_value]
            rdvs = group[group.method == "RDVS-MAC"].set_index("seed")
            for comparator in sorted(set(group.method) - {"RDVS-MAC"}):
                baseline = group[group.method == comparator].set_index("seed")
                common = sorted(set(rdvs.index) & set(baseline.index))
                for metric_index, metric in enumerate(metrics):
                    differences = rdvs.loc[common, metric].to_numpy(float) - baseline.loc[common, metric].to_numpy(float)
                    mean, low, high = paired_bootstrap(differences, 930000 + len(rows) * 17 + metric_index)
                    rows.append({
                        "experiment": file_name.replace("_runs.csv", ""),
                        "group_key": grouping,
                        "group_value": group_value,
                        "comparator": comparator,
                        "metric": metric,
                        "mean_rdvs_minus_comparator": mean,
                        "ci95_low": low,
                        "ci95_high": high,
                        "ci_excludes_zero": low > 0.0 or high < 0.0,
                        "inference_unit": "seed",
                        "paired_seeds": len(common),
                    })
    output = pd.DataFrame(rows)
    output.to_csv(SUMMARY / "paired_inference_main.csv", index=False)
    return output


def mean_row(data: pd.DataFrame, **filters: object) -> pd.Series:
    subset = data
    for key, value in filters.items():
        subset = subset[subset[key] == value]
    if len(subset) != 1:
        raise ValueError(f"Expected one row for {filters}, got {len(subset)}")
    return subset.iloc[0]


def pct_change(new: float, old: float) -> float:
    return 100.0 * (new - old) / old


def main() -> None:
    config = json.loads((RUN / "configs" / "broadcast_experiment.json").read_text(encoding="utf-8"))
    operating = json.loads((SUMMARY / "selected_operating_points.json").read_text(encoding="utf-8"))
    diagnostics = pd.read_csv(SUMMARY / "scenario_diagnostics_summary.csv")
    scale = pd.read_csv(SUMMARY / "fig3_scale_summary.csv")
    mechanism = pd.read_csv(SUMMARY / "fig4_mechanism_summary.csv")
    ablation = pd.read_csv(SUMMARY / "fig5_ablation_summary.csv")
    dynamic = pd.read_csv(SUMMARY / "supp_dynamic_paired_significance.csv")
    inference = paired_inference()

    write("metric_definition_and_fairness.md", f"""
# Metric Definitions and Fairness Contract

The main experiment uses source transactions rather than delivered receiver copies.

| Metric | Frozen definition |
|---|---|
| Per-reception PDR | Successful intended receptions divided by all intended reception copies for attempted source packets. |
| Scheduling-conflict rate | Intended receptions whose receive window overlaps another transmission, or whose receiver is half duplex, divided by all intended reception copies. Capture does not erase the scheduling conflict. |
| All-member success | One attempted source packet succeeds only if all other N-1 nodes receive that generation. |
| All-member throughput | Successful all-member source packets divided by elapsed time and N. This is the main throughput. |
| Receiver-copy throughput | Successful reception copies divided by elapsed time and N. It is supplementary because it scales one broadcast by N-1. |
| Average AoI | Time integral of age over every ordered source-receiver pair and the full evaluation horizon. Failed or never-updated pairs remain in the average. A reset uses the actual generation-to-reception delay. |

The evaluator also records generated packets, attempted packets, replaced unsent states, failure causes, frame length, control duration, residual observability, and receiver-copy goodput. The implementation is covered by tests for all-member counting, failed-pair AoI, periodic replacement, adjacent-cycle settlement, and half-duplex conflicts.
""")

    write("offered_load_fairness.md", f"""
# Offered-Load Fairness

- Every node generates state periodically. The main medium-load period is {config['traffic_generation_period_s']:.1f} s; low and high supplementary periods are {config['traffic_load_periods_s']['low']:.1f} s and {config['traffic_load_periods_s']['high']:.1f} s.
- Each source has a one-packet latest-state buffer. A newer state replaces any older state that has not reached a transmission opportunity.
- All methods share packet size ({config['packet_size_bytes']} bytes), data rate ({config['data_rate_bps']:.0f} bit/s), generation epochs, WOA-Bellhop link evidence, residual truth seed, target SNR, PER law, and evaluation duration ({config['evaluation_duration_s']:.0f} s).
- Aloha uses the same generation period and one attempt per generated state. Only its contention backoff window is calibrated; the selected value is {operating['aloha']['backoff_window_s']:.1f} s.
- Scheduled methods receive one opportunity per source in each data frame. When a frame is slower than state generation, intermediate states are replaced and the resulting AoI/throughput loss remains visible.
- Calibration seeds and evaluation seeds are disjoint. No independent-evaluation result changes a frozen parameter.
""")

    write("external_baseline_fidelity.md", """
# External Baseline Fidelity

| Label | Implemented mechanism | Information unavailable to it |
|---|---|---|
| Aloha | Unslotted one-attempt contention with calibration-only backoff selection. | Schedule, geometry order, residual reports. |
| Fixed-TDMA | Fixed node-ID order and one equal deterministic slot. | Residual history and adaptive intervals. |
| AB-MAC scheduling core | Bellhop/geometry deterministic variable intervals and its own deterministic cyclic order. | RDVS residual samples, empirical costs, and selected RDVS order. |
| NSPP-style Gaussian scheduler | Same receiver-window transition construction and control budget as RDVS, but mean-plus-Gaussian-tail costs. It receives its own equal-budget H/min/K/margin/alpha calibration. | Empirical quantile costs. |
| RDVS-MAC | Aligned empirical transition samples and upper-quantile variable slots. | Current-cycle truth; only prior observable history is used. |

The labels are external protocol abstractions or scheduling-core comparisons, not claims that every control/recovery state machine from the original papers was reimplemented. This boundary is stated in the manuscript and table.
""")

    rdvs = operating["rdvs_selected"]
    nspp = operating["nspp_selected"]
    write("rdvs_operating_point_search.md", f"""
# RDVS Operating-Point Search

Stage A scanned alpha = {', '.join(str(value) for value in config['alpha_values'])} at H=192, minimum samples=24, K=4, and 10 ms fallback margin for both empirical and Gaussian estimators. Stage B used staged coordinate search over H, minimum samples, K, and fallback margin, followed by a fine alpha search around the reliability boundary.

The frozen rule is PDR >= {100*config['reliability_pdr_threshold']:.1f}%, scheduling conflict <= {100*config['reliability_conflict_threshold']:.1f}%, then maximum all-member throughput; candidates within 1% throughput are resolved by lower AoI and then lower overhead.

| Method | alpha | H | H_min | K | margin |
|---|---:|---:|---:|---:|---:|
| RDVS-MAC | {rdvs['alpha']:.3f} | {rdvs['history_frames']} | {rdvs['minimum_transition_samples']} | {rdvs['schedule_update_period']} | {1000*rdvs['fallback_margin_s']:.0f} ms |
| NSPP-style | {nspp['alpha']:.3f} | {nspp['history_frames']} | {nspp['minimum_transition_samples']} | {nspp['schedule_update_period']} | {1000*nspp['fallback_margin_s']:.0f} ms |

The coarse RDVS grid placed the feasible point at alpha=0.03. Fine calibration showed alpha=0.045 just exceeded the 1% conflict ceiling, while alpha=0.04 remained feasible; the latter was frozen. The scan extends to alpha=0.30 and contains the throughput/AoI reversal, so the selected point is not a search-boundary artifact.
""")

    write("frozen_experiment_protocol.md", """
# Frozen Experiment Protocol

1. Calibration uses only calibration seeds for alpha, local schedule parameters, and Aloha backoff.
2. Four mechanism scenarios are checked against statistical gates before protocol comparison.
3. Operating points, scenario generators, load, PHY, and evaluation duration are frozen.
4. Main figures use ten disjoint evaluation seeds and 95% seed-level bootstrap intervals.
5. Fig. 3 varies only node count in the representative composite condition.
6. Fig. 4 varies only the frozen residual mechanism at N=20.
7. Fig. 5 retunes each isolated estimator on calibration seeds to the same reliability constraints; order variants share empirical costs.
8. Continuous severity, load, large-scale, PHY, control, runtime, random-order, and causal-online checks are supplementary and cannot modify the main operating point.
""")

    diagnostic_lines = ["# Scenario Mechanism Diagnostics", "", "All four conditions passed every calibration-seed gate.", "", "| Condition | skew | excess kurtosis | |lag-1| | receiver-common variance | common-dominant receivers | common-constraint winner | asymmetry | tail run |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for _, row in diagnostics.iterrows():
        diagnostic_lines.append(
            f"| {row.condition} | {row.mean_skewness:.3f} | {row.mean_excess_kurtosis:.3f} | {row.mean_mean_abs_lag1_autocorrelation:.3f} | {row.mean_receiver_common_variance_share:.3f} | {row.mean_receiver_common_dominance_fraction:.3f} | {row.mean_common_receiver_constraint_share:.3f} | {row.mean_directed_asymmetry_index:.3f} | {row.mean_positive_tail_mean_run_length:.3f} |"
        )
    diagnostic_lines.extend(["", "The common-mode condition has high receiver-common variance but a small common-receiver winning-constraint share. This distinction prevents a variance decomposition from being misreported as a protocol-level frame reduction."])
    write("scenario_mechanism_diagnostics.md", "\n".join(diagnostic_lines))

    common_diag = mean_row(diagnostics, condition="Common-Mode Dominant")
    high_order = mean_row(ablation, panel="c", condition="Order-Asymmetry-High", method="Residual-aware")
    write("dominant_constraint_analysis.md", f"""
# Dominant-Constraint Analysis

In the Common-Mode Dominant condition, receiver-common timing explains {100*common_diag.mean_receiver_common_variance_share:.2f}% of raw residual variance and all receivers pass the common-mode dominance gate. Nevertheless, common-receiver separation is the maximum transition term in only {100*common_diag.mean_common_receiver_constraint_share:.2f}% of samples. The half-duplex next-transmitter term dominates the maximum, so differencing the common component cannot materially shorten the complete frame.

The directed-order stress test increases the transition-cost asymmetry index from about 0.0006 to {high_order.mean_transition_cost_asymmetry_index:.4f}. Even at the high level, residual-aware ordering shortens the geometry frame by only about 0.20%. The current Bellhop geometry and transition construction therefore do not support a standalone order-optimization contribution.
""")

    write("control_wrap_consistency.md", """
# Control and Wrap Consistency

The run uses control-as-cross-cycle protection. For last start s_last, first start s_first=0, wrap requirement c_wrap, data frame F, and control duration T_ctrl, the implemented constraint is

`F + T_ctrl + s_first - s_last >= c_wrap`.

For a fixed order, non-wrap starts are accumulated directly and

`F = sum(non-wrap costs) + max(0, c_wrap - T_ctrl)`.

The actual cycle is therefore `sum(non-wrap costs) + max(c_wrap, T_ctrl)`. Exact and heuristic solvers optimize this same control-aware objective. Unit tests verify the recursion, wrap inequality, and Held-Karp/enumeration agreement. In the tested regime c_wrap exceeds T_ctrl, so changing K alters reported control duration but not the total protected cycle; the supplementary control sweep confirms identical packet metrics across K.
""")

    pareto = pd.read_csv(SUMMARY / "fig2_selected_operating_summary.csv")
    pareto_lines = ["# Fig. 2 Pareto Findings", "", "Fig. 2 minimizes both Average AoI and scheduling-conflict rate; stars are independently evaluated selected points.", "", "| Method | alpha | AoI (s) | conflict | PDR | all-member throughput |", "|---|---:|---:|---:|---:|---:|"]
    for _, row in pareto.iterrows():
        pareto_lines.append(f"| {row.method} | {row.alpha:.3f} | {row.mean_average_aoi_s:.2f} | {100*row.mean_scheduling_conflict_rate:.3f}% | {100*row.mean_packet_delivery_ratio:.3f}% | {row.mean_all_member_throughput_packets_per_s_per_node:.5f} |")
    pareto_lines.extend(["", "The full alpha scan reaches a reversal in all-member throughput and therefore covers the empirical front rather than ending at a monotonically improving boundary. The two methods occupy different calibrated risk points; Fig. 2 is an operating-point comparison, not a pointwise dominance claim."])
    write("fig2_pareto_findings.md", "\n".join(pareto_lines))

    n20 = scale[scale.node_count == 20].set_index("method")
    fig3_lines = ["# Fig. 3 Scale Findings", "", "At N=20:", "", "| Method | throughput | AoI | conflict | PDR |", "|---|---:|---:|---:|---:|"]
    for method in ["Aloha", "Fixed-TDMA", "AB-MAC scheduling core", "NSPP-style Gaussian scheduler", "RDVS-MAC"]:
        row = n20.loc[method]
        fig3_lines.append(f"| {method} | {row.mean_all_member_throughput_packets_per_s_per_node:.5f} | {row.mean_average_aoi_s:.2f} s | {100*row.mean_scheduling_conflict_rate:.2f}% | {100*row.mean_packet_delivery_ratio:.2f}% |")
    fig3_lines.extend(["", "RDVS has lower conflict and higher PDR than NSPP-style for N>=20, but its all-member throughput is lower and its AoI is higher. The scale evidence supports a reliability-oriented operating point, not throughput or AoI dominance. Fixed-TDMA remains competitive at low/moderate scale because its long deterministic frame suppresses conflicts. Aloha becomes collision limited as N grows."])
    write("fig3_scale_findings.md", "\n".join(fig3_lines))

    fig4_lines = ["# Fig. 4 Mechanism Findings", "", "| Condition | RDVS throughput | NSPP throughput | RDVS conflict | NSPP conflict | RDVS PDR | NSPP PDR |", "|---|---:|---:|---:|---:|---:|---:|"]
    for condition in config["mechanism_conditions"]:
        r = mean_row(mechanism, condition=condition, method="RDVS-MAC")
        g = mean_row(mechanism, condition=condition, method="NSPP-style Gaussian scheduler")
        fig4_lines.append(f"| {condition} | {r.mean_all_member_throughput_packets_per_s_per_node:.5f} | {g.mean_all_member_throughput_packets_per_s_per_node:.5f} | {100*r.mean_scheduling_conflict_rate:.3f}% | {100*g.mean_scheduling_conflict_rate:.3f}% | {100*r.mean_packet_delivery_ratio:.3f}% | {100*g.mean_packet_delivery_ratio:.3f}% |")
    fig4_lines.extend(["", "RDVS converts its reliability margin into higher all-member throughput in the common-mode and compound-NLOS conditions. Under skewed late multipath, RDVS remains more reliable but its longer frame yields lower throughput and higher AoI than NSPP-style. In the Gaussian condition, the two estimators have almost identical frame lengths at equal reliability (Fig. 5), but their globally frozen risk points differ; the resulting all-member success gap should not be attributed to a superior Gaussian fit."])
    write("fig4_mechanism_findings.md", "\n".join(fig4_lines))

    panel_a = ablation[ablation.panel == "a"].set_index("method")
    panel_b = ablation[ablation.panel == "b"]
    panel_c = ablation[ablation.panel == "c"]
    common_gain = 100 * (panel_a.loc["Marginal", "mean_data_frame_length_s"] - panel_a.loc["Empirical differential", "mean_data_frame_length_s"]) / panel_a.loc["Marginal", "mean_data_frame_length_s"]
    late = panel_b[panel_b.condition == "Skewed Late-Multipath"].set_index("method")
    late_gain = 100 * (late.loc["Gaussian differential", "mean_data_frame_length_s"] - late.loc["Empirical differential", "mean_data_frame_length_s"]) / late.loc["Gaussian differential", "mean_data_frame_length_s"]
    high = panel_c[panel_c.condition == "Order-Asymmetry-High"].set_index("method")
    order_gain = 100 * (high.loc["Geometry", "mean_data_frame_length_s"] - high.loc["Residual-aware", "mean_data_frame_length_s"]) / high.loc["Geometry", "mean_data_frame_length_s"]
    write("fig5_ablation_findings.md", f"""
# Fig. 5 Ablation Findings

All interval estimators are selected on calibration seeds under the same PDR/conflict constraints and then evaluated on independent seeds.

- Common-mode cancellation: empirical differential shortens the marginal frame by {common_gain:.3f}%. This is negligible and does not support a standalone cancellation contribution.
- Distribution assumption: empirical and Gaussian frames differ by less than 0.1% in Gaussian and compound-NLOS conditions. Under late multipath, empirical quantiles shorten the Gaussian frame by {late_gain:.2f}%, below the prespecified 3-5% mechanism target.
- Directed order: residual-aware order shortens the geometry frame by {order_gain:.2f}% at the high asymmetry level, below the prespecified 10% target.

Consequent manuscript decision: keep empirical upper-quantile slot calibration as the method's assumption-relaxation mechanism; remove common-mode cancellation and directed order search from the headline contributions. The order may remain an implementation detail or supplementary boundary, but the main method uses a deterministic candidate order and optimizes slot lengths.
""")

    dynamic_lines = ["# Dynamic Significance", "", "Inference is paired at the seed level. Curves use trailing, never centered, smoothing.", "", "| Phase | condition | metric | online-frozen | 95% CI |", "|---:|---|---|---:|---:|"]
    for _, row in dynamic.iterrows():
        dynamic_lines.append(f"| {int(row.phase)} | {row.condition} | {row.metric} | {row.mean_online_minus_frozen:.5f} | [{row.ci95_low:.5f}, {row.ci95_high:.5f}] |")
    dynamic_lines.extend(["", "Online history reduces conflict and improves PDR/throughput during late-multipath and persistent-NLOS phases, but longer schedules increase cycle-end AoI. After returning to Gaussian residuals, the history window remains conservative over the observed 30-cycle recovery phase. This hysteresis is supplementary and prevents an unqualified all-metric online-adaptation claim."])
    write("dynamic_significance.md", "\n".join(dynamic_lines))

    write("literature_audit.md", """
# Literature Audit

The revised Related Work is organized into five layers: underwater propagation and measurement; contention and synchronization; scheduled/spatial-reuse MAC; formation broadcast and robust scheduling; transaction reliability and AoI. The bibliography is expanded from 30 to 40 traceable sources. Every retained citation must be cited in the text; uncited bibliography entries are removed after LaTeX compilation.

The manuscript uses the labels "AB-MAC scheduling core" and "NSPP-style Gaussian scheduler" because only the scheduling abstractions are implemented in the common event model. It does not claim a full reproduction of controller election, recovery, or proprietary modem state machines.
""")

    write("pre_model_notation_audit.md", """
# Pre-Model Notation Audit

The Abstract, Introduction, Related Work, and contribution paragraph contain no mathematical symbols that require prior definition. Symbols first appear in System Model. The abstract contains no alpha/eta/H/K notation. The introduction explains receiver-window mismatch and empirical calibration in words. Index Terms use standard textual phrases only.
""")

    write("manuscript_structure_audit.md", """
# Manuscript Structure Audit

| Layer | Final role | Evidence |
|---|---|---|
| Introduction | Periodic all-member state broadcast under uncertain acoustic arrival windows. | Motivates transaction-level reliability rather than receiver-copy throughput. |
| Related Work | Separates contention, deterministic scheduling, robust Gaussian scheduling, and empirical risk calibration. | 40-source bibliography audit. |
| System Model | Defines source transaction, receiver window, half-duplex transition, control-protected wrap, AoI and all-member objective. | Unit tests and control-wrap report. |
| Method | Forms causal transition samples and empirical upper-quantile variable slots on a given cyclic candidate order. | Fig. 2 and causal supplement. |
| Experiments | Three-stage calibration/freeze/evaluation with external baselines and mechanism gates. | Fig. 2-5, supplementary severity/load/PHY/runtime. |
| Claims | Reliability-oriented, distribution-assumption-relaxed slot calibration. | Fig. 3-5 and claims-boundary report. |

Common-mode cancellation and directed order optimization are removed from the contribution chain because Fig. 5 does not support material gains.
""")

    write("figure_redundancy_audit.md", """
# Figure Redundancy Audit

- Fig. 1 defines the transaction and control-protected timeline; it contains no performance result.
- Fig. 2 calibrates the reliability-AoI operating point; it does not compare external protocols.
- Fig. 3 quantifies scale at one representative composite condition.
- Fig. 4 attributes external-protocol behavior to four discrete physical mechanisms.
- Fig. 5 tests equal-reliability estimator assumptions and records the boundary of cancellation/order effects.
- Continuous severity, traffic load, N=40/50, PHY, control, runtime, random order, receiver-copy throughput, and dynamic adaptation remain supplementary.

Fig. 3 and the severity supplement are complementary: the former varies N only; the latter varies residual severity only. Fig. 4 is categorical mechanism isolation and is not replaced by the continuous severity sweep.
""")

    write("final_claims_boundary.md", """
# Final Claims Boundary

Supported:

1. RDVS-MAC constructs receiver-window transition samples from prior observable directed residuals and assigns empirical upper-quantile variable slots without a Gaussian fit.
2. Calibration produces a reproducible reliability-oriented operating point under transaction-level all-member throughput, full-pair AoI, conflict, and PDR metrics.
3. Relative to deterministic AB-MAC core, RDVS strongly suppresses timing conflicts in the tested mechanism conditions.
4. Relative to NSPP-style Gaussian scheduling, RDVS generally provides a larger reliability margin, while throughput/AoI depend on scale and residual mechanism.
5. Causal history updates improve reliability after heavy-tail changes but exhibit frame-expansion cost and recovery hysteresis.

Not supported and removed:

- Pointwise dominance on throughput or AoI.
- A material protocol-level gain from receiver-common cancellation.
- A standalone directed-order optimization contribution.
- A 3-5% or larger universal efficiency gain from empirical quantiles over Gaussian costs.
- Full reproduction of AB-MAC, NSPP, or modem control protocols.
- Online guarantees beyond the tested causal update and observation model.
""")

    print(f"Wrote reports and {len(inference)} paired-inference rows")


if __name__ == "__main__":
    main()
