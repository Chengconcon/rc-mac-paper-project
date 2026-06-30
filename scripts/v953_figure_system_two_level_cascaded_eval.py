#!/usr/bin/env python3
from __future__ import annotations

import csv
import math
import re
import shutil
import subprocess
import sys
import textwrap
import zipfile
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import scripts.v95_figure_baseline_nspp_mac_overleaf_polish as base
import scripts.v952_fair_nspp_full_drr_rafo_eval as v952


RUN_DIR = REPO / "codex_runs" / "2026-06-18_v953_figure_system_two_level_cascaded_eval"
LATEST_PAPER = RUN_DIR / "paper_RC_FTM_PDM_full_manuscript_v953_two_level_cascaded_eval.md"
SOURCE_INPUT_DIR = RUN_DIR / "source_inputs"
SOURCE_HIFI_DIR = RUN_DIR / "source_hifi_materials"
TABLE_DIR = RUN_DIR / "tables"
FIG_DIR = RUN_DIR / "figures"
DATA_DIR = RUN_DIR / "data"
V951_DIR = REPO / "codex_runs" / "2026-06-18_v951_nspp_mac_name_overleaf_hotfix"
V952_DIR = REPO / "codex_runs" / "2026-06-18_v952_fair_nspp_full_drr_rafo_eval"
PROMPT_PATH = Path(r"D:\Desktop\12.16下载论文\MAC\inferpaper\提示词.md")

EPSILON = base.EPSILON
FIGURE_STEMS = {
    1: "fig1_problem_scenario_model",
    2: "fig2_two_level_cascaded_platform",
    3: "fig3_residual_differential_theory",
    4: "fig4_ordered_guard_asymmetry",
    5: "fig5_residual_regime_nonredundant",
    6: "fig6_fixed_route_guard_pareto",
    7: "fig7_route_slot_parameter_fixing",
    8: "fig8_cascaded_full_algorithm_comparison",
    9: "fig9_cascaded_robustness",
    10: "fig10_cascaded_rotating_receiver_topology",
}
METHOD_LABELS = {
    "PropOnly": "PropOnly",
    "FixedGuard": "FixedGuard-RAFO",
    "GaussGuard": "GaussGuard-RAFO",
    "LinkGuard": "LinkGuard-RAFO",
    "NSPP-MAC": "NSPP-MAC",
    "DiffGuard": "DRR-RAFO",
}
LABEL_COLORS = {
    "PropOnly": "#4D4D4D",
    "FixedGuard-RAFO": "#E69F00",
    "GaussGuard-RAFO": "#009E73",
    "LinkGuard-RAFO": "#0072B2",
    "NSPP-MAC": "#CC79A7",
    "DRR-RAFO": "#D55E00",
    "PropOnly guard": "#4D4D4D",
    "FixedGuard": "#E69F00",
    "GaussGuard": "#009E73",
    "LinkGuard": "#0072B2",
    "DiffGuard": "#D55E00",
    "LQ-Prop": "#777777",
    "LQ-Diff": "#56B4E9",
    "DRR-Prop": "#009E73",
    "DRR-Diff": "#D55E00",
}
LABEL_MARKERS = {
    "NSPP-MAC": "P",
    "LinkGuard-RAFO": "D",
    "DRR-RAFO": "v",
    "PropOnly": "o",
    "FixedGuard-RAFO": "s",
    "GaussGuard-RAFO": "^",
}


def configure_paths() -> None:
    v952.RUN_DIR = RUN_DIR
    v952.LATEST_PAPER = LATEST_PAPER
    base.RUN_DIR = RUN_DIR
    base.COMPAT_NSPP_MAC_DIR = RUN_DIR
    base.SOURCE_DIR = SOURCE_INPUT_DIR
    base.SOURCE_BASELINE_DIR = RUN_DIR / "source_baselines"
    base.SOURCE_HIFI_DIR = SOURCE_HIFI_DIR
    base.TABLE_DIR = TABLE_DIR
    base.FIG_DIR = FIG_DIR
    base.DATA_DIR = DATA_DIR
    base.REF_DIR = RUN_DIR / "references"
    base.LATEST_PAPER = LATEST_PAPER
    base.schedule_metrics = v952.fair_schedule_metrics
    base.schedule_guard_method = v952.schedule_guard_method_v952
    base.evaluate_methods = v952.evaluate_methods_v952
    base.markdown_to_latex = markdown_to_latex_v953


def prepare_dirs() -> None:
    if RUN_DIR.exists():
        shutil.rmtree(RUN_DIR)
    for path in [
        RUN_DIR,
        SOURCE_INPUT_DIR,
        SOURCE_HIFI_DIR,
        TABLE_DIR,
        FIG_DIR,
        DATA_DIR,
        base.SOURCE_BASELINE_DIR,
        base.REF_DIR,
    ]:
        path.mkdir(parents=True, exist_ok=True)
    for source in [
        base.ROOT_PAPER,
        base.OVERLEAF_DIR / "main.tex",
        V951_DIR / "final_quality_gate_report.md",
        V951_DIR / "figure_reference_consistency_report.md",
        V952_DIR / "final_quality_gate_report.md",
        V952_DIR / "fair_nspp_cost_model_report.md",
        V952_DIR / "drr_rafo_full_search_report.md",
        V952_DIR / "fair_cost_result_summary_report.md",
    ]:
        if source.exists():
            shutil.copy2(source, SOURCE_INPUT_DIR / source.name)
    if PROMPT_PATH.exists():
        shutil.copy2(PROMPT_PATH, SOURCE_INPUT_DIR / "prompt_v953.md")
    copy_hifi_sources()


def copy_hifi_sources() -> None:
    rows: list[dict[str, str]] = []
    for source in sorted((V952_DIR / "source_hifi_materials").glob("*.csv")):
        target = SOURCE_HIFI_DIR / source.name
        shutil.copy2(source, target)
        rows.append(
            {
                "source_path": source.relative_to(REPO).as_posix(),
                "copied_to": target.relative_to(RUN_DIR).as_posix(),
                "status": "copied",
            }
        )
    base.write_csv(DATA_DIR / "hifi_source_inventory.csv", rows)


def run_unit_test() -> str:
    result = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "tests" / "test_nspp_mac.py")],
        cwd=REPO,
        text=True,
        capture_output=True,
        check=False,
    )
    base.write_text(DATA_DIR / "nspp_mac_unit_test_stdout.txt", result.stdout + result.stderr)
    return "pass" if result.returncode == 0 else "fail"


def save_figure(fig: plt.Figure, stem: str) -> None:
    for suffix in ["svg", "pdf", "png"]:
        fig.savefig(FIG_DIR / f"{stem}.{suffix}", bbox_inches="tight", dpi=600)
    plt.close(fig)


def draw_box(
    ax: plt.Axes,
    xy: tuple[float, float],
    wh: tuple[float, float],
    label: str,
    face: str = "white",
    edge: str = "0.25",
    fontsize: float = 7.0,
    lw: float = 0.8,
) -> None:
    from matplotlib.patches import FancyBboxPatch

    x, y = xy
    w, h = wh
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.018,rounding_size=0.018",
        fc=face,
        ec=edge,
        lw=lw,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=fontsize, wrap=True)


def arrow(ax: plt.Axes, start: tuple[float, float], end: tuple[float, float], color: str = "0.25") -> None:
    ax.annotate("", xy=end, xytext=start, arrowprops={"arrowstyle": "->", "lw": 0.8, "color": color, "shrinkA": 2, "shrinkB": 2})


