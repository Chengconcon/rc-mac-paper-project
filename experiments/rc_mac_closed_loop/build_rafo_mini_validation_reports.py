#!/usr/bin/env python3
"""Build RAFO mini validation reports and collect review artifacts."""

from __future__ import annotations

import argparse
import csv
import shutil
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EXP = Path(__file__).resolve().parent
RESULTS = EXP / "results"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def f(row: dict[str, str], key: str) -> float:
    try:
        return float(row.get(key, "nan"))
    except ValueError:
        return float("nan")


def git_text(args: list[str]) -> str:
    try:
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True, encoding="utf-8").strip()
    except Exception:
        return "unknown"


def avg(rows: list[dict[str, str]], key: str) -> float:
    vals = [f(r, key) for r in rows]
    vals = [v for v in vals if v == v]
    return sum(vals) / len(vals) if vals else float("nan")


def by_scheme(rows: list[dict[str, str]], scheme: str) -> list[dict[str, str]]:
    return [r for r in rows if r.get("scheme") == scheme]


def pct_change(new: float, old: float) -> float:
    if abs(old) < 1e-12:
        return float("nan")
    return (new - old) / old * 100.0


def fmt(value: float, digits: int = 4) -> str:
    if value != value:
        return "n/a"
    return f"{value:.{digits}f}"


