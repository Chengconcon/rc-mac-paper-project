#!/usr/bin/env python3
"""WOA-derived residual polarization mini case."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import run_rafo_polarization_ablation as pol
import utils_metrics as u


RUN_DIR = Path(__file__).resolve().parents[2] / "codex_runs" / "2026-06-18_rafo_polarization_ablation"
CASE_MAP = {
    "woa_native_benign": ("uniform_same_direction_control", 0.0, 0.0),
    "woa_derived_mismatch": ("mixed_relay_polarization", 0.6, 0.02),
    "woa_derived_stress": ("woa_derived_polarization_stress", 1.0, 0.05),
}


def plot(summary: list[dict[str, object]], out: Path) -> None:
    pol.style()
    fig_dir = out / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    rows = [r for r in summary if r["case"] == "woa_derived_stress" and r["scheme"] in {"Previous-RCGuard-Only", "GraphReuse-RCGuard-NoScheduling", "RAFO-UndirectedResidualRisk", "Full-RAFO-Polarization", "Oracle-Polarization-UpperBound"}]
    x = range(len(rows))
    labels = [str(r["scheme"]).replace("-Polarization", "").replace("RAFO-", "") for r in rows]
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    ax.bar(x, [float(r["frame_length_s_mean"]) for r in rows], color="#4F81BD", edgecolor="0.2", linewidth=0.5, label="frame length")
    ax.set_ylabel("frame length (s)")
    ax.set_xticks(list(x), labels, rotation=28, ha="right")
    ax2 = ax.twinx()
    ax2.plot(list(x), [float(r["timing_collision_rate_mean"]) for r in rows], marker="o", color="#D95319", markerfacecolor="white", label="collision")
    ax2.set_ylabel("timing collision rate")
    lines, names = ax.get_legend_handles_labels()
    lines2, names2 = ax2.get_legend_handles_labels()
    ax.legend(lines + lines2, names + names2, frameon=True, edgecolor="0.2", fancybox=False)
    fig.tight_layout(pad=0.55)
    fig.savefig(fig_dir / "fig_rafo_woa_polarization_mini.pdf", bbox_inches="tight")
    fig.savefig(fig_dir / "fig_rafo_woa_polarization_mini.svg", bbox_inches="tight")
    plt.close(fig)


def residual_stats(case: str, rows: list[dict[str, object]]) -> dict[str, object]:
    vals = [r for r in rows if r["scheme"] == "Full-RAFO-Polarization"]
    boundary = {
        "woa_native_benign": "WOA-native/Bellhop-adapter benign context",
        "woa_derived_mismatch": "WOA-derived profile mismatch",
        "woa_derived_stress": "WOA-derived stress with polarization tail",
    }[case]
    return {
        "case": case,
        "case_boundary": boundary,
        "seed_count": len({r["seed"] for r in vals}),
        "mean_same_direction_pair_count": sum(float(r["same_direction_pair_count"]) for r in vals) / max(len(vals), 1),
        "mean_opposite_asymmetric_pair_count": sum(float(r["opposite_asymmetric_pair_count"]) for r in vals) / max(len(vals), 1),
        "mean_heavy_tail_pair_count": sum(float(r["heavy_tail_pair_count"]) for r in vals) / max(len(vals), 1),
        "supplementary_boundary": "WOA-derived supplementary evidence only; no broad WOA robustness claim",
    }


def run(args: argparse.Namespace) -> None:
    rows = []
    for case, (scenario, strength, gap) in CASE_MAP.items():
        for seed_index in range(args.seed_count):
            for row in pol.run_scenario(scenario, args.seed_base + seed_index, args.cycles, args.window, polarization_strength=strength, nominal_gap=gap):
                row["case"] = case
                rows.append(row)
    tables = args.output_dir / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    u.write_csv(tables / "woa_polarization_cycle_metrics.csv", rows)
    summary = pol.add_gain_columns(pol.summarize(rows, ["case", "scenario", "scheme"]))
    u.write_csv(tables / "woa_polarization_summary.csv", summary)
    u.write_csv(tables / "woa_polarization_residual_stats.csv", [residual_stats(case, rows) for case in CASE_MAP])
    plot(summary, args.output_dir)
    report = """# WOA Polarization Report

This mini case uses the same opportunity set, residual histories, nominal delay inputs, conflict graph inputs, and no-leakage planning rules across schemes. It separates WOA-native/Bellhop-adapter benign context, WOA-derived mismatch, and WOA-derived stress with polarization tail.

This is WOA-derived supplementary evidence, not broad WOA/Bellhop/NS-3 packet-level robustness.
"""
    (args.output_dir / "woa_polarization_report.md").write_text(report, encoding="utf-8")
    print(f"wrote {tables / 'woa_polarization_summary.csv'}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=RUN_DIR)
    parser.add_argument("--seed-count", type=int, default=20)
    parser.add_argument("--seed-base", type=int, default=20260618)
    parser.add_argument("--cycles", type=int, default=72)
    parser.add_argument("--window", type=int, default=24)
    args = parser.parse_args()
    run(args)


if __name__ == "__main__":
    main()