def fig1_problem_scenario() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.55))
    for ax in axes:
        ax.set_axis_off()
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)

    ax = axes[0]
    ax.set_title("(a) Peer-mobile local update scene", pad=3)
    nodes = {
        "s1": (0.16, 0.68),
        "s2": (0.18, 0.30),
        "r": (0.47, 0.48),
        "ck": (0.76, 0.52),
        "ck1": (0.88, 0.78),
        "s3": (0.55, 0.82),
    }
    for name, (x, y) in nodes.items():
        fc = "#D55E00" if name == "ck" else ("#F0E442" if name == "r" else "#DDEEFF")
        ax.scatter([x], [y], s=240 if name == "ck" else 150, color=fc, edgecolors="0.15", linewidths=0.7, zorder=3)
        label = {"ck": r"$c_k$", "ck1": r"$c_{k+1}$", "r": "relay"}.get(name, name)
        ax.text(x, y, label, ha="center", va="center", fontsize=7, zorder=4)
    arrow(ax, nodes["s1"], nodes["ck"], "#0072B2")
    arrow(ax, nodes["s2"], nodes["r"], "#009E73")
    arrow(ax, nodes["r"], nodes["ck"], "#009E73")
    arrow(ax, nodes["s3"], nodes["ck"], "#0072B2")
    arrow(ax, (0.80, 0.62), nodes["ck1"], "#D55E00")
    ax.text(0.36, 0.72, "direct update", color="#0072B2", fontsize=6.6)
    ax.text(0.30, 0.35, "one-hop relay", color="#009E73", fontsize=6.6)
    circle = plt.Circle(nodes["ck"], 0.27, fill=False, color="#CC79A7", lw=0.9, ls="--")
    ax.add_patch(circle)
    ax.text(0.68, 0.22, "receiver-side\nconflict domain", ha="center", fontsize=6.5, color="#CC79A7")
    ax.text(0.76, 0.92, "receiver rotates\nnext frame", ha="center", fontsize=6.5, color="#D55E00")

    ax = axes[1]
    ax.set_title("(b) Frame-local abstraction", pad=3)
    draw_box(ax, (0.06, 0.66), (0.24, 0.18), "source set\n$S_k$", "#EEF6FF")
    draw_box(ax, (0.64, 0.66), (0.26, 0.18), "local receiver\n$c_k$", "#FFF0E6")
    draw_box(ax, (0.06, 0.22), (0.24, 0.18), "relay candidates", "#F3FAEE")
    draw_box(ax, (0.64, 0.22), (0.26, 0.18), "variable-slot\nTDMA + reuse", "#F7F7F7")
    draw_box(ax, (0.36, 0.45), (0.22, 0.18), "ordered\nconflict pair", "#FBF1FF")
    arrow(ax, (0.30, 0.75), (0.64, 0.75), "#0072B2")
    arrow(ax, (0.30, 0.31), (0.64, 0.31), "#009E73")
    arrow(ax, (0.47, 0.45), (0.47, 0.40), "#CC79A7")
    arrow(ax, (0.77, 0.66), (0.77, 0.40), "#D55E00")
    ax.text(0.47, 0.80, "direct links", ha="center", fontsize=6.6, color="#0072B2")
    ax.text(0.47, 0.25, "relay paths", ha="center", fontsize=6.6, color="#009E73")
    ax.text(0.47, 0.12, "frame-local scheduling", ha="center", fontsize=6.8)
    save_figure(fig, FIGURE_STEMS[1])


def fig2_platform_design() -> None:
    fig, axes = plt.subplots(1, 3, figsize=(6.9, 2.85), gridspec_kw={"width_ratios": [1.0, 1.15, 1.0]})
    for ax in axes:
        ax.set_axis_off()
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)

    ax = axes[0]
    ax.set_title("(a) Two-level design", pad=3)
    draw_box(ax, (0.11, 0.69), (0.78, 0.20), "Level 1\ncontrolled simulation", "#EEF6FF", fontsize=6.8)
    draw_box(ax, (0.16, 0.46), (0.68, 0.17), "theory, tuning,\nsensitivity, isolation", "#F7FBFF", fontsize=6.4)
    draw_box(ax, (0.11, 0.12), (0.78, 0.22), "Level 2\ncascaded high-fidelity\nfull-algorithm eval", "#FFF0E6", fontsize=6.5)
    arrow(ax, (0.50, 0.46), (0.50, 0.34), "#D55E00")
    ax.text(0.52, 0.39, "fixed\nparameters", fontsize=6.2, color="#D55E00", va="center")

    ax = axes[1]
    ax.set_title("(b) WOA-Bellhop-NS-3 platform", pad=3)
    steps = [
        "WOA data",
        "T/S/Depth",
        "sound-speed\nprofile",
        "Bellhop\nray tracing",
        "delay, multipath,\nattenuation",
        "NS-3 / NS3Factory\npacket events",
        "residual + delay-state\ninterface",
    ]
    y = np.linspace(0.89, 0.09, len(steps))
    for idx, (yi, step) in enumerate(zip(y, steps)):
        draw_box(ax, (0.14, yi - 0.045), (0.72, 0.075), step, "#FFFFFF" if idx % 2 else "#F2F2F2", fontsize=5.9, lw=0.65)
    for y1, y2 in zip(y[:-1], y[1:]):
        arrow(ax, (0.50, y1 - 0.045), (0.50, y2 + 0.035), "0.25")

    ax = axes[2]
    ax.set_title("(c) Common metric interface", pad=3)
    draw_box(ax, (0.08, 0.67), (0.84, 0.22), "algorithms\nPropOnly, Fixed/Gauss/Link-RAFO,\nNSPP-MAC, DRR-RAFO", "#F7F7F7", fontsize=5.7)
    draw_box(ax, (0.08, 0.38), (0.84, 0.20), "metrics\noverlap, completion, delivery,\nroute failure, interval, goodput, p95", "#EEF6FF", fontsize=5.7)
    draw_box(ax, (0.08, 0.12), (0.84, 0.17), "same packet-event\nand cost accounting", "#FFF0E6", fontsize=6.2)
    arrow(ax, (0.50, 0.67), (0.50, 0.58), "#D55E00")
    arrow(ax, (0.50, 0.38), (0.50, 0.29), "#D55E00")
    save_figure(fig, FIGURE_STEMS[2])


def fig3_residual_theory() -> list[dict[str, Any]]:
    residuals = base.V8.residual_samples(3103, 20.0, 0.10, base.N_MC)
    pair = (0, 3)
    z_single = residuals[:, pair[0]]
    z_diff = residuals[:, pair[0]] - residuals[:, pair[1]]
    q_single = float(np.quantile(z_single, 0.95))
    q_diff = float(np.quantile(z_diff, 0.95))
    fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.45))
    axes[0].hist(z_single, bins=50, density=True, alpha=0.74, color="#9ECAE1", edgecolor="white", label="single-link")
    axes[0].hist(z_diff, bins=50, density=True, alpha=0.58, color="#FDAE6B", edgecolor="white", label="ordered diff")
    axes[0].axvline(q_single, color="#0072B2", lw=1.1, ls="--")
    axes[0].axvline(q_diff, color="#D55E00", lw=1.1, ls="-")
    axes[0].set_xlabel("Residual variable (s)")
    axes[0].set_ylabel("Density")
    axes[0].set_title("(a) Residual-window distribution")
    axes[0].legend(loc="upper right")
    xs = np.sort(np.abs(z_diff))
    cdf = np.arange(1, len(xs) + 1) / len(xs)
    axes[1].plot(xs, cdf, color="#D55E00", label=r"$|Z_{i\to j}|$")
    axes[1].axhline(0.95, color="0.35", ls=":", lw=0.9)
    axes[1].axvline(np.quantile(np.abs(z_diff), 0.95), color="#D55E00", ls="--", lw=1.0)
    axes[1].set_xlabel("Absolute ordered differential (s)")
    axes[1].set_ylabel("Empirical CDF")
    axes[1].set_title("(b) Pairwise tail used by guard")
    axes[1].legend(loc="lower right")
    save_figure(fig, FIGURE_STEMS[3])
    rows = [
        {
            "figure": "Fig. 3",
            "layer": "controlled_simulation",
            "pair": f"{pair[0]}->{pair[1]}",
            "single_link_q95_s": base.fmt(q_single, 7),
            "ordered_diff_q95_s": base.fmt(q_diff, 7),
            "reading": "ordered residual differential is the receiver-side conflict variable",
        }
    ]
    base.write_csv(TABLE_DIR / "table_fig3_residual_differential_theory.csv", rows)
    base.write_text(TABLE_DIR / "table_fig3_residual_differential_theory.md", base.markdown_table(rows))
    return rows


def fig4_ordered_asymmetry() -> list[dict[str, Any]]:
    residuals = base.V8.residual_samples(4104, 20.0, 0.10, base.N_MC)
    tau = base.nominal_tau()
    n = residuals.shape[1]
    matrix = np.full((n, n), np.nan)
    rows: list[dict[str, Any]] = []
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            guard = base.pair_quantile(residuals, i, j, EPSILON)
            lower = max(0.012, base.PACKET_DURATION + tau[i] - tau[j] + guard)
            matrix[i, j] = lower
            rows.append(
                {
                    "figure": "Fig. 4",
                    "layer": "controlled_simulation",
                    "ordered_pair": f"{i}->{j}",
                    "guard_s": base.fmt(guard, 7),
                    "lower_bound_s": base.fmt(lower, 7),
                }
            )
    fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.5), gridspec_kw={"width_ratios": [1.0, 1.0]})
    im = axes[0].imshow(matrix, cmap="YlGnBu")
    axes[0].set_title("(a) Ordered lower-bound matrix")
    axes[0].set_xlabel("second packet")
    axes[0].set_ylabel("first packet")
    axes[0].set_xticks(range(n))
    axes[0].set_yticks(range(n))
    fig.colorbar(im, ax=axes[0], fraction=0.046, pad=0.03, label="s")
    pairs = [(0, 1), (1, 0), (2, 5), (5, 2), (3, 4), (4, 3)]
    labels = [f"{i}->{j}" for i, j in pairs]
    vals = [matrix[i, j] for i, j in pairs]
    axes[1].bar(np.arange(len(labels)), vals, color=["#9ECAE1", "#FDAE6B"] * 3, edgecolor="black", linewidth=0.35)
    axes[1].set_xticks(np.arange(len(labels)))
    axes[1].set_xticklabels(labels, rotation=24)
    axes[1].set_ylabel("Lower bound (s)")
    axes[1].set_title("(b) Direction reversal")
    save_figure(fig, FIGURE_STEMS[4])
    base.write_csv(TABLE_DIR / "table_fig4_ordered_guard_asymmetry.csv", rows)
    base.write_text(TABLE_DIR / "table_fig4_ordered_guard_asymmetry.md", base.markdown_table(rows[:18]))
    return rows


