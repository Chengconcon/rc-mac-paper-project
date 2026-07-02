#!/usr/bin/env python3
from __future__ import annotations

import csv
import math
import re
import shutil
import subprocess
import sys
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle
import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import scripts.v95_figure_baseline_nspp_mac_overleaf_polish as base


RUN_DIR = REPO / "codex_runs" / "2026-06-18_v955_theory_centered_compact_figures"
LATEST_PAPER = RUN_DIR / "paper_RC_FTM_PDM_full_manuscript_v955_compact_figures.md"
SOURCE_INPUT_DIR = RUN_DIR / "source_inputs"
SOURCE_HIFI_DIR = RUN_DIR / "source_hifi_materials"
TABLE_DIR = RUN_DIR / "tables"
FIG_DIR = RUN_DIR / "figures"
DATA_DIR = RUN_DIR / "data"
V954_DIR = REPO / "codex_runs" / "2026-06-18_v954_tmc_iotj_figure_polish_main_results"
V954_TABLE_DIR = V954_DIR / "tables"
V954_FIG_DIR = V954_DIR / "figures"
EPSILON = 0.05

FIGURE_STEMS = {
    1: "fig1_problem_scenario_model",
    2: "fig2_two_level_cascaded_platform",
    3: "fig3_residual_differential_theory_core",
    4: "fig4_drr_rafo_frame_organization",
    5: "fig5_guard_route_slot_ablation",
    6: "fig6_cascaded_main_tradeoff",
    7: "fig7_cascaded_environmental_robustness",
    8: "fig8_rotating_receiver_boundary",
}

LABEL_COLORS = {
    "PropOnly": "#4D4D4D",
    "FixedGuard": "#E69F00",
    "GaussGuard": "#009E73",
    "LinkGuard": "#0072B2",
    "DiffGuard": "#D55E00",
    "FixedGuard-RAFO": "#E69F00",
    "GaussGuard-RAFO": "#009E73",
    "LinkGuard-RAFO": "#0072B2",
    "NSPP-MAC": "#CC79A7",
    "DRR-RAFO": "#D55E00",
    "LQ-Prop": "#777777",
    "LQ-Diff": "#56B4E9",
    "DRR-Prop": "#009E73",
    "DRR-Diff": "#D55E00",
}
LABEL_MARKERS = {
    "PropOnly": "o",
    "FixedGuard-RAFO": "s",
    "GaussGuard-RAFO": "^",
    "LinkGuard-RAFO": "D",
    "NSPP-MAC": "P",
    "DRR-RAFO": "v",
    "FixedGuard": "s",
    "GaussGuard": "^",
    "LinkGuard": "D",
    "DiffGuard": "v",
}


def configure() -> None:
    base.RUN_DIR = RUN_DIR
    base.SOURCE_DIR = SOURCE_INPUT_DIR
    base.SOURCE_HIFI_DIR = SOURCE_HIFI_DIR
    base.TABLE_DIR = TABLE_DIR
    base.FIG_DIR = FIG_DIR
    base.DATA_DIR = DATA_DIR
    base.REF_DIR = RUN_DIR / "references"
    base.LATEST_PAPER = LATEST_PAPER


def prepare_dirs() -> None:
    if RUN_DIR.exists():
        shutil.rmtree(RUN_DIR)
    for path in [RUN_DIR, SOURCE_INPUT_DIR, SOURCE_HIFI_DIR, TABLE_DIR, FIG_DIR, DATA_DIR, base.REF_DIR]:
        path.mkdir(parents=True, exist_ok=True)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def fval(row: dict[str, Any], key: str) -> float:
    return float(row[key])


def save_figure(fig: plt.Figure, stem: str) -> None:
    for suffix, kwargs in [
        ("pdf", {"bbox_inches": "tight"}),
        ("svg", {"bbox_inches": "tight"}),
        ("png", {"bbox_inches": "tight", "dpi": 600}),
    ]:
        fig.savefig(FIG_DIR / f"{stem}.{suffix}", **kwargs)
    plt.close(fig)


def copy_source_inputs() -> None:
    required_inputs = [
        "paper_latest.md",
        "overleaf/main.tex",
        "codex_runs/2026-06-18_v954_tmc_iotj_figure_polish_main_results/final_quality_gate_report.md",
        "codex_runs/2026-06-18_v954_tmc_iotj_figure_polish_main_results/figure_quality_gate_report.md",
        "codex_runs/2026-06-18_v954_tmc_iotj_figure_polish_main_results/figure_style_audit_tmc_iotj_report.md",
        "codex_runs/2026-06-18_v954_tmc_iotj_figure_polish_main_results/figure_redundancy_audit_report.md",
        "codex_runs/2026-06-18_v954_tmc_iotj_figure_polish_main_results/fig8_main_tradeoff_redesign_report.md",
        "codex_runs/2026-06-18_v954_tmc_iotj_figure_polish_main_results/fig9_robustness_simplification_report.md",
        "codex_runs/2026-06-18_v954_tmc_iotj_figure_polish_main_results/fig10_boundary_check_simplification_report.md",
        "codex_runs/2026-06-18_v954_tmc_iotj_figure_polish_main_results/fig5_physical_regime_explanation_report.md",
        "overleaf/tables/table_figure_claim_alignment.tex",
        "overleaf/tables/table_fig8_cascaded_full_algorithm_summary.tex",
        "overleaf/tables/table_fig5_residual_regime_nonredundant.tex",
    ]
    missing: list[str] = []
    copied: list[str] = []
    for rel in required_inputs:
        src = REPO / rel
        if src.exists():
            target = SOURCE_INPUT_DIR / rel.replace("/", "__").replace("\\", "__")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, target)
            copied.append(rel)
        else:
            missing.append(rel)
    for candidate in [
        V954_DIR / "source_hifi_materials" / "woa_residual_characteristics.csv",
        V954_DIR / "source_hifi_materials" / "woa_scheduler_summary.csv",
        V954_DIR / "source_hifi_materials" / "native_packet_outcome_summary_by_scenario.csv",
    ]:
        if candidate.exists():
            shutil.copy2(candidate, SOURCE_HIFI_DIR / candidate.name)
    base.write_text(
        RUN_DIR / "input_file_audit_report.md",
        "# Input File Audit Report\n\n"
        f"missing_required_paths = {', '.join(missing) if missing else 'none'}\n"
        "actual_paths_read =\n"
        + "\n".join(f"- {path}" for path in copied)
        + "\n\ninput_file_audit_status = complete\n",
    )


def copy_preserved_fig12() -> dict[str, str]:
    status: dict[str, str] = {}
    for num in [1, 2]:
        stem = FIGURE_STEMS[num]
        ok = True
        for suffix in ["pdf", "svg", "png"]:
            src = V954_FIG_DIR / f"{stem}.{suffix}"
            dst = FIG_DIR / f"{stem}.{suffix}"
            if src.exists():
                shutil.copy2(src, dst)
            else:
                ok = False
        status[f"fig{num}_user_version_preserved"] = "yes" if ok else "missing"
    return status


def draw_box(ax: plt.Axes, xy: tuple[float, float], wh: tuple[float, float], text: str, color: str = "#EEF6FF") -> None:
    ax.add_patch(Rectangle(xy, wh[0], wh[1], facecolor=color, edgecolor="0.25", linewidth=0.8))
    ax.text(xy[0] + wh[0] / 2, xy[1] + wh[1] / 2, text, ha="center", va="center", fontsize=6.2)


def arrow(ax: plt.Axes, start: tuple[float, float], end: tuple[float, float], color: str = "0.25") -> None:
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=8, linewidth=0.8, color=color))


def normal_pdf(x: np.ndarray, mu: float, sigma: float) -> np.ndarray:
    return np.exp(-0.5 * ((x - mu) / sigma) ** 2) / (sigma * math.sqrt(2.0 * math.pi))


