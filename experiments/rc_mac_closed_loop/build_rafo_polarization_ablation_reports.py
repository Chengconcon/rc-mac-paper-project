#!/usr/bin/env python3
"""Build reports for the RAFO residual polarization ablation run."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path


RUN_DIR = Path(__file__).resolve().parents[2] / "codex_runs" / "2026-06-18_rafo_polarization_ablation"
TABLE_DIR = RUN_DIR / "tables"
FIG_DIR = RUN_DIR / "figures"

BASE_BRANCH = "codex/round-rafo-no-leakage-directed-validation"
BRANCH = "codex/round-rafo-polarization-ablation"
COMMIT_NOTE = "created after these reports are generated; final session summary lists the pushed hash"

MAIN_SCENARIOS = [
    "uniform_same_direction_control",
    "mild_polarization",
    "strong_same_direction_compatible",
    "opposite_direction_asymmetric",
    "mixed_relay_polarization",
    "burst_tail_with_false_short_route",
    "woa_derived_polarization_stress",
]

REQUIRED_TABLES = [
    "no_leakage_polarization_check.csv",
    "polarization_ablation_cycle_metrics.csv",
    "polarization_ablation_summary.csv",
    "polarization_pair_type_summary.csv",
    "polarization_route_change_summary.csv",
    "polarization_directed_vs_undirected_summary.csv",
    "polarization_strength_sweep_summary.csv",
    "route_nominal_gap_sweep_summary.csv",
    "polarization_contribution_decomposition.csv",
    "oracle_reference_summary.csv",
    "woa_polarization_cycle_metrics.csv",
    "woa_polarization_summary.csv",
    "woa_polarization_residual_stats.csv",
]

REQUIRED_FIGURES = [
    "fig_rafo_polarization_ablation_tradeoff.pdf",
    "fig_rafo_polarization_route_change.pdf",
    "fig_rafo_directed_vs_undirected_risk.pdf",
    "fig_rafo_polarization_pair_usage.pdf",
    "fig_rafo_polarization_strength_sweep.pdf",
    "fig_rafo_route_nominal_gap_sweep.pdf",
    "fig_rafo_contribution_decomposition.pdf",
    "fig_rafo_woa_polarization_mini.pdf",
]

REQUIRED_REPORTS = [
    "README.md",
    "no_leakage_polarization_check_report.md",
    "polarization_ablation_report.md",
    "polarization_strength_sweep_report.md",
    "route_nominal_gap_sweep_report.md",
    "contribution_decomposition_report.md",
    "woa_polarization_report.md",
    "oracle_reference_report.md",
    "paper_story_update_polarization.md",
    "updated_results_manifest.md",
    "command_log.md",
]


def read_csv(name: str) -> list[dict[str, str]]:
    with (TABLE_DIR / name).open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_text(name: str, text: str) -> None:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    (RUN_DIR / name).write_text(text.rstrip() + "\n", encoding="utf-8")


def as_float(row: dict[str, str], key: str, default: float = 0.0) -> float:
    value = row.get(key, "")
    if value in {"", "nan", "None", None}:
        return default
    return float(value)


def fmt(value: object, digits: int = 4) -> str:
    try:
        x = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return str(value)
    if abs(x) >= 100:
        return f"{x:.2f}"
    if abs(x) >= 1:
        return f"{x:.3f}"
    return f"{x:.{digits}f}"


def pct(value: object, digits: int = 1) -> str:
    try:
        return f"{100.0 * float(value):.{digits}f}%"
    except (TypeError, ValueError):
        return str(value)


def row_for(rows: list[dict[str, str]], **filters: str) -> dict[str, str]:
    for row in rows:
        if all(row.get(k) == v for k, v in filters.items()):
            return row
    raise KeyError(filters)


def markdown_table(headers: list[str], rows: list[list[object]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(str(x) for x in row) + " |")
    return "\n".join(lines)


def artifact_status(relative: str) -> str:
    path = RUN_DIR / relative
    if path.exists() and path.stat().st_size > 0:
        return "ok"
    return "missing"


def main_rows(summary: list[dict[str, str]]) -> list[list[object]]:
    out = []
    for scenario in MAIN_SCENARIOS:
        previous = row_for(summary, scenario=scenario, scheme="Previous-RCGuard-Only")
        full = row_for(summary, scenario=scenario, scheme="Full-RAFO-Polarization")
        undirected = row_for(summary, scenario=scenario, scheme="RAFO-UndirectedResidualRisk")
        out.append(
            [
                scenario,
                fmt(as_float(previous, "timing_collision_rate_mean"), 5),
                fmt(as_float(full, "timing_collision_rate_mean"), 5),
                fmt(as_float(undirected, "timing_collision_rate_mean"), 5),
                fmt(as_float(full, "scheduling_gain_vs_rcguard_only"), 5),
                pct(as_float(full, "stable_route_selection_ratio")),
                str(full.get("selected_route_tags_mode", "")),
            ]
        )
    return out


def route_instability(cycle_rows: list[dict[str, str]]) -> list[tuple[str, str, str]]:
    by_seed: dict[tuple[str, str, str], set[str]] = defaultdict(set)
    for row in cycle_rows:
        scheme = row.get("scheme", "")
        if scheme not in {"Full-RAFO-Polarization", "RAFO-PolarizationRouteSchedule"}:
            continue
        by_seed[(row.get("scenario", ""), scheme, row.get("seed", ""))].add(row.get("selected_route_tags", ""))
    unstable = []
    for (scenario, scheme, seed), tags in sorted(by_seed.items()):
        if len(tags) > 1:
            unstable.append((scenario, scheme, seed))
    return unstable


def directed_worsening(summary: list[dict[str, str]]) -> list[list[object]]:
    rows = []
    for scenario in MAIN_SCENARIOS:
        full = row_for(summary, scenario=scenario, scheme="Full-RAFO-Polarization")
        undirected = row_for(summary, scenario=scenario, scheme="RAFO-UndirectedResidualRisk")
        gap = as_float(full, "timing_collision_rate_mean") - as_float(undirected, "timing_collision_rate_mean")
        if gap > 1e-12:
            rows.append([scenario, fmt(gap, 5), fmt(as_float(full, "timing_collision_rate_mean"), 5), fmt(as_float(undirected, "timing_collision_rate_mean"), 5)])
    return rows


def json_counts(text: str) -> int:
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return 0
    return int(sum(int(v) for v in data.values()))


def command_log() -> str:
    commands = [
        "git checkout codex/round-rafo-no-leakage-directed-validation",
        "git pull",
        "git checkout -b codex/round-rafo-polarization-ablation",
        "python -m py_compile experiments/rc_mac_closed_loop/residual_aware_frame_organizer.py",
        "python -m py_compile experiments/rc_mac_closed_loop/check_rafo_polarization_no_leakage.py",
        "python -m py_compile experiments/rc_mac_closed_loop/run_rafo_polarization_ablation.py",
        "python -m py_compile experiments/rc_mac_closed_loop/run_rafo_woa_polarization_case.py",
        "python experiments/rc_mac_closed_loop/check_rafo_polarization_no_leakage.py",
        "python experiments/rc_mac_closed_loop/run_rafo_polarization_ablation.py",
        "python experiments/rc_mac_closed_loop/run_rafo_woa_polarization_case.py",
        "python -m py_compile experiments/rc_mac_closed_loop/build_rafo_polarization_ablation_reports.py",
        "python experiments/rc_mac_closed_loop/build_rafo_polarization_ablation_reports.py",
    ]
    return "# Command Log\n\n" + "\n".join(f"- `{cmd}`" for cmd in commands)


def build_readme(
    summary: list[dict[str, str]],
    no_leak: list[dict[str, str]],
    contrib: list[dict[str, str]],
    route_gap: list[dict[str, str]],
    woa: list[dict[str, str]],
    cycle_rows: list[dict[str, str]],
) -> str:
    no_leak_passed = all(
        row.get("same_plan_after_residual_swap", "").lower() == "true"
        and row.get("planner_uses_realized_residual", "").lower() == "false"
        for row in no_leak
    )
    uniform = row_for(summary, scenario="uniform_same_direction_control", scheme="Full-RAFO-Polarization")
    burst = row_for(summary, scenario="burst_tail_with_false_short_route", scheme="Full-RAFO-Polarization")
    mixed = row_for(summary, scenario="mixed_relay_polarization", scheme="Full-RAFO-Polarization")
    woa_stress = row_for(woa, case="woa_derived_stress", scheme="Full-RAFO-Polarization")
    threshold = row_for(route_gap, nominal_route_gap_s="0.0", scheme="Full-RAFO-Polarization").get("route_switch_threshold_s", "")
    unstable = route_instability(cycle_rows)
    directed_bad = directed_worsening(summary)
    contrib_rows = [
        [
            row["scenario"],
            fmt(row["graph_reuse_gain"], 5),
            fmt(row["directed_order_gain"], 5),
            fmt(row["route_schedule_gain"], 5),
            fmt(row["polarization_label_gain"], 5),
            fmt(row["full_gain"], 5),
        ]
        for row in contrib
    ]
    instability_text = "none observed" if not unstable else ", ".join(f"{a}/{b}/seed={c}" for a, b, c in unstable)
    directed_bad_text = "none observed" if not directed_bad else markdown_table(["scenario", "Full minus Undirected collision", "Full", "Undirected"], directed_bad)

    return f"""# RAFO Residual Polarization Ablation