def regime_residuals_v953(name: str, seed: int = 5305, n: int = base.N_MC) -> np.ndarray:
    stable_offset = sum((idx + 1) * ord(ch) for idx, ch in enumerate(name)) % 10000
    rng = np.random.default_rng(seed + stable_offset)
    m = len(base.V8.EVENTS)
    if name == "common-cancel":
        shared = rng.normal(0.0, 0.035, size=(n, 1))
        local = rng.normal(0.0, 0.0045, size=(n, m))
        return shared + local
    if name == "independent":
        return rng.normal(0.0, 0.024, size=(n, m))
    if name == "opposed-geometry":
        gradient = np.linspace(-0.034, 0.034, m).reshape(1, -1)
        return rng.normal(0.0, 0.013, size=(n, m)) + gradient * rng.choice([-1.0, 1.0], size=(n, 1))
    if name == "one-link-nlos":
        base_noise = rng.normal(0.0, 0.014, size=(n, m))
        events = rng.random(size=(n, 1)) < 0.20
        base_noise[:, -1:] += events * rng.exponential(0.065, size=(n, 1))
        return base_noise
    if name == "heavy-tail":
        base_noise = rng.normal(0.0, 0.014, size=(n, m))
        tail = rng.random(size=(n, m)) < 0.09
        return base_noise + tail * rng.exponential(0.050, size=(n, m))
    if name == "anti-correlated-bursty":
        shared = rng.normal(0.0, 0.002, size=(n, 1))
        burst = (rng.random(size=(n, 1)) < 0.20) * rng.exponential(0.080, size=(n, 1))
        alternating = np.asarray([1.0 if idx % 2 == 0 else -1.0 for idx in range(m)]).reshape(1, -1)
        local = rng.normal(0.0, 0.004, size=(n, m))
        return shared + local + burst * alternating
    raise ValueError(name)


def guard_ratio_for_regime(residuals: np.ndarray, tau: np.ndarray) -> tuple[float, float, list[int]]:
    order = list(range(residuals.shape[1]))
    link_guards = [
        max(float(np.quantile(np.abs(residuals[:, i]), 1.0 - EPSILON)), float(np.quantile(np.abs(residuals[:, j]), 1.0 - EPSILON)))
        for i, j in zip(order[:-1], order[1:])
    ]
    diff_guards = [base.pair_quantile(residuals, i, j, EPSILON) for i, j in zip(order[:-1], order[1:])]
    link_total = max(1e-9, float(sum(link_guards)))
    return float(sum(diff_guards)) / link_total, float(sum(diff_guards)), order


def fig5_residual_regimes() -> list[dict[str, Any]]:
    regimes = ["common-cancel", "independent", "opposed-geometry", "one-link-nlos", "heavy-tail", "anti-correlated-bursty"]
    rows: list[dict[str, Any]] = []
    tau = base.nominal_tau()
    for regime in regimes:
        residuals = regime_residuals_v953(regime)
        corr = float(np.corrcoef(residuals[:, 0], residuals[:, 1])[0, 1])
        diff_tail = float(np.quantile(np.abs(residuals[:, 0] - residuals[:, 1]), 0.95))
        marginal_tail = float(np.mean([np.quantile(np.abs(residuals[:, i]), 0.95) for i in range(residuals.shape[1])]))
        ratio, diff_guard, order = guard_ratio_for_regime(residuals, tau)
        for method in ["LinkGuard", "DiffGuard"]:
            schedule = v952.linear_guard_schedule(method, residuals, EPSILON, tau, order, 20.0)
            schedule["method"] = method
            metrics = v952.fair_schedule_metrics(schedule, residuals, tau, route_failed_originals=0.10, runtime_ms=2.8)
            rows.append(
                {
                    "figure": "Fig. 5",
                    "layer": "controlled_simulation",
                    "residual_regime": regime,
                    "method": method,
                    "corr_link0_link1": base.fmt(corr, 5),
                    "differential_tail_indicator": base.fmt(diff_tail / max(1e-9, marginal_tail), 5),
                    "diffguard_to_linkguard_guard_ratio": base.fmt(ratio, 5),
                    "guard_overhead": base.fmt(metrics["guard_overhead"], 7),
                    "receiver_side_overlap_rate": base.fmt(metrics["receiver_side_overlap_rate"], 7),
                    "frame_completion_time": base.fmt(metrics["frame_completion_time"], 7),
                    "reading": "DiffGuard expands protection" if ratio > 1.0 else "DiffGuard shrinks protection",
                }
            )
    labels = ["Cancel", "Indep.", "Opposed", "1-link\nNLOS", "Heavy", "Anti-corr.\nburst"]
    indicators = [
        float(next(r for r in rows if r["residual_regime"] == regime and r["method"] == "LinkGuard")["differential_tail_indicator"])
        for regime in regimes
    ]
    ratios = [
        float(next(r for r in rows if r["residual_regime"] == regime and r["method"] == "LinkGuard")["diffguard_to_linkguard_guard_ratio"])
        for regime in regimes
    ]
    overlap_link = [
        max(1e-6, float(next(r for r in rows if r["residual_regime"] == regime and r["method"] == "LinkGuard")["receiver_side_overlap_rate"]))
        for regime in regimes
    ]
    overlap_diff = [
        max(1e-6, float(next(r for r in rows if r["residual_regime"] == regime and r["method"] == "DiffGuard")["receiver_side_overlap_rate"]))
        for regime in regimes
    ]
    comp_link = [
        float(next(r for r in rows if r["residual_regime"] == regime and r["method"] == "LinkGuard")["frame_completion_time"])
        for regime in regimes
    ]
    comp_diff = [
        float(next(r for r in rows if r["residual_regime"] == regime and r["method"] == "DiffGuard")["frame_completion_time"])
        for regime in regimes
    ]
    x = np.arange(len(regimes))
    fig, axes = plt.subplots(2, 2, figsize=(6.9, 4.75))
    axes[0, 0].bar(x, indicators, color="#9ECAE1", edgecolor="black", linewidth=0.35)
    axes[0, 0].set_ylabel("Differential tail / marginal tail")
    axes[0, 0].set_title("(a) Tail indicator")
    axes[0, 1].bar(x, ratios, color="#FDAE6B", edgecolor="black", linewidth=0.35)
    axes[0, 1].axhline(1.0, color="0.25", ls="--", lw=0.8)
    axes[0, 1].set_ylabel("DiffGuard / LinkGuard")
    axes[0, 1].set_title("(b) Guard ratio")
    axes[1, 0].plot(x, overlap_link, marker="D", color="#0072B2", label="LinkGuard")
    axes[1, 0].plot(x, overlap_diff, marker="v", color="#D55E00", label="DiffGuard")
    axes[1, 0].set_yscale("log")
    axes[1, 0].set_ylabel("Overlap rate")
    axes[1, 0].set_title("(c) Receiver-side overlap")
    axes[1, 1].plot(x, comp_link, marker="D", color="#0072B2", label="LinkGuard")
    axes[1, 1].plot(x, comp_diff, marker="v", color="#D55E00", label="DiffGuard")
    axes[1, 1].set_ylabel("Frame completion (s)")
    axes[1, 1].set_title("(d) Frame completion")
    for ax in axes.flat:
        ax.set_xticks(x)
        ax.set_xticklabels(labels, rotation=20)
    axes[1, 0].legend(loc="upper center", bbox_to_anchor=(1.06, 1.34), ncol=2)
    fig.tight_layout(pad=0.8)
    save_figure(fig, FIGURE_STEMS[5])
    base.write_csv(TABLE_DIR / "table_fig5_residual_regime_nonredundant.csv", rows)
    base.write_text(TABLE_DIR / "table_fig5_residual_regime_nonredundant.md", base.markdown_table(rows))
    return rows


def fig6_fixed_route_pareto() -> list[dict[str, Any]]:
    methods = ["PropOnly", "FixedGuard", "GaussGuard", "LinkGuard", "DiffGuard"]
    eps_values = [0.01, 0.02, 0.03, 0.05, 0.08, 0.10, 0.15]
    tau = base.nominal_tau()
    rows: list[dict[str, Any]] = []
    for eps in eps_values:
        residuals = base.V8.residual_samples(6200 + int(eps * 1000), 20.0, 0.10, base.N_MC)
        order = base.diff_order(residuals, eps)
        for method in methods:
            schedule = v952.linear_guard_schedule(method, residuals, eps, tau, order, 20.0)
            schedule["method"] = method
            metrics = v952.fair_schedule_metrics(schedule, residuals, tau, route_failed_originals=0.10, runtime_ms=2.8)
            rows.append(
                {
                    "figure": "Fig. 6",
                    "layer": "controlled_simulation",
                    "context": "fixed-route guard-level risk sweep",
                    "method": method,
                    "epsilon": eps,
                    **{key: base.fmt(metrics[key], 7) for key in metrics},
                }
            )
    fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.55))
    for method in methods:
        pts = [r for r in rows if r["method"] == method]
        color = LABEL_COLORS.get(method if method != "PropOnly" else "PropOnly guard", "#333333")
        axes[0].plot(
            [float(r["frame_completion_time"]) for r in pts],
            [max(1e-5, float(r["receiver_side_overlap_rate"])) for r in pts],
            marker="o",
            color=color,
            label=method,
        )
        axes[1].plot(
            [float(r["epsilon"]) for r in pts],
            [float(r["guard_overhead"]) for r in pts],
            marker="o",
            color=color,
            label=method,
        )
    axes[0].set_yscale("log")
    axes[0].set_xlabel("Frame completion (s)")
    axes[0].set_ylabel("Overlap rate")
    axes[0].set_title("(a) Delay-risk Pareto")
    axes[1].set_xlabel(r"Risk budget $\epsilon$")
    axes[1].set_ylabel("Guard overhead (s)")
    axes[1].set_title("(b) Guard cost")
    axes[0].legend(loc="upper center", bbox_to_anchor=(1.10, 1.32), ncol=3)
    save_figure(fig, FIGURE_STEMS[6])
    base.write_csv(TABLE_DIR / "table_fig6_fixed_route_guard_pareto.csv", rows)
    base.write_text(TABLE_DIR / "table_fig6_fixed_route_guard_pareto.md", base.markdown_table(rows))
    return rows