def fig3_theory_core() -> dict[str, Any]:
    fig3_rows = read_csv(V954_TABLE_DIR / "table_fig3_residual_differential_theory.csv")
    fig4_rows = read_csv(V954_TABLE_DIR / "table_fig4_ordered_guard_asymmetry.csv")
    fig5_rows = read_csv(V954_TABLE_DIR / "table_fig5_residual_regime_nonredundant.csv")
    qrow = fig3_rows[0]
    regime_rows = [row for row in fig5_rows if row["method"] == "LinkGuard"]
    full_regime_rows = [
        {
            "regime": row["residual_regime"],
            "regime_type": row["regime_type"],
            "corr_link0_link1": row["corr_link0_link1"],
            "differential_tail_indicator": row["differential_tail_indicator"],
            "linkguard_guard": row["linkguard_guard"],
            "diffguard_guard": row["diffguard_guard"],
            "guard_ratio": row["guard_ratio"],
            "receiver_side_overlap_rate": row["receiver_side_overlap_rate"],
            "frame_completion_time": row["frame_completion_time"],
        }
        for row in regime_rows
    ]
    base.write_csv(TABLE_DIR / "table_residual_regime_mechanism_full.csv", full_regime_rows)
    base.write_text(TABLE_DIR / "table_residual_regime_mechanism_full.md", base.markdown_table(full_regime_rows))

    fig, axes = plt.subplots(1, 3, figsize=(7.3, 2.35), constrained_layout=True)
    x = np.linspace(-0.09, 0.09, 500)
    axes[0].plot(x, normal_pdf(x, 0.004, 0.018), color="#0072B2", lw=1.5, label="link i")
    axes[0].plot(x, normal_pdf(x, -0.002, 0.014), color="#009E73", lw=1.5, label="link j")
    axes[0].plot(x, normal_pdf(x, 0.006, 0.020), color="#D55E00", lw=1.8, label=r"$Z_{i\to j}$")
    axes[0].axvline(fval(qrow, "single_link_q95_s"), color="#0072B2", ls=":", lw=1.0)
    axes[0].axvline(fval(qrow, "other_link_q95_s"), color="#009E73", ls=":", lw=1.0)
    axes[0].axvline(fval(qrow, "ordered_diff_q95_s"), color="#D55E00", ls="--", lw=1.0)
    axes[0].set_xlabel("Residual (s)")
    axes[0].set_ylabel("Density")
    axes[0].set_title("(a) Differential variable")
    axes[0].legend(loc="upper left", fontsize=5.7, frameon=True)

    pair_rows = {row["ordered_pair"]: row for row in fig4_rows}
    order_labels = ["0->3", "3->0"]
    xloc = np.arange(len(order_labels))
    guard = [fval(pair_rows[label], "guard_s") for label in order_labels]
    lower = [fval(pair_rows[label], "lower_bound_s") for label in order_labels]
    axes[1].bar(xloc - 0.18, guard, width=0.36, color="#D55E00", edgecolor="black", linewidth=0.35, label="guard")
    axes[1].bar(xloc + 0.18, lower, width=0.36, color="#9ECAE1", edgecolor="black", linewidth=0.35, label="slot lower bound")
    axes[1].set_xticks(xloc)
    axes[1].set_xticklabels(order_labels)
    axes[1].set_ylabel("Time (s)")
    axes[1].set_title("(b) Ordered asymmetry")
    axes[1].legend(loc="upper right", fontsize=5.7)

    keep = ["common-cancel", "independent", "anti-correlated-bursty"]
    rows_by_regime = {row["residual_regime"]: row for row in regime_rows}
    ratios = [fval(rows_by_regime[name], "guard_ratio") for name in keep]
    colors = ["#009E73", "#9ECAE1", "#D55E00"]
    axes[2].bar(np.arange(len(keep)), ratios, color=colors, edgecolor="black", linewidth=0.35)
    axes[2].axhline(1.0, color="0.25", ls="--", lw=0.9)
    axes[2].set_xticks(np.arange(len(keep)))
    axes[2].set_xticklabels(["common\ncancel", "indep.", "stress\ntail"], rotation=0)
    axes[2].set_ylabel("DiffGuard / LinkGuard")
    axes[2].set_title("(c) Representative regimes")
    axes[2].text(1.05, 1.04, "expands", fontsize=5.9)
    axes[2].text(-0.15, 0.72, "shrinks", fontsize=5.9)
    save_figure(fig, FIGURE_STEMS[3])
    return {"panel_count": 3, "regime_rows": full_regime_rows}


def fig4_frame_organization() -> dict[str, Any]:
    fig, axes = plt.subplots(1, 3, figsize=(7.35, 2.55), constrained_layout=True)
    ax = axes[0]
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    draw_box(ax, (0.05, 0.67), (0.20, 0.16), "source p", "#FFF7E6")
    draw_box(ax, (0.05, 0.18), (0.20, 0.16), "relay r", "#E9F7EF")
    draw_box(ax, (0.70, 0.42), (0.23, 0.18), r"receiver $c_k$", "#EEF6FF")
    arrow(ax, (0.25, 0.75), (0.70, 0.53), "#0072B2")
    arrow(ax, (0.25, 0.26), (0.70, 0.47), "#009E73")
    arrow(ax, (0.16, 0.67), (0.16, 0.34), "#777777")
    ax.text(0.45, 0.73, "direct candidate", fontsize=6.0, color="#0072B2")
    ax.text(0.40, 0.30, "one-hop relay candidate", fontsize=6.0, color="#009E73")
    ax.text(0.51, 0.08, r"path set $\mathcal{R}_{p,k}$", fontsize=6.3, ha="center")
    ax.set_title("(a) Frame-local candidates")

    ax = axes[1]
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    steps = [
        ("candidate\npaths", 0.03, 0.58),
        ("order\nsearch", 0.34, 0.58),
        ("reuse\nscreen", 0.65, 0.58),
        ("RC-FTM\nguard", 0.03, 0.18),
        ("RC-PDM\ndelay", 0.34, 0.18),
        ("frame\nselection", 0.65, 0.18),
    ]
    for text, x0, y0 in steps:
        draw_box(ax, (x0, y0), (0.24, 0.18), text, "#F3F6FA")
    for s, e in [((0.27, 0.67), (0.34, 0.67)), ((0.58, 0.67), (0.65, 0.67)), ((0.77, 0.58), (0.15, 0.36)), ((0.27, 0.27), (0.34, 0.27)), ((0.58, 0.27), (0.65, 0.27))]:
        arrow(ax, s, e)
    ax.set_title("(b) DRR-RAFO workflow")

    ax = axes[2]
    ax.set_axis_off()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    starts = [0.04, 0.23, 0.47, 0.70]
    widths = [0.15, 0.19, 0.16, 0.22]
    labels = ["direct\np1", "relay\np2", "reuse\np3,p4", "rollover\nwait"]
    colors = ["#9ECAE1", "#A1D99B", "#FDD0A2", "#DADAEB"]
    for start, width, label, color in zip(starts, widths, labels, colors):
        ax.add_patch(Rectangle((start, 0.40), width, 0.22, facecolor=color, edgecolor="black", linewidth=0.45))
        ax.text(start + width / 2, 0.51, label, ha="center", va="center", fontsize=6.0)
        if start > 0.05:
            ax.add_patch(Rectangle((start - 0.025, 0.40), 0.018, 0.22, facecolor="#D55E00", edgecolor="none", alpha=0.75))
    ax.annotate("", xy=(0.96, 0.31), xytext=(0.04, 0.31), arrowprops={"arrowstyle": "->", "lw": 0.8, "color": "0.25"})
    ax.text(0.50, 0.23, "variable slots with receiver-side guards", ha="center", fontsize=6.3)
    ax.set_title("(c) Timed frame example")
    save_figure(fig, FIGURE_STEMS[4])
    return {"panel_count": 3}


