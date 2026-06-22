#!/usr/bin/env python3
"""WOA-derived mini case with the same candidate opportunity universe."""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import residual_aware_frame_organizer as rafo
import run_rafo_frame_no_leakage_validation as frame_nl
import run_rafo_frame_validation as frame_base
import utils_metrics as u


RUN_DIR = Path(__file__).resolve().parents[2] / "codex_runs" / "2026-06-18_rafo_no_leakage_directed_validation"
CASES = ["woa_native_benign", "woa_derived_mismatch", "woa_derived_stress"]
SCHEMES = ["Serialized-RAFO", "RouteThen-RCGuard", "GraphReuse-FixedGuard", "Full-RAFO", "Oracle-RAFO-UpperBound"]
METRICS = [
    "frame_length_s",
    "mean_packet_delay_s",
    "p95_packet_delay_s",
    "timing_collision_rate",
    "guard_overhead_s",
    "directed_residual_risk_cost",
    "objective_total",
]


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "font.size": 8,
            "axes.labelsize": 8,
            "legend.fontsize": 6.6,
            "xtick.labelsize": 6.5,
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


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def platform_context(results_dir: Path) -> dict[str, object]:
    bellhop = read_csv(results_dir / "woa_bellhop_ns3_case_matrix" / "bellhop_real_run_summary.csv")
    profiles = read_csv(results_dir / "woa_bellhop_ns3_case_matrix" / "woa_ssp_profiles.csv")
    arrival_count = int(float(bellhop[0].get("arrival_component_count", 0) or 0)) if bellhop else 0
    ray_spread = float(bellhop[0].get("ray_delay_spread_s", 0.0) or 0.0) if bellhop else 0.0
    speeds = {r.get("case", ""): float(r.get("sound_speed_mps_proxy", 1485.0) or 1485.0) for r in profiles}
    aligned = speeds.get("aligned", 1485.0)
    compound = speeds.get("compound_mismatch", 1500.0)
    return {
        "arrival_count": arrival_count,
        "ray_spread_proxy_s": ray_spread,
        "nominal_delay_difference_s": abs(1200.0 / aligned - 1200.0 / compound),
        "has_bellhop_adapter_context": bool(bellhop),
    }


def laplace(rng: random.Random, scale: float) -> float:
    x = rng.random() - 0.5
    return -scale * math.copysign(math.log(1.0 - 2.0 * abs(x)), x)


def histories(case: str, ids: list[str], cycles: int, seed: int, nominal_diff: float) -> dict[str, list[float]]:
    rng = random.Random(seed)
    out = {opp_id: [] for opp_id in ids}
    for t in range(cycles):
        common = rng.gauss(0.0, 0.0020 if case == "woa_native_benign" else 0.0045)
        for idx, opp_id in enumerate(ids):
            if case == "woa_native_benign":
                value = 0.65 * common + rng.gauss(0.0, 0.0014)
            elif opp_id in {"S_A", "A_G", "D_A"}:
                burst = 0.018 + rng.random() * 0.015 if case == "woa_derived_mismatch" and t % 31 == 4 else 0.0
                burst += 0.030 + rng.random() * 0.024 if case == "woa_derived_stress" and t % 19 in {2, 3} else 0.0
                value = common + laplace(rng, 0.0038 if case == "woa_derived_mismatch" else 0.0050) + burst + 0.10 * nominal_diff
            elif opp_id in {"S_B", "B_G", "D_B"}:
                value = 0.35 * common + rng.gauss(0.0, 0.0017)
            else:
                value = 0.5 * common + rng.gauss(0.0, 0.0021)
            out[opp_id].append(value)
    return out