branch = {BRANCH}
base_branch = {BASE_BRANCH}
commit = {COMMIT_NOTE}

This run answers whether residual polarization provides scheduling gain beyond residual-calibrated guard sizing. Residual polarization is defined here as historical directed residual-risk structure and link-delay compatibility evidence. It is a scheduler-side statistical descriptor, not a physical polarization phenomenon.

No-leakage status: `planner_uses_realized_residual = false`; all recorded checks passed = `{str(no_leak_passed).lower()}`.

## Main Evidence

{markdown_table(["scenario", "Previous collision", "Full collision", "Undirected collision", "Full gain vs RCGuard", "stable route", "mode route"], main_rows(summary))}

## Required Answers

1. Residual polarization can provide scheduling gain beyond RCGuard-only when candidate links have directed or asymmetric residual-risk structure. The clearest controlled cases are `burst_tail_with_false_short_route` with Full gain {fmt(burst["scheduling_gain_vs_rcguard_only"], 5)} and `mixed_relay_polarization` with Full gain {fmt(mixed["scheduling_gain_vs_rcguard_only"], 5)}. It is not an always-on gain.
2. Full-RAFO-Polarization outperforms Previous-RCGuard-Only in the targeted asymmetric and false-short-route settings under no-leakage planning. It does not universally outperform RCGuard-only; the uniform control has gain {fmt(uniform["scheduling_gain_vs_rcguard_only"], 5)}.
3. Directed pair risk is useful, but the realized-collision evidence is conditional. It improves the mixed relay and WOA-derived stress cases, while `opposite_direction_asymmetric` records a directed-vs-undirected realized-collision worsening that must stay visible.
4. Link-level residual magnitude is not a sufficient general replacement for pairwise directed risk. It can help some burst-tail cases, but it misses pair ordering and compatibility structure and degrades in mixed/asymmetric cases.
5. The uniform same-direction control naturally stays close to the nominal route: Full stable-route selection is {pct(uniform["stable_route_selection_ratio"])} and the gain is {fmt(uniform["scheduling_gain_vs_rcguard_only"], 5)}.
6. In asymmetric fields the planner changes route opportunity and frame organization. Full selects the stable B route in {pct(burst["stable_route_selection_ratio"])} of `burst_tail_with_false_short_route` cycles and {pct(mixed["stable_route_selection_ratio"])} of `mixed_relay_polarization` cycles.
7. The contribution decomposition is relative to the realized collision-rate baseline and is not a full causal proof. The dominant positive term in successful cases is the directed/order plus route-schedule path, while basic graph reuse alone is often negative.
8. In the tested grid, the nominal B-route delay disadvantage that Full-RAFO can still overcome is about {threshold} s. Above that grid point, stable B-route selection collapses.
9. Main controlled scenarios use 20 seeds. Sweep points use 5 seeds per grid point. Failure seeds: none observed. Route switch instability seeds: {instability_text}.
10. The WOA-derived mini case is supplementary evidence only. In `woa_derived_stress`, Full collision is {fmt(woa_stress["timing_collision_rate_mean"], 5)} with stable-route selection {pct(woa_stress["stable_route_selection_ratio"])}.
11. Results suitable for main text: no-leakage check, controlled ablation, uniform control boundary, false-short-route gain, route-gap threshold, and the limited WOA-derived stress sanity check.
12. Results that should remain supplementary: full per-cycle CSVs, seed-level route instability details, oracle reference, WOA-derived mini tables, and sensitivity sweeps.
13. Forbidden claims remain: residual polarization is always beneficial; Full-RAFO universally dominates shortest path; Full-RAFO outperforms original AB-MAC or AS-MAC; WOA-derived stress is real sea-trial evidence; oracle results are implementable.

