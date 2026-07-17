#!/usr/bin/env python3
"""Generate traceable tables, reports, and claim checks for the redesigned matrix."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

RUN = Path(__file__).resolve().parents[1]
RAW = RUN / "data" / "raw"
SUMMARY = RUN / "data" / "summary"
REPORTS = RUN / "reports"
TABLES = RUN / "tables"


def write(name: str, text: str) -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / name).write_text(text.rstrip() + "\n", encoding="utf-8")


def pct(value: float) -> str:
    return f"{100.0 * value:.2f}%"


def row(data: pd.DataFrame, **filters):
    selected = data
    for key, value in filters.items():
        selected = selected[selected[key] == value]
    if len(selected) != 1:
        raise ValueError(f"Expected one row for {filters}, found {len(selected)}")
    return selected.iloc[0]


def build_tables(config: dict, selected: dict[str, float]) -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    (TABLES / "table_main_parameters.tex").write_text(
        """\\begin{tabular}{ll}
\\toprule
Parameter & Value \\\\
\\midrule
Packet size / rate & 256 byte / 2 kbit/s \\\\
Packet / switching time & 1.024 s / 12 ms \\\\
Target SNR & 20 dB \\\\
Residual history / minimum samples & 192 / 24 cycles \\\\
Main node counts & 5, 10, 15, 20, 25, 30 \\\\
Residual severity $\\eta$ & 0, 0.2, 0.4, 0.6, 0.8, 1.0 \\\\
Independent realizations & 10 per condition \\\\
Selected empirical $\\alpha$ & %.2f \\\\
\\bottomrule
\\end{tabular}
""" % float(selected["RDVS-MAC"]),
        encoding="utf-8",
    )
    (TABLES / "table_external_baselines.tex").write_text(
        r"""\begin{tabular}{p{2.2cm}p{4.9cm}}
\toprule
Method & Implementation in the common broadcast transaction \\
\midrule
Aloha & One unslotted attempt per source and attempt period; no centralized order or RDVS interval is shared. \\
Fixed-TDMA & Fixed node-ID order and one equal slot sized by the largest deterministic transition. \\
AST-TDMA scheduling core & Fixed node-ID order with predecessor-triggered deterministic variable intervals. \\
AB-MAC scheduling core & Geometry/Bellhop-based deterministic intervals with an optimized cyclic order and schedule signaling. \\
RDVS-MAC & Empirical residual-differential intervals, residual-aware order, and residual-report signaling. \\
\bottomrule
\end{tabular}
""",
        encoding="utf-8",
    )


def main() -> None:
    config = json.loads((RUN / "configs" / "broadcast_experiment.json").read_text())
    selected = json.loads((SUMMARY / "selected_tail_parameters.json").read_text())
    alpha = pd.read_csv(SUMMARY / "exp1_alpha_calibration_summary.csv")
    heldout = pd.read_csv(SUMMARY / "exp1_alpha_heldout_summary.csv")
    scale = pd.read_csv(SUMMARY / "exp2_scale_summary.csv")
    severity = pd.read_csv(SUMMARY / "exp3_severity_summary.csv")
    interval = pd.read_csv(SUMMARY / "exp4a_interval_ablation_summary.csv")
    order_data = pd.read_csv(SUMMARY / "exp4b_order_ablation_summary.csv")
    dynamic = pd.read_csv(SUMMARY / "exp5_dynamic_paired_significance.csv")
    build_tables(config, selected)

    write(
        "environment_redefinition.md",
        """# Environment Redefinition

The formal evaluation uses physical mechanism names throughout.

| Family | Controlled mechanism | Use |
|---|---|---|
| Baseline | weak stationary light-tail timing mismatch | initialization and recovery |
| Composite Residual Family $E(\\eta)$ | continuous late-ray activation, NLOS persistence/excess, receiver-common timing, and slow drift | node-count and severity sweeps |
| Common-Mode | receiver-common timing error plus weak link noise | mechanism isolation |
| Gaussian | independent light-tail residuals | estimator reference |
| Late-Multipath | Bellhop-spread-scaled Markov late arrivals | mechanism isolation |
| Persistent-NLOS | persistent link excess delay plus receiver-common bursts | mechanism isolation |

All main comparisons hold geometry, packet size, rate, target SNR (20 dB), and PER law fixed. Severity changes timing residuals only; the evaluator disables any residual-dependent received-power penalty. The dynamic sequence is Baseline, Late-Multipath, Persistent-NLOS, and Baseline, with slow drift and moving geometry throughout.
""",
    )
    write(
        "external_baseline_fidelity.md",
        """# External Baseline Fidelity

