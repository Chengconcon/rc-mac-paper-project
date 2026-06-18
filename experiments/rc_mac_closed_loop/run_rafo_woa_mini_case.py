#!/usr/bin/env python3
"""Run a WOA-derived mini mismatch case through Serial RCGuard and Full RAFO."""

from __future__ import annotations

import argparse
import csv
import math
import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import residual_aware_frame_organizer as rafo
import run_rafo_frame_validation as frame_validation
import run_rafo_serial_validation as serial_validation
import utils_metrics as u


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


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def platform_context(results_dir: Path) -> dict[str, object]:
    bellhop_rows = read_csv(results_dir / "woa_bellhop_ns3_case_matrix" / "bellhop_real_run_summary.csv")
    profile_rows = read_csv(results_dir / "woa_bellhop_ns3_case_matrix" / "woa_ssp_profiles.csv")
    arrival_count = 0
    ray_spread = 0.0
    if bellhop_rows:
        arrival_count = int(float(bellhop_rows[0].get("arrival_component_count", 0) or 0))
        ray_spread = float(bellhop_rows[0].get("ray_delay_spread_s", 0.0) or 0.0)
    speeds = {row.get("case", ""): float(row.get("sound_speed_mps_proxy", 1485.0) or 1485.0) for row in profile_rows}
    aligned_speed = speeds.get("aligned", 1485.0)
    compound_speed = speeds.get("compound_mismatch", max(aligned_speed + 15.0, 1500.0))
    nominal_delay_difference = abs(1200.0 / aligned_speed - 1200.0 / compound_speed)
    return {
        "arrival_count": arrival_count,
        "ray_spread_proxy_s": ray_spread,
        "aligned_speed_mps": aligned_speed,
        "compound_speed_mps": compound_speed,
        "nominal_delay_difference_s": nominal_delay_difference,
        "has_bellhop_real_run": bool(bellhop_rows and str(bellhop_rows[0].get("engine_executed", "")).lower() == "true"),
    }


def laplace(rng: random.Random, scale: float) -> float:
    x = rng.random() - 0.5
    return -scale * math.copysign(math.log(1.0 - 2.0 * abs(x)), x)


def case_histories(opp_ids: list[str], case: str, cycles: int, seed: int, nominal_diff: float) -> dict[str, list[float]]:
    rng = random.Random(seed)
    histories = {opp_id: [] for opp_id in opp_ids}
    for t in range(cycles):
        common = rng.gauss(0.0, 0.0022 if case == "woa_native_benign" else 0.0052)
        for idx, opp_id in enumerate(opp_ids):
            if case == "woa_native_benign":
                value = 0.75 * common + rng.gauss(0.0, 0.0013)
            elif opp_id in {"S_A", "A_G", "D_A"}:
                burst = 0.030 + rng.random() * 0.022 if t % 19 in {2, 3} else 0.0
                direction = -1.0 if opp_id == "D_A" else 1.0
                value = direction * common + laplace(rng, 0.0048) + burst + nominal_diff * 0.12 * direction
            elif opp_id in {"S_B", "B_G", "D_B"}:
                value = 0.35 * common + rng.gauss(0.0, 0.0017)
            elif opp_id == "C_G":
                value = 0.55 * common + rng.gauss(0.0, 0.0022)
            else:
                burst = 0.022 + rng.random() * 0.020 if (t + idx) % 21 == 0 else 0.0
                direction = 1.0 if idx % 2 == 0 else -1.0
                value = direction * common + laplace(rng, 0.0042) + burst + nominal_diff * 0.10 * direction
            histories[opp_id].append(value)
    return histories