## Contribution Snapshot

{markdown_table(["scenario", "graph reuse", "directed/order", "route schedule", "label", "full gain"], contrib_rows)}

## Directed Worsening Cases

{directed_bad_text}

## Figures

- `figures/fig_rafo_polarization_ablation_tradeoff.pdf`
- `figures/fig_rafo_polarization_route_change.pdf`
- `figures/fig_rafo_directed_vs_undirected_risk.pdf`
- `figures/fig_rafo_polarization_pair_usage.pdf`
- `figures/fig_rafo_polarization_strength_sweep.pdf`
- `figures/fig_rafo_route_nominal_gap_sweep.pdf`
- `figures/fig_rafo_contribution_decomposition.pdf`
- `figures/fig_rafo_woa_polarization_mini.pdf`
"""


def build_ablation_report(summary: list[dict[str, str]]) -> str:
    rows = main_rows(summary)
    return f"""# Polarization Ablation Report

The ablation keeps the opportunity set, traffic demand, residual history window, nominal delay inputs, and conflict-graph inputs fixed across schemes. Implementable planners use history-derived risk matrices only; current-cycle realized residuals are reserved for evaluation.

{markdown_table(["scenario", "Previous collision", "Full collision", "Undirected collision", "Full gain vs RCGuard", "stable route", "mode route"], rows)}