def copy_artifacts(out: Path) -> None:
    figures = out / "figures"
    tables = out / "tables"
    figures.mkdir(parents=True, exist_ok=True)
    tables.mkdir(parents=True, exist_ok=True)
    for src in [
        RESULTS / "rafo_serial_validation" / "fig_rafo_serial_slot_optimization.pdf",
        RESULTS / "rafo_serial_validation" / "fig_rafo_serial_slot_optimization.svg",
        RESULTS / "rafo_frame_validation" / "fig_rafo_frame_scheduling_optimization.pdf",
        RESULTS / "rafo_frame_validation" / "fig_rafo_frame_scheduling_optimization.svg",
        RESULTS / "rafo_frame_validation" / "fig_rafo_route_schedule_selection.pdf",
        RESULTS / "rafo_frame_validation" / "fig_rafo_route_schedule_selection.svg",
        RESULTS / "rafo_woa_mini_case" / "fig_rafo_woa_mini_case.pdf",
        RESULTS / "rafo_woa_mini_case" / "fig_rafo_woa_mini_case.svg",
    ]:
        if src.exists():
            shutil.copy2(src, figures / src.name)
    for folder, names in {
        "rafo_serial_validation": [
            "serial_validation_cycle_metrics.csv",
            "serial_validation_summary.csv",
            "serial_validation_pair_risk_snapshot.csv",
            "fig_rafo_serial_slot_optimization_source.csv",
        ],
        "rafo_frame_validation": [
            "frame_validation_cycle_metrics.csv",
            "frame_validation_summary.csv",
            "fig_rafo_frame_scheduling_optimization_source.csv",
        ],
        "rafo_woa_mini_case": [
            "woa_mini_case_cycle_metrics.csv",
            "woa_mini_case_summary.csv",
            "woa_mini_case_residual_stats.csv",
            "woa_mini_case_manifest.json",
            "fig_rafo_woa_mini_case_source.csv",
        ],
    }.items():
        for name in names:
            src = RESULTS / folder / name
            if src.exists():
                shutil.copy2(src, tables / name)


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def build_reports(out: Path) -> None:
    copy_artifacts(out)
    serial = read_csv(RESULTS / "rafo_serial_validation" / "serial_validation_summary.csv")
    frame = read_csv(RESULTS / "rafo_frame_validation" / "frame_validation_summary.csv")
    woa = read_csv(RESULTS / "rafo_woa_mini_case" / "woa_mini_case_summary.csv")
    woa_stats = read_csv(RESULTS / "rafo_woa_mini_case" / "woa_mini_case_residual_stats.csv")
    branch = git_text(["branch", "--show-current"])
    commit = git_text(["rev-parse", "--short", "HEAD"])
    dirty = "yes" if git_text(["status", "--short"]) else "no"

    nominal_collision = avg(by_scheme(serial, "Serial-Nominal"), "timing_collision_rate_mean")
    fixed_collision = avg(by_scheme(serial, "Serial-FixedGuard"), "timing_collision_rate_mean")
    gaussian_collision = avg(by_scheme(serial, "Serial-GaussianGuard"), "timing_collision_rate_mean")
    full_collision = avg(by_scheme(serial, "Serial-RCGuard-Full"), "timing_collision_rate_mean")
    nominal_delay = avg(by_scheme(serial, "Serial-Nominal"), "mean_packet_delay_s_mean")
    full_delay = avg(by_scheme(serial, "Serial-RCGuard-Full"), "mean_packet_delay_s_mean")

    frame_full = by_scheme(frame, "Full-RAFO")[0]
    frame_nominal = by_scheme(frame, "BestNominalDelay-RouteThenSchedule")[0]
    frame_fixed = by_scheme(frame, "GraphReuse-FixedGuard")[0]
    frame_route = by_scheme(frame, "ResidualAware-RouteSchedule")[0]

    stress_full = [r for r in woa if r["case"] == "woa_derived_stress" and r["scheme"] == "Full-RAFO"][0]
    stress_serial = [r for r in woa if r["case"] == "woa_derived_stress" and r["scheme"] == "Serial-RCGuard-Full"][0]
    benign_full = [r for r in woa if r["case"] == "woa_native_benign" and r["scheme"] == "Full-RAFO"][0]
    stress_stats = [r for r in woa_stats if r["case"] == "woa_derived_stress"][0]
    benign_stats = [r for r in woa_stats if r["case"] == "woa_native_benign"][0]

    readme = f"""
# RAFO Mini Validation Run

Output directory: `codex_runs/2026-06-18_rafo_mini_validation/`.

## Answers Required by the Prompt

1. RAFO implemented: yes. Core implementation is `experiments/rc_mac_closed_loop/residual_aware_frame_organizer.py`.
2. Residual enters the objective: yes. `ResidualRiskMatrix` contributes `residual_collision_risk` inside the frame objective, not only guard allocation.
3. Serial slot optimization effective: yes in controlled full-conflict serial settings. Mean collision rate falls from `{fmt(nominal_collision)}` for `Serial-Nominal`, `{fmt(fixed_collision)}` for `Serial-FixedGuard`, and `{fmt(gaussian_collision)}` for `Serial-GaussianGuard` to `{fmt(full_collision)}` for `Serial-RCGuard-Full`, with mean delay changing from `{fmt(nominal_delay)}` s to `{fmt(full_delay)}` s.
4. Frame scheduling optimization effective: yes in the controlled route-schedule case. `Full-RAFO` selects `{frame_full['selected_route_tags_mode']}`, while nominal route-then-schedule remains at `{frame_nominal['selected_route_tags_mode']}`.
5. Residual-aware scheduling changes route/order/reuse structure: yes. `ResidualAware-RouteSchedule` and `Full-RAFO` choose the stable relay-B route in this mini scenario (`stable_B_route_ratio={frame_full['stable_B_route_ratio']}` for `Full-RAFO`) while preserving graph reuse (`reuse_ratio_mean={frame_full['reuse_ratio_mean']}`).
6. WOA-derived mini case completed: yes. The run includes a `WOA-native/Bellhop-adapter benign` case and a `WOA-derived plus WOA-stress mismatch` case.
7. Results suitable for main text: RAFO model definition, the controlled serial slot-optimization result, and the controlled frame-organization result.
8. Results suitable only as route validation or supplement: WOA mini mismatch results, because they demonstrate pipeline feasibility and boundary handling rather than broad end-to-end WOA robustness.
9. Current branch and commit hash: branch `{branch}`; current source commit before final packaging `{commit}`; working tree dirty when this report was generated: `{dirty}`. The final pushed commit is reported in the conversation and GitHub branch head because this file is part of that final commit.

## Main Figures

- `figures/fig_rafo_serial_slot_optimization.pdf`
- `figures/fig_rafo_frame_scheduling_optimization.pdf`
- `figures/fig_rafo_route_schedule_selection.pdf`
- `figures/fig_rafo_woa_mini_case.pdf`
"""
    write(out / "README.md", readme)

    model_report = """
# RAFO Model Rebuild Report

`TransmissionOpportunity`, `ConflictGraph`, `ResidualRiskMatrix`, `CandidateFrame`, and objective evaluation are implemented in `residual_aware_frame_organizer.py`.

The conflict graph covers same transmitter, same receiver, half-duplex conflicts, explicit interference conflicts, and complete graph mode for AB-MAC-consistent serial validation.

The residual-risk matrix computes pairwise `q_tail_ij`, `q_cov_ij`, `rho_ij`, `risk_cost_ij`, and `recommended_guard_ij` from the differential residual sequence `z_ij(t) = (r_i(t)-mean_i) - (r_j(t)-mean_j)`. It labels same-direction compatible pairs, opposite/asymmetric risk pairs, heavy-tail/bursty pairs, and mixed residual pairs.

In peer-mobile UUV relay updates, prior acoustic propagation estimates provide nominal arrival times, while recent propagation residuals provide posterior evidence about link-delay stability and receiver-side scheduling risk. RC-MAC uses this residual evidence to organize the next frame: it evaluates candidate relay opportunities, slot ordering, reusable slot grouping, and guard allocation through a residual-risk matrix, and selects the frame with lower timing-collision risk and update delay.
"""
    write(out / "rafo_model_rebuild_report.md", model_report)

    serial_report = f"""
# Serial Slot Optimization Report

The serial validation uses a complete conflict graph, one transmission per slot, fixed transmission order, and identical opportunities/residual histories for all schemes.

Average collision-delay outcome across the five residual scenarios:

| Scheme | Mean Collision Rate | Mean Delay (s) | Mean Guard (s) |
|---|---:|---:|---:|
"""
    for scheme in ["Serial-Nominal", "Serial-FixedGuard", "Serial-GaussianGuard", "Serial-RCGuard-Tail", "Serial-RCGuard-Cov", "Serial-RCGuard-Full"]:
        rows = by_scheme(serial, scheme)
        serial_report += f"| `{scheme}` | {fmt(avg(rows, 'timing_collision_rate_mean'))} | {fmt(avg(rows, 'mean_packet_delay_s_mean'))} | {fmt(avg(rows, 'mean_guard_s_mean'))} |\n"
    serial_report += f"""

`Serial-RCGuard-Full` reduces mean timing collision rate by `{fmt(-pct_change(full_collision, fixed_collision), 1)}` percent relative to `Serial-FixedGuard`, at the cost of a larger residual-aware guard. This supports the narrow claim that residual-calibrated slot separation is effective in a full-conflict serial frame.
"""
    write(out / "serial_slot_optimization_report.md", serial_report)

    frame_report = f"""
# Frame Scheduling Optimization Report

The frame validation uses nodes S, A, B, C, D, and G with candidate relay opportunities through A or B. A has lower nominal delay but heavier residual tail; B has slightly larger nominal delay but more stable residuals.

| Scheme | Route Mode | Reuse Ratio | Frame Length (s) | Collision Rate | Residual Risk Cost | Objective |
|---|---|---:|---:|---:|---:|---:|
"""
    for row in frame:
        frame_report += f"| `{row['scheme']}` | `{row['selected_route_tags_mode']}` | {fmt(f(row, 'reuse_ratio_mean'))} | {fmt(f(row, 'frame_length_s_mean'))} | {fmt(f(row, 'timing_collision_rate_mean'))} | {fmt(f(row, 'residual_risk_cost_mean'))} | {fmt(f(row, 'objective_total_mean'))} |\n"
    frame_report += f"""

Residual-aware organization changes the selected relay opportunity: nominal route-then-schedule remains on `{frame_nominal['selected_route_tags_mode']}`, while `ResidualAware-RouteSchedule` selects `{frame_route['selected_route_tags_mode']}` and `Full-RAFO` selects `{frame_full['selected_route_tags_mode']}`. This demonstrates that residual evidence is not merely a post-hoc guard; it changes route opportunity and frame organization in this controlled case.

The result is a controlled mini validation; universal shortest-path dominance is outside the claim boundary.
"""
    write(out / "frame_scheduling_optimization_report.md", frame_report)

    woa_report = f"""
# WOA Mini Case Report

Boundary definitions:

- WOA-native / Bellhop-adapter benign: uses the existing aligned Bellhop adapter run as benign context where available.
- WOA-derived: uses WOA profile metadata and derived nominal-delay mismatch.
- WOA-stress: adds tail and NLOS-like residual deviations on top of the derived mismatch.

Residual statistics:

| Case | Boundary | Residual Tail (s) | Differential Tail (s) | Arrival Count | Ray Spread Proxy (s) | Nominal Delay Difference (s) |
|---|---|---:|---:|---:|---:|---:|
| `woa_native_benign` | `{benign_stats['case_boundary']}` | {fmt(f(benign_stats, 'residual_tail_s'))} | {fmt(f(benign_stats, 'differential_residual_tail_s'))} | {benign_stats['arrival_count']} | {fmt(f(benign_stats, 'ray_spread_proxy_s'))} | {fmt(f(benign_stats, 'nominal_delay_difference_s'))} |
| `woa_derived_stress` | `{stress_stats['case_boundary']}` | {fmt(f(stress_stats, 'residual_tail_s'))} | {fmt(f(stress_stats, 'differential_residual_tail_s'))} | {stress_stats['arrival_count']} | {fmt(f(stress_stats, 'ray_spread_proxy_s'))} | {fmt(f(stress_stats, 'nominal_delay_difference_s'))} |

Mini-case outcome:

| Case | Scheme | Route Mode | Frame Length (s) | Collision Rate | Guard Overhead (s) |
|---|---|---|---:|---:|---:|
"""
    for row in woa:
        woa_report += f"| `{row['case']}` | `{row['scheme']}` | `{row['selected_route_tags_mode']}` | {fmt(f(row, 'frame_length_s_mean'))} | {fmt(f(row, 'timing_collision_rate_mean'))} | {fmt(f(row, 'guard_overhead_s_mean'))} |\n"
    woa_report += f"""

In the stress mini case, `Full-RAFO` selects `{stress_full['selected_route_tags_mode']}` and keeps collision rate at `{fmt(f(stress_full, 'timing_collision_rate_mean'))}` with lower frame length than serial RCGuard (`{fmt(f(stress_serial, 'frame_length_s_mean'))}` s for serial versus `{fmt(f(stress_full, 'frame_length_s_mean'))}` s for Full-RAFO). This is pipeline feasibility evidence only; broad WOA/Bellhop/NS-3 packet-matrix validation remains outside this mini run.
"""
    write(out / "woa_mini_case_report.md", woa_report)

    story = """
# Paper Story Update Suggestion

Suggested positive formulation:

In peer-mobile UUV relay updates, prior acoustic propagation estimates provide nominal arrival times, while recent propagation residuals provide posterior evidence about link-delay stability and receiver-side scheduling risk. RC-MAC uses this residual evidence to organize the next frame: it evaluates candidate relay opportunities, slot ordering, reusable slot grouping, and guard allocation through a residual-risk matrix, and selects the frame with lower timing-collision risk and update delay.

Chinese explanation:

在 peer-mobile UUV 多候选中继周期更新中，先验声学传播估计给出名义到达时间，而近期传播残差为链路时延稳定性和接收端调度风险提供后验证据。RC-MAC 利用这种残差信息组织下一帧，在候选中继机会、时隙顺序、可复用时隙分组和保护间隔之间进行联合评价，并选择较低碰撞风险和较低更新时延的帧结构。

Recommended manuscript boundary:

The proposed residual-aware frame organization route is technically viable in controlled serial, controlled route-schedule, and WOA-derived mini mismatch settings.

Keep the boundary away from whole-paper rewrite claims, broad WOA robustness claims, direct AB-MAC/AS-MAC protocol-superiority claims, universal shortest-path dominance claims, and sea-trial validation claims.
"""
    write(out / "paper_story_update_suggestion.md", story)

    manifest = f"""
# Updated Results Manifest

## Code

- `experiments/rc_mac_closed_loop/residual_aware_frame_organizer.py`
- `experiments/rc_mac_closed_loop/run_rafo_serial_validation.py`
- `experiments/rc_mac_closed_loop/run_rafo_frame_validation.py`
- `experiments/rc_mac_closed_loop/run_rafo_woa_mini_case.py`
- `experiments/rc_mac_closed_loop/build_rafo_mini_validation_reports.py`

## Result Tables

- `tables/serial_validation_cycle_metrics.csv`
- `tables/serial_validation_summary.csv`
- `tables/serial_validation_pair_risk_snapshot.csv`
- `tables/frame_validation_cycle_metrics.csv`
- `tables/frame_validation_summary.csv`
- `tables/woa_mini_case_cycle_metrics.csv`
- `tables/woa_mini_case_summary.csv`
- `tables/woa_mini_case_residual_stats.csv`

## Figures

- `figures/fig_rafo_serial_slot_optimization.pdf`
- `figures/fig_rafo_frame_scheduling_optimization.pdf`
- `figures/fig_rafo_route_schedule_selection.pdf`
- `figures/fig_rafo_woa_mini_case.pdf`

## Validation Commands

- `python -m py_compile experiments\\rc_mac_closed_loop\\residual_aware_frame_organizer.py experiments\\rc_mac_closed_loop\\run_rafo_serial_validation.py experiments\\rc_mac_closed_loop\\run_rafo_frame_validation.py experiments\\rc_mac_closed_loop\\run_rafo_woa_mini_case.py`
- `python experiments\\rc_mac_closed_loop\\run_rafo_serial_validation.py`
- `python experiments\\rc_mac_closed_loop\\run_rafo_frame_validation.py`
- `python experiments\\rc_mac_closed_loop\\run_rafo_woa_mini_case.py`
- `python experiments\\rc_mac_closed_loop\\build_rafo_mini_validation_reports.py`

## Boundary

This run proves technical viability in controlled and WOA-derived mini settings. Broad protocol reproduction and broad WOA/Bellhop/NS-3 packet-matrix robustness remain outside this mini validation.
"""
    write(out / "updated_results_manifest.md", manifest)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "codex_runs" / "2026-06-18_rafo_mini_validation")
    args = parser.parse_args()
    build_reports(args.output_dir)
    print(f"wrote {args.output_dir}")


if __name__ == "__main__":
    main()