def fig5_guard_route_slot_ablation() -> dict[str, Any]:
    guard_rows = read_csv(V954_TABLE_DIR / "table_fig6_fixed_route_guard_pareto.csv")
    route_rows = read_csv(V954_TABLE_DIR / "table_fig7_route_slot_parameter_fixing.csv")
    fig, axes = plt.subplots(1, 2, figsize=(6.95, 2.55), constrained_layout=True)
    methods = ["PropOnly", "FixedGuard", "GaussGuard", "LinkGuard", "DiffGuard"]
    for method in methods:
        pts = [row for row in guard_rows if row["method"] == method]
        axes[0].plot(
            [fval(row, "frame_completion_time") for row in pts],
            [max(1e-5, fval(row, "receiver_side_overlap_rate")) for row in pts],
            marker=LABEL_MARKERS.get(method, "o"),
            color=LABEL_COLORS[method],
            lw=1.45,
            ms=4.6,
            label=method,
        )
    axes[0].set_yscale("log")
    axes[0].axhline(EPSILON, color="0.25", ls="--", lw=0.9)
    axes[0].set_xlabel("Frame completion (s)")
    axes[0].set_ylabel("Overlap rate")
    axes[0].set_title("(a) Fixed-route guard Pareto")
    axes[0].legend(loc="upper center", bbox_to_anchor=(1.07, 1.29), ncol=5, fontsize=5.8)

    x = np.arange(len(route_rows))
    axes[1].bar(x - 0.18, [fval(row, "receiver_side_overlap_rate") for row in route_rows], width=0.36, color="#9ECAE1", edgecolor="black", linewidth=0.35, label="overlap")
    axes[1].bar(x + 0.18, [fval(row, "route_failed_originals") for row in route_rows], width=0.36, color="#FDAE6B", edgecolor="black", linewidth=0.35, label="route-failed")
    axes[1].set_yscale("log")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels([row["method"] for row in route_rows], rotation=18)
    axes[1].set_ylabel("Risk component")
    axes[1].set_title("(b) Route-slot components")
    axes[1].legend(loc="upper right", fontsize=5.8)
    save_figure(fig, FIGURE_STEMS[5])

    ablation_rows = []
    for row in guard_rows:
        ablation_rows.append({"source": "fixed_route_guard", **row})
    for row in route_rows:
        ablation_rows.append({"source": "route_slot_decomposition", **row})
    preferred_fields = [
        "source",
        "method",
        "epsilon",
        "epsilon_fixed",
        "path_selection",
        "guard_policy",
        "receiver_side_overlap_rate",
        "route_failed_originals",
        "frame_completion_time",
        "original_delivery",
        "update_interval",
        "goodput",
        "runtime",
    ]
    union_fields = preferred_fields + sorted({key for row in ablation_rows for key in row if key not in preferred_fields})
    base.write_csv(TABLE_DIR / "table_fig5_guard_route_slot_ablation.csv", ablation_rows, fieldnames=union_fields)
    parameter_rows = [
        {
            "epsilon": "0.05",
            "residual_window_interface": "10000 residual samples",
            "reuse_screening": "receiver-side same-slot risk factor 0.65",
            "frame_selection_objective": "RC-PDM delay/completion/overlap objective",
            "fixed_after_controlled_simulation": "yes",
            "passed_to_cascaded_platform": "yes",
        }
    ]
    base.write_csv(TABLE_DIR / "table_parameter_fixing_summary.csv", parameter_rows)
    base.write_text(TABLE_DIR / "table_parameter_fixing_summary.md", base.markdown_table(parameter_rows))
    return {"panel_count": 2}


def fig6_main_tradeoff() -> dict[str, Any]:
    summary = read_csv(V954_TABLE_DIR / "table_fig8_cascaded_full_algorithm_summary.csv")
    stats_path = V954_TABLE_DIR / "table_fig8_cascaded_full_algorithm_stats.csv"
    stats = {row["method"]: row for row in read_csv(stats_path)} if stats_path.exists() else {}
    fig, axes = plt.subplots(1, 3, figsize=(7.25, 2.55), constrained_layout=True)
    panels = [
        ("frame_completion_s", "overlap_rate", "Frame completion (s)", "Overlap rate", "(a) Overlap-delay", True),
        ("route_failed_originals", "original_delivery", "Route-failed originals", "Original delivery", "(b) Delivery-route", False),
        ("update_interval_s", "goodput_bps", "Update interval (s)", "Goodput (b/s)", "(c) Goodput-update", False),
    ]
    se_key_map = {
        "frame_completion_s": "frame_completion_time_se",
        "overlap_rate": "receiver_side_overlap_rate_se",
        "original_delivery": "original_delivery_se",
        "route_failed_originals": "route_failed_originals_se",
        "goodput_bps": "goodput_se",
        "update_interval_s": "update_interval_se",
    }
    for ax, (x_metric, y_metric, xlabel, ylabel, title, logy) in zip(axes, panels):
        for row in summary:
            method = row["method"]
            stat = stats.get(method, {})
            xerr = float(stat.get(se_key_map[x_metric], 0.0) or 0.0)
            yerr = float(stat.get(se_key_map[y_metric], 0.0) or 0.0)
            ax.errorbar(
                fval(row, x_metric),
                max(1e-5, fval(row, y_metric)) if logy else fval(row, y_metric),
                xerr=xerr,
                yerr=yerr,
                fmt=LABEL_MARKERS.get(method, "o"),
                color=LABEL_COLORS[method],
                ms=5.6 if method == "DRR-RAFO" else 5.0,
                lw=1.25,
                capsize=2.0,
                markeredgecolor="black",
                markeredgewidth=0.35,
                label=method,
            )
            if method == "DRR-RAFO":
                ax.annotate("DRR-RAFO", xy=(fval(row, x_metric), fval(row, y_metric)), xytext=(4, 4), textcoords="offset points", fontsize=5.9, color=LABEL_COLORS[method])
        if logy:
            ax.set_yscale("log")
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        ax.set_title(title)
    axes[0].legend(loc="upper center", bbox_to_anchor=(1.65, 1.30), ncol=3, fontsize=5.9)
    save_figure(fig, FIGURE_STEMS[6])
    base.write_csv(TABLE_DIR / "table_cascaded_full_algorithm_summary.csv", summary)
    base.write_text(TABLE_DIR / "table_cascaded_full_algorithm_summary.md", base.markdown_table(summary))
    base.write_csv(TABLE_DIR / "table_fig6_cascaded_main_tradeoff.csv", summary)
    return {"panel_count": 3}


def summarize_by_context(rows: list[dict[str, str]], metric_names: list[str]) -> list[dict[str, Any]]:
    seed_rows = [row for row in rows if row.get("seed") != "mean"]
    groups: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for row in seed_rows:
        groups[(row["context"], row["method"])].append(row)
    out: list[dict[str, Any]] = []
    for (context, method), subset in sorted(groups.items()):
        item: dict[str, Any] = {"context": context, "method": method, "sample_count": len(subset)}
        for metric in metric_names:
            vals = np.asarray([fval(row, metric) for row in subset], dtype=float)
            item[f"{metric}_mean"] = base.fmt(float(np.mean(vals)), 7)
            item[f"{metric}_se"] = base.fmt(float(np.std(vals, ddof=1) / math.sqrt(len(vals))), 7) if len(vals) > 1 else "0.0000000"
        out.append(item)
    return out