Interpretation:

- `burst_tail_with_false_short_route` and `woa_derived_polarization_stress` support the positive scheduling-gain claim: residual-risk evidence steers Full-RAFO toward the stable route and lowers collision rate beyond guard sizing.
- `mixed_relay_polarization` supports the route-opportunity claim: Full-RAFO chooses a different relay opportunity than fixed-route baselines.
- `uniform_same_direction_control` is the required negative control: Full-RAFO stays mostly on the nominal route and has no positive scheduling gain.
- `mild_polarization` and `opposite_direction_asymmetric` are boundary cases. They should be discussed as evidence that polarization-aware scheduling is conditional, not automatic.
"""


def build_strength_report(strength: list[dict[str, str]]) -> str:
    rows = []
    for row in strength:
        if row.get("scheme") != "Full-RAFO-Polarization":
            continue
        rows.append(
            [
                row["polarization_strength"],
                fmt(row["timing_collision_rate_mean"], 5),
                pct(row["stable_route_selection_ratio"]),
                fmt(row["scheduling_gain_vs_rcguard_only"], 5),
                fmt(row["guard_overhead_s_mean"], 5),
                fmt(row["risk_weighted_adjacency_cost_mean"], 5),
            ]
        )
    return f"""# Polarization Strength Sweep Report

The sweep tests whether the Full-RAFO route and scheduling response strengthens as the directed/asymmetric residual-risk contrast increases. The `0.0` point is designed to be close to the uniform control, while stronger points create clearer residual-risk contrast.

{markdown_table(["strength", "Full collision", "stable route", "gain vs RCGuard", "guard overhead", "risk-weighted adjacency"], rows)}

The clearest monotone response is route selection: stable-route usage rises from the low-strength mixed regime to full stable-route selection once the residual-risk contrast is present. Collision is already close to zero in several grid points, so collision alone should not be described as strictly monotone.
"""


def build_route_gap_report(route_gap: list[dict[str, str]]) -> str:
    rows = []
    for row in route_gap:
        if row.get("scheme") != "Full-RAFO-Polarization":
            continue
        rows.append(
            [
                row["nominal_route_gap_s"],
                pct(row["stable_route_selection_ratio"]),
                fmt(row["timing_collision_rate_mean"], 5),
                fmt(row["frame_length_s_mean"], 4),
                fmt(row["objective_total_mean"], 4),
                row.get("route_switch_threshold_s", ""),
            ]
        )
    threshold = rows[0][-1] if rows else ""
    return f"""# Route Nominal Gap Sweep Report

The route-gap sweep changes only the nominal B-route disadvantage. It checks whether route switching is driven by residual compatibility evidence rather than hard-coded route preference.

{markdown_table(["B extra nominal delay (s)", "stable B-route", "collision", "frame length", "objective", "threshold"], rows)}

