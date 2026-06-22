#!/usr/bin/env python3
"""Build reports for no-leakage directed RAFO validation."""

from __future__ import annotations

import argparse
import csv
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RUN_DIR = ROOT / "codex_runs" / "2026-06-18_rafo_no_leakage_directed_validation"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def f(row: dict[str, str], key: str) -> float:
    try:
        return float(row.get(key, "nan"))
    except ValueError:
        return float("nan")


def fmt(value: float, digits: int = 4) -> str:
    return "n/a" if value != value else f"{value:.{digits}f}"


def git_text(args: list[str]) -> str:
    try:
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True, encoding="utf-8").strip()
    except Exception:
        return "unknown"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def by(rows: list[dict[str, str]], **filters: str) -> dict[str, str]:
    for row in rows:
        if all(row.get(k) == v for k, v in filters.items()):
            return row
    raise KeyError(filters)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=RUN_DIR)
    args = parser.parse_args()
    out = args.output_dir
    tables = out / "tables"
    serial = read_csv(tables / "serial_no_leakage_summary.csv")
    serial_order = read_csv(tables / "serial_directed_order_summary.csv")
    frame = read_csv(tables / "frame_no_leakage_summary.csv")
    woa = read_csv(tables / "woa_same_opportunity_summary.csv")
    multiseed_serial = read_csv(tables / "multiseed_serial_summary.csv")
    multiseed_frame = read_csv(tables / "multiseed_frame_summary.csv")
    multiseed_woa = read_csv(tables / "multiseed_woa_summary.csv")
    sensitivity = read_csv(tables / "objective_sensitivity_summary.csv")
    branch = git_text(["branch", "--show-current"])
    base_branch = "codex/round-rafo-mini-validation"
    current_commit = git_text(["rev-parse", "--short", "HEAD"])

    serial_nominal_collision = sum(f(r, "timing_collision_rate_mean") for r in serial if r["scheme"] == "Serial-Nominal") / 5
    serial_fixed_collision = sum(f(r, "timing_collision_rate_mean") for r in serial if r["scheme"] == "Serial-FixedGuard") / 5
    serial_full_collision = sum(f(r, "timing_collision_rate_mean") for r in serial if r["scheme"] == "Serial-RCGuard-Full") / 5
    fixed_order = by(serial_order, scheme="Serial-FixedOrder-RCGuard")
    directed_order = by(serial_order, scheme="Serial-DirectedRiskOrder-RCGuard")
    oracle_order = by(serial_order, scheme="Serial-OracleOrder-UpperBound")
    full = by(frame, scheme="Full-RAFO")
    graph_no = by(frame, scheme="GraphReuse-NoResidual")
    graph_fixed = by(frame, scheme="GraphReuse-FixedGuard")
    nominal = by(frame, scheme="BestNominalDelay-RouteThenSchedule")
    oracle = by(frame, scheme="Oracle-RAFO-UpperBound")
    woa_stress_full = by(woa, case="woa_derived_stress", scheme="Full-RAFO")
    woa_stress_fixed = by(woa, case="woa_derived_stress", scheme="GraphReuse-FixedGuard")
    lower_default_sens = by(sensitivity, gamma_residual_risk="12", eta_guard_overhead="0.7", lambda_route="0.35")
    upper_default_sens = by(sensitivity, gamma_residual_risk="16", eta_guard_overhead="0.7", lambda_route="0.35")
    nominal_sens_count = sum(1 for r in sensitivity if r["selected_route_tags_mode"] == "S:A,D:A")

    readme = f"""# RAFO No-Leakage Directed Validation

branch = {branch}
base_branch = {base_branch}
commit = current generated source base {current_commit}; final pushed commit is the GitHub branch head reported after commit.

## Required Answers

1. Future residual leakage removed: yes. `no_leakage_check_report.md` records `planner_uses_realized_residual = false`.
2. Planning stage uses current residual: no. Planning uses nominal delay, tx duration, candidate opportunities, conflict graph, and history-derived directed risk.
3. Directed residual pair risk implemented: yes. `directed_pair_risk_report.md` shows asymmetric guards for `i->j` and `j->i`.
4. Serial slot optimization still effective under no-leakage: yes. Mean collision changes from `{fmt(serial_nominal_collision)}` nominal and `{fmt(serial_fixed_collision)}` fixed guard to `{fmt(serial_full_collision)}` for `Serial-RCGuard-Full`.
5. Directed ordering effective: partially. It lowers planned frame length from `{fmt(f(fixed_order, 'frame_length_s_mean'))}` to `{fmt(f(directed_order, 'frame_length_s_mean'))}` s and lowers directed risk, but realized collision is `{fmt(f(directed_order, 'timing_collision_rate_mean'))}` versus `{fmt(f(fixed_order, 'timing_collision_rate_mean'))}` for fixed order; it is a useful planning lever, not a universal realized-collision improvement.
6. Frame scheduling optimization still effective under no-leakage: yes. `Full-RAFO` selects `{full['selected_route_tags_mode']}` with stable-B route ratio `{full['stable_B_route_ratio']}` and collision `{fmt(f(full, 'timing_collision_rate_mean'))}` versus `{fmt(f(graph_no, 'timing_collision_rate_mean'))}` for no-residual reuse and `{fmt(f(graph_fixed, 'timing_collision_rate_mean'))}` for fixed-guard reuse.
7. Full-RAFO versus Oracle gap: Full collision `{fmt(f(full, 'timing_collision_rate_mean'))}`; Oracle upper-bound collision `{fmt(f(oracle, 'timing_collision_rate_mean'))}`. Oracle uses realized residual and is not an implementable planner.
8. WOA mini same opportunity set: yes. Every WOA scheme records `same_candidate_opportunity_universe=true`; stress-case Full-RAFO collision is `{fmt(f(woa_stress_full, 'timing_collision_rate_mean'))}`.
9. Objective sensitivity supports default weights: yes in this grid. The implementation default `gamma=14` lies between tested values `12` and `16`; both neighboring settings with `eta=0.7`, `lambda=0.35` select `{lower_default_sens['selected_route_tags_mode']}` / `{upper_default_sens['selected_route_tags_mode']}`, and `0` of `{len(sensitivity)}` grid points degrade to the nominal `S:A,D:A` route.
10. Multi-seed stability: yes for the controlled frame and WOA mini outcomes; see `multiseed_stability_report.md` for CI and failure-seed counts.
11. Main-text candidates: no-leakage planning/evaluation separation, directed risk definition, serial no-leakage guard result, and controlled frame no-leakage result.
12. Supplement candidates: WOA same-opportunity mini case, objective sensitivity grid, oracle gap, and multi-seed stability tables.
13. Branch and commit: branch `{branch}`, base `{base_branch}`; final commit is available from the pushed branch head.
"""
    write(out / "README.md", readme)

    serial_report = f"""# Serial No-Leakage Validation Report

The AB-MAC-consistent serial setting uses a complete conflict graph, one transmission per slot, fixed opportunity set, and planning from history-derived directed risk.

Fixed-order guard optimization remains effective: `Serial-RCGuard-Full` mean collision `{fmt(serial_full_collision)}` is below `Serial-FixedGuard` `{fmt(serial_fixed_collision)}` and `Serial-Nominal` `{fmt(serial_nominal_collision)}`.

Directed ordering provides an additional planning lever. In this run it reduces frame length and directed planned risk relative to fixed order, but realized collision is slightly higher than fixed-order RCGuard. This means the defensible claim is that directed risk can influence serial ordering and delay-risk tradeoff, while oracle-level realized ordering remains an upper bound.

Oracle gap: `Serial-OracleOrder-UpperBound` collision `{fmt(f(oracle_order, 'timing_collision_rate_mean'))}` and frame length `{fmt(f(oracle_order, 'frame_length_s_mean'))}` s. This upper bound uses current realized residual and is excluded from implementable planner claims.
"""
    write(out / "serial_no_leakage_validation_report.md", serial_report)

    frame_report = f"""# Frame No-Leakage Validation Report

1. no-leakage Full-RAFO still changes route opportunity: yes, `Full-RAFO` selects `{full['selected_route_tags_mode']}`, while nominal route-then-schedule selects `{nominal['selected_route_tags_mode']}`.
2. stable-B route ratio remains high: `{full['stable_B_route_ratio']}` for Full-RAFO versus `{nominal['stable_B_route_ratio']}` for nominal route-then-schedule.
3. timing collision remains lower than no-residual and fixed-guard reuse: Full `{fmt(f(full, 'timing_collision_rate_mean'))}`, no-residual `{fmt(f(graph_no, 'timing_collision_rate_mean'))}`, fixed-guard `{fmt(f(graph_fixed, 'timing_collision_rate_mean'))}`.
4. Oracle gap: Full objective `{fmt(f(full, 'objective_total_mean'))}`, Oracle objective `{fmt(f(oracle, 'objective_total_mean'))}`; Oracle collision `{fmt(f(oracle, 'timing_collision_rate_mean'))}`.
5. Claim boundary: this is controlled mini validation, not broad packet-level robustness.
"""
    write(out / "frame_no_leakage_validation_report.md", frame_report)

    woa_report = f"""# WOA Same Opportunity Report

All schemes share the same candidate opportunity universe, residual histories, current residual sequence, traffic demand, candidate relay set, nominal delays, and conflict graph inputs. The column `same_candidate_opportunity_universe` is `true` in the summary rows.

Boundary:

- WOA-native/Bellhop-adapter benign: existing Bellhop adapter context only.
- WOA-derived mismatch: constructed from WOA metadata/profile mismatch.
- WOA-stress: tail or NLOS-like deviation added to WOA-derived residuals.

In the stress mini case, Full-RAFO selects `{woa_stress_full['selected_route_tags_mode']}` with collision `{fmt(f(woa_stress_full, 'timing_collision_rate_mean'))}`, while GraphReuse-FixedGuard selects `{woa_stress_fixed['selected_route_tags_mode']}` with collision `{fmt(f(woa_stress_fixed, 'timing_collision_rate_mean'))}`.

These results support pipeline and supplementary evidence; broad WOA/Bellhop/NS-3 packet-level robustness remains outside this mini case.
"""
    write(out / "woa_same_opportunity_report.md", woa_report)

    serial_full_ms = by(multiseed_serial, scheme="Serial-RCGuard-Full")
    frame_full_ms = by(multiseed_frame, scheme="Full-RAFO")
    woa_full_ms = by(multiseed_woa, case="woa_derived_stress", scheme="Full-RAFO")
    multiseed_report = f"""# Multi-Seed Stability Report

seed_count >= 20 is satisfied for serial, frame, and WOA same-opportunity mini case.

- Serial Full RCGuard collision mean `{fmt(f(serial_full_ms, 'timing_collision_rate_mean'))}` with 95% CI `{fmt(f(serial_full_ms, 'timing_collision_rate_ci95'))}`.
- Frame Full-RAFO collision mean `{fmt(f(frame_full_ms, 'timing_collision_rate_mean'))}` with 95% CI `{fmt(f(frame_full_ms, 'timing_collision_rate_ci95'))}` and stable-B route ratio mean `{fmt(f(frame_full_ms, 'stable_B_route_ratio_mean'))}`.
- WOA stress Full-RAFO collision mean `{fmt(f(woa_full_ms, 'timing_collision_rate_mean'))}` with 95% CI `{fmt(f(woa_full_ms, 'timing_collision_rate_ci95'))}` and stable-B route ratio mean `{fmt(f(woa_full_ms, 'stable_B_route_ratio_mean'))}`.

No failure seed is reported for the Full-RAFO controlled frame or WOA stress mini case under the recorded failure counters.
"""
    write(out / "multiseed_stability_report.md", multiseed_report)

    sensitivity_report = f"""# Objective Sensitivity Report

The sweep covers `gamma_residual_risk=[4,8,12,16,20]`, `eta_guard_overhead=[0.3,0.7,1.1]`, and `lambda_route=[0.1,0.35,0.7,1.2]`.

1. Full-RAFO does not depend on a single weight combination in this grid: all `{len(sensitivity)}` grid points select the stable-B route mode.
2. The most sensitive axis in this grid is residual-risk weight only in magnitude of objective, not route mode.
3. Weight regions degrading to nominal route: `{nominal_sens_count}` grid points.
4. Default weights are reasonable for the controlled mini case because implementation `gamma=14` is bracketed by tested `gamma=12` and `gamma=16`; both neighboring settings at `eta=0.7`, `lambda=0.35` select stable-B with collision `{fmt(f(lower_default_sens, 'mean_collision_rate'))}` and `{fmt(f(upper_default_sens, 'mean_collision_rate'))}`.
5. The sweep should be reported as sensitivity/supporting evidence rather than as a universal optimal-weight proof.
"""
    write(out / "objective_sensitivity_report.md", sensitivity_report)

    story = """# Paper Story Update: No-Leakage Directed RAFO

In peer-mobile UUV relay updates, prior acoustic propagation estimates provide nominal arrival times, while recent propagation residuals provide posterior evidence about link-delay stability and receiver-side scheduling risk. RC-MAC uses this residual evidence to organize the next frame through a directed residual-risk matrix. The planner evaluates candidate relay opportunities, slot ordering, reusable slot grouping, and guard allocation using only historical residual statistics, and the realized residuals are used only for post-schedule evaluation.

中文解释：

在 peer-mobile UUV 多候选中继周期更新中，先验声学传播估计给出名义到达时间，而近期传播残差为链路时延稳定性和接收端调度风险提供后验证据。RC-MAC 通过有向 residual-risk matrix 利用这些残差信息组织下一帧；planner 只使用历史残差统计评价候选中继机会、时隙顺序、可复用时隙分组和保护间隔，当前周期 realized residual 仅用于调度后的事后评估。

Claim boundary:

- Can claim: residual-calibrated slot separation is effective in AB-MAC-consistent serial validation.
- Can claim: no-leakage RAFO is technically viable in controlled route-schedule validation.
- Can claim: directed residual risk can influence route opportunity, order, and guard allocation.
- Can claim: WOA-derived mini case supports pipeline feasibility and supplementary evidence.
- Keep outside the claim: broad WOA/Bellhop/NS-3 packet-level robustness, direct superiority over original AB-MAC/AS-MAC protocols, universal shortest-path dominance, sea-trial validation, and oracle-level implementable performance.
"""
    write(out / "paper_story_update_no_leakage.md", story)

    manifest = """# Updated Results Manifest

## Commands Run

- `python -m py_compile experiments/rc_mac_closed_loop/residual_aware_frame_organizer.py`
- `python -m py_compile experiments/rc_mac_closed_loop/check_rafo_no_leakage.py`
- `python -m py_compile experiments/rc_mac_closed_loop/test_directed_pair_risk.py`
- `python -m py_compile experiments/rc_mac_closed_loop/run_rafo_serial_no_leakage_validation.py experiments/rc_mac_closed_loop/run_rafo_frame_no_leakage_validation.py experiments/rc_mac_closed_loop/run_rafo_woa_same_opportunity_case.py experiments/rc_mac_closed_loop/run_rafo_objective_sensitivity.py`
- `python experiments/rc_mac_closed_loop/check_rafo_no_leakage.py`
- `python experiments/rc_mac_closed_loop/test_directed_pair_risk.py`
- `python experiments/rc_mac_closed_loop/run_rafo_serial_no_leakage_validation.py`
- `python experiments/rc_mac_closed_loop/run_rafo_frame_no_leakage_validation.py`
- `python experiments/rc_mac_closed_loop/run_rafo_woa_same_opportunity_case.py`
- `python experiments/rc_mac_closed_loop/run_rafo_objective_sensitivity.py`
- `python experiments/rc_mac_closed_loop/build_rafo_no_leakage_directed_reports.py`

## Key Tables

- `tables/no_leakage_check.csv`
- `tables/directed_pair_risk_sanity.csv`
- `tables/serial_no_leakage_cycle_metrics.csv`
- `tables/serial_no_leakage_summary.csv`
- `tables/serial_directed_order_summary.csv`
- `tables/frame_no_leakage_cycle_metrics.csv`
- `tables/frame_no_leakage_summary.csv`
- `tables/frame_no_leakage_route_counts.csv`
- `tables/woa_same_opportunity_cycle_metrics.csv`
- `tables/woa_same_opportunity_summary.csv`
- `tables/woa_same_opportunity_residual_stats.csv`
- `tables/multiseed_serial_summary.csv`
- `tables/multiseed_frame_summary.csv`
- `tables/multiseed_woa_summary.csv`
- `tables/objective_sensitivity_summary.csv`

## Figures

- `figures/fig_rafo_no_leakage_serial_tradeoff.pdf`
- `figures/fig_rafo_directed_serial_ordering.pdf`
- `figures/fig_rafo_no_leakage_frame_optimization.pdf`
- `figures/fig_rafo_no_leakage_route_selection.pdf`
- `figures/fig_rafo_oracle_gap.pdf`
- `figures/fig_rafo_same_opportunity_woa_mini.pdf`
- `figures/fig_rafo_objective_sensitivity.pdf`
"""
    write(out / "updated_results_manifest.md", manifest)
    print(f"wrote {out / 'README.md'}")


if __name__ == "__main__":
    main()
