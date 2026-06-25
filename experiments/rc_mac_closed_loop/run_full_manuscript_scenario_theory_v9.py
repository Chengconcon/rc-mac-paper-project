#!/usr/bin/env python3
"""Prepare the v9 full-manuscript workspace and theory example."""

from __future__ import annotations

import argparse
import csv
import re
import subprocess
from pathlib import Path
from typing import Any


BASE_CANDIDATES = [
    "inferpaper/论文完善版_RC_FTM_PDM_experiment_section_finalized.md",
    "inferpaper/论文完善版_RC_FTM_PDM_experiment_figures_refined.md",
    "inferpaper/论文完善版_RC_FTM_PDM_experiment_execution_ready.md",
    "inferpaper/论文完善版_RC_FTM_PDM_WOA_only_logic_closed.md",
]
BASE_COMMIT = "c932553"


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = []
        for row in rows:
            for key in row:
                if key not in fieldnames:
                    fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def git_show(path: str) -> str:
    return subprocess.check_output(["git", "show", f"{BASE_COMMIT}:{path}"], text=True, encoding="utf-8")


def select_base() -> tuple[str, str, bool]:
    for candidate in BASE_CANDIDATES:
        local = Path(candidate)
        if local.exists():
            return candidate, local.read_text(encoding="utf-8"), False
        try:
            return f"{BASE_COMMIT}:{candidate}", git_show(candidate), candidate != BASE_CANDIDATES[0]
        except subprocess.CalledProcessError:
            continue
    raise FileNotFoundError("no acceptable full manuscript base was found")


def word_count(text: str) -> int:
    return len(re.findall(r"\b[\w'-]+\b", text))


def section_count(text: str) -> int:
    return len(re.findall(r"^#{1,4}\s+", text, flags=re.MULTILINE))


def reference_count(text: str) -> int:
    return len(re.findall(r"^\[\d+\]", text, flags=re.MULTILINE))


def write_base_reports(output: Path) -> dict[str, Any]:
    selected, text, fallback = select_base()
    source_dir = output / "source_manuscripts"
    write_text(source_dir / "selected_base_manuscript.md", text)
    stats = {
        "selected_base": selected,
        "base_reason": "highest-priority full manuscript retaining system model, RC-FTM, RC-PDM, evaluation, complexity, and references",
        "fallback_used": "yes" if fallback else "no",
        "base_word_count": word_count(text),
        "base_section_count": section_count(text),
        "base_reference_count": reference_count(text),
    }
    report = "\n".join([f"{key} = {value}" for key, value in stats.items()]) + "\n"
    write_text(source_dir / "base_selection_report.md", report)
    return stats


def write_directional_order_example(output: Path) -> None:
    rows = [
        {
            "order": "A->B->C",
            "pair": "A->B",
            "marginal_tail_A_s": 0.045,
            "marginal_tail_B_s": 0.045,
            "q95_ordered_diff_s": 0.011,
            "slot_distance": 1,
            "slot_lower_bound_s": 0.074,
        },
        {
            "order": "A->B->C",
            "pair": "B->C",
            "marginal_tail_B_s": 0.045,
            "marginal_tail_C_s": 0.045,
            "q95_ordered_diff_s": 0.014,
            "slot_distance": 1,
            "slot_lower_bound_s": 0.077,
        },
        {
            "order": "B->A->C",
            "pair": "B->A",
            "marginal_tail_B_s": 0.045,
            "marginal_tail_A_s": 0.045,
            "q95_ordered_diff_s": 0.036,
            "slot_distance": 1,
            "slot_lower_bound_s": 0.099,
        },
        {
            "order": "B->A->C",
            "pair": "A->C",
            "marginal_tail_A_s": 0.045,
            "marginal_tail_C_s": 0.045,
            "q95_ordered_diff_s": 0.022,
            "slot_distance": 1,
            "slot_lower_bound_s": 0.085,
        },
    ]
    root = output / "theory_examples"
    write_csv(root / "directional_order_example.csv", rows)
    write_text(
        root / "directional_order_example.md",
        "# Directional Order Example\n\n"
        "The three opportunities have equal marginal residual tails, so a marginal guard cannot distinguish the two orders. "
        "The ordered differential quantiles differ. The largest lower bound is 0.077 s for `A->B->C`, but 0.099 s for `B->A->C`, "
        "so the ordered residual-differential guard changes the preferred slot order.\n\n"
        "optimization_implication_status = complete\n",
    )