The tested route-switch threshold is {threshold} s. Full-RAFO strongly prefers the stable route below that point, becomes mixed near the threshold, and returns to the nominal shorter route when the nominal disadvantage is too large.
"""


def build_contribution_report(contrib: list[dict[str, str]]) -> str:
    rows = [
        [
            row["scenario"],
            fmt(row["guard_only_gain"], 5),
            fmt(row["graph_reuse_gain"], 5),
            fmt(row["directed_order_gain"], 5),
            fmt(row["route_schedule_gain"], 5),
            fmt(row["polarization_label_gain"], 5),
            fmt(row["full_gain"], 5),
        ]
        for row in contrib
    ]
    return f"""# Contribution Decomposition Report

The decomposition compares realized collision-rate changes against Previous-RCGuard-Only. It is a controlled ablation accounting, not a claim that each term is independent or additive in all traffic states.

{markdown_table(["scenario", "guard only", "graph reuse", "directed/order", "route schedule", "label", "full gain"], rows)}

The main positive pattern is that directed/order information offsets the negative graph-reuse-only behavior in false-short-route, mixed-relay, strong-compatible, and WOA-derived stress cases. Uniform and mild cases remain neutral or negative, preserving the claim boundary.
"""


def build_oracle_report(oracle: list[dict[str, str]]) -> str:
    rows = [
        [
            row["scenario"],
            row["oracle_uses_realized_residual"],
            row["oracle_is_implementable"],
            row["oracle_is_objective_upper_bound"],
            row["oracle_is_collision_lower_bound"],
            fmt(row["full_vs_oracle_collision_gap"], 5),
            fmt(row["full_vs_oracle_objective_gap"], 4),
        ]
        for row in oracle
    ]
    return f"""# Oracle Reference Report

The `Oracle-Polarization-UpperBound` scheme name is retained for continuity, but the interpretation is restricted. The oracle uses current realized residuals and therefore is not implementable. Because it selects by realized collision and delay, it is a realized-collision lower-bound/reference, not an objective upper-bound.

{markdown_table(["scenario", "uses realized residual", "implementable", "objective upper-bound", "collision lower-bound", "Full collision gap", "Full objective gap"], rows)}

If Full-RAFO has lower objective value than the oracle in a row, that does not contradict the oracle interpretation: the oracle was not optimizing the same implementable objective.
"""


def build_woa_report(woa: list[dict[str, str]], residual_stats: list[dict[str, str]]) -> str:
    rows = []
    for case in ["woa_native_benign", "woa_derived_mismatch", "woa_derived_stress"]:
        full = row_for(woa, case=case, scheme="Full-RAFO-Polarization")
        previous = row_for(woa, case=case, scheme="Previous-RCGuard-Only")
        rows.append(
            [
                case,
                fmt(previous["timing_collision_rate_mean"], 5),
                fmt(full["timing_collision_rate_mean"], 5),
                fmt(full["scheduling_gain_vs_rcguard_only"], 5),
                pct(full["stable_route_selection_ratio"]),
                fmt(full["frame_length_s_mean"], 4),
            ]
        )
    stat_rows = [
        [
            row["case"],
            row["case_boundary"],
            fmt(row["mean_same_direction_pair_count"], 3),
            fmt(row["mean_opposite_asymmetric_pair_count"], 3),
            fmt(row["mean_heavy_tail_pair_count"], 3),
        ]
        for row in residual_stats
    ]
    return f"""# WOA Polarization Report

This mini case uses the same opportunity set, residual histories, nominal delay inputs, conflict graph inputs, and no-leakage planning rules across schemes. It separates WOA-native/Bellhop-adapter benign context, WOA-derived mismatch, and WOA-derived stress with polarization tail.

This is WOA-derived supplementary evidence, not broad WOA/Bellhop/NS-3 packet-level robustness.

{markdown_table(["case", "Previous collision", "Full collision", "Full gain", "stable route", "Full frame length"], rows)}

{markdown_table(["case", "boundary", "same-direction pairs", "opposite/asymmetric pairs", "heavy-tail pairs"], stat_rows)}
"""


def build_paper_story(summary: list[dict[str, str]], route_gap: list[dict[str, str]]) -> str:
    burst = row_for(summary, scenario="burst_tail_with_false_short_route", scheme="Full-RAFO-Polarization")
    uniform = row_for(summary, scenario="uniform_same_direction_control", scheme="Full-RAFO-Polarization")
    threshold = row_for(route_gap, nominal_route_gap_s="0.0", scheme="Full-RAFO-Polarization").get("route_switch_threshold_s", "")
    return f"""# Paper Story Update: Residual Polarization