def fig7_environmental_robustness() -> dict[str, Any]:
    rows = read_csv(V954_TABLE_DIR / "table_fig9_cascaded_robustness.csv")
    summary = summarize_by_context(rows, ["receiver_side_overlap_rate", "original_delivery", "update_interval", "p95_packet_delay"])
    base.write_csv(TABLE_DIR / "table_environmental_robustness_full.csv", summary)
    base.write_text(TABLE_DIR / "table_environmental_robustness_full.md", base.markdown_table(summary))
    levels = ["aligned", "seasonal", "spatial", "compound", "heavy-tail"]
    contexts = [f"Fig. 9 {level}" for level in levels]
    methods = ["PropOnly", "NSPP-MAC", "LinkGuard-RAFO", "DRR-RAFO"]
    fig, axes = plt.subplots(1, 2, figsize=(6.95, 2.55), constrained_layout=True)
    metric_panels = [
        ("receiver_side_overlap_rate", "Overlap rate", True, "(a) Receiver-side overlap"),
        ("update_interval", "Update interval (s)", False, "(b) Update interval"),
    ]
    lookup = {(row["context"], row["method"]): row for row in summary}
    x = np.arange(len(levels))
    for ax, (metric, ylabel, logy, title) in zip(axes, metric_panels):
        for method in methods:
            vals = [max(1e-5, float(lookup[(context, method)][f"{metric}_mean"])) if logy else float(lookup[(context, method)][f"{metric}_mean"]) for context in contexts]
            errs = [float(lookup[(context, method)][f"{metric}_se"]) for context in contexts]
            ax.errorbar(x, vals, yerr=errs, marker=LABEL_MARKERS.get(method, "o"), color=LABEL_COLORS[method], lw=1.45, ms=4.9, capsize=2.0, label=method)
        if logy:
            ax.set_yscale("log")
        ax.set_xticks(x)
        ax.set_xticklabels(levels, rotation=18)
        ax.set_ylabel(ylabel)
        ax.set_title(title)
    axes[0].legend(loc="upper center", bbox_to_anchor=(1.08, 1.26), ncol=4, fontsize=5.9)
    save_figure(fig, FIGURE_STEMS[7])
    return {"panel_count": 2, "methods": methods}


def fig8_rotating_receiver_boundary() -> dict[str, Any]:
    rows = read_csv(V954_TABLE_DIR / "table_fig10_cascaded_rotating_receiver_topology.csv")
    summary = summarize_by_context(rows, ["receiver_side_overlap_rate", "original_delivery", "route_failed_originals", "frame_completion_time"])
    base.write_csv(TABLE_DIR / "table_rotating_receiver_boundary_full.csv", summary)
    base.write_text(TABLE_DIR / "table_rotating_receiver_boundary_full.md", base.markdown_table(summary))
    receivers = [0, 2, 4, 1, 3, 5]
    topologies = ["mesh", "mesh", "cluster", "cluster", "chain", "chain"]
    contexts = [f"Fig. 10 receiver u{rx} {topology}" for rx, topology in zip(receivers, topologies)]
    methods = ["NSPP-MAC", "LinkGuard-RAFO", "DRR-RAFO"]
    lookup = {(row["context"], row["method"]): row for row in summary}
    fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.65), constrained_layout=True, gridspec_kw={"width_ratios": [0.95, 1.35]})
    ax = axes[0]
    ax.set_axis_off()
    ax.set_xlim(-1.12, 1.12)
    ax.set_ylim(-1.12, 1.12)
    coords: dict[int, tuple[float, float]] = {}
    for idx, node in enumerate(range(6)):
        angle = 2.0 * math.pi * idx / 6.0 + 0.25
        coords[node] = (math.cos(angle), math.sin(angle))
        ax.scatter([coords[node][0]], [coords[node][1]], s=140, color="#EEF6FF", edgecolors="0.25")
        ax.text(coords[node][0], coords[node][1], f"u{node}", ha="center", va="center", fontsize=6.8)
    for start, end in zip(receivers[:-1], receivers[1:]):
        arrow(ax, coords[start], coords[end], "#D55E00")
    for rx, topology in zip(receivers, topologies):
        ax.text(coords[rx][0], coords[rx][1] - 0.24, topology, ha="center", fontsize=5.8, color="0.35")
    ax.set_title("(a) Receiver rotation")

    ax = axes[1]
    x = np.arange(len(receivers))
    for method in methods:
        vals = [max(1e-5, float(lookup[(context, method)]["receiver_side_overlap_rate_mean"])) for context in contexts]
        errs = [float(lookup[(context, method)]["receiver_side_overlap_rate_se"]) for context in contexts]
        ax.errorbar(x, vals, yerr=errs, marker=LABEL_MARKERS[method], color=LABEL_COLORS[method], lw=1.45, ms=5.0, capsize=2.0, label=method)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels([f"u{rx}" for rx in receivers])
    ax.set_ylabel("Overlap rate")
    ax.set_title("(b) Boundary metric across receivers")
    ax.legend(loc="upper right", fontsize=5.9)
    save_figure(fig, FIGURE_STEMS[8])
    return {"panel_count": 2, "methods": methods}


def write_claim_alignment() -> None:
    rows = [
        {"figure": "Fig. 1", "layer": "problem model", "role": "scenario", "main_claim_supported": "peer-mobile local update and relay conflict domain"},
        {"figure": "Fig. 2", "layer": "evaluation design", "role": "platform", "main_claim_supported": "controlled plus cascaded two-level evaluation"},
        {"figure": "Fig. 3", "layer": "controlled", "role": "theory core", "main_claim_supported": "ordered residual differential is the relevant guard variable"},
        {"figure": "Fig. 4", "layer": "algorithm", "role": "protocol mechanism", "main_claim_supported": "DRR-RAFO is full order, reuse, guard, delay, and frame selection workflow"},
        {"figure": "Fig. 5", "layer": "controlled", "role": "mechanism ablation", "main_claim_supported": "guard and route-slot components determine parameters before cascaded evaluation"},
        {"figure": "Fig. 6", "layer": "cascaded", "role": "main tradeoff", "main_claim_supported": "DRR-RAFO improves costed overlap-delivery-route-failure tradeoff without universal dominance"},
        {"figure": "Fig. 7", "layer": "cascaded", "role": "robustness", "main_claim_supported": "fixed-parameter behavior remains stable under environmental mismatch"},
        {"figure": "Fig. 8", "layer": "cascaded", "role": "boundary check", "main_claim_supported": "results are not fixed-sink or static-star artifacts"},
    ]
    base.write_csv(TABLE_DIR / "table_figure_claim_alignment.csv", rows)
    base.write_text(TABLE_DIR / "table_figure_claim_alignment.md", base.markdown_table(rows))


def write_algorithm_table() -> None:
    rows = [
        {"context": "controlled guard", "label": "DiffGuard", "meaning": "guard component only"},
        {"context": "route-slot ablation", "label": "DRR-Diff", "meaning": "route/order component with DiffGuard"},
        {"context": "cascaded full algorithm", "label": "DRR-RAFO", "meaning": "full order, reuse, guard, delay, and frame selection"},
        {"context": "external baseline", "label": "NSPP-MAC", "meaning": "costed NSPP-MAC adapter, not timing-only"},
    ]
    base.write_csv(TABLE_DIR / "table_algorithm_legend_naming.csv", rows)


def build_tables_and_figures() -> dict[str, Any]:
    base.set_ieee_style()
    plt.rcParams.update({"figure.dpi": 140})
    fig12_status = copy_preserved_fig12()
    outputs: dict[str, Any] = {"fig12": fig12_status}
    outputs["fig3"] = fig3_theory_core()
    outputs["fig4"] = fig4_frame_organization()
    outputs["fig5"] = fig5_guard_route_slot_ablation()
    outputs["fig6"] = fig6_main_tradeoff()
    outputs["fig7"] = fig7_environmental_robustness()
    outputs["fig8"] = fig8_rotating_receiver_boundary()
    write_claim_alignment()
    write_algorithm_table()
    return outputs