def residual_stats(case: str, histories: dict[str, list[float]], context: dict[str, object]) -> dict[str, object]:
    values = [v for series in histories.values() for v in series]
    differential = []
    series = list(histories.values())
    for i in range(len(series)):
        for j in range(i + 1, len(series)):
            n = min(len(series[i]), len(series[j]))
            differential.extend(series[i][k] - series[j][k] for k in range(n))
    return {
        "case": case,
        "case_boundary": "WOA-native/Bellhop-adapter benign" if case == "woa_native_benign" else "WOA-derived plus WOA-stress mismatch",
        "residual_tail_s": rafo.quantile((max(0.0, v) for v in values), 0.95),
        "differential_residual_tail_s": rafo.quantile((max(0.0, v) for v in differential), 0.95),
        "ray_spread_proxy_s": context["ray_spread_proxy_s"],
        "arrival_count": context["arrival_count"],
        "nominal_delay_difference_s": 0.0 if case == "woa_native_benign" else context["nominal_delay_difference_s"],
        "source_boundary_note": "mini case route feasibility evidence only; no full high-fidelity robustness claim",
    }


def evaluate_serial(case: str, histories: dict[str, list[float]], cycles: int, window: int) -> list[dict[str, object]]:
    opps = serial_validation.opportunities()
    opp_map = {o.opp_id: o for o in opps}
    ids = [o.opp_id for o in opps]
    graph = rafo.ConflictGraph.from_opportunities(opps, complete=True)
    frame = rafo.CandidateFrame.serial(ids, label="woa_mini_serial_full")
    rows = []
    for cycle in range(window, cycles):
        matrix = rafo.ResidualRiskMatrix.from_histories({opp_id: histories[opp_id][cycle - window : cycle] for opp_id in ids}, q_min_s=0.0015)
        residuals = {opp_id: histories[opp_id][cycle] for opp_id in ids}
        ev = rafo.evaluate_frame(opp_map, frame, matrix, graph, residuals, "full", fixed_guard_s=0.012)
        rows.append(
            {
                "case": case,
                "scheme": "Serial-RCGuard-Full",
                "cycle": cycle,
                "selected_route_tags": "serial-local",
                "frame_length_s": ev.frame_length_s,
                "mean_packet_delay_s": ev.mean_packet_delay_s,
                "timing_collision_rate": ev.timing_collision_rate,
                "guard_overhead_s": ev.guard_overhead_s,
                "residual_risk_cost": ev.residual_risk_cost,
                "objective_total": ev.objective_total,
            }
        )
    return rows


def evaluate_full_rafo(case: str, histories: dict[str, list[float]], cycles: int, window: int) -> list[dict[str, object]]:
    opps = frame_validation.all_opportunities()
    opp_map = {o.opp_id: o for o in opps}
    ids = [o.opp_id for o in opps]
    rows = []
    for cycle in range(window, cycles):
        matrix = rafo.ResidualRiskMatrix.from_histories({opp_id: histories[opp_id][cycle - window : cycle] for opp_id in ids}, q_min_s=0.0015)
        residuals = {opp_id: histories[opp_id][cycle] for opp_id in ids}
        ev, route_tag, frame_mode = frame_validation.evaluate_scheme("Full-RAFO", opp_map, matrix, residuals)
        rows.append(
            {
                "case": case,
                "scheme": "Full-RAFO",
                "cycle": cycle,
                "selected_route_tags": route_tag,
                "frame_mode": frame_mode,
                "frame_length_s": ev.frame_length_s,
                "mean_packet_delay_s": ev.mean_packet_delay_s,
                "timing_collision_rate": ev.timing_collision_rate,
                "guard_overhead_s": ev.guard_overhead_s,
                "residual_risk_cost": ev.residual_risk_cost,
                "objective_total": ev.objective_total,
            }
        )
    return rows