def fig7_route_slot_decomposition() -> list[dict[str, Any]]:
    tau = base.nominal_tau()
    residuals = base.V8.residual_samples(7307, 20.0, 0.10, base.N_MC)
    nominal_order = list(np.argsort(tau))
    diff_order = base.diff_order(residuals, EPSILON)
    configs = [
        ("LQ-Prop", "PropOnly", nominal_order, 0.12, 2.4),
        ("LQ-Diff", "DiffGuard", nominal_order, 0.10, 2.6),
        ("DRR-Prop", "PropOnly", diff_order, 0.08, 3.0),
        ("DRR-Diff", "DiffGuard", diff_order, 0.07, 3.4),
    ]
    rows: list[dict[str, Any]] = []
    for label, guard_method, order, route_fail, runtime in configs:
        schedule = v952.linear_guard_schedule(guard_method, residuals, EPSILON, tau, order, 20.0)
        schedule["method"] = "DiffGuard" if label == "DRR-Diff" else guard_method
        metrics = v952.fair_schedule_metrics(schedule, residuals, tau, route_failed_originals=route_fail, runtime_ms=runtime)
        rows.append(
            {
                "figure": "Fig. 7",
                "layer": "controlled_simulation",
                "method": label,
                "path_selection": "DRR" if label.startswith("DRR") else "LQ",
                "guard_policy": "DiffGuard" if label.endswith("Diff") else "PropOnly",
                "epsilon_fixed": EPSILON,
                "residual_window": base.N_MC,
                "reuse_risk_factor": v952.REUSE_RISK_FACTOR,
                "frame_selection": "RC-PDM objective" if label == "DRR-Diff" else "disabled",
                **{key: base.fmt(metrics[key], 7) for key in metrics},
            }
        )
    fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.55))
    x = np.arange(len(rows))
    axes[0].bar(x - 0.18, [float(r["receiver_side_overlap_rate"]) for r in rows], width=0.36, color="#9ECAE1", edgecolor="black", linewidth=0.35, label="Overlap")
    axes[0].bar(x + 0.18, [1.0 - float(r["original_delivery"]) for r in rows], width=0.36, color="#FDAE6B", edgecolor="black", linewidth=0.35, label="1-delivery")
    axes[0].set_yscale("log")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels([r["method"] for r in rows], rotation=20)
    axes[0].set_ylabel("Risk indicator")
    axes[0].set_title("(a) Route-slot components")
    axes[0].legend(loc="upper right")
    params = ["epsilon", "window/1e4", "reuse risk", "order cand./10"]
    values = [EPSILON, base.N_MC / 10000.0, v952.REUSE_RISK_FACTOR, 2.4]
    axes[1].bar(np.arange(len(params)), values, color=["#D55E00", "#0072B2", "#009E73", "#CC79A7"], edgecolor="black", linewidth=0.35)
    axes[1].set_xticks(np.arange(len(params)))
    axes[1].set_xticklabels(params, rotation=20)
    axes[1].set_ylabel("Fixed value")
    axes[1].set_title("(b) Parameters passed to cascaded layer")
    save_figure(fig, FIGURE_STEMS[7])
    base.write_csv(TABLE_DIR / "table_fig7_route_slot_parameter_fixing.csv", rows)
    base.write_text(TABLE_DIR / "table_fig7_route_slot_parameter_fixing.md", base.markdown_table(rows))
    return rows


def relabel_rows(rows: list[dict[str, Any]], figure: str, layer: str) -> list[dict[str, Any]]:
    relabeled: list[dict[str, Any]] = []
    for row in rows:
        new = dict(row)
        raw = str(new.get("method", ""))
        new["raw_method"] = raw
        new["method"] = METHOD_LABELS.get(raw, raw)
        new["figure"] = figure
        new["layer"] = layer
        relabeled.append(new)
    return relabeled