def residual_stats(case: str, hist: dict[str, list[float]], context: dict[str, object]) -> dict[str, object]:
    values = [v for series in hist.values() for v in series]
    diffs = []
    series = list(hist.values())
    for i in range(len(series)):
        for j in range(i + 1, len(series)):
            n = min(len(series[i]), len(series[j]))
            diffs.extend(series[i][k] - series[j][k] for k in range(n))
    boundary = {
        "woa_native_benign": "WOA-native/Bellhop-adapter benign context",
        "woa_derived_mismatch": "WOA-derived profile mismatch",
        "woa_derived_stress": "WOA-derived residual plus stress tail",
    }[case]
    return {
        "case": case,
        "case_boundary": boundary,
        "residual_tail_s": rafo.quantile((max(0.0, v) for v in values), 0.95),
        "differential_residual_tail_s": rafo.quantile((max(0.0, v) for v in diffs), 0.95),
        "ray_spread_proxy_s": context["ray_spread_proxy_s"],
        "arrival_count": context["arrival_count"],
        "nominal_delay_difference_s": 0.0 if case == "woa_native_benign" else context["nominal_delay_difference_s"],
        "same_candidate_opportunity_universe": "true",
    }


def select_scheme(
    scheme: str,
    opp_map: dict[str, rafo.TransmissionOpportunity],
    matrix: rafo.ResidualRiskMatrix,
    residuals: dict[str, float],
) -> tuple[rafo.PlannedFrame, rafo.FrameEvaluation, str, str, bool]:
    if scheme == "Serialized-RAFO":
        ids = frame_base.route_candidates()["S:A,D:A"]
        planned, graph, tag, mode = frame_nl.planned_candidate(ids, "S:A,D:A", "serial_residual", "full", opp_map, matrix, rafo.ObjectiveWeights(), complete_graph=True)
        ev = rafo.evaluate_frame_realized({i: opp_map[i] for i in ids}, planned, matrix, graph, residuals)
        return planned, ev, tag, mode, False
    mapped = {
        "RouteThen-RCGuard": "RouteThen-RCGuard",
        "GraphReuse-FixedGuard": "GraphReuse-FixedGuard",
        "Full-RAFO": "Full-RAFO",
        "Oracle-RAFO-UpperBound": "Oracle-RAFO-UpperBound",
    }[scheme]
    return frame_nl.select_and_evaluate(mapped, opp_map, matrix, residuals)


def run_one_seed(seed: int, cycles: int, window: int, context: dict[str, object]) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    opps = frame_base.all_opportunities()
    opp_map = {o.opp_id: o for o in opps}
    ids = [o.opp_id for o in opps]
    rows: list[dict[str, object]] = []
    stats: list[dict[str, object]] = []
    for ci, case in enumerate(CASES):
        hist = histories(case, ids, cycles, seed + ci * 1000, float(context["nominal_delay_difference_s"]))
        stats.append({"seed": seed, **residual_stats(case, hist, context)})
        for cycle in range(window, cycles):
            matrix = rafo.ResidualRiskMatrix.from_histories({i: hist[i][cycle - window : cycle] for i in ids}, q_min_s=0.0015)
            residuals = {i: hist[i][cycle] for i in ids}
            for scheme in SCHEMES:
                planned, ev, tag, mode, leakage = select_scheme(scheme, opp_map, matrix, residuals)
                rows.append(
                    {
                        "experiment": "rafo_woa_same_opportunity_case",
                        "seed": seed,
                        "case": case,
                        "cycle": cycle,
                        "scheme": scheme,
                        "candidate_opportunity_universe": "|".join(ids),
                        "selected_route_tags": tag,
                        "selected_order": "|".join(ev.frame.opportunity_ids),
                        "slot_structure": "|".join("+".join(sorted(slot)) for slot in ev.frame.slots),
                        "frame_mode": mode,
                        "frame_length_s": ev.frame_length_s,
                        "mean_packet_delay_s": ev.mean_packet_delay_s,
                        "p95_packet_delay_s": ev.p95_packet_delay_s,
                        "timing_collision_rate": ev.timing_collision_rate,
                        "guard_overhead_s": ev.guard_overhead_s,
                        "directed_residual_risk_cost": ev.residual_risk_cost,
                        "objective_total": ev.objective_total,
                        "planner_uses_realized_residual": str(leakage).lower(),
                        "objective_breakdown": json.dumps(ev.objective_breakdown, sort_keys=True),
                    }
                )
    return rows, stats