def summarize(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    summary = rafo.summarize_rows(
        rows,
        ["case", "scheme"],
        ["frame_length_s", "mean_packet_delay_s", "timing_collision_rate", "guard_overhead_s", "residual_risk_cost", "objective_total"],
    )
    for item in summary:
        vals = [row for row in rows if row["case"] == item["case"] and row["scheme"] == item["scheme"]]
        routes = sorted({str(row.get("selected_route_tags", "")) for row in vals})
        item["selected_route_tags_mode"] = max(routes, key=lambda tag: sum(1 for row in vals if row.get("selected_route_tags") == tag)) if routes else ""
        item["guard_overhead_difference_vs_serial_s"] = ""
    by_case = {str(row["case"]): [r for r in summary if r["case"] == row["case"]] for row in summary}
    for case_rows in by_case.values():
        serial = next((r for r in case_rows if r["scheme"] == "Serial-RCGuard-Full"), None)
        if serial:
            base = float(serial["guard_overhead_s_mean"])
            for row in case_rows:
                row["guard_overhead_difference_vs_serial_s"] = float(row["guard_overhead_s_mean"]) - base
    return summary


def plot(summary: list[dict[str, object]], out: Path) -> None:
    style()
    rows = sorted(summary, key=lambda r: (str(r["case"]), str(r["scheme"])))
    labels = [f"{'Benign' if r['case'] == 'woa_native_benign' else 'Stress'}\n{r['scheme'].replace('-RCGuard-Full','')}" for r in rows]
    x = list(range(len(rows)))
    guard = [float(r["guard_overhead_s_mean"]) for r in rows]
    collision = [float(r["timing_collision_rate_mean"]) for r in rows]
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    ax.bar(x, guard, color="#4F81BD", edgecolor="0.2", linewidth=0.5, label="guard overhead")
    ax.set_ylabel("guard overhead (s)")
    ax.set_xticks(x, labels)
    ax2 = ax.twinx()
    ax2.plot(x, collision, marker="o", color="#D95319", markerfacecolor="white", label="collision rate")
    ax2.set_ylabel("timing collision rate")
    lines, names = ax.get_legend_handles_labels()
    lines2, names2 = ax2.get_legend_handles_labels()
    ax.legend(lines + lines2, names + names2, frameon=True, edgecolor="0.2", fancybox=False, loc="best")
    fig.tight_layout(pad=0.55)
    fig.savefig(out / "fig_rafo_woa_mini_case.svg", bbox_inches="tight")
    fig.savefig(out / "fig_rafo_woa_mini_case.pdf", bbox_inches="tight")
    plt.close(fig)
    u.write_csv(out / "fig_rafo_woa_mini_case_source.csv", rows)


def run(args: argparse.Namespace) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    context = platform_context(args.results_dir)
    rows: list[dict[str, object]] = []
    stats: list[dict[str, object]] = []
    serial_ids = [o.opp_id for o in serial_validation.opportunities()]
    frame_ids = [o.opp_id for o in frame_validation.all_opportunities()]
    for idx, case in enumerate(["woa_native_benign", "woa_derived_stress"]):
        serial_hist = case_histories(serial_ids, case, args.cycles, args.seed + idx * 100, float(context["nominal_delay_difference_s"]))
        frame_hist = case_histories(frame_ids, case, args.cycles, args.seed + idx * 100 + 7, float(context["nominal_delay_difference_s"]))
        stats.append(residual_stats(case, frame_hist, context))
        rows.extend(evaluate_serial(case, serial_hist, args.cycles, args.window))
        rows.extend(evaluate_full_rafo(case, frame_hist, args.cycles, args.window))
    summary = summarize(rows)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    u.write_csv(args.output_dir / "woa_mini_case_cycle_metrics.csv", rows)
    u.write_csv(args.output_dir / "woa_mini_case_summary.csv", summary)
    u.write_csv(args.output_dir / "woa_mini_case_residual_stats.csv", stats)
    u.write_json(args.output_dir / "woa_mini_case_manifest.json", {"context": context, "status": "completed_woa_native_and_derived_stress_mini_case"})
    plot(summary, args.output_dir)
    return rows, summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, default=Path(__file__).parent / "results")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent / "results" / "rafo_woa_mini_case")
    parser.add_argument("--cycles", type=int, default=112)
    parser.add_argument("--window", type=int, default=24)
    parser.add_argument("--seed", type=int, default=20260618)
    args = parser.parse_args()
    _, summary = run(args)
    print(f"wrote {args.output_dir / 'woa_mini_case_summary.csv'} ({len(summary)} rows)")


if __name__ == "__main__":
    main()