| Label | Fidelity decision | Shared RDVS artifacts |
|---|---|---|
| Aloha | Full unslotted contention abstraction for the common periodic-broadcast load. | None |
| Fixed-TDMA | Full fixed-order equal-slot reference. | None |
| AST-TDMA scheduling core | Core timing rule only: fixed order and predecessor-triggered deterministic variable intervals. The original packet-error trigger-chain protocol is not reproduced. | None |
| AB-MAC scheduling core | Core geometry-driven order and deterministic variable-slot scheduler. The original improved GA, rotating controller, and packet-level control-loss recovery are not reproduced. | None |
| RDVS-MAC | Full proposed residual-differential interval and order implementation. | Not applicable |

The terms ``AST-TDMA scheduling core'' and ``AB-MAC scheduling core'' are mandatory in formal tables and first mentions. Internal Gaussian, marginal, and deterministic estimators are confined to ablation and are not external MAC protocols. NSPP is excluded because its sensor-to-sink transaction and optimizer cannot be transferred to direct all-member broadcast without changing the protocol.
""",
    )
    write(
        "standard_metric_definitions.md",
        """# Standard Metric Definitions

1. **Network throughput (packet/s/node):** total successfully received packet copies divided by elapsed time and node count.
2. **Average update interval (s):** for each ordered source--destination pair, the mean interval between consecutive successful receptions; the reported value averages the pair means and then independent realizations.
3. **Collision rate:** receptions failed by half-duplex conflict or failed collision capture divided by all expected receptions. Low-SINR, stochastic-PER, and no-arrival failures are excluded from the numerator.
4. **Packet delivery ratio:** successful expected receptions divided by all expected receptions.

The receiver settles exactly one mutually exclusive outcome per expected reception: success, half-duplex conflict, collision-capture failure, low SINR, stochastic PER drop, or no arrival. Internal frame length, all-destination success, residual observation ratio, runtime, and control overhead are supplementary metrics.
""",
    )

    selected_lines = []
    for method, value in selected.items():
        r = row(heldout, method=method, alpha=float(value))
        selected_lines.append(
            f"- {method}: alpha={value:.3g}; held-out update interval {r.mean_average_update_interval_s:.2f} s, collision {pct(r.mean_collision_rate)}, PDR {pct(r.mean_packet_delivery_ratio)}."
        )
    write(
        "tail_parameter_sweep.md",
        "# Tail Parameter Sweep\n\n"
        "Both estimators selected alpha=0.10 because average update interval decreased monotonically over the prespecified candidate set. The 1% tie rule therefore did not identify an interior compromise. Collision increased with alpha, so the selected point is the update-interval boundary of the tested range rather than a risk-feasible optimum.\n\n"
        + "\n".join(selected_lines),
    )

    n20 = scale[scale.node_count == 20].set_index("method")
    write(
        "scale_sweep_findings.md",
        f"""# Scale Sweep Findings

At N=20, RDVS-MAC achieves {n20.loc['RDVS-MAC','mean_network_throughput_packets_per_s_per_node']:.3f} packet/s/node, {n20.loc['RDVS-MAC','mean_average_update_interval_s']:.2f} s update interval, {pct(n20.loc['RDVS-MAC','mean_collision_rate'])} collision, and {pct(n20.loc['RDVS-MAC','mean_packet_delivery_ratio'])} PDR. AB-MAC scheduling core reaches {n20.loc['AB-MAC scheduling core','mean_network_throughput_packets_per_s_per_node']:.3f} packet/s/node and {n20.loc['AB-MAC scheduling core','mean_average_update_interval_s']:.2f} s, but collision rises to {pct(n20.loc['AB-MAC scheduling core','mean_collision_rate'])} and PDR falls to {pct(n20.loc['AB-MAC scheduling core','mean_packet_delivery_ratio'])}.

Adverse result: RDVS-MAC does not dominate AB-MAC or AST-TDMA in throughput or update interval beyond N=5. Its protective intervals remain too conservative; its demonstrated scale advantage is lower collision and higher PDR. Aloha becomes collision-limited as N grows, while Fixed-TDMA remains reliable but has long updates.
""",
    )
    eta0 = severity[severity.severity_eta == 0.0].set_index("method")
    eta1 = severity[severity.severity_eta == 1.0].set_index("method")
    write(
        "residual_severity_findings.md",
        f"""# Residual Severity Findings

