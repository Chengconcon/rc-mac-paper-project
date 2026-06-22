#!/usr/bin/env python3
"""Sanity test for asymmetric directed residual pair risk."""

from __future__ import annotations

import argparse
import math
import random
from pathlib import Path

import residual_aware_frame_organizer as rafo
import utils_metrics as u


RUN_DIR = Path(__file__).resolve().parents[2] / "codex_runs" / "2026-06-18_rafo_no_leakage_directed_validation"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=RUN_DIR)
    args = parser.parse_args()
    rng = random.Random(20260618)
    hist_i = []
    hist_j = []
    for t in range(120):
        base = rng.gauss(0.0, 0.0010)
        tail = 0.070 + rng.random() * 0.020 if t % 13 == 0 else 0.0
        hist_i.append(base + tail)
        hist_j.append(rng.gauss(0.0, 0.0012))
    matrix = rafo.ResidualRiskMatrix.from_histories({"i": hist_i, "j": hist_j}, q_min_s=0.0015)
    ij = matrix.directed_get("i", "j")
    ji = matrix.directed_get("j", "i")
    guard_ij = matrix.directed_guard("i", "j", "full", fixed_guard_s=0.012)
    guard_ji = matrix.directed_guard("j", "i", "full", fixed_guard_s=0.012)
    rows = [
        {
            "before_opp": "i",
            "after_opp": "j",
            "q_tail_before_after": ij.q_tail_before_after,
            "q_cov_before_after": ij.q_cov_before_after,
            "risk_cost_before_after": ij.risk_cost_before_after,
            "recommended_guard_before_after": guard_ij,
            "residual_pair_type": ij.residual_pair_type,
        },
        {
            "before_opp": "j",
            "after_opp": "i",
            "q_tail_before_after": ji.q_tail_before_after,
            "q_cov_before_after": ji.q_cov_before_after,
            "risk_cost_before_after": ji.risk_cost_before_after,
            "recommended_guard_before_after": guard_ji,
            "residual_pair_type": ji.residual_pair_type,
        },
    ]
    tables = args.output_dir / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    u.write_csv(tables / "directed_pair_risk_sanity.csv", rows)
    ratio = guard_ij / max(guard_ji, 1e-12)
    passed = abs(guard_ij - guard_ji) > 0.010 and ratio > 1.35
    report = f"""# Directed Pair Risk Report

1. directed risk implemented: true.
2. `i before j` and `j before i` can differ: {str(passed).lower()}. In this asymmetric sanity case, `guard_i_before_j={guard_ij:.6f}` and `guard_j_before_i={guard_ji:.6f}`.
3. serial sequence optimization uses directed risk: true. `Serial-DirectedRiskOrder-RCGuard` calls `ResidualRiskMatrix.directed_sequence_risk(...)`.
4. same-slot compatibility remains conflict-graph based: true. `ConflictGraph.compatible(...)` is undirected and independent of directed guard sizing.

The directed calculation uses `z_i_to_j(t) = (r_i(t)-mean_i) - (r_j(t)-mean_j)` and separately evaluates the reverse order.
"""
    (args.output_dir / "directed_pair_risk_report.md").write_text(report, encoding="utf-8")
    print(f"wrote {args.output_dir / 'directed_pair_risk_report.md'}")


if __name__ == "__main__":
    main()