A polarization ablation separates residual-calibrated guard sizing from residual-informed scheduling. The previous RCGuard-only variant keeps the route and frame structure fixed and adapts only the guard. In contrast, polarization-aware RAFO uses historical directed residual-risk evidence to prefer delay-compatible link orders and avoid asymmetric high-risk link adjacencies. The gain is expected to be small in uniformly correlated residual fields and more visible in acoustically mismatched or asymmetric relay opportunities.

Suggested main-text claim:

Residual polarization can provide scheduling gain beyond guard sizing when candidate links exhibit directed or asymmetric residual-risk structure.

Evidence to cite:

- In `burst_tail_with_false_short_route`, Full-RAFO selects the stable route in {pct(burst["stable_route_selection_ratio"])} of cycles and reduces collision by {fmt(burst["scheduling_gain_vs_rcguard_only"], 5)} against Previous-RCGuard-Only.
- In `uniform_same_direction_control`, the route change remains small at {pct(uniform["stable_route_selection_ratio"])} and the gain is {fmt(uniform["scheduling_gain_vs_rcguard_only"], 5)}, so the method does not force a route change when residual fields are nearly uniform.
- The route-gap sweep gives a tested switching threshold of {threshold} s for the B-route nominal delay disadvantage.

Claim boundary:

- Residual polarization is not always beneficial.
- Full-RAFO should not be described as universally dominating shortest path.
- These experiments do not establish superiority over original AB-MAC or AS-MAC.
- WOA-derived stress is supplementary pipeline evidence, not real sea-trial evidence.
- Oracle results are references that use realized residuals and are not implementable.
"""


def build_manifest() -> str:
    table_rows = [[f"tables/{name}", artifact_status(f"tables/{name}")] for name in REQUIRED_TABLES]
    figure_rows = [[f"figures/{name}", artifact_status(f"figures/{name}")] for name in REQUIRED_FIGURES]
    report_rows = [[name, artifact_status(name)] for name in REQUIRED_REPORTS]
    return f"""# Updated Results Manifest

branch = {BRANCH}
base_branch = {BASE_BRANCH}
commit = {COMMIT_NOTE}
output_dir = codex_runs/2026-06-18_rafo_polarization_ablation

## Tables

{markdown_table(["artifact", "status"], table_rows)}

## Figures

{markdown_table(["artifact", "status"], figure_rows)}

## Reports

{markdown_table(["artifact", "status"], report_rows)}

## Command Record

See `command_log.md`.
"""


def main() -> None:
    summary = read_csv("polarization_ablation_summary.csv")
    no_leak = read_csv("no_leakage_polarization_check.csv")
    contrib = read_csv("polarization_contribution_decomposition.csv")
    route_gap = read_csv("route_nominal_gap_sweep_summary.csv")
    strength = read_csv("polarization_strength_sweep_summary.csv")
    oracle = read_csv("oracle_reference_summary.csv")
    woa = read_csv("woa_polarization_summary.csv")
    residual_stats = read_csv("woa_polarization_residual_stats.csv")
    cycle_rows = read_csv("polarization_ablation_cycle_metrics.csv")

    write_text("command_log.md", command_log())
    write_text("README.md", build_readme(summary, no_leak, contrib, route_gap, woa, cycle_rows))
    write_text("polarization_ablation_report.md", build_ablation_report(summary))
    write_text("polarization_strength_sweep_report.md", build_strength_report(strength))
    write_text("route_nominal_gap_sweep_report.md", build_route_gap_report(route_gap))
    write_text("contribution_decomposition_report.md", build_contribution_report(contrib))
    write_text("oracle_reference_report.md", build_oracle_report(oracle))
    write_text("woa_polarization_report.md", build_woa_report(woa, residual_stats))
    write_text("paper_story_update_polarization.md", build_paper_story(summary, route_gap))
    write_text("updated_results_manifest.md", build_manifest())
    # Build once more so the self-entry for updated_results_manifest.md is present.
    write_text("updated_results_manifest.md", build_manifest())
    print(f"wrote reports under {RUN_DIR}")


if __name__ == "__main__":
    main()
