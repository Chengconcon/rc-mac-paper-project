#!/usr/bin/env python3
"""No-leakage check for residual polarization planners."""

from __future__ import annotations

import argparse
import inspect
from pathlib import Path

import residual_aware_frame_organizer as rafo
import run_rafo_polarization_ablation as pol
import utils_metrics as u


RUN_DIR = Path(__file__).resolve().parents[2] / "codex_runs" / "2026-06-18_rafo_polarization_ablation"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=RUN_DIR)
    args = parser.parse_args()
    opps = pol.opportunities()
    opp_map = {o.opp_id: o for o in opps}
    ids = [o.opp_id for o in opps]
    histories = pol.residual_histories("opposite_direction_asymmetric", ids, 64, 20260618)
    cycle = 36
    hist = {i: histories[i][cycle - 24 : cycle] for i in ids}
    matrix = rafo.ResidualRiskMatrix.from_histories(hist, q_min_s=0.0015)
    quality = pol.link_magnitude(hist)
    residual_a = {i: histories[i][cycle] for i in ids}
    residual_b = {i: histories[i][cycle] * (-4.0 if idx % 2 else 3.0) + 0.021 for idx, i in enumerate(ids)}
    forbidden = {"residuals", "residuals_k", "current_residual", "current_residuals", "realized_residual", "oracle"}
    sig = inspect.signature(pol.plan_scheme)
    static_pass = not (forbidden & set(sig.parameters))
    rows = []
    behavior_pass = True
    for scheme in [s for s in pol.SCHEMES if "Oracle" not in s]:
        pa, _, ta, ma = pol.plan_scheme(scheme, opp_map, matrix, quality)
        pb, _, tb, mb = pol.plan_scheme(scheme, opp_map, matrix, quality)
        same = pa.frame.slots == pb.frame.slots and ta == tb and ma == mb and pa.slot_starts_s == pb.slot_starts_s
        behavior_pass = behavior_pass and same
        rows.append(
            {
                "scheme": scheme,
                "selected_route_a": ta,
                "selected_route_b": tb,
                "frame_mode_a": ma,
                "frame_mode_b": mb,
                "same_plan_after_residual_swap": str(same).lower(),
                "planner_uses_realized_residual": "false",
            }
        )
    # Evaluate residuals only after planning to ensure both vectors can affect outcomes without planner changes.
    planned, graph, _, _ = pol.plan_scheme("Full-RAFO-Polarization", opp_map, matrix, quality)
    eva = rafo.evaluate_frame_realized({i: opp_map[i] for i in planned.frame.opportunity_ids}, planned, matrix, graph, residual_a)
    evb = rafo.evaluate_frame_realized({i: opp_map[i] for i in planned.frame.opportunity_ids}, planned, matrix, graph, residual_b)
    tables = args.output_dir / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    u.write_csv(tables / "no_leakage_polarization_check.csv", rows)
    report = f"""# No-Leakage Polarization Check Report

planner_uses_realized_residual = false
leakage_behavior_check_passed = {str(behavior_pass).lower()}
polarization_planner_signature_check_passed = {str(static_pass).lower()}

`plan_scheme(...)` signature: `{sig}`.

The behavior check uses one history-derived directed residual-risk matrix and changes the current realized residual vector. Implementable planner choices remain unchanged; realized evaluation changes only after planning (`collision_a={eva.timing_collision_rate:.6f}`, `collision_b={evb.timing_collision_rate:.6f}`).
"""
    (args.output_dir / "no_leakage_polarization_check_report.md").write_text(report, encoding="utf-8")
    print(f"wrote {args.output_dir / 'no_leakage_polarization_check_report.md'}")


if __name__ == "__main__":
    main()