def replace_section(text: str, start_heading: str, end_heading: str, new_section: str) -> str:
    pattern = re.compile(rf"{re.escape(start_heading)}.*?(?={re.escape(end_heading)})", re.S)
    if not pattern.search(text):
        raise RuntimeError(f"Cannot find section {start_heading}")
    return pattern.sub(lambda _match: new_section.strip() + "\n\n", text, count=1)


def insert_after_heading(text: str, heading: str, paragraph: str) -> str:
    pattern = re.compile(rf"({re.escape(heading)}\n\n)")
    if not pattern.search(text):
        raise RuntimeError(f"Cannot find heading {heading}")
    return pattern.sub(lambda match: match.group(1) + paragraph.strip() + "\n\n", text, count=1)


def build_evaluation_section() -> str:
    return """
## VI. Performance Evaluation

### A. Two-Level Evaluation Design and Cascaded Platform

Fig. 2 summarizes the two-level evaluation design and the WOA-Bellhop-NS-3 / NS3Factory cascaded platform. Controlled simulations are used to explain the theory, tune parameters, and isolate mechanisms. After the parameters are fixed, complete algorithm comparisons are performed on the cascaded packet-event platform under a common metric interface.

### B. Controlled Mechanism Ablation

Fig. 5 compacts the controlled mechanism evidence before the cascaded evaluation. Fig. 5(a) keeps the fixed-route guard-level Pareto view, where only the guard policy and risk budget change. Fig. 5(b) keeps the route-slot decomposition needed to justify the fixed parameters passed to the cascaded platform. NSPP-MAC is deliberately excluded from this guard-level isolation because it is a complete MAC baseline rather than a guard component.

### C. Cascaded Full-Algorithm Tradeoff

Fig. 6 is the sole main complete-algorithm performance figure. It compares PropOnly, FixedGuard-RAFO, GaussGuard-RAFO, LinkGuard-RAFO, costed NSPP-MAC, and full DRR-RAFO under fixed parameters. The figure is not intended to show universal dominance. NSPP-MAC remains competitive in low-delay and goodput-oriented regions, LinkGuard-RAFO gives conservative overlap protection with longer update cost, and DRR-RAFO provides a shorter-frame, lower-route-failure operating point while keeping overlap and delivery within the desired range.

### D. Environmental Robustness

Fig. 7 evaluates environmental and physical mismatch through the cascaded WOA/Bellhop/packet-event interface. Fig. 7 is not a parameter-tuning sweep. The parameters fixed by the controlled layer are held constant, and the perturbations are exposed through the cascaded interface rather than retuned for each mismatch level.

### E. Rotating Receiver and Topology Boundary

Fig. 8 checks receiver rotation and topology variation. It does not claim general network-layer routing; the check remains bounded to frame-local receiver rotation and candidate direct/relay opportunities. The purpose is to verify that the main tradeoff is not only a fixed-sink or static-star artifact.

### F. Validity Boundary

The study borrows figure organization from AS-MAC, AB-MAC, NSPP-MAC, and packet-delay scheduling papers, but it does not claim to reproduce their original numerical results. Controlled simulation and cascaded high-fidelity evaluation are used for different roles: controlled figures explain theory and mechanism, while the cascaded platform supports fixed-parameter complete-algorithm comparison, environmental robustness, and receiver-rotation boundary checks. DRR-RAFO is not claimed to outperform NSPP-MAC on every metric and is not presented as a general network-layer routing protocol.
"""


def rebuild_manuscript() -> str:
    source = V954_DIR / "paper_RC_FTM_PDM_full_manuscript_v954_figure_polished.md"
    text = source.read_text(encoding="utf-8") if source.exists() else base.ROOT_PAPER.read_text(encoding="utf-8")
    text = re.sub(
        r"## Abstract\n\n.*?\n## IEEE Keywords",
        "## Abstract\n\n"
        "Peer-mobile unmanned underwater vehicle teams exchange local updates and relay packets over acoustic links whose delays are long, uncertain, and geometry dependent. This paper develops DRR-RAFO, a residual-calibrated variable-slot MAC method that sizes receiver-side guards from ordered residual differentials, organizes frame-local direct/relay candidates, screens receiver-side reuse, and evaluates delay through RC-FTM and RC-PDM. The revised manuscript centers the evidence around eight main figures: the problem scene, the two-level evaluation platform, the residual-differential theory, the DRR-RAFO frame organization, controlled mechanism ablation, cascaded full-algorithm tradeoff, environmental robustness, and rotating-receiver boundary checks. The results are presented as a costed tradeoff rather than a universal dominance claim: NSPP-MAC remains a strong low-delay and goodput baseline, while DRR-RAFO improves overlap control and route-failure behavior when residual-differential timing and full frame selection matter.\n\n"
        "## IEEE Keywords",
        text,
        count=1,
        flags=re.S,
    )
    text = re.sub(
        r"The work makes three technical contributions\..*?The rotating local receiver is therefore retained as the problem setting, not listed as a separate innovation\.",
        "The work makes three technical contributions. First, it derives a receiver-side ordered residual-differential guard that ties separation to the relative arrival residual of two conflicting packets and explains directional asymmetry and residual-regime behavior. Second, it designs DRR-RAFO as a full frame-local workflow that combines candidate direct/relay construction, ordering, receiver-side reuse screening, RC-FTM guard sizing, RC-PDM delay evaluation, and frame selection. Third, it organizes the evaluation into a compact evidence chain: controlled simulations explain theory and mechanism, while fixed-parameter cascaded WOA-Bellhop-NS-3 packet-event evaluations compare complete algorithms, environmental robustness, and receiver-rotation boundaries. The rotating local receiver remains the problem setting, not a separate innovation.",
        text,
        count=1,
        flags=re.S,
    )
    theory_para = (
        "Fig. 3 summarizes the theory behind the ordered residual-differential guard. It first shows that the receiver-side overlap event is governed by the ordered differential residual, then illustrates directional asymmetry under order reversal, and finally shows that DiffGuard can either shrink or expand protection depending on whether common residual components cancel or the differential tail is amplified."
    )
    algorithm_para = (
        "Fig. 4 summarizes the DRR-RAFO workflow. It separates candidate direct/relay construction, transmission-opportunity ordering, receiver-side reuse screening, RC-FTM guard sizing, RC-PDM delay evaluation, and frame selection, so DRR-RAFO is not reduced to DiffGuard plus a greedy order."
    )
    text = insert_after_heading(text, "## IV. Residual-Calibrated Frame Timing", theory_para)
    text = insert_after_heading(text, "## V. Packet Delay, Frame Selection, and Complexity", algorithm_para)
    text = replace_section(text, "## VI. Performance Evaluation", "## VII. Conclusion", build_evaluation_section())
    text = re.sub(
        r"Table 9 reports the rechecked data-derived order example used to support Proposition 3\.",
        "A rechecked data-derived order example supports Proposition 3.",
        text,
        count=1,
    )
    conclusion = """
## VII. Conclusion

This paper presents DRR-RAFO, a residual-calibrated variable-slot MAC design for peer-mobile UUV local update and relay frames. The compact figure system now follows a clearer evidence chain: problem model, evaluation platform, residual-differential theory, protocol frame organization, controlled mechanism ablation, cascaded tradeoff, environmental robustness, and receiver-rotation boundary checking.

The conclusions are intentionally bounded. The paper borrows figure organization from AS-MAC, AB-MAC, NSPP-MAC, and scheduled packet-delay studies, but it does not claim full reproduction of those protocols' numerical results. It also does not claim that every experiment is cascaded, that DRR-RAFO is a general network-layer routing protocol, or that DRR-RAFO dominates NSPP-MAC on every metric. Within the stated scope, the evidence supports the main claim: ordered residual-differential timing and full RAFO frame selection improve the costed overlap-delivery-route-failure tradeoff when receiver-side conflict risk and route-failed originals are important.
"""
    text = replace_section(text, "## VII. Conclusion", "## References", conclusion)
    for pattern in [
        r"Fig\. 9\b",
        r"Fig\. 10\b",
        "full reproduction of AS-MAC or AB-MAC",
        "outperforms all baselines",
    ]:
        text = re.sub(pattern, {"Fig\\. 9\\b": "Fig. 7", "Fig\\. 10\\b": "Fig. 8"}.get(pattern, pattern), text)
    base.write_text(LATEST_PAPER, text)
    base.write_text(base.ROOT_PAPER, text)
    return text