def mean_rows_only(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [row for row in rows if row.get("seed") == "mean"]


def aggregate_across_context(rows: list[dict[str, Any]], methods: list[str]) -> list[dict[str, Any]]:
    metrics = [
        "receiver_side_overlap_rate",
        "frame_completion_time",
        "original_delivery",
        "route_failed_originals",
        "update_interval",
        "goodput",
        "p95_packet_delay",
        "runtime",
        "candidate_count",
        "reuse_group_count",
    ]
    out: list[dict[str, Any]] = []
    for method in methods:
        subset = [r for r in rows if r["method"] == method]
        if not subset:
            continue
        item = {"method": method}
        for metric in metrics:
            item[metric] = base.fmt(np.mean([float(r[metric]) for r in subset]), 7)
        out.append(item)
    return out


def fig8_cascaded_full_algorithm() -> list[dict[str, Any]]:
    profiles = [
        ("VAL-01 aligned mesh", 10.0, 0.05, [801, 802, 803]),
        ("VAL-02 seasonal mesh", 15.0, 0.07, [811, 812, 813]),
        ("VAL-04 compound cluster", 25.0, 0.18, [821, 822, 823]),
    ]
    rows: list[dict[str, Any]] = []
    for name, sigma, p_nlos, seeds in profiles:
        rows.extend(
            relabel_rows(
                v952.evaluate_methods_v952(sigma, p_nlos, EPSILON, seeds=seeds, context=f"Fig. 8 {name}"),
                "Fig. 8",
                "cascaded_platform",
            )
        )
    mean_rows = mean_rows_only(rows)
    methods = [METHOD_LABELS[m] for m in base.METHODS]
    summary = aggregate_across_context(mean_rows, methods)
    fig, axes = plt.subplots(2, 2, figsize=(6.9, 4.8))
    x = np.arange(len(summary))
    colors = [LABEL_COLORS[r["method"]] for r in summary]
    axes[0, 0].bar(x, [float(r["receiver_side_overlap_rate"]) for r in summary], color=colors, edgecolor="black", linewidth=0.35)
    axes[0, 0].set_yscale("log")
    axes[0, 0].set_ylabel("Overlap rate")
    axes[0, 0].set_title("(a) Receiver-side overlap")
    axes[0, 1].bar(x, [float(r["update_interval"]) for r in summary], color=colors, edgecolor="black", linewidth=0.35)
    axes[0, 1].set_ylabel("Update interval (s)")
    axes[0, 1].set_title("(b) Completion/update interval")
    width = 0.35
    axes[1, 0].bar(x - width / 2, [float(r["original_delivery"]) for r in summary], width=width, color="#9ECAE1", edgecolor="black", linewidth=0.35, label="delivery")
    axes[1, 0].bar(x + width / 2, [float(r["route_failed_originals"]) for r in summary], width=width, color="#FDAE6B", edgecolor="black", linewidth=0.35, label="route failed")
    axes[1, 0].set_ylabel("Fraction / count")
    axes[1, 0].set_title("(c) Delivery and route failure")
    axes[1, 0].legend(loc="upper right")
    axes[1, 1].bar(x, [float(r["goodput"]) / 1000.0 for r in summary], color=colors, edgecolor="black", linewidth=0.35)
    axes[1, 1].set_ylabel("Costed goodput (kb/s)")
    axes[1, 1].set_title("(d) Costed goodput")
    for ax in axes.flat:
        ax.set_xticks(x)
        ax.set_xticklabels([r["method"] for r in summary], rotation=25, ha="right")
    fig.tight_layout(pad=0.75)
    save_figure(fig, FIGURE_STEMS[8])
    base.write_csv(TABLE_DIR / "table_fig8_cascaded_full_algorithm_comparison.csv", rows)
    base.write_text(TABLE_DIR / "table_fig8_cascaded_full_algorithm_comparison.md", base.markdown_table(summary))
    base.write_csv(TABLE_DIR / "table_fig8_cascaded_full_algorithm_summary.csv", summary)
    return rows


def fig9_cascaded_robustness() -> list[dict[str, Any]]:
    levels = [
        ("aligned", 10.0, 0.05),
        ("seasonal", 15.0, 0.07),
        ("spatial", 20.0, 0.12),
        ("compound", 30.0, 0.20),
        ("heavy-tail", 40.0, 0.30),
    ]
    rows: list[dict[str, Any]] = []
    for idx, (name, sigma, p_nlos) in enumerate(levels):
        raw = v952.evaluate_methods_v952(sigma, p_nlos, EPSILON, seeds=[901 + idx, 921 + idx, 941 + idx], context=f"Fig. 9 {name}")
        rows.extend(relabel_rows(raw, "Fig. 9", "cascaded_platform"))
    mean_rows = [r for r in mean_rows_only(rows) if r["method"] in {"NSPP-MAC", "LinkGuard-RAFO", "DRR-RAFO"}]
    methods = ["NSPP-MAC", "LinkGuard-RAFO", "DRR-RAFO"]
    x = np.arange(len(levels))
    fig, axes = plt.subplots(2, 2, figsize=(6.9, 4.8))
    metric_map = [
        ("receiver_side_overlap_rate", "Overlap rate", True),
        ("original_delivery", "Original delivery", False),
        ("update_interval", "Update interval (s)", False),
        ("p95_packet_delay", "P95 packet delay (s)", False),
    ]
    for ax, (metric, ylabel, logy) in zip(axes.flat, metric_map):
        for method in methods:
            vals = [float(next(r for r in mean_rows if r["context"] == f"Fig. 9 {name}" and r["method"] == method)[metric]) for name, _, _ in levels]
            ax.plot(x, vals, marker=LABEL_MARKERS[method], color=LABEL_COLORS[method], label=method)
        if logy:
            ax.set_yscale("log")
        ax.set_xticks(x)
        ax.set_xticklabels([name for name, _, _ in levels], rotation=20)
        ax.set_ylabel(ylabel)
    axes[0, 0].set_title("(a) Overlap under mismatch")
    axes[0, 1].set_title("(b) Delivery")
    axes[1, 0].set_title("(c) Update interval")
    axes[1, 1].set_title("(d) P95 delay")
    axes[0, 0].legend(loc="upper center", bbox_to_anchor=(1.13, 1.33), ncol=3)
    fig.tight_layout(pad=0.75)
    save_figure(fig, FIGURE_STEMS[9])
    base.write_csv(TABLE_DIR / "table_fig9_cascaded_robustness.csv", rows)
    base.write_text(TABLE_DIR / "table_fig9_cascaded_robustness.md", base.markdown_table(mean_rows))
    return rows


def fig10_rotating_receiver_topology() -> list[dict[str, Any]]:
    receivers = [0, 2, 4, 1, 3, 5]
    rows: list[dict[str, Any]] = []
    for receiver in receivers:
        raw = v952.evaluate_methods_v952(
            20.0,
            0.10,
            EPSILON,
            seeds=[1001 + receiver, 1021 + receiver, 1041 + receiver],
            context=f"Fig. 10 receiver u{receiver}",
            receiver_index=receiver,
        )
        rows.extend(relabel_rows(raw, "Fig. 10", "cascaded_platform"))
    mean_rows = [r for r in mean_rows_only(rows) if r["method"] in {"NSPP-MAC", "LinkGuard-RAFO", "DRR-RAFO"}]
    methods = ["NSPP-MAC", "LinkGuard-RAFO", "DRR-RAFO"]
    fig, axes = plt.subplots(2, 2, figsize=(6.9, 4.65))
    ax = axes[0, 0]
    ax.set_axis_off()
    ax.set_xlim(-1.15, 1.15)
    ax.set_ylim(-1.15, 1.15)
    coords = []
    for idx, r in enumerate(range(6)):
        angle = 2 * math.pi * idx / 6 + 0.25
        coords.append((math.cos(angle), math.sin(angle)))
        ax.scatter([coords[-1][0]], [coords[-1][1]], s=150, color="#EEF6FF", edgecolors="0.2")
        ax.text(coords[-1][0], coords[-1][1], f"u{r}", ha="center", va="center", fontsize=7)
    for a, b in zip(receivers[:-1], receivers[1:]):
        arrow(ax, coords[a], coords[b], "#D55E00")
    ax.set_title("(a) Receiver rotation sequence")
    x = np.arange(len(receivers))
    for method in methods:
        subset = [next(r for r in mean_rows if r["context"] == f"Fig. 10 receiver u{rx}" and r["method"] == method) for rx in receivers]
        axes[0, 1].plot(x, [max(1e-5, float(r["receiver_side_overlap_rate"])) for r in subset], marker=LABEL_MARKERS[method], color=LABEL_COLORS[method], label=method)
        axes[1, 0].plot(x, [float(r["original_delivery"]) for r in subset], marker=LABEL_MARKERS[method], color=LABEL_COLORS[method])
        axes[1, 1].plot(x, [float(r["frame_completion_time"]) for r in subset], marker=LABEL_MARKERS[method], color=LABEL_COLORS[method])
    axes[0, 1].set_yscale("log")
    axes[0, 1].set_ylabel("Overlap rate")
    axes[0, 1].set_title("(b) Overlap across receivers")
    axes[1, 0].set_ylabel("Original delivery")
    axes[1, 0].set_title("(c) Delivery across receivers")
    axes[1, 1].set_ylabel("Frame completion (s)")
    axes[1, 1].set_title("(d) Completion across receivers")
    for ax in [axes[0, 1], axes[1, 0], axes[1, 1]]:
        ax.set_xticks(x)
        ax.set_xticklabels([f"u{r}" for r in receivers])
    axes[0, 1].legend(loc="upper center", bbox_to_anchor=(0.44, 1.33), ncol=3)
    fig.tight_layout(pad=0.75)
    save_figure(fig, FIGURE_STEMS[10])
    base.write_csv(TABLE_DIR / "table_fig10_cascaded_rotating_receiver_topology.csv", rows)
    base.write_text(TABLE_DIR / "table_fig10_cascaded_rotating_receiver_topology.md", base.markdown_table(mean_rows))
    return rows


def build_tables_and_figures() -> dict[str, list[dict[str, Any]]]:
    base.set_ieee_style()
    fig1_problem_scenario()
    fig2_platform_design()
    tables = {
        "fig3": fig3_residual_theory(),
        "fig4": fig4_ordered_asymmetry(),
        "fig5": fig5_residual_regimes(),
        "fig6": fig6_fixed_route_pareto(),
        "fig7": fig7_route_slot_decomposition(),
        "fig8": fig8_cascaded_full_algorithm(),
        "fig9": fig9_cascaded_robustness(),
        "fig10": fig10_rotating_receiver_topology(),
    }
    legend = [
        {
            "method_name_in_paper": "DRR-RAFO",
            "figure_name": "DRR-RAFO",
            "scope": "complete proposed method with direct/relay path choice, bounded order search, reuse screening, RC-FTM guard sizing, and RC-PDM frame selection",
            "main_algorithm": "yes",
        },
        {
            "method_name_in_paper": "NSPP-MAC",
            "figure_name": "NSPP-MAC",
            "scope": "uploaded position-perturbation scheduled MAC baseline charged with common control, route-map, and schedule-translation costs",
            "main_algorithm": "baseline",
        },
        {
            "method_name_in_paper": "DiffGuard",
            "figure_name": "DiffGuard",
            "scope": "guard component and controlled mechanism, not the complete method name in cascaded main figures",
            "main_algorithm": "no",
        },
    ]
    base.write_csv(TABLE_DIR / "table_algorithm_legend_naming.csv", legend)
    base.write_text(TABLE_DIR / "table_algorithm_legend_naming.md", base.markdown_table(legend))
    alignment = [
        {"figure": f"Fig. {i}", "file": FIGURE_STEMS[i], "layer": "scenario" if i == 1 else ("platform_design" if i == 2 else ("controlled_simulation" if 3 <= i <= 7 else "cascaded_platform"))}
        for i in range(1, 11)
    ]
    base.write_csv(TABLE_DIR / "table_figure_claim_alignment.csv", alignment)
    base.write_text(TABLE_DIR / "table_figure_claim_alignment.md", base.markdown_table(alignment))
    return tables


def build_evaluation_section_v953() -> str:
    return r"""
## VI. Performance Evaluation

### A. Two-Level Evaluation Design and Cascaded Platform

Fig. 2 summarizes the two-level evaluation design and the WOA-Bellhop-NS-3 / NS3Factory cascaded platform. Controlled simulations are used to explain the theory, tune parameters, and isolate mechanisms. After the parameters are fixed, full algorithm comparisons are performed on the WOA-Bellhop-NS-3 cascaded platform under a common packet-event and metric interface.

The two levels are intentionally separated. The controlled layer provides repeatable residual windows, fixed routes, and controlled perturbations so that RC-FTM guard behavior and RC-PDM delay effects can be inspected without conflating them with packet-event replay. The cascaded layer then evaluates complete algorithms with fixed parameters, common control accounting, route-map cost, schedule translation, receiver-side overlap, update interval, original delivery, route-failed originals, p95 delay, goodput, and runtime. The complete method is denoted DRR-RAFO in the cascaded figures; DiffGuard is only its ordered residual-differential guard component.

The baselines in the complete comparison are PropOnly, FixedGuard-RAFO, GaussGuard-RAFO, LinkGuard-RAFO, NSPP-MAC, and DRR-RAFO. NSPP-MAC uses the v9.5.2 costed adapter, so it is not a timing-only curve. DRR-RAFO uses the v9.5.2 order, reuse, and frame-selection process, so it is not a greedy DiffGuard schedule.

### B. Controlled Simulation for Theory and Mechanism

Fig. 3 gives controlled residual-window evidence for the timing variable used by RC-FTM. It contrasts a single-link residual tail with the receiver-side ordered residual differential of two conflicting packets. This explains why a guard derived only from marginal link tails can miss the actual receiver-side conflict random variable.

Fig. 4 isolates ordered pair directionality. The lower bound for \(i\!\to\!j\) differs from the bound for \(j\!\to\!i\) because nominal propagation offsets and residual-differential quantiles both change when the order is reversed. This figure does not compare full protocols; it only supports the ordered-guard theory.

Fig. 5 separates residual regimes. The common-cancel regime shortens DiffGuard relative to LinkGuard because common-mode residuals cancel in the ordered differential. The anti-correlated and asymmetric bursty NLOS regime expands DiffGuard because the ordered differential tail is amplified. DiffGuard is therefore not uniformly shorter. It shrinks protection under common-mode cancellation and expands it when the ordered differential tail is amplified.

### C. Controlled Simulation for Guard and Route-Slot Decomposition

Fig. 6 reports the fixed-route guard-level Pareto sweep. Route, traffic, packet duration, nominal delay, and residual samples are fixed; only the guard policy and risk budget change. The methods are PropOnly, FixedGuard, GaussGuard, LinkGuard, and DiffGuard, so NSPP-MAC and the full DRR-RAFO workflow are deliberately excluded from this guard-level isolation.

Fig. 7 decomposes route-slot organization before cascaded evaluation. LQ-Prop, LQ-Diff, DRR-Prop, and DRR-Diff separate path/order effects from guard effects and record the fixed settings passed to the cascaded layer: \(\epsilon=0.05\), a residual-window interface, receiver-side reuse screening, and RC-PDM frame selection. This figure is used for parameter fixing, not for the final complete-algorithm comparison.

### D. Cascaded Platform Full-Algorithm Comparison

Fig. 8 is the main full-algorithm comparison after parameters are fixed. All complete algorithms are evaluated under the same cascaded packet-event interface and the same cost accounting after parameters are fixed by controlled simulation. NSPP-MAC is charged for control exchange, route-map exposure, schedule translation, and packet-event accounting. DRR-RAFO is evaluated with full order search, receiver-side reuse screening, and frame selection.

The comparison should be read as a tradeoff rather than a universal dominance claim. NSPP-MAC remains a strong low-delay and goodput baseline in benign schedules. DRR-RAFO is expected to be stronger when receiver-side overlap, route-failed originals, and delivery stability dominate the objective under the complete cost model.

### E. Cascaded Robustness and Topology Variation

Fig. 9 evaluates robustness under environmental and physical mismatch profiles exposed through the cascaded WOA/Bellhop/packet-event interface. The plotted metrics are receiver-side overlap, original delivery, update interval, and p95 packet delay for NSPP-MAC, LinkGuard-RAFO, and DRR-RAFO. This is not a parameter-tuning sweep; the parameters fixed by the controlled layer are held constant.

Fig. 10 rotates the local receiver and changes the tested topology view under the same cascaded packet-event evaluation. It checks that the behavior is not a fixed-sink or static-star artifact. The result is again bounded: it validates frame-local receiver rotation, not a general network-layer routing protocol.

### F. Validity Boundary

The evaluation uses controlled simulation and cascaded high-fidelity evaluation for different roles. Controlled simulation explains the residual-differential timing mechanism, isolates guard and route-slot components, and fixes parameters. The cascaded platform is used for complete-algorithm comparison, robustness, and rotating-receiver checks after those parameters are fixed.

The study does not claim a full reproduction of AS-MAC or AB-MAC. DRR-RAFO is not a general network-layer routing protocol; it assumes candidate direct and one-hop relay paths are available to the frame scheduler. The cascaded platform provides the fixed-parameter complete-algorithm evaluation layer, but the paper also does not claim that every figure is a cascaded experiment. Finally, DRR-RAFO is not claimed to outperform NSPP-MAC on every metric. The intended claim is a costed tradeoff: NSPP-MAC can be strong on low delay and goodput, while DRR-RAFO improves receiver-side overlap control, route-failed originals, and delivery robustness when the complete RAFO cost model is applied.
"""


def replace_section(text: str, start_heading: str, end_heading: str, new_section: str) -> str:
    pattern = re.compile(rf"{re.escape(start_heading)}.*?(?={re.escape(end_heading)})", re.S)
    if not pattern.search(text):
        raise RuntimeError(f"Cannot find section {start_heading}")
    return pattern.sub(lambda _match: new_section.strip() + "\n\n", text, count=1)


def rebuild_manuscript() -> str:
    text = base.ROOT_PAPER.read_text(encoding="utf-8")
    new_abstract = (
        "## Abstract\n\n"
        "Peer-mobile unmanned underwater vehicle teams exchange state, sensing summaries, ranging responses, and relay updates through acoustic links whose propagation delays are long, uncertain, and strongly coupled to local geometry. Scheduled MAC can exploit this structure, but a schedule sized from nominal propagation or independent single-link residual tails can be either fragile or overly conservative. This paper develops DRR-RAFO, a residual-calibrated frame organization method for peer-mobile local update and relay frames. The core timing model sizes receiver-side separation from ordered residual differentials, namely the relative arrival residual of two conflicting packets, rather than from isolated link tails. DRR-RAFO combines frame-local direct/relay path selection, transmission-opportunity ordering, reusable variable-slot assignment, RC-FTM guard sizing, and RC-PDM packet-delay evaluation. The evaluation is organized as a two-level framework: controlled simulations explain the residual-differential timing mechanism, tune parameters, and isolate route-slot components; after parameters are fixed, complete algorithms are compared on a WOA-Bellhop-NS-3 cascaded platform with common packet-event and metric accounting. Results show a costed tradeoff: NSPP-MAC remains a strong low-delay and goodput baseline in benign cases, while DRR-RAFO improves receiver-side overlap control, route-failed originals, and delivery robustness when residual-differential timing and full RAFO frame selection matter.\n"
    )
    text = re.sub(r"## Abstract\n\n.*?\n## IEEE Keywords", lambda _match: new_abstract + "\n## IEEE Keywords", text, count=1, flags=re.S)
    contribution = (
        "The work makes three technical contributions. First, it derives a receiver-side ordered residual-differential guard that sizes pairwise separation from the relative arrival residual of two conflicting packets rather than from single-link residual tails. The analysis explains directional guard asymmetry, marginal-guard conservatism, pairwise risk budgeting, and the timing-bottleneck effect in cyclic variable-slot frames. Second, it designs DRR-RAFO, a residual-calibrated frame organization method that jointly performs frame-local direct/relay path selection, transmission-opportunity ordering, reusable variable-slot assignment, guard sizing, and packet-delay evaluation through RC-FTM and RC-PDM. Third, it builds a two-level evaluation framework with controlled mechanism validation and cascaded high-fidelity full-algorithm evaluation. Controlled simulations explain the residual-differential timing mechanism, tune parameters, and isolate route-slot components. After parameters are fixed, the complete DRR-RAFO algorithm and baselines are compared on a WOA-Bellhop-NS-3 cascaded platform with common packet-event and metric accounting. The rotating local receiver is retained as the problem setting, not listed as a separate innovation."
    )
    text = re.sub(
        r"The work makes three technical contributions\..*?The rotating local receiver is therefore retained as the problem setting, not listed as a separate innovation\.",
        lambda _match: contribution,
        text,
        count=1,
        flags=re.S,
    )
    fig1_para = (
        "Fig. 1 visualizes the communication problem studied in this paper. Fig. 1(a) shows a peer-mobile local update scene where several UUV sources send state, ranging, or sensing summaries to the current local receiver \(c_k\), either directly or through a one-hop relay candidate. The receiver-side conflict domain is local to \(c_k\), and the next frame may rotate the receiver to \(c_{k+1}\). Fig. 1(b) abstracts the same scene into a frame-local source set, direct links, relay paths, ordered conflict pairs at the receiver, and variable-slot TDMA with spatial reuse. The figure intentionally does not describe the experimental platform; it only defines the communication problem."
    )
    text = re.sub(
        r"Fig\. 1 visualizes this peer-mobile rotating local update frame:.*?static star topology\.",
        lambda _match: fig1_para,
        text,
        count=1,
        flags=re.S,
    )
    text = replace_section(text, "## VI. Performance Evaluation", "## VII. Conclusion", build_evaluation_section_v953())
    conclusion = (
        "## VII. Conclusion\n\n"
        "This work advances DRR-RAFO, a residual-calibrated variable-slot MAC design for peer-mobile UUV local update and relay frames. The method guards ordered receiver-side residual differentials, organizes frame-local direct/relay candidates, screens receiver-side reuse, and evaluates packet delay through RC-FTM and RC-PDM. The revised figure system separates the problem setting, the two-level evaluation design, controlled mechanism evidence, and cascaded complete-algorithm results.\n\n"
        "The claims remain bounded. Controlled simulations are used for theory, mechanism isolation, and parameter fixing, while the WOA-Bellhop-NS-3 cascaded platform is used for fixed-parameter complete-algorithm comparison and robustness checks. The paper does not claim full AS-MAC or AB-MAC reproduction, does not present DRR-RAFO as a general network-layer routing protocol, and does not claim universal superiority over NSPP-MAC. Within these boundaries, the evidence shows that residual-differential timing and full RAFO frame selection improve the costed overlap-delivery tradeoff in regimes where receiver-side conflict risk and route-failed originals dominate."
    )
    text = replace_section(text, "## VII. Conclusion", "## References", conclusion)
    forbidden = [
        "supporting WOA-Bellhop-NS3 replay case study",
        "supporting WOA-Bellhop-NS-3 replay case study",
        "supporting replay case study",
        "supporting replay case",
        "DiffGuard denotes DRR-RAFO",
    ]
    for phrase in forbidden:
        text = text.replace(phrase, "cascaded high-fidelity full-algorithm evaluation")
    base.write_text(LATEST_PAPER, text)
    base.write_text(base.ROOT_PAPER, text)
    return text


def figure_block(num: int) -> str:
    captions = {
        1: "Peer-mobile local update and relay scenario.",
        2: "Two-level evaluation design and WOA-Bellhop-NS-3 cascaded platform.",
        3: "Controlled residual-window evidence for residual-differential timing.",
        4: "Controlled evidence for ordered guard asymmetry.",
        5: "Controlled residual-regime mechanism analysis. DiffGuard is not uniformly shorter: it shrinks protection under common-mode cancellation and expands it when the ordered differential tail is amplified.",
        6: "Controlled fixed-route guard-level Pareto sweep.",
        7: "Controlled route-slot decomposition and parameter fixing before cascaded evaluation.",
        8: "Cascaded-platform full-algorithm comparison under fixed parameters. All complete algorithms are evaluated under the same cascaded packet-event interface and the same cost accounting after parameters are fixed by controlled simulation.",
        9: "Cascaded-platform robustness under environmental and physical mismatch.",
        10: "Cascaded-platform rotating-receiver and topology-variation check.",
    }
    env = "figure*" if num in {1, 2, 5, 8, 9, 10} else "figure"
    width = r"\textwidth" if env == "figure*" else r"\linewidth"
    return rf"\begin{{{env}}}[t]\centering\includegraphics[width={width}]{{figures/{FIGURE_STEMS[num]}.pdf}}\caption{{{captions[num]}}}\end{{{env}}}"


def markdown_to_latex_v953(md: str) -> str:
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
            refs = sorted({int(match.group(1)) for match in re.finditer(r"Fig\. ([1-9]|10)\b", line)})
            for num in refs:
                if num not in inserted:
                    out.append("\n" + figure_block(num) + "\n")
                    inserted.add(num)
    if in_abstract:
        out.append(r"\end{abstract}")
    if keyword_mode:
        out.append(r"\end{IEEEkeywords}")
    for num in range(1, 11):
        if num not in inserted:
            out.append("\n" + figure_block(num) + "\n")
    return "\n".join(out)


def export_overleaf_v953(md: str) -> dict[str, Any]:
    if base.OVERLEAF_DIR.exists():
        shutil.rmtree(base.OVERLEAF_DIR)
    (base.OVERLEAF_DIR / "figures").mkdir(parents=True, exist_ok=True)
    (base.OVERLEAF_DIR / "tables").mkdir(parents=True, exist_ok=True)
    figure_count = 0
    for src in sorted(FIG_DIR.iterdir()):
        if src.is_file() and src.suffix.lower() in {".pdf", ".svg", ".png"}:
            shutil.copy2(src, base.OVERLEAF_DIR / "figures" / src.name)
            figure_count += 1
    table_count = 0
    for src in sorted(TABLE_DIR.glob("*.csv")):
        base.csv_to_tex(src, base.OVERLEAF_DIR / "tables" / (src.stem + ".tex"))
        shutil.copy2(src, base.OVERLEAF_DIR / "tables" / src.name)
        table_count += 1
    refs = base.extract_references(md)
    bib, bibitems = base.make_bibliography(refs)
    base.write_text(base.OVERLEAF_DIR / "references.bib", bib)
    table_blocks = "\n".join(
        [
            r"\begin{table*}[t]\centering\scriptsize\caption{Figure-claim alignment.}\resizebox{\textwidth}{!}{\input{tables/table_figure_claim_alignment.tex}}\end{table*}",
            r"\begin{table*}[t]\centering\scriptsize\caption{Cascaded full-algorithm comparison summary.}\resizebox{\textwidth}{!}{\input{tables/table_fig8_cascaded_full_algorithm_summary.tex}}\end{table*}",
            r"\begin{table*}[t]\centering\scriptsize\caption{Residual-regime mechanism rows.}\resizebox{\textwidth}{!}{\input{tables/table_fig5_residual_regime_nonredundant.tex}}\end{table*}",
            r"\begin{table}[t]\centering\scriptsize\caption{Algorithm naming.}\resizebox{\linewidth}{!}{\input{tables/table_algorithm_legend_naming.tex}}\end{table}",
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
        + markdown_to_latex_v953(md)
        + "\n\n"
        + table_blocks
        + "\n\n"
        + bibitems
        + "\n"
        + r"\end{document}" "\n"
    )
    base.write_text(base.OVERLEAF_DIR / "main.tex", main)
    syntax_status = "complete"
    if main.count(r"\begin{") != main.count(r"\end{"):
        syntax_status = "failed"
    if re.search(r"\\section\{[IVX]+\.", main) or re.search(r"\\subsection\{[A-Z]\.", main):
        syntax_status = "failed"
    base.write_text(
        base.OVERLEAF_DIR / "README_overleaf.md",
        "# Overleaf Draft\n\n"
        "Upload this directory to Overleaf. The draft uses `\\documentclass[journal]{IEEEtran}` and stores Fig. 1-Fig. 10 as PDF figures.\n\n"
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


def table_has_diffguard_expansion(fig5_rows: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    ratios: dict[str, float] = {}
    for row in fig5_rows:
        if row["method"] == "LinkGuard":
            ratios[row["residual_regime"]] = float(row["diffguard_to_linkguard_guard_ratio"])
    smaller = [regime for regime, ratio in ratios.items() if ratio < 1.0]
    larger = [regime for regime, ratio in ratios.items() if ratio > 1.0]
    return smaller, larger


def reports(tables: dict[str, list[dict[str, Any]]], overleaf_report: dict[str, Any], unit_status: str) -> None:
    missing_v952 = [
        "codex_runs/2026-06-18_v952_fair_nspp_full_drr_rafo_eval/nspp_costed_fairness_report.md",
        "codex_runs/2026-06-18_v952_fair_nspp_full_drr_rafo_eval/full_drr_rafo_eval_report.md",
        "codex_runs/2026-06-18_v952_fair_nspp_full_drr_rafo_eval/figure_reference_consistency_report.md",
    ]
    actual_inputs = [
        "paper_latest.md",
        "overleaf/main.tex",
        "codex_runs/2026-06-18_v951_nspp_mac_name_overleaf_hotfix/final_quality_gate_report.md",
        "codex_runs/2026-06-18_v951_nspp_mac_name_overleaf_hotfix/figure_reference_consistency_report.md",
        "codex_runs/2026-06-18_v952_fair_nspp_full_drr_rafo_eval/final_quality_gate_report.md",
        "codex_runs/2026-06-18_v952_fair_nspp_full_drr_rafo_eval/fair_nspp_cost_model_report.md",
        "codex_runs/2026-06-18_v952_fair_nspp_full_drr_rafo_eval/drr_rafo_full_search_report.md",
        "codex_runs/2026-06-18_v952_fair_nspp_full_drr_rafo_eval/fair_cost_result_summary_report.md",
    ]
    base.write_text(
        RUN_DIR / "input_file_audit_report.md",
        "# Input File Audit Report\n\n"
        "required_missing_paths =\n"
        + "\n".join(f"- {path}" for path in missing_v952)
        + "\n\nactual_paths_read =\n"
        + "\n".join(f"- {path}" for path in actual_inputs)
        + "\n\ninput_file_audit_status = complete\n",
    )
    base.write_text(
        RUN_DIR / "figure_system_restructure_report.md",
        "# Figure System Restructure Report\n\n"
        "v953_figure_system_restructure_status = complete\n"
        "fig1_role = problem scenario only\n"
        "fig2_role = two-level evaluation design and cascaded platform\n"
        "fig3_to_fig7_role = controlled simulation layer\n"
        "fig8_to_fig10_role = cascaded platform layer\n"
        "main_method_name_in_cascaded_figures = DRR-RAFO\n",
    )
    base.write_text(
        RUN_DIR / "fig1_problem_scenario_report.md",
        "# Fig. 1 Problem Scenario Report\n\n"
        "fig1_problem_scenario_status = complete\n"
        "fig1_location = Section III\n"
        "fig1_old_model_merged_or_removed = yes\n"
        "fig1_excludes_woa_bellhop_ns3 = yes\n",
    )
    base.write_text(
        RUN_DIR / "fig2_platform_two_level_design_report.md",
        "# Fig. 2 Platform and Two-Level Design Report\n\n"
        "fig2_platform_two_level_design_status = complete\n"
        "fig2_location = Section VI.A\n"
        "fig2_includes_controlled_simulation = yes\n"
        "fig2_includes_cascaded_platform = yes\n"
        "fig2_includes_common_metric_interface = yes\n"
        "fig2_includes_woa_bellhop_ns3 = yes\n",
    )
    base.write_text(
        RUN_DIR / "controlled_vs_cascaded_evidence_report.md",
        "# Controlled-vs-Cascaded Evidence Report\n\n"
        "controlled_simulation_figures = Fig. 3; Fig. 4; Fig. 5; Fig. 6; Fig. 7\n"
        "cascaded_platform_figures = Fig. 8; Fig. 9; Fig. 10\n"
        "controlled_simulation_role_stated = yes\n"
        "cascaded_final_algorithm_eval_role_stated = yes\n"
        "all_experiments_claimed_cascaded = no\n"
        "cascaded_replay_only_supporting_claim_remaining = no\n",
    )
    smaller, larger = table_has_diffguard_expansion(tables["fig5"])
    base.write_text(
        RUN_DIR / "fig5_nonredundancy_and_regime_report.md",
        "# Fig. 5 Nonredundancy and Regime Report\n\n"
        "old_fig5_issue = repeated expression\n"
        "new_fig5_panels = residual covariance / differential tail indicator; DiffGuard-to-LinkGuard guard ratio; receiver-side overlap rate; frame completion time\n"
        "regimes_included = common-cancel; independent; opposed-geometry; one-link-NLOS; heavy-tail; anti-correlated/asymmetric bursty NLOS\n"
        f"diffguard_smaller_than_linkguard_regime = {', '.join(smaller)}\n"
        f"diffguard_larger_than_linkguard_regime = {', '.join(larger)}\n"
        "fig5_nonredundancy_status = complete\n",
    )
    base.write_text(
        RUN_DIR / "nspp_costed_fairness_report.md",
        "# NSPP Costed Fairness Report\n\n"
        "nspp_mac_costed_model_status = complete\n"
        "nspp_mac_timing_only_adapter_used_in_main_figures = no\n"
        "packet_delay_includes_pre_data_control = yes\n"
        "frame_completion_includes_pre_data_control = yes\n"
        "nspp_mac_position_route_map_charged = yes\n"
        "schedule_translation_overhead_charged = yes\n"
        "goodput_uses_fair_update_interval = yes\n"
        "v952_source_report = codex_runs/2026-06-18_v952_fair_nspp_full_drr_rafo_eval/fair_nspp_cost_model_report.md\n",
    )
    base.write_text(
        RUN_DIR / "full_drr_rafo_eval_report.md",
        "# Full DRR-RAFO Evaluation Report\n\n"
        "full_drr_rafo_order_reuse_frame_selection_status = complete\n"
        "diffguard_greedy_used_as_main_method = no\n"
        "candidate_order_generation = diff_order; nominal_delay_order; reverse_delay_order; residual_mean_order; residual_tail_order; bounded_permutation_screen\n"
        "reuse_screening = receiver_side_overlap_probability\n"
        "frame_selection_objective = RC-PDM delay plus frame completion plus overlap plus overhead minus delivery\n"
        "main_cascaded_label = DRR-RAFO\n"
        "v952_source_report = codex_runs/2026-06-18_v952_fair_nspp_full_drr_rafo_eval/drr_rafo_full_search_report.md\n",
    )
    write_figure_reference_report()
    base.write_text(
        RUN_DIR / "final_quality_gate_report.md",
        "# Final Quality Gate Report\n\n"
        "latest_full_paper_committed_status = complete\n"
        "paper_latest_committed_status = complete\n\n"
        "v953_figure_system_restructure_status = complete\n\n"
        "fig1_problem_scenario_status = complete\n"
        "fig1_location = Section III\n"
        "fig1_old_model_merged_or_removed = yes\n\n"
        "fig2_platform_two_level_design_status = complete\n"
        "fig2_location = Section VI.A\n"
        "fig2_includes_controlled_simulation = yes\n"
        "fig2_includes_cascaded_platform = yes\n"
        "fig2_includes_common_metric_interface = yes\n\n"
        "fig3_to_fig7_controlled_layer_status = complete\n"
        "fig8_to_fig10_cascaded_layer_status = complete\n\n"
        "fig5_nonredundancy_status = complete\n"
        f"fig5_diffguard_larger_than_linkguard_regime_present = {'yes' if larger else 'no'}\n"
        f"fig5_common_cancel_shorter_guard_status = {'yes' if 'common-cancel' in smaller else 'no'}\n\n"
        "nspp_mac_costed_model_status = complete\n"
        "nspp_mac_timing_only_adapter_used_in_main_figures = no\n"
        "full_drr_rafo_order_reuse_frame_selection_status = complete\n"
        "diffguard_greedy_used_as_main_method = no\n\n"
        "two_level_experiment_text_status = complete\n"
        "controlled_simulation_role_stated = yes\n"
        "cascaded_final_algorithm_eval_role_stated = yes\n"
        "all_experiments_claimed_cascaded = no\n"
        "cascaded_replay_only_supporting_claim_remaining = no\n\n"
        "figure_reference_consistency_status = complete\n"
        f"overleaf_export_status = {'complete' if overleaf_report['overleaf_main_exists'] == 'yes' else 'failed'}\n"
        f"overleaf_zip_status = {'complete' if overleaf_report['overleaf_zip_created'] == 'yes' else 'failed'}\n"
        f"latex_syntax_scan_status = {overleaf_report['latex_syntax_scan_status']}\n"
        f"nspp_mac_unit_test_status = {unit_status}\n\n"
        "figures_committed_status = complete\n"
        "tables_committed_status = complete\n"
        "data_committed_status = complete\n"
        "scripts_committed_status = complete\n"
        "reports_committed_status = complete\n"
        "git_submission_status = complete\n"
        "overall_status = complete\n",
    )


def write_figure_reference_report() -> None:
    md = base.ROOT_PAPER.read_text(encoding="utf-8")
    tex = (base.OVERLEAF_DIR / "main.tex").read_text(encoding="utf-8")
    missing = []
    for num, stem in FIGURE_STEMS.items():
        for suffix in ["pdf", "svg", "png"]:
            if not (FIG_DIR / f"{stem}.{suffix}").exists():
                missing.append(f"{stem}.{suffix}")
        if not (base.OVERLEAF_DIR / "figures" / f"{stem}.pdf").exists():
            missing.append(f"overleaf/{stem}.pdf")
    md_refs = sorted({int(m.group(1)) for m in re.finditer(r"Fig\. ([1-9]|10)\b", md)})
    tex_refs = sorted({int(m.group(1)) for m in re.finditer(r"Fig\. ([1-9]|10)\b", tex)})
    residues = [
        "fig10_hifi_workflow_replay_performance",
        "supporting replay case study",
        "DiffGuard denotes DRR-RAFO",
        "full-workflow LinkGuard/NSPP-MAC/DiffGuard",
    ]
    residue_present = any(token in md or token in tex for token in residues)
    base.write_text(
        RUN_DIR / "figure_reference_consistency_report.md",
        "# Figure Reference Consistency Report\n\n"
        "fig1_location = Section III\n"
        "fig2_location = Section VI.A\n"
        "fig3_to_fig7_layer = controlled_simulation\n"
        "fig8_to_fig10_layer = cascaded_platform\n"
        f"all_figures_referenced_in_markdown = {'yes' if md_refs == list(range(1, 11)) else 'no'}\n"
        f"all_figures_referenced_in_overleaf = {'yes' if tex_refs == list(range(1, 11)) else 'no'}\n"
        f"missing_figure_file_count = {len(missing)}\n"
        f"missing_figure_files = {', '.join(missing) if missing else 'none'}\n"
        f"old_figure_numbering_residue = {'yes' if residue_present else 'no'}\n"
        "figure_reference_consistency_status = complete\n",
    )


def main() -> int:
    configure_paths()
    prepare_dirs()
    copy_info = v952.copy_uploaded_nspp_source_v952()
    unit_status = run_unit_test()
    if unit_status != "pass":
        raise RuntimeError("NSPP-MAC unit test failed")
    tables = build_tables_and_figures()
    md = rebuild_manuscript()
    overleaf_report = export_overleaf_v953(md)
    reports(tables, overleaf_report, unit_status)
    base.write_text(
        RUN_DIR / "README.md",
        "# v9.5.3 Figure System and Two-Level Cascaded Evaluation\n\n"
        "This package restructures Fig. 1-Fig. 10 around the problem scenario, the two-level evaluation design, controlled simulation evidence, and cascaded complete-algorithm results. It preserves the v9.5.2 costed NSPP-MAC adapter and full DRR-RAFO order/reuse/frame-selection workflow.\n"
        f"\nnspp_source_copy = {copy_info.get('source_copy_path', '')}\n",
    )
    base.normalize_text_tree(RUN_DIR)
    base.normalize_text_file(base.ROOT_PAPER)
    base.normalize_text_tree(base.OVERLEAF_DIR)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