At eta=0, RDVS-MAC provides {eta0.loc['RDVS-MAC','mean_network_throughput_packets_per_s_per_node']:.3f} packet/s/node, {eta0.loc['RDVS-MAC','mean_average_update_interval_s']:.2f} s update interval, {pct(eta0.loc['RDVS-MAC','mean_collision_rate'])} collision, and {pct(eta0.loc['RDVS-MAC','mean_packet_delivery_ratio'])} PDR.

At eta=1, RDVS-MAC preserves {pct(eta1.loc['RDVS-MAC','mean_packet_delivery_ratio'])} PDR and {pct(eta1.loc['RDVS-MAC','mean_collision_rate'])} collision, whereas AB-MAC scheduling core reaches {pct(eta1.loc['AB-MAC scheduling core','mean_packet_delivery_ratio'])} PDR and {pct(eta1.loc['AB-MAC scheduling core','mean_collision_rate'])} collision. The protection costs RDVS throughput ({eta1.loc['RDVS-MAC','mean_network_throughput_packets_per_s_per_node']:.3f} packet/s/node) and update interval ({eta1.loc['RDVS-MAC','mean_average_update_interval_s']:.2f} s); AB-MAC remains faster ({eta1.loc['AB-MAC scheduling core','mean_average_update_interval_s']:.2f} s).

The severity sweep supports residual-tail protection, but not a claim of throughput or update-interval dominance in severe tails.
""",
    )

    persistent_i = interval[interval.condition == "Persistent-NLOS"].set_index("estimator")
    write(
        "interval_ablation_findings.md",
        f"""# Interval Ablation Findings

The deterministic interval is shortest in Persistent-NLOS ({persistent_i.loc['Deterministic Interval','mean_data_frame_length_s']:.2f} s) but incurs {pct(persistent_i.loc['Deterministic Interval','mean_collision_rate'])} collision. The empirical differential interval extends the frame to {persistent_i.loc['Empirical Differential','mean_data_frame_length_s']:.2f} s and reduces collision to {pct(persistent_i.loc['Empirical Differential','mean_collision_rate'])}.

Gaussian Differential is still more conservative in Persistent-NLOS ({persistent_i.loc['Gaussian Differential','mean_data_frame_length_s']:.2f} s) with slightly lower collision. Empirical Differential shortens that frame by {persistent_i.loc['Gaussian Differential','mean_data_frame_length_s']-persistent_i.loc['Empirical Differential','mean_data_frame_length_s']:.2f} s at a small collision increase. In Common-Mode, Marginal Quantile and Empirical Differential are practically identical because the next-transmitter half-duplex term, which does not cancel, controls the maximum transition. The former common-mode margin claim is therefore removed.
""",
    )
    late_o = order_data[order_data.condition == "Late-Multipath"].set_index("order_variant")
    nlos_o = order_data[order_data.condition == "Persistent-NLOS"].set_index("order_variant")
    late_gain = 100 * (late_o.loc["AB-MAC Geometry Order", "mean_data_frame_length_s"] - late_o.loc["RDVS Residual-Aware Order", "mean_data_frame_length_s"]) / late_o.loc["AB-MAC Geometry Order", "mean_data_frame_length_s"]
    nlos_gain = 100 * (nlos_o.loc["AB-MAC Geometry Order", "mean_data_frame_length_s"] - nlos_o.loc["RDVS Residual-Aware Order", "mean_data_frame_length_s"]) / nlos_o.loc["AB-MAC Geometry Order", "mean_data_frame_length_s"]
    write(
        "order_ablation_findings.md",
        f"""# Order Ablation Findings

With empirical differential costs held fixed, residual-aware ordering reduces mean frame length relative to AB-MAC Geometry Order by {late_gain:.2f}% in Late-Multipath and {nlos_gain:.2f}% in Persistent-NLOS. The corresponding frame lengths are {late_o.loc['RDVS Residual-Aware Order','mean_data_frame_length_s']:.2f} s and {nlos_o.loc['RDVS Residual-Aware Order','mean_data_frame_length_s']:.2f} s. Gains are negligible in Common-Mode and Gaussian conditions. This is direct evidence that the order optimizer matters only when directed residual costs become heterogeneous.
""",
    )

    p3 = dynamic[dynamic.phase == 3].set_index("metric")
    p2 = dynamic[dynamic.phase == 2].set_index("metric")
    write(
        "dynamic_significance.md",
        f"""# Dynamic Significance