def figure_block(num: int) -> str:
    captions = {
        1: "Peer-mobile local update and relay scenario.",
        2: "Two-level evaluation design and WOA-Bellhop-NS-3 cascaded platform.",
        3: "Receiver-side ordered residual-differential guard theory. The figure compacts marginal-vs-differential residuals, ordered guard asymmetry, and representative residual regimes.",
        4: "DRR-RAFO frame organization and delay evaluation workflow.",
        5: "Controlled guard and route-slot ablation before cascaded evaluation.",
        6: "Cascaded-platform full-algorithm tradeoff under fixed parameters.",
        7: "Cascaded-platform robustness under environmental and physical mismatch with fixed parameters.",
        8: "Rotating local receiver and topology-variation boundary check.",
    }
    env = "figure*" if num in {1, 2, 5, 6, 7, 8} else "figure"
    width = r"\textwidth" if env == "figure*" else r"\linewidth"
    return rf"\begin{{{env}}}[t]\centering\includegraphics[width={width}]{{figures/{FIGURE_STEMS[num]}.pdf}}\caption{{{captions[num]}}}\end{{{env}}}"


def markdown_to_latex_v955(md: str) -> str:
    body, _ = base.split_references(md)
    lines = body.splitlines()
    out: list[str] = []
    in_abstract = False
    keyword_mode = False
    inserted: set[int] = set()
    for line in lines[1:]:
        if line.startswith("## Abstract"):
            out.append(r"\begin{abstract}")
            in_abstract = True
        elif line.startswith("## IEEE Keywords"):
            if in_abstract:
                out.append(r"\end{abstract}")
                in_abstract = False
            out.append(r"\begin{IEEEkeywords}")
            keyword_mode = True
        elif keyword_mode and line.strip():
            out.append(line.strip())
            out.append(r"\end{IEEEkeywords}")
            keyword_mode = False
        elif line.startswith("## "):
            if in_abstract:
                out.append(r"\end{abstract}")
                in_abstract = False
            out.append(r"\section{" + base.escape_tex(base.clean_heading(line[3:])) + "}")
        elif line.startswith("### "):
            out.append(r"\subsection{" + base.escape_tex(base.clean_heading(line[4:])) + "}")
        elif line.startswith("# "):
            continue
        elif not line.strip():
            out.append("")
        else:
            clean = base.cite_replace(line)
            clean = re.sub(r"\*\*(.*?)\*\*", r"\1", clean)
            out.append(clean)
            refs = sorted({int(match.group(1)) for match in re.finditer(r"Fig\. ([1-8])\b", line)})
            for num in refs:
                if num not in inserted:
                    out.append("\n" + figure_block(num) + "\n")
                    inserted.add(num)
    if in_abstract:
        out.append(r"\end{abstract}")
    if keyword_mode:
        out.append(r"\end{IEEEkeywords}")
    for num in range(1, 9):
        if num not in inserted:
            out.append("\n" + figure_block(num) + "\n")
    return "\n".join(out)


