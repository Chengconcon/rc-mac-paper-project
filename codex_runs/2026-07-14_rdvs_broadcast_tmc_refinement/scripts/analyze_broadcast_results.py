#!/usr/bin/env python3
"""Produce paired statistics, LaTeX tables, and evidence reports."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np

RUN_ROOT = Path(__file__).resolve().parents[1]
METHODS = ["ALOHA-Broadcast", "Fixed-TDMA", "AB-style Det.", "Gaussian-Chance", "RDVS-MAC"]
REGIMES = ["E1", "E2", "E3", "E4", "E5", "E6"]


def read_csv(name: str) -> list[dict[str, str]]:
    with (RUN_ROOT / "data" / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def bootstrap_ci(values: list[float], seed: int, resamples: int = 10000) -> tuple[float, float]:
    array = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    means = np.mean(rng.choice(array, (resamples, len(array)), replace=True), axis=1)
    return float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0])
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def paired_environment_findings(rows: list[dict[str, str]]) -> list[dict[str, Any]]:
    findings = []
    for regime_index, regime in enumerate(REGIMES):
        subset = [row for row in rows if row["regime"] == regime]
        throughput_means = {
            method: np.mean([float(row["reliable_broadcast_throughput_bps"]) for row in subset if row["method"] == method])
            for method in METHODS if method != "RDVS-MAC"
        }
        strongest = max(throughput_means, key=throughput_means.get)
        seeds = sorted({int(row["seed"]) for row in subset})
        differences = []
        relative = []
        for seed in seeds:
            rdvs = next(float(row["reliable_broadcast_throughput_bps"]) for row in subset if row["method"] == "RDVS-MAC" and int(row["seed"]) == seed)
            baseline = next(float(row["reliable_broadcast_throughput_bps"]) for row in subset if row["method"] == strongest and int(row["seed"]) == seed)
            differences.append(rdvs - baseline)
            relative.append(100.0 * (rdvs - baseline) / max(baseline, 1e-12))
        low, high = bootstrap_ci(differences, 22000 + regime_index)
        rel_low, rel_high = bootstrap_ci(relative, 23000 + regime_index)
        findings.append(
            {
                "regime": regime,
                "strongest_baseline": strongest,
                "sample_count": len(seeds),
                "rdvs_mean_throughput_bps": float(np.mean([float(row["reliable_broadcast_throughput_bps"]) for row in subset if row["method"] == "RDVS-MAC"])),
                "baseline_mean_throughput_bps": throughput_means[strongest],
                "paired_mean_difference_bps": float(np.mean(differences)),
                "paired_difference_ci95_low_bps": low,
                "paired_difference_ci95_high_bps": high,
                "paired_relative_difference_pct": float(np.mean(relative)),
                "paired_relative_ci95_low_pct": rel_low,
                "paired_relative_ci95_high_pct": rel_high,
                "statistically_distinguishable": "yes" if low > 0.0 or high < 0.0 else "no",
            }
        )
    return findings


def ablation_decomposition(rows: list[dict[str, str]]) -> list[dict[str, Any]]:
    metrics = ["cycle_length_s", "receiver_overlap_rate", "broadcast_reception_ratio", "reliable_broadcast_throughput_bps"]
    output = []
    for regime in ("E2", "E4", "E6"):
        subset = [row for row in rows if row["regime"] == regime]
        for metric in metrics:
            means = {
                variant: float(np.mean([float(row[metric]) for row in subset if row["variant"] == variant]))
                for variant in sorted({row["variant"] for row in subset})
            }
            v0 = means["V0 deterministic + fixed"]
            v1 = means["V1 residual + fixed"]
            v2 = means["V2 deterministic + optimized"]
            v3 = means["V3 residual + optimized"]
            output.append(
                {
                    "regime": regime,
                    "metric": metric,
                    "v0": v0,
                    "v1": v1,
                    "v2": v2,
                    "v3": v3,
                    "residual_effect_fixed": v1 - v0,
                    "deterministic_order_effect": v2 - v0,
                    "residual_effect_optimized": v3 - v2,
                    "factor_interaction": (v3 - v2) - (v1 - v0),
                }
            )
    return output


def latex_escape(value: str) -> str:
    return value.replace("_", r"\_").replace("%", r"\%")


def write_tables(calibration: list[dict[str, str]], environment: list[dict[str, str]], findings: list[dict[str, Any]], decomposition: list[dict[str, Any]]) -> None:
    tables = RUN_ROOT / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    selected = json.loads((RUN_ROOT / "data" / "selected_epsilon.json").read_text(encoding="utf-8"))["epsilon_star"]
    lines = [r"\begin{tabular}{rrrr}", r"\hline", r"$\epsilon$ & Transition UCB$_{95}$ & Overlap (\%) & Cycle (s) \\", r"\hline"]
    for row in calibration:
        mark = r"$^\star$" if abs(float(row["epsilon"]) - float(selected)) < 1e-12 else ""
        lines.append(f"{float(row['epsilon']):.3f}{mark} & {100*float(row['worst_case_transition_violation_ucb95']):.2f} & {100*float(row['mean_receiver_overlap_rate']):.2f} & {float(row['mean_cycle_length_s']):.2f} \\")
    lines.extend([r"\hline", r"\end{tabular}", ""])
    (tables / "table_epsilon_calibration.tex").write_text("\n".join(lines), encoding="utf-8")

    lines = [r"\begin{tabular}{llrrrr}", r"\hline", r"Regime & Method & Cycle (s) & Overlap (\%) & BRR (\%) & Throughput (kb/s) \\", r"\hline"]
    for regime in REGIMES:
        for method in METHODS:
            row = next(item for item in environment if item["regime"] == regime and item["method"] == method)
            lines.append(f"{regime} & {latex_escape(method)} & {float(row['mean_cycle_length_s']):.2f} & {100*float(row['mean_receiver_overlap_rate']):.2f} & {100*float(row['mean_broadcast_reception_ratio']):.2f} & {0.001*float(row['mean_reliable_broadcast_throughput_bps']):.2f} \\")
    lines.extend([r"\hline", r"\end{tabular}", ""])
    (tables / "table_environment_metrics.tex").write_text("\n".join(lines), encoding="utf-8")

    lines = [r"\begin{tabular}{llrrrr}", r"\hline", r"Regime & Baseline & Difference (b/s) & Relative (\%) & 95\% CI (\%) & $n$ \\", r"\hline"]
    for row in findings:
        lines.append(f"{row['regime']} & {latex_escape(row['strongest_baseline'])} & {row['paired_mean_difference_bps']:.1f} & {row['paired_relative_difference_pct']:.2f} & [{row['paired_relative_ci95_low_pct']:.2f}, {row['paired_relative_ci95_high_pct']:.2f}] & {row['sample_count']} \\")
    lines.extend([r"\hline", r"\end{tabular}", ""])
    (tables / "table_paired_throughput_findings.tex").write_text("\n".join(lines), encoding="utf-8")

    lines = [r"\begin{tabular}{llrrrrr}", r"\hline", r"Regime & Metric & V0 & V1 & V2 & V3 & Interaction \\", r"\hline"]
    for row in decomposition:
        lines.append(f"{row['regime']} & {latex_escape(row['metric'])} & {row['v0']:.3f} & {row['v1']:.3f} & {row['v2']:.3f} & {row['v3']:.3f} & {row['factor_interaction']:.3f} \\")
    lines.extend([r"\hline", r"\end{tabular}", ""])
    (tables / "table_two_factor_ablation.tex").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    calibration = read_csv("fig3_calibration_summary.csv")
    environment_summary = read_csv("fig5_environment_summary.csv")
    environment_runs = read_csv("fig5_environment_runs.csv")
    ablation_runs = read_csv("fig6_ablation_runs.csv")
    findings = paired_environment_findings(environment_runs)
    decomposition = ablation_decomposition(ablation_runs)
    write_csv(RUN_ROOT / "data" / "paired_environment_findings.csv", findings)
    write_csv(RUN_ROOT / "data" / "ablation_factor_decomposition.csv", decomposition)
    write_tables(calibration, environment_summary, findings, decomposition)

    selected = json.loads((RUN_ROOT / "data" / "selected_epsilon.json").read_text(encoding="utf-8"))["epsilon_star"]
    calibration_row = next(row for row in calibration if abs(float(row["epsilon"]) - float(selected)) < 1e-12)
    (RUN_ROOT / "reports" / "risk_budget_calibration_report.md").write_text(
        "# Risk-Budget Calibration\n\n"
        f"The preregistered rule selected epsilon*={selected}. At this point, the worst-regime transition-violation UCB95 is {100*float(calibration_row['worst_case_transition_violation_ucb95']):.2f}%, mean receiver overlap is {100*float(calibration_row['mean_receiver_overlap_rate']):.2f}%, and mean cycle length is {float(calibration_row['mean_cycle_length_s']):.3f} s. Calibration and test residual traces use independent random streams.\n",
        encoding="utf-8",
    )
    finding_lines = ["# Matched Broadcast Comparison", "", "Same-seed paired RDVS-MAC throughput differences against the strongest mean external baseline in each residual regime:", ""]
    for row in findings:
        qualifier = "paired CI excludes zero" if row["statistically_distinguishable"] == "yes" else "highest/lower mean is not statistically distinguishable"
        finding_lines.append(f"- {row['regime']}: {row['paired_relative_difference_pct']:.2f}% [{row['paired_relative_ci95_low_pct']:.2f}%, {row['paired_relative_ci95_high_pct']:.2f}%] vs {row['strongest_baseline']} (n={row['sample_count']}; {qualifier}).")
    (RUN_ROOT / "reports" / "full_algorithm_comparison_report.md").write_text("\n".join(finding_lines) + "\n", encoding="utf-8")

    ablation_lines = ["# Two-Factor Ablation", "", "The decomposition keeps transition protection and cyclic order as separate factors. Positive/negative signs follow each raw metric and are not converted into a universal benefit score.", ""]
    for row in decomposition:
        if row["metric"] == "cycle_length_s":
            ablation_lines.append(f"- {row['regime']}: deterministic ordering changes cycle length by {row['deterministic_order_effect']:.3f} s; residual protection under optimized order changes it by {row['residual_effect_optimized']:.3f} s; interaction={row['factor_interaction']:.3f} s.")
    (RUN_ROOT / "reports" / "two_factor_ablation_report.md").write_text("\n".join(ablation_lines) + "\n", encoding="utf-8")

    source_rows = []
    for path in sorted((RUN_ROOT / "source_inputs").rglob("*")):
        if path.is_file():
            source_rows.append({"file": str(path.relative_to(RUN_ROOT)).replace("\\", "/"), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size})
    write_csv(RUN_ROOT / "reports" / "source_input_hash_manifest.csv", source_rows)


if __name__ == "__main__":
    main()