def summarize(rows: list[dict[str, object]], group_keys: list[str]) -> list[dict[str, object]]:
    summary = rafo.summarize_rows(rows, group_keys, METRICS)
    for item in summary:
        vals = [r for r in rows if all(r.get(k) == item.get(k) for k in group_keys)]
        routes = {tag: sum(1 for r in vals if r["selected_route_tags"] == tag) for tag in sorted({str(r["selected_route_tags"]) for r in vals})}
        item["selected_route_tags_mode"] = max(routes, key=routes.get) if routes else ""
        item["stable_B_route_ratio"] = sum(c for tag, c in routes.items() if "B" in tag) / max(len(vals), 1)
        item["same_candidate_opportunity_universe"] = "true"
    return summary


def multiseed_summary(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    seed_summary = summarize(rows, ["seed", "case", "scheme"])
    out = []
    for case in CASES:
        for scheme in SCHEMES:
            vals = [r for r in seed_summary if r["case"] == case and r["scheme"] == scheme]
            item: dict[str, object] = {"case": case, "scheme": scheme, "seed_count": len(vals)}
            for metric in METRICS:
                series = [float(v[f"{metric}_mean"]) for v in vals]
                m = rafo.mean(series)
                sd = rafo.stdev(series)
                item[f"{metric}_mean"] = m
                item[f"{metric}_std"] = sd
                item[f"{metric}_ci95"] = 1.96 * sd / math.sqrt(max(len(series), 1))
            item["stable_B_route_ratio_mean"] = rafo.mean(float(v["stable_B_route_ratio"]) for v in vals)
            out.append(item)
    return out


def plot(summary: list[dict[str, object]], out: Path) -> None:
    style()
    fig_dir = out / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    rows = [r for r in summary if r["case"] == "woa_derived_stress"]
    x = list(range(len(rows)))
    labels = [str(r["scheme"]).replace("-UpperBound", "").replace("GraphReuse-", "Reuse-") for r in rows]
    frame = [float(r["frame_length_s_mean"]) for r in rows]
    coll = [float(r["timing_collision_rate_mean"]) for r in rows]
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    ax.bar(x, frame, color="#4F81BD", edgecolor="0.2", linewidth=0.5, label="frame length")
    ax.set_ylabel("frame length (s)")
    ax.set_xticks(x, labels, rotation=28, ha="right")
    ax2 = ax.twinx()
    ax2.plot(x, coll, marker="o", color="#D95319", markerfacecolor="white", label="collision")
    ax2.set_ylabel("timing collision rate")
    lines, names = ax.get_legend_handles_labels()
    lines2, names2 = ax2.get_legend_handles_labels()
    ax.legend(lines + lines2, names + names2, frameon=True, edgecolor="0.2", fancybox=False)
    fig.tight_layout(pad=0.55)
    fig.savefig(fig_dir / "fig_rafo_same_opportunity_woa_mini.pdf", bbox_inches="tight")
    fig.savefig(fig_dir / "fig_rafo_same_opportunity_woa_mini.svg", bbox_inches="tight")
    plt.close(fig)


def run(args: argparse.Namespace) -> None:
    context = platform_context(args.results_dir)
    rows: list[dict[str, object]] = []
    stats: list[dict[str, object]] = []
    for seed_index in range(args.seed_count):
        r, s = run_one_seed(args.seed_base + seed_index, args.cycles, args.window, context)
        rows.extend(r)
        stats.extend(s)
    tables = args.output_dir / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    u.write_csv(tables / "woa_same_opportunity_cycle_metrics.csv", rows)
    summary = summarize(rows, ["case", "scheme"])
    u.write_csv(tables / "woa_same_opportunity_summary.csv", summary)
    u.write_csv(tables / "woa_same_opportunity_residual_stats.csv", stats)
    u.write_csv(tables / "multiseed_woa_summary.csv", multiseed_summary(rows))
    plot(summary, args.output_dir)
    print(f"wrote {tables / 'woa_same_opportunity_summary.csv'}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=RUN_DIR)
    parser.add_argument("--results-dir", type=Path, default=Path(__file__).parent / "results")
    parser.add_argument("--seed-count", type=int, default=20)
    parser.add_argument("--seed-base", type=int, default=20260618)
    parser.add_argument("--cycles", type=int, default=80)
    parser.add_argument("--window", type=int, default=24)
    args = parser.parse_args()
    run(args)


if __name__ == "__main__":
    main()
