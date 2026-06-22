#!/usr/bin/env python3
"""Static and behavioral leakage checks for RAFO planning."""

from __future__ import annotations

import argparse
import inspect
from pathlib import Path

import residual_aware_frame_organizer as rafo
import run_rafo_frame_no_leakage_validation as frame_nl
import run_rafo_frame_validation as frame_base
import utils_metrics as u


RUN_DIR = Path(__file__).resolve().parents[2] / "codex_runs" / "2026-06-18_rafo_no_leakage_directed_validation"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=RUN_DIR)
    args = parser.parse_args()
    opps = frame_base.all_opportunities()
    opp_map = {o.opp_id: o for o in opps}
    ids = [o.opp_id for o in opps]
    histories = frame_base.residual_histories(ids, 64, 20260618)
    cycle = 32
    matrix = rafo.ResidualRiskMatrix.from_histories({i: histories[i][cycle - 24 : cycle] for i in ids}, q_min_s=0.0015)
    residuals_a = {i: histories[i][cycle] for i in ids}
    residuals_b = {i: histories[i][cycle] * (-3.0 if idx % 2 else 2.0) + 0.017 for idx, i in enumerate(ids)}
    planned_a, _, route_a, mode_a, leakage_a = frame_nl.select_and_evaluate("Full-RAFO", opp_map, matrix, residuals_a)
    planned_b, _, route_b, mode_b, leakage_b = frame_nl.select_and_evaluate("Full-RAFO", opp_map, matrix, residuals_b)
    plan_sig = inspect.signature(rafo.plan_frame)
    candidate_sig = inspect.signature(frame_nl.candidate_set)
    forbidden = {"residuals", "residuals_k", "current_residual", "current_residuals", "realized_residual"}
    static_passed = not (forbidden & set(plan_sig.parameters)) and not (forbidden & set(candidate_sig.parameters))
    same_plan = (
        route_a == route_b
        and mode_a == mode_b
        and planned_a.frame.slots == planned_b.frame.slots
        and planned_a.slot_starts_s == planned_b.slot_starts_s
    )
    planner_uses_realized_residual = bool(leakage_a or leakage_b)
    rows = [
        {
            "check": "static_signature",
            "passed": str(static_passed).lower(),
            "planner_uses_realized_residual": str(planner_uses_realized_residual).lower(),
            "detail": f"plan_frame={plan_sig}; candidate_set={candidate_sig}",
        },
        {
            "check": "behavior_same_history_different_current_residual",
            "passed": str(same_plan).lower(),
            "planner_uses_realized_residual": str(planner_uses_realized_residual).lower(),
            "detail": f"route_a={route_a}; route_b={route_b}; mode_a={mode_a}; mode_b={mode_b}",
        },
    ]
    tables = args.output_dir / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    u.write_csv(tables / "no_leakage_check.csv", rows)
    report = f"""# No-Leakage Check Report

planner_uses_realized_residual = {str(planner_uses_realized_residual).lower()}
leakage_behavior_check_passed = {str(same_plan).lower()}
static_signature_check_passed = {str(static_passed).lower()}

The planning interface `plan_frame(...)` and the candidate generation interface `candidate_set(...)` do not accept a current realized residual vector. The behavioral check keeps the same history-derived residual-risk matrix and candidate frames while replacing the current residual vector; the selected route, frame mode, slot structure, and planned starts remain {'unchanged' if same_plan else 'changed'}.
"""
    (args.output_dir / "no_leakage_check_report.md").write_text(report, encoding="utf-8")
    print(f"wrote {args.output_dir / 'no_leakage_check_report.md'}")


if __name__ == "__main__":
    main()