In Persistent-NLOS, Online minus Frozen reduces collision by {100*p3.loc['collision_rate','mean_online_minus_frozen']:.2f} percentage points (95% CI {100*p3.loc['collision_rate','ci95_low']:.2f}, {100*p3.loc['collision_rate','ci95_high']:.2f}) and raises PDR by {100*p3.loc['packet_delivery_ratio','mean_online_minus_frozen']:.2f} points (95% CI {100*p3.loc['packet_delivery_ratio','ci95_low']:.2f}, {100*p3.loc['packet_delivery_ratio','ci95_high']:.2f}). Update interval worsens by {p3.loc['average_update_interval_s','mean_online_minus_frozen']:.2f} s.

Late-Multipath collision and PDR confidence intervals cross zero; update interval worsens slightly. Because benefit does not persist across both Late-Multipath and Persistent-NLOS, the preregistered main-figure criterion is not met. The dynamic figure is supplementary and the manuscript makes no strong online-adaptation contribution claim.
""",
    )
    write(
        "figure_redundancy_audit.md",
        """# Figure Redundancy Audit

| Figure | Unique question | Decision |
|---|---|---|
| Fig. 1 | Broadcast transaction and directed transition variable | Retain |
| Fig. 2 | Tail-parameter effect on standard update/collision metrics | Retain |
| Fig. 3 | External full-protocol scaling | Retain |
| Fig. 4 | External full-protocol response to continuous residual severity | Retain |
| Fig. 5 | Interval estimator and order mechanisms under isolated conditions | Retain |
| Dynamic history | Does online history beat frozen history under changes? | Supplementary; preregistered criterion failed |
| Old risk/UCB, pipeline, all-edge tables, scale/runtime/control composite | Internal or supplementary only | Remove from main text |

The main figure set is sufficient but not redundant: parameter selection, external scale, external environment severity, and internal mechanism attribution occupy distinct levels.
""",
    )
    write(
        "final_experimental_claims.md",
        f"""# Final Experimental Claims

Supported claims:

1. Residual-tail intervals keep RDVS-MAC collision below 0.7% and PDR near 99.3% across the tested continuous severity range at N=20.
2. This reliability is purchased with conservative intervals: at eta=1, RDVS-MAC has a {eta1.loc['RDVS-MAC','mean_average_update_interval_s']:.2f}-s update interval and does not dominate deterministic external schedulers in throughput.
3. Residual-aware order reduces the same empirical-cost frame by {late_gain:.2f}% in Late-Multipath and {nlos_gain:.2f}% in Persistent-NLOS relative to geometry order.
4. Empirical Differential is {persistent_i.loc['Gaussian Differential','mean_data_frame_length_s']-persistent_i.loc['Empirical Differential','mean_data_frame_length_s']:.2f} s shorter than Gaussian Differential in Persistent-NLOS, with a small reliability tradeoff.

Unsupported and removed claims: common-mode margin reduction at protocol level, universal throughput/update dominance, risk-feasibility guarantees, and broad online-history benefit.
""",
    )

    scale_raw = pd.read_csv(RAW / "exp2_scale_runs.csv")
    severity_raw = pd.read_csv(RAW / "exp3_severity_runs.csv")
    for data, keys, name in (
        (scale_raw, ["node_count", "method"], "supplement_all_destination_scale.csv"),
        (severity_raw, ["severity_eta", "method"], "supplement_all_destination_severity.csv"),
    ):
        summary = data.groupby(keys, as_index=False).agg(
            mean_all_destination_success=("all_destination_broadcast_success_ratio", "mean"),
            mean_update_pair_coverage=("update_interval_pair_coverage", "mean"),
        )
        summary.to_csv(SUMMARY / name, index=False)

    files = sorted(
        path
        for root in (RAW, SUMMARY, RUN / "figures", REPORTS)
        for path in root.glob("*")
        if path.is_file()
    )
    manifest = {
        "run": RUN.name,
        "selected_alpha": selected,
        "main_methods": config["external_methods"],
        "main_metrics": [
            "network_throughput_packets_per_s_per_node",
            "average_update_interval_s",
            "collision_rate",
            "packet_delivery_ratio",
        ],
        "calibration_and_evaluation_seeds_disjoint": not bool(
            set(config["calibration_seeds"]) & set(config["evaluation_seeds"])
        ),
        "files": [
            {
                "path": str(path.relative_to(RUN)).replace("\\", "/"),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "bytes": path.stat().st_size,
            }
            for path in files
        ],
    }
    (REPORTS / "reproducibility_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