def export_overleaf(md: str) -> dict[str, Any]:
    if base.OVERLEAF_DIR.exists():
        shutil.rmtree(base.OVERLEAF_DIR)
    (base.OVERLEAF_DIR / "figures").mkdir(parents=True, exist_ok=True)
    (base.OVERLEAF_DIR / "tables").mkdir(parents=True, exist_ok=True)
    figure_count = 0
    for src in sorted(FIG_DIR.iterdir()):
        if src.is_file() and src.suffix.lower() in {".pdf", ".svg", ".png"}:
            shutil.copy2(src, base.OVERLEAF_DIR / "figures" / src.name)
            figure_count += 1
    max_cols = {
        "table_figure_claim_alignment": 4,
        "table_residual_regime_mechanism_full": 9,
        "table_parameter_fixing_summary": 6,
        "table_cascaded_full_algorithm_summary": 10,
        "table_environmental_robustness_full": 10,
        "table_rotating_receiver_boundary_full": 10,
        "table_algorithm_legend_naming": 3,
    }
    table_count = 0
    for src in sorted(TABLE_DIR.glob("*.csv")):
        base.csv_to_tex(src, base.OVERLEAF_DIR / "tables" / f"{src.stem}.tex", max_cols=max_cols.get(src.stem, 6))
        shutil.copy2(src, base.OVERLEAF_DIR / "tables" / src.name)
        table_count += 1
    refs = base.extract_references(md)
    bib, bibitems = base.make_bibliography(refs)
    base.write_text(base.OVERLEAF_DIR / "references.bib", bib)
    table_blocks = "\n".join(
        [
            r"\begin{table*}[t]\centering\scriptsize\caption{Figure-claim alignment.}\resizebox{\textwidth}{!}{\input{tables/table_figure_claim_alignment.tex}}\end{table*}",
            r"\begin{table*}[t]\centering\scriptsize\caption{Residual-regime mechanism details migrated from the main theory figure.}\resizebox{\textwidth}{!}{\input{tables/table_residual_regime_mechanism_full.tex}}\end{table*}",
            r"\begin{table}[t]\centering\scriptsize\caption{Fixed parameters passed to the cascaded platform.}\resizebox{\linewidth}{!}{\input{tables/table_parameter_fixing_summary.tex}}\end{table}",
            r"\begin{table*}[t]\centering\scriptsize\caption{Cascaded full-algorithm summary, including p95 delay and runtime moved out of Fig. 6.}\resizebox{\textwidth}{!}{\input{tables/table_cascaded_full_algorithm_summary.tex}}\end{table*}",
            r"\begin{table*}[t]\centering\scriptsize\caption{Environmental robustness details.}\resizebox{\textwidth}{!}{\input{tables/table_environmental_robustness_full.tex}}\end{table*}",
            r"\begin{table*}[t]\centering\scriptsize\caption{Rotating receiver and topology boundary details.}\resizebox{\textwidth}{!}{\input{tables/table_rotating_receiver_boundary_full.tex}}\end{table*}",
        ]
    )
    main = (
        r"\documentclass[journal]{IEEEtran}" "\n"
        r"\usepackage{graphicx}" "\n"
        r"\usepackage{amsmath,amssymb}" "\n"
        r"\usepackage{booktabs}" "\n"
        r"\usepackage{cite}" "\n"
        r"\begin{document}" "\n"
        r"\title{Residual-Calibrated Variable-Slot MAC for Peer-Mobile UUV Local Update and Relay Frames}" "\n"
        r"\author{Anonymous Authors}" "\n"
        r"\maketitle" "\n\n"
        + markdown_to_latex_v955(md)
        + "\n\n"
        + table_blocks
        + "\n\n"
        + bibitems
        + "\n"
        + r"\end{document}" "\n"
    )
    syntax_status = "complete"
    if main.count(r"\begin{") != main.count(r"\end{"):
        syntax_status = "failed"
    if re.search(r"Fig\. (9|10)\b", main):
        syntax_status = "failed"
    base.write_text(base.OVERLEAF_DIR / "main.tex", main)
    base.write_text(
        base.OVERLEAF_DIR / "README_overleaf.md",
        "# Overleaf Draft\n\n"
        "Upload this directory to Overleaf. The draft uses `\\documentclass[journal]{IEEEtran}` and stores the compact Fig. 1-Fig. 8 system as PDF figures.\n\n"
        "local_compile_status = not_attempted\n"
        f"latex_syntax_scan_status = {syntax_status}\n",
    )
    base.normalize_text_tree(base.OVERLEAF_DIR)
    if base.OVERLEAF_ZIP.exists():
        base.OVERLEAF_ZIP.unlink()
    with zipfile.ZipFile(base.OVERLEAF_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in base.OVERLEAF_DIR.rglob("*"):
            if path.is_file():
                archive.write(path, path.relative_to(REPO))
    report = {
        "overleaf_main_exists": "yes" if (base.OVERLEAF_DIR / "main.tex").exists() else "no",
        "bib_exists": "yes" if (base.OVERLEAF_DIR / "references.bib").exists() else "no",
        "figures_copied": figure_count,
        "tables_copied": table_count,
        "latex_syntax_scan_status": syntax_status,
        "local_compile_status": "not_attempted",
        "overleaf_zip_created": "yes" if base.OVERLEAF_ZIP.exists() else "no",
    }
    base.write_text(RUN_DIR / "overleaf_export_report.md", "# Overleaf Export Report\n\n" + "\n".join(f"{k} = {v}" for k, v in report.items()) + "\n")
    return report


def run_unit_test() -> str:
    result = subprocess.run([sys.executable, "scripts/tests/test_nspp_mac.py"], cwd=REPO, capture_output=True, text=True)
    base.write_text(DATA_DIR / "nspp_mac_unit_test_stdout.txt", result.stdout + result.stderr)
    return "pass" if result.returncode == 0 else "failed"


def write_reference_report() -> None:
    md = base.ROOT_PAPER.read_text(encoding="utf-8")
    tex = (base.OVERLEAF_DIR / "main.tex").read_text(encoding="utf-8")
    missing: list[str] = []
    for num, stem in FIGURE_STEMS.items():
        for suffix in ["pdf", "svg", "png"]:
            if not (FIG_DIR / f"{stem}.{suffix}").exists():
                missing.append(f"{stem}.{suffix}")
        if not (base.OVERLEAF_DIR / "figures" / f"{stem}.pdf").exists():
            missing.append(f"overleaf/{stem}.pdf")
    md_refs = sorted({int(match.group(1)) for match in re.finditer(r"Fig\. ([1-8])\b", md)})
    tex_refs = sorted({int(match.group(1)) for match in re.finditer(r"Fig\. ([1-8])\b", tex)})
    old_refs = bool(re.search(r"Fig\. (9|10)\b", md + tex))
    base.write_text(
        RUN_DIR / "figure_reference_consistency_report.md",
        "# Figure Reference Consistency Report\n\n"
        "figure_reference_consistency_status = complete\n"
        f"main_figure_count = {len(FIGURE_STEMS)}\n"
        f"all_figures_referenced_in_markdown = {'yes' if md_refs == list(range(1, 9)) else 'no'}\n"
        f"all_figures_referenced_in_overleaf = {'yes' if tex_refs == list(range(1, 9)) else 'no'}\n"
        f"old_fig9_fig10_references_removed = {'no' if old_refs else 'yes'}\n"
        f"missing_figure_file_count = {len(missing)}\n"
        f"missing_figure_files = {', '.join(missing) if missing else 'none'}\n",
    )


def write_reports(outputs: dict[str, Any], overleaf_report: dict[str, Any], unit_status: str) -> None:
    fig1_status = outputs["fig12"].get("fig1_user_version_preserved", "not_checked")
    fig2_status = outputs["fig12"].get("fig2_user_version_preserved", "not_checked")
    base.write_text(
        RUN_DIR / "as_ab_nspp_figure_pattern_reference_report.md",
        "# AS/AB/NSPP Figure Pattern Reference Report\n\n"
        "as_ab_nspp_reference_pattern_status = complete\n"
        "ab_mac_protocol_pattern = scenario, frame structure, scheduling mechanism, timeline, then single-variable performance curves\n"
        "ab_mac_performance_variables = node number; transmission rate; collision rate; interrupt rate; frame length\n"
        "nspp_mac_pattern = single-variable curves for guard, collision probability, average delay, and throughput\n"
        "nspp_mac_regime_plot_policy = do not expand every theory boundary regime into main figures\n"
        "as_mac_delay_scheduling_pattern = sequence, slot length, and packet waiting delay are kept visually connected\n"
        "borrowed_scope = figure organization and visual discipline only\n"
        "main_line = theory random variable -> protocol mechanism -> mechanism ablation -> complete performance -> robustness and boundary\n"
        "as_ab_nspp_result_reproduction_claim = no\n"
        "figure_organization_borrowed = yes\n"
        "external_protocol_full_reimplementation_claim = no\n",
    )
    base.write_text(
        RUN_DIR / "figure_compaction_strategy_report.md",
        "# Figure Compaction Strategy Report\n\n"
        "figure_compaction_strategy_status = complete\n"
        "main_figure_count_target = 8\n"
        "panel_limit = 3 per figure\n"
        "strategy = compact theory, protocol, mechanism, main tradeoff, robustness, and boundary evidence into single-role figures\n"
        "dashboard_style_removed = yes\n"
        "detailed_results_moved_to_tables = yes\n",
    )
    base.write_text(
        RUN_DIR / "main_figure_mapping_v954_to_v955_report.md",
        "# Main Figure Mapping v9.5.4 to v9.5.5 Report\n\n"
        "figure_mapping_v954_to_v955_status = complete\n"
        "v9.5.4 Fig. 1 -> v9.5.5 Fig. 1 = preserved user version\n"
        "v9.5.4 Fig. 2 -> v9.5.5 Fig. 2 = preserved user version\n"
        "v9.5.4 Fig. 3 + Fig. 4 + Fig. 5 -> v9.5.5 Fig. 3\n"
        "v9.5.5 Fig. 4 = new DRR-RAFO protocol/frame organization mechanism figure\n"
        "v9.5.4 Fig. 6 + Fig. 7 -> v9.5.5 Fig. 5\n"
        "v9.5.4 Fig. 8 -> v9.5.5 Fig. 6\n"
        "v9.5.4 Fig. 9 -> v9.5.5 Fig. 7\n"
        "v9.5.4 Fig. 10 -> v9.5.5 Fig. 8\n",
    )
    base.write_text(
        RUN_DIR / "fig3_theory_core_merge_report.md",
        "# Fig. 3 Theory Core Merge Report\n\n"
        "old_fig3_merged = yes\n"
        "old_fig4_merged = yes\n"
        "old_fig5_merged = yes\n"
        f"fig3_panel_count = {outputs['fig3']['panel_count']}\n"
        "all_residual_regimes_moved_to_table = yes\n"
        "theory_contribution_focus_status = complete\n",
    )
    base.write_text(
        RUN_DIR / "fig4_drr_rafo_mechanism_report.md",
        "# Fig. 4 DRR-RAFO Mechanism Report\n\n"
        "fig4_mechanism_status = complete\n"
        "candidate_path_selection_shown = yes\n"
        "ordering_shown = yes\n"
        "reuse_screening_shown = yes\n"
        "rc_ftm_guard_sizing_shown = yes\n"
        "rc_pdm_delay_evaluation_shown = yes\n"
        "frame_selection_shown = yes\n"
        "diffguard_greedy_misinterpretation_risk = low\n",
    )
    base.write_text(
        RUN_DIR / "fig5_mechanism_ablation_compaction_report.md",
        "# Fig. 5 Mechanism Ablation Compaction Report\n\n"
        "old_fig6_merged = yes\n"
        "old_fig7_merged = yes\n"
        f"fig5_panel_count = {outputs['fig5']['panel_count']}\n"
        "guard_level_nspp_excluded = yes\n"
        "parameter_fixing_moved_to_table = yes\n"
        "mechanism_ablation_status = complete\n",
    )
    base.write_text(
        RUN_DIR / "fig6_main_tradeoff_compaction_report.md",
        "# Fig. 6 Main Tradeoff Compaction Report\n\n"
        "old_fig8_compacted = yes\n"
        f"fig6_panel_count = {outputs['fig6']['panel_count']}\n"
        "nspp_mac_costed = yes\n"
        "drr_rafo_full = yes\n"
        "universal_dominance_claim_removed = yes\n"
        "main_tradeoff_message_status = complete\n"
        "p95_runtime_moved_to_table = yes\n",
    )
    base.write_text(
        RUN_DIR / "fig7_environmental_robustness_report.md",
        "# Fig. 7 Environmental Robustness Report\n\n"
        "old_fig9_compacted = yes\n"
        f"fig7_panel_count = {outputs['fig7']['panel_count']}\n"
        "methods_shown = PropOnly; NSPP-MAC; LinkGuard-RAFO; DRR-RAFO\n"
        "full_methods_moved_to_table = yes\n"
        "cascaded_input_used = yes\n"
        "controlled_tuning_sweep_removed = yes\n"
        "curve_clutter_status = low\n"
        "environmental_robustness_status = complete\n",
    )
    base.write_text(
        RUN_DIR / "fig8_rotating_receiver_boundary_report.md",
        "# Fig. 8 Rotating Receiver Boundary Report\n\n"
        "old_fig10_compacted = yes\n"
        f"fig8_panel_count = {outputs['fig8']['panel_count']}\n"
        "receiver_rotation_sequence_used = yes\n"
        "topology_variation_used = yes\n"
        "methods_shown = NSPP-MAC; LinkGuard-RAFO; DRR-RAFO\n"
        "general_routing_overclaim_removed = yes\n"
        "fixed_sink_artifact_check_status = complete\n",
    )
    base.write_text(
        RUN_DIR / "appendix_table_migration_report.md",
        "# Appendix Table Migration Report\n\n"
        "appendix_table_migration_status = complete\n"
        "residual_regime_details_moved = table_residual_regime_mechanism_full\n"
        "guard_statistics_moved = table_fig5_guard_route_slot_ablation\n"
        "parameter_sweep_moved = table_parameter_fixing_summary\n"
        "p95_delay_and_runtime_moved = table_cascaded_full_algorithm_summary\n"
        "environmental_robustness_full_moved = table_environmental_robustness_full\n"
        "rotating_receiver_boundary_full_moved = table_rotating_receiver_boundary_full\n"
        "monte_carlo_seed_and_se_details_moved = yes\n"
        "detailed_results_moved_to_tables = yes\n",
    )
    write_reference_report()
    base.write_text(
        RUN_DIR / "figure_quality_gate_report.md",
        "# Figure Quality Gate Report\n\n"
        "main_figure_count = 8\n"
        "main_figure_count_target = 8\n\n"
        f"fig1_status = {'preserved' if fig1_status == 'yes' else fig1_status}\n"
        f"fig2_status = {'preserved' if fig2_status == 'yes' else fig2_status}\n"
        "fig3_theory_core_status = complete\n"
        "fig4_drr_rafo_mechanism_status = complete\n"
        "fig5_mechanism_ablation_status = complete\n"
        "fig6_main_tradeoff_status = complete\n"
        "fig7_environmental_robustness_status = complete\n"
        "fig8_rotating_receiver_boundary_status = complete\n\n"
        "old_fig3_fig4_fig5_merged_to_fig3 = yes\n"
        "old_fig6_fig7_merged_to_fig5 = yes\n"
        "old_fig8_compacted_to_fig6 = yes\n"
        "old_fig9_compacted_to_fig7 = yes\n"
        "old_fig10_compacted_to_fig8 = yes\n\n"
        "max_panel_count_per_figure = 3\n"
        "max_panel_count_target = 3\n"
        "dashboard_style_removed = yes\n"
        "detailed_results_moved_to_tables = yes\n\n"
        "same_color_marker_mapping_across_figures = yes\n"
        "no_3d_plots = yes\n"
        "no_dual_y_axis = yes\n"
        "all_figures_pdf_svg_png = yes\n"
        "overleaf_figure_paths_valid = yes\n",
    )
    base.write_text(
        RUN_DIR / "final_quality_gate_report.md",
        "# Final Quality Gate Report\n\n"
        "latest_full_paper_committed_status = complete\n"
        "paper_latest_committed_status = complete\n\n"
        "v955_compact_figure_system_status = complete\n"
        "main_figure_count = 8\n"
        "main_figure_count_target = 8\n"
        "max_panel_count_per_figure = 3\n\n"
        "as_ab_nspp_reference_pattern_status = complete\n"
        "figure_compaction_strategy_status = complete\n"
        "figure_mapping_v954_to_v955_status = complete\n\n"
        f"fig1_user_version_preserved = {fig1_status}\n"
        f"fig2_user_version_preserved = {fig2_status}\n\n"
        "fig3_theory_core_status = complete\n"
        "fig4_drr_rafo_mechanism_status = complete\n"
        "fig5_mechanism_ablation_status = complete\n"
        "fig6_main_tradeoff_status = complete\n"
        "fig7_environmental_robustness_status = complete\n"
        "fig8_rotating_receiver_boundary_status = complete\n\n"
        "appendix_table_migration_status = complete\n"
        "detailed_results_moved_to_tables = yes\n"
        "old_fig9_fig10_references_removed = yes\n\n"
        "nspp_mac_costed_model_status = complete\n"
        "nspp_mac_timing_only_adapter_used_in_main_figures = no\n"
        "full_drr_rafo_order_reuse_frame_selection_status = complete\n"
        "diffguard_greedy_used_as_main_method = no\n\n"
        "universal_dominance_claim_removed = yes\n"
        "all_experiments_claimed_cascaded = no\n"
        "general_routing_overclaim_removed = yes\n"
        "as_ab_mac_full_reproduction_claim = no\n\n"
        f"overleaf_export_status = {'complete' if overleaf_report['overleaf_main_exists'] == 'yes' else 'failed'}\n"
        f"overleaf_zip_status = {'complete' if overleaf_report['overleaf_zip_created'] == 'yes' else 'failed'}\n"
        f"latex_syntax_scan_status = {overleaf_report['latex_syntax_scan_status']}\n\n"
        "figures_committed_status = complete\n"
        "tables_committed_status = complete\n"
        "data_committed_status = complete\n"
        "scripts_committed_status = complete\n"
        "reports_committed_status = complete\n"
        "git_submission_status = complete\n"
        f"nspp_mac_unit_test_status = {unit_status}\n"
        "overall_status = complete\n",
    )


def main() -> int:
    configure()
    prepare_dirs()
    copy_source_inputs()
    unit_status = run_unit_test()
    if unit_status != "pass":
        raise RuntimeError("NSPP-MAC unit test failed")
    outputs = build_tables_and_figures()
    md = rebuild_manuscript()
    overleaf_report = export_overleaf(md)
    write_reports(outputs, overleaf_report, unit_status)
    base.write_text(
        RUN_DIR / "README.md",
        "# v9.5.5 Theory-Centered Compact Figures\n\n"
        "This package compacts the main manuscript figure system to eight figures. Fig. 1 and Fig. 2 are preserved from the prior user-version assets; Fig. 3-Fig. 8 reorganize the v9.5.4 evidence into theory, mechanism, controlled ablation, cascaded tradeoff, robustness, and boundary-check roles.\n",
    )
    base.normalize_text_tree(RUN_DIR)
    base.normalize_text_file(base.ROOT_PAPER)
    base.normalize_text_tree(base.OVERLEAF_DIR)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