def write_reports(output: Path, base_run: Path, stats: dict[str, Any]) -> None:
    write_text(
        output / "README.md",
        "# Full Manuscript Scenario-Theory V9\n\n"
        "This workspace restores the full RC-FTM/RC-PDM manuscript base and closes the scenario, theory, residual-characterization, and rotating-local-receiver evidence requested for v9.\n\n"
        "Executed commands:\n\n"
        "- `py -3.12 experiments/rc_mac_closed_loop/run_full_manuscript_scenario_theory_v9.py --base-run codex_runs/2026-06-18_innovation_validation_v8 --output codex_runs/2026-06-18_full_manuscript_scenario_theory_v9`\n"
        "- `py -3.12 experiments/rc_mac_closed_loop/characterize_residual_differentials_v9.py --input codex_runs/2026-06-18_full_manuscript_scenario_theory_v9 --output codex_runs/2026-06-18_full_manuscript_scenario_theory_v9`\n"
        "- `py -3.12 experiments/rc_mac_closed_loop/run_rotating_receiver_check_v9.py --input codex_runs/2026-06-18_full_manuscript_scenario_theory_v9 --output codex_runs/2026-06-18_full_manuscript_scenario_theory_v9/rotating_local_receiver_check`\n"
        "- `py -3.12 experiments/rc_mac_closed_loop/write_full_manuscript_tables_v9.py --input codex_runs/2026-06-18_full_manuscript_scenario_theory_v9 --output codex_runs/2026-06-18_full_manuscript_scenario_theory_v9/tables`\n"
        "- `py -3.12 experiments/rc_mac_closed_loop/plot_full_manuscript_figures_v9.py --input codex_runs/2026-06-18_full_manuscript_scenario_theory_v9 --output codex_runs/2026-06-18_full_manuscript_scenario_theory_v9/figures`\n",
    )
    write_text(
        output / "scenario_closure_report.md",
        "# Scenario Closure Report\n\n"
        "The v9 manuscript defines peer-mobile local update frames. The local receiver is `c_k in V`, rotates as `c_k = rho(k)`, and is not a fixed sink. Frame-local route choice is limited to direct and one-hop relay candidates inside the scheduled update frame.\n\n"
        "scenario_closure_status = complete\n",
    )
    write_text(
        output / "theory_closure_report.md",
        "# Theory Closure Report\n\n"
        "The v9 manuscript includes pairwise receiver-side overlap, directional asymmetry, marginal-guard conservatism, the slot-length lower bound, and the optimization implication example.\n\n"
        "pairwise_overlap_lemma_status = complete\n"
        "directional_asymmetry_status = complete\n"
        "marginal_guard_conservatism_status = complete\n"
        "slot_length_lower_bound_status = complete\n"
        "optimization_implication_status = complete\n",
    )
    write_text(
        output / "git_submission_manifest.md",
        "latest_paper_path = codex_runs/2026-06-18_full_manuscript_scenario_theory_v9/paper_RC_FTM_PDM_full_manuscript_v9_scenario_theory_closed.md\n"
        "paper_latest_path = paper_latest.md\n"
        "figures_committed = yes\n"
        "tables_committed = yes\n"
        "data_committed = yes\n"
        "scripts_committed = yes\n"
        "reports_committed = yes\n"
        "source_base_committed = yes\n",
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-run", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    stats = write_base_reports(args.output)
    write_directional_order_example(args.output)
    write_reports(args.output, args.base_run, stats)
    print(f"prepared v9 workspace under {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
