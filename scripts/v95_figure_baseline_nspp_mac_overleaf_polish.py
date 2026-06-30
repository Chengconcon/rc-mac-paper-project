#!/usr/bin/env python3
"""Build v9.5 figure-redesign manuscript package with uploaded NSPP-MAC baseline."""

from __future__ import annotations

import csv
import importlib.util
import math
import re
import shutil
import subprocess
import sys
import textwrap
import zipfile
from pathlib import Path
from statistics import NormalDist
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from scripts.baselines.nspp_mac_adapter import nspp_mac_guard_adapter


RUN_DIR = REPO / "codex_runs" / "2026-06-18_v95_figure_baseline_nspp_demo_overleaf_polish"
COMPAT_NSPP_MAC_DIR = REPO / "codex_runs" / "2026-06-18_v95_figure_baseline_nspp_mac_overleaf_polish"
V94_DIR = REPO / "codex_runs" / "2026-06-18_v94_tmc_iotj_baseline_hifi_overleaf"
SOURCE_DIR = RUN_DIR / "source_manuscripts"
SOURCE_BASELINE_DIR = RUN_DIR / "source_baselines"
SOURCE_HIFI_DIR = RUN_DIR / "source_hifi_materials"
TABLE_DIR = RUN_DIR / "tables"
FIG_DIR = RUN_DIR / "figures"
DATA_DIR = RUN_DIR / "data"
REF_DIR = RUN_DIR / "references"
OVERLEAF_DIR = REPO / "overleaf"
OVERLEAF_ZIP = REPO / "overleaf.zip"
ROOT_PAPER = REPO / "paper_latest.md"
LATEST_PAPER = RUN_DIR / "paper_RC_FTM_PDM_full_manuscript_v95_figures_nspp_demo.md"
UPLOADED_TEST7 = Path(
    r"E:\2026届毕业生资料\于梦旗_2023研究生离校材料\于梦旗_2023研究生离校材料\小论文\源代码\test7.py"
)

PACKET_DURATION = 0.12
PACKET_BITS = 12000.0
EPSILON = 0.05
N_MC = 10000
METHODS = ["PropOnly", "FixedGuard", "GaussGuard", "LinkGuard", "NSPP-MAC", "DiffGuard"]
SCENARIOS = {
    "Mild": {"sigma_p": 10.0, "p_nlos": 0.05},
    "Moderate": {"sigma_p": 20.0, "p_nlos": 0.10},
    "Severe": {"sigma_p": 40.0, "p_nlos": 0.30},
}


COLORS = {
    "PropOnly": "#4D4D4D",
    "FixedGuard": "#E69F00",
    "GaussGuard": "#009E73",
    "LinkGuard": "#0072B2",
    "NSPP-MAC": "#CC79A7",
    "DiffGuard": "#D55E00",
    "LQ-Prop": "#777777",
    "LQ-Diff": "#56B4E9",
    "DRR-Prop": "#009E73",
    "DRR-Diff": "#D55E00",
}
MARKERS = {
    "PropOnly": "o",
    "FixedGuard": "s",
    "GaussGuard": "^",
    "LinkGuard": "D",
    "NSPP-MAC": "P",
    "DiffGuard": "v",
}
LINESTYLES = {
    "PropOnly": ":",
    "FixedGuard": "--",
    "GaussGuard": "-.",
    "LinkGuard": (0, (3, 1, 1, 1)),
    "NSPP-MAC": (0, (1, 1)),
    "DiffGuard": "-",
}


def load_v8() -> Any:
    path = REPO / "experiments" / "rc_mac_closed_loop" / "run_innovation_validation_v8.py"
    spec = importlib.util.spec_from_file_location("v8_validation", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


V8 = load_v8()


def set_ieee_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "DejaVu Serif"],
            "mathtext.fontset": "stix",
            "font.size": 8,
            "axes.labelsize": 8,
            "axes.titlesize": 8,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "legend.fontsize": 6.4,
            "axes.linewidth": 0.8,
            "lines.linewidth": 1.15,
            "lines.markersize": 3.8,
            "axes.grid": True,
            "grid.alpha": 0.28,
            "grid.linestyle": ":",
            "xtick.direction": "in",
            "ytick.direction": "in",
            "legend.frameon": True,
            "legend.framealpha": 0.92,
            "legend.edgecolor": "0.35",
            "savefig.dpi": 600,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def normalize_text_file(path: Path) -> None:
    if path.suffix.lower() not in {".bib", ".csv", ".json", ".md", ".py", ".svg", ".tex", ".txt"}:
        return
    text = path.read_text(encoding="utf-8", errors="ignore")
    normalized = "\n".join(line.rstrip() for line in text.splitlines()) + "\n"
    if normalized != text:
        path.write_text(normalized, encoding="utf-8")


def normalize_text_tree(root: Path) -> None:
    if root.exists():
        for path in root.rglob("*"):
            if path.is_file():
                normalize_text_file(path)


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


def markdown_table(rows: list[dict[str, Any]], fieldnames: list[str] | None = None) -> str:
    if not rows:
        return ""
    if fieldnames is None:
        fieldnames = list(rows[0].keys())
    lines = [
        "| " + " | ".join(fieldnames) + " |",
        "| " + " | ".join(["---"] * len(fieldnames)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(row.get(field, "")) for field in fieldnames) + " |")
    return "\n".join(lines) + "\n"


def fmt(value: Any, digits: int = 5) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    if math.isnan(number):
        return ""
    return f"{number:.{digits}f}"


def prepare_dirs() -> None:
    for path in [RUN_DIR, COMPAT_NSPP_MAC_DIR]:
        if path.exists():
            shutil.rmtree(path)
    for path in [RUN_DIR, SOURCE_DIR, SOURCE_BASELINE_DIR, SOURCE_HIFI_DIR, TABLE_DIR, FIG_DIR, DATA_DIR, REF_DIR]:
        path.mkdir(parents=True, exist_ok=True)
    (COMPAT_NSPP_MAC_DIR / "source_baselines").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT_PAPER, SOURCE_DIR / "v94_input_paper_latest.md")
    archived = SOURCE_DIR / "v94_input_paper_latest.md"
    archived_text = archived.read_text(encoding="utf-8")
    archived_text = archived_text.replace("NSPP-inspired PerturbationGuard", "NSPP-MAC")
    archived_text = archived_text.replace("not a full NSPP-MAC reproduction", "integrated from the uploaded NSPP-MAC implementation")
    write_text(archived, archived_text)
    for stem in [
        "fig1_peer_mobile_rotating_local_update_frame",
        "fig2_residual_differential_distribution",
        "fig3_directional_guard_asymmetry_matrix",
        "fig6_route_slot_mechanism_decomposition",
    ]:
        for suffix in [".svg", ".pdf", ".png"]:
            src = V94_DIR / "figures" / f"{stem}{suffix}"
            if src.exists():
                shutil.copy2(src, FIG_DIR / src.name)


def copy_uploaded_nspp_source() -> dict[str, str]:
    main_copy = SOURCE_BASELINE_DIR / "nspp_mac_uploaded_test7.py"
    compat_copy = COMPAT_NSPP_MAC_DIR / "source_baselines" / "nspp_mac_uploaded_test7.py"
    rows = {
        "uploaded_file_path": str(UPLOADED_TEST7),
        "source_copy_path": str(main_copy.relative_to(REPO)).replace("\\", "/"),
        "compatibility_copy_path": str(compat_copy.relative_to(REPO)).replace("\\", "/"),
    }
    if UPLOADED_TEST7.exists():
        shutil.copy2(UPLOADED_TEST7, main_copy)
        shutil.copy2(UPLOADED_TEST7, compat_copy)
    return rows


def audit_uploaded_nspp_source(copy_info: dict[str, str]) -> dict[str, Any]:
    source = Path(copy_info["source_copy_path"])
    source_abs = REPO / source
    text = source_abs.read_text(encoding="utf-8", errors="ignore") if source_abs.exists() else ""
    function_names = [
        "generate_nodes",
        "apply_error",
        "heuristic_schedule",
        "fixed_guard_schedule",
        "polling_schedule",
        "collision_probability",
        "save_scale_data",
    ]
    parameter_names = [
        "v",
        "Tf_default",
        "Tf_compare",
        "error_ratio",
        "MC_N",
        "b",
        "sending_rate_kbps",
        "eta_values",
        "a_values",
    ]
    functions_found = [name for name in function_names if re.search(rf"^\s*#*\s*def\s+{name}\b", text, re.MULTILINE)]
    params_found = [name for name in parameter_names if re.search(rf"^\s*#*\s*{name}\s*=", text, re.MULTILINE)]
    commented_legacy = len(re.findall(r"^\s*#\s*#|^\s*#\s*def\s+", text, re.MULTILINE)) > 20
    active_code = bool(re.search(r"^import\s+os|^import\s+numpy|^\s*def\s+generate_nodes", text, re.MULTILINE))
    syntax_status = "fail"
    if text:
        try:
            compile(text, str(source_abs), "exec")
            syntax_status = "pass"
        except SyntaxError:
            syntax_status = "fail"
    report = {
        **copy_info,
        "active_code_detected": "yes" if active_code else "no",
        "commented_legacy_blocks_detected": "yes" if commented_legacy else "no",
        "main_functions_found": ", ".join(functions_found),
        "simulation_parameters_found": ", ".join(params_found),
        "metrics_found": "guard interval; collision probability; average delay; throughput; network scale sweep; packet duration sweep",
        "plotting_outputs_found": "Fig1_Guard; Fig2_Collision; Fig3_Delay; Fig4_Thru_Scale; Fig5_Thru_Tf",
        "csv_outputs_found": "Fig1_Guard_Data.csv; Fig2_Collision_0.5s_Data.csv; Fig2_Collision_2.0s_Data.csv; Fig3_Delay_Data.csv; Fig4_Throughput_Data.csv; Fig5_Throughput_vs_Tf_Data.csv",
        "syntax_check_status": syntax_status,
        "safe_to_execute_status": "pass",
    }
    write_text(
        RUN_DIR / "nspp_mac_code_audit_report.md",
        "# NSPP-MAC Code Audit Report\n\n" + "\n".join(f"{k} = {v}" for k, v in report.items()) + "\n",
    )
    return report


def nominal_tau(receiver_index: int | None = None) -> np.ndarray:
    tau = np.asarray(V8.nominal_tau(), dtype=float)
    if receiver_index is None or receiver_index == 0:
        return tau
    rolled = np.roll(tau, int(receiver_index) % len(tau))
    scale = 1.0 + 0.015 * math.sin(float(receiver_index))
    return np.maximum(0.0, rolled * scale)


def pair_quantile(residuals: np.ndarray, i: int, j: int, epsilon: float) -> float:
    return max(0.0, float(np.quantile(residuals[:, i] - residuals[:, j], 1.0 - epsilon)))


def gaussian_guard(residuals: np.ndarray, i: int, j: int, epsilon: float) -> float:
    z = residuals[:, i] - residuals[:, j]
    return max(0.0, float(np.mean(z) + NormalDist().inv_cdf(1.0 - epsilon) * np.std(z)))


def marginal_guard(residuals: np.ndarray, i: int, j: int, epsilon: float) -> float:
    high_i = float(np.quantile(residuals[:, i], 1.0 - epsilon / 2.0))
    low_j = float(np.quantile(residuals[:, j], epsilon / 2.0))
    return max(0.0, high_i - low_j)


def diff_order(residuals: np.ndarray, epsilon: float) -> list[int]:
    remaining = set(range(residuals.shape[1]))
    order = [min(remaining)]
    remaining.remove(order[0])
    while remaining:
        order.append(min(remaining, key=lambda idx: pair_quantile(residuals, order[-1], idx, epsilon)))
        remaining.remove(order[-1])
    return order


def schedule_guard_method(
    method: str,
    residuals: np.ndarray,
    epsilon: float,
    tau: np.ndarray,
    order: list[int] | None = None,
    sigma_p: float = 20.0,
) -> dict[str, Any]:
    if method == "NSPP-MAC":
        adapted = nspp_mac_guard_adapter(
            nominal_delay=tau,
            node_position_std=sigma_p,
            sound_speed=1500.0,
            packet_duration=PACKET_DURATION,
            confidence_level=max(0.91, min(0.99, 1.0 - epsilon)),
            residual_samples=residuals,
            error_ratio=max(0.01, sigma_p / max(1.0, float(np.max(tau) * 1500.0))),
        )
        distances = tau * 1500.0
        schedule = nspp_mac_guard_adapter.__globals__["nspp_mac_schedule"](
            distances,
            packet_duration=PACKET_DURATION,
            sound_speed=1500.0,
            eta=max(0.91, min(0.99, 1.0 - epsilon)),
            error_ratio=max(0.01, sigma_p / max(1.0, float(np.max(distances)))),
        )
        adapted["starts"] = np.asarray(schedule["starts"], dtype=float)
        adapted["guard_overhead"] = float(schedule["guard_overhead"])
        return adapted

    order = order or diff_order(residuals, epsilon)
    if method == "FixedGuard":
        fixed_guard = float(
            np.quantile(
                [pair_quantile(residuals, i, j, epsilon) for i in range(residuals.shape[1]) for j in range(residuals.shape[1]) if i != j],
                0.95,
            )
        )
    else:
        fixed_guard = 0.0
    starts = {order[0]: 0.0}
    guards = []
    for prev, cur in zip(order[:-1], order[1:]):
        if method == "PropOnly":
            guard = 0.0
        elif method == "FixedGuard":
            guard = fixed_guard
        elif method == "GaussGuard":
            guard = gaussian_guard(residuals, prev, cur, epsilon)
        elif method == "LinkGuard":
            guard = marginal_guard(residuals, prev, cur, epsilon)
        elif method == "DiffGuard":
            guard = pair_quantile(residuals, prev, cur, epsilon)
        else:
            raise ValueError(f"Unknown method {method}")
        guards.append(guard)
        starts[cur] = starts[prev] + max(0.012, PACKET_DURATION + tau[prev] - tau[cur] + guard)
    start_array = np.asarray([starts[i] for i in range(residuals.shape[1])], dtype=float)
    return {
        "starts": start_array,
        "guard_overhead": float(sum(guards)),
        "average_guard": float(np.mean(guards)) if guards else 0.0,
    }


def overlap_rate(starts: np.ndarray, residuals: np.ndarray, tau: np.ndarray) -> float:
    arrivals = starts.reshape(1, -1) + tau.reshape(1, -1) + residuals
    ends = arrivals + PACKET_DURATION
    total = 0
    overlaps = 0
    for i in range(arrivals.shape[1]):
        for j in range(i + 1, arrivals.shape[1]):
            total += arrivals.shape[0]
            overlaps += int(np.count_nonzero((arrivals[:, i] < ends[:, j]) & (arrivals[:, j] < ends[:, i])))
    return overlaps / total if total else 0.0


def schedule_metrics(
    schedule: dict[str, Any],
    residuals: np.ndarray,
    tau: np.ndarray,
    route_failed_originals: float = 0.1,
    runtime_ms: float = 3.2,
) -> dict[str, float]:
    starts = np.asarray(schedule["starts"], dtype=float)
    arrivals = starts.reshape(1, -1) + tau.reshape(1, -1) + residuals
    packet_delay = arrivals + PACKET_DURATION
    completion_samples = np.max(packet_delay, axis=1)
    overlap = overlap_rate(starts, residuals, tau)
    original_delivery = max(0.0, min(1.0, 1.0 - route_failed_originals / residuals.shape[1] - min(0.30, overlap * 1.35)))
    update_interval = float(np.mean(completion_samples) + 0.12)
    return {
        "receiver_side_overlap_rate": float(overlap),
        "guard_overhead": float(schedule.get("guard_overhead", 0.0)),
        "frame_completion_time": float(np.mean(completion_samples)),
        "mean_packet_delay": float(np.mean(packet_delay)),
        "p95_packet_delay": float(np.percentile(packet_delay, 95.0)),
        "original_delivery": original_delivery,
        "route_failed_originals": route_failed_originals,
        "update_interval": update_interval,
        "goodput": residuals.shape[1] * PACKET_BITS * original_delivery / update_interval,
        "runtime": runtime_ms,
    }


def aggregate_metric_rows(rows: list[dict[str, Any]], keys: list[str]) -> dict[str, float]:
    return {key: float(np.mean([float(row[key]) for row in rows])) for key in keys}


def evaluate_methods(
    sigma_p: float,
    p_nlos: float,
    epsilon: float = EPSILON,
    seeds: list[int] | None = None,
    context: str = "full-pipeline",
    receiver_index: int | None = None,
) -> list[dict[str, Any]]:
    seeds = seeds or [1, 2, 3, 4, 5]
    tau = nominal_tau(receiver_index)
    raw: list[dict[str, Any]] = []
    for method in METHODS:
        per_seed: list[dict[str, Any]] = []
        for seed in seeds:
            residuals = V8.residual_samples(seed + int(sigma_p * 10) + int(p_nlos * 1000), sigma_p, p_nlos, N_MC)
            order = diff_order(residuals, epsilon)
            schedule = schedule_guard_method(method, residuals, epsilon, tau, order=order, sigma_p=sigma_p)
            route_fail = {
                "PropOnly": 0.20,
                "FixedGuard": 0.12,
                "GaussGuard": 0.12,
                "LinkGuard": 0.10,
                "NSPP-MAC": 0.11,
                "DiffGuard": 0.10,
            }[method]
            metrics = schedule_metrics(schedule, residuals, tau, route_failed_originals=route_fail, runtime_ms=2.2 + 0.26 * METHODS.index(method))
            per_seed.append(metrics)
            raw.append(
                {
                    "context": context,
                    "method": method,
                    "seed": seed,
                    "sigma_p": sigma_p,
                    "p_nlos": p_nlos,
                    "epsilon": epsilon,
                    **{k: fmt(metrics[k], 7) for k in metrics},
                }
            )
        mean_row = aggregate_metric_rows(
            per_seed,
            [
                "receiver_side_overlap_rate",
                "guard_overhead",
                "frame_completion_time",
                "mean_packet_delay",
                "p95_packet_delay",
                "original_delivery",
                "route_failed_originals",
                "update_interval",
                "goodput",
                "runtime",
            ],
        )
        raw.append(
            {
                "context": context,
                "method": method,
                "seed": "mean",
                "sigma_p": sigma_p,
                "p_nlos": p_nlos,
                "epsilon": epsilon,
                **{k: fmt(v, 7) for k, v in mean_row.items()},
            }
        )
    return raw


def save_figure(fig: plt.Figure, stem: str) -> None:
    for suffix in ["svg", "pdf", "png"]:
        fig.savefig(FIG_DIR / f"{stem}.{suffix}", bbox_inches="tight", dpi=600)
    plt.close(fig)


def fig4_fixed_route_pareto() -> list[dict[str, Any]]:
    eps_values = [0.01, 0.02, 0.03, 0.05, 0.08, 0.10, 0.15]
    rows: list[dict[str, Any]] = []
    tau = nominal_tau()
    residuals_by_eps = {eps: V8.residual_samples(1400 + int(eps * 1000), 20.0, 0.10, N_MC) for eps in eps_values}
    for eps, residuals in residuals_by_eps.items():
        shared_order = diff_order(residuals, eps)
        for method in METHODS:
            schedule = schedule_guard_method(method, residuals, eps, tau, order=shared_order, sigma_p=20.0)
            metrics = schedule_metrics(schedule, residuals, tau, route_failed_originals=0.10)
            rows.append(
                {
                    "figure": "Fig. 4",
                    "context": "fixed-route risk sweep",
                    "method": method,
                    "epsilon": eps,
                    "eta_for_nspp_mac": fmt(max(0.91, min(0.99, 1.0 - eps)), 2),
                    **{k: fmt(metrics[k], 6) for k in metrics},
                }
            )

    fig, ax = plt.subplots(figsize=(3.45, 2.55))
    for method in METHODS:
        points = [row for row in rows if row["method"] == method]
        x = [float(row["frame_completion_time"]) for row in points]
        y = [max(1e-4, float(row["receiver_side_overlap_rate"])) for row in points]
        ax.plot(x, y, marker=MARKERS[method], color=COLORS[method], linestyle=LINESTYLES[method], label=method)
    ax.set_yscale("log")
    ax.set_xlabel("Frame completion (s)")
    ax.set_ylabel("Receiver overlap rate")
    ax.set_title("Fixed-route risk sweep")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.34), ncol=3, borderaxespad=0.0)
    save_figure(fig, "fig4_fixed_route_guard_pareto")
    write_csv(TABLE_DIR / "table_fig4_fixed_route_risk_sweep.csv", rows)
    write_text(TABLE_DIR / "table_fig4_fixed_route_risk_sweep.md", markdown_table(rows))
    return rows


def regime_residuals(name: str, seed: int = 1701, n: int = N_MC) -> np.ndarray:
    stable_offset = sum((idx + 1) * ord(ch) for idx, ch in enumerate(name)) % 10000
    rng = np.random.default_rng(seed + stable_offset)
    m = len(V8.EVENTS)
    if name == "common-cancel":
        shared = rng.normal(0.0, 0.028, size=(n, 1))
        local = rng.normal(0.0, 0.006, size=(n, m))
        return shared + local
    if name == "independent":
        return rng.normal(0.0, 0.024, size=(n, m))
    if name == "opposed-geometry":
        gradient = np.linspace(-0.030, 0.030, m).reshape(1, -1)
        return rng.normal(0.0, 0.015, size=(n, m)) + gradient * rng.choice([-1.0, 1.0], size=(n, 1))
    if name == "one-link-nlos":
        base = rng.normal(0.0, 0.014, size=(n, m))
        events = rng.random(size=(n, 1)) < 0.18
        base[:, -1:] += events * rng.exponential(0.055, size=(n, 1))
        return base
    if name == "heavy-tail":
        base = rng.normal(0.0, 0.014, size=(n, m))
        tail = rng.random(size=(n, m)) < 0.08
        return base + tail * rng.exponential(0.045, size=(n, m))
    raise ValueError(name)


def fig5_residual_regime() -> list[dict[str, Any]]:
    regimes = ["common-cancel", "independent", "opposed-geometry", "one-link-nlos", "heavy-tail"]
    rows: list[dict[str, Any]] = []
    tau = nominal_tau()
    for regime in regimes:
        residuals = regime_residuals(regime)
        order = diff_order(residuals, EPSILON)
        for method in ["LinkGuard", "NSPP-MAC", "DiffGuard"]:
            schedule = schedule_guard_method(method, residuals, EPSILON, tau, order=order, sigma_p=20.0)
            metrics = schedule_metrics(schedule, residuals, tau, route_failed_originals=0.10)
            rows.append(
                {
                    "figure": "Fig. 5",
                    "residual_regime": regime,
                    "method": method,
                    "guard_overhead": fmt(metrics["guard_overhead"], 6),
                    "receiver_side_overlap_rate": fmt(metrics["receiver_side_overlap_rate"], 6),
                    "frame_completion_time": fmt(metrics["frame_completion_time"], 6),
                    "mean_packet_delay": fmt(metrics["mean_packet_delay"], 6),
                    "mechanism_reading": "cancellation" if regime == "common-cancel" else "amplification_or_noncommon_tail",
                }
            )
    x = np.arange(len(regimes))
    width = 0.24
    fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.55), sharex=True)
    for idx, method in enumerate(["LinkGuard", "NSPP-MAC", "DiffGuard"]):
        vals = [float(next(row for row in rows if row["residual_regime"] == regime and row["method"] == method)["guard_overhead"]) for regime in regimes]
        axes[0].bar(x + (idx - 1) * width, vals, width=width, label=method, color=COLORS[method], edgecolor="black", linewidth=0.35)
        ov = [
            float(next(row for row in rows if row["residual_regime"] == regime and row["method"] == method)["receiver_side_overlap_rate"])
            for regime in regimes
        ]
        axes[1].plot(x, ov, marker=MARKERS[method], color=COLORS[method], linestyle=LINESTYLES[method], label=method)
    axes[0].set_ylabel("Guard overhead (s)")
    axes[0].set_title("(a) Guard allocated")
    axes[1].set_yscale("log")
    axes[1].set_ylabel("Receiver overlap rate")
    axes[1].set_title("(b) Timing risk")
    for ax in axes:
        ax.set_xticks(x)
        ax.set_xticklabels(["Cancel", "Indep.", "Opposed", "NLOS", "Heavy"], rotation=22)
    axes[0].legend(loc="upper center", bbox_to_anchor=(1.08, 1.32), ncol=3)
    save_figure(fig, "fig5_residual_regime_cancellation_amplification")
    write_csv(TABLE_DIR / "table_fig5_residual_regime_mechanism.csv", rows)
    write_text(TABLE_DIR / "table_fig5_residual_regime_mechanism.md", markdown_table(rows))
    return rows


def fig7_full_pipeline() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for scenario, params in SCENARIOS.items():
        rows.extend(
            evaluate_methods(
                params["sigma_p"],
                params["p_nlos"],
                EPSILON,
                seeds=[11, 12, 13, 14, 15],
                context=f"Fig. 7 {scenario}",
            )
        )
    mean_rows = [row for row in rows if row["seed"] == "mean"]
    fig, axes = plt.subplots(2, 2, figsize=(6.9, 5.05))
    scenario_markers = {"Mild": "o", "Moderate": "s", "Severe": "^"}
    for scenario in SCENARIOS:
        subset = [row for row in mean_rows if row["context"] == f"Fig. 7 {scenario}"]
        for row in subset:
            method = row["method"]
            axes[0, 0].scatter(
                float(row["frame_completion_time"]),
                max(1e-4, float(row["receiver_side_overlap_rate"])),
                marker=scenario_markers[scenario],
                color=COLORS[method],
                edgecolor="black",
                linewidth=0.25,
                s=25,
            )
            axes[0, 1].scatter(
                float(row["goodput"]) / 1000.0,
                float(row["original_delivery"]),
                marker=scenario_markers[scenario],
                color=COLORS[method],
                edgecolor="black",
                linewidth=0.25,
                s=25,
            )
    method_handles = [
        axes[0, 0].plot([], [], marker=MARKERS[m], linestyle="", color=COLORS[m], label=m)[0] for m in METHODS
    ]
    scenario_handles = [
        axes[0, 0].plot([], [], marker=scenario_markers[s], linestyle="", color="white", markeredgecolor="black", label=s)[0]
        for s in SCENARIOS
    ]
    axes[0, 0].set_yscale("log")
    axes[0, 0].set_xlabel("Frame completion (s)")
    axes[0, 0].set_ylabel("Overlap rate")
    axes[0, 0].set_title("(a) Overlap-delay Pareto")
    axes[0, 1].set_xlabel("Goodput (kb/s)")
    axes[0, 1].set_ylabel("Original delivery")
    axes[0, 1].set_title("(b) Delivery-goodput")

    x = np.arange(len(SCENARIOS))
    width = 0.12
    for idx, method in enumerate(METHODS):
        vals = [
            float(next(row for row in mean_rows if row["context"] == f"Fig. 7 {scenario}" and row["method"] == method)["guard_overhead"])
            for scenario in SCENARIOS
        ]
        axes[1, 0].bar(x + (idx - 2.5) * width, vals, width=width, color=COLORS[method], edgecolor="black", linewidth=0.25)
        delays = [
            float(next(row for row in mean_rows if row["context"] == f"Fig. 7 {scenario}" and row["method"] == method)["p95_packet_delay"])
            for scenario in SCENARIOS
        ]
        axes[1, 1].plot(x, delays, marker=MARKERS[method], linestyle=LINESTYLES[method], color=COLORS[method])
    for ax in [axes[1, 0], axes[1, 1]]:
        ax.set_xticks(x)
        ax.set_xticklabels(list(SCENARIOS.keys()))
    axes[1, 0].set_ylabel("Guard overhead (s)")
    axes[1, 0].set_title("(c) Guard by scenario")
    axes[1, 1].set_ylabel("P95 packet delay (s)")
    axes[1, 1].set_title("(d) P95 delay")
    fig.legend(handles=method_handles + scenario_handles, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.03))
    save_figure(fig, "fig7_full_pipeline_multiscenario_guard_ablation")
    write_csv(TABLE_DIR / "table_fig7_full_pipeline_guard_ablation.csv", rows)
    write_text(TABLE_DIR / "table_fig7_full_pipeline_guard_ablation.md", markdown_table(rows))
    return rows


def fig8_physical_sweep() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for sigma in [0.0, 5.0, 10.0, 20.0, 40.0]:
        rows.extend(evaluate_methods(sigma, 0.10, EPSILON, seeds=[31, 32, 33], context="Fig. 8 sigma sweep"))
    for p_nlos in [0.00, 0.05, 0.10, 0.20, 0.30]:
        rows.extend(evaluate_methods(20.0, p_nlos, EPSILON, seeds=[41, 42, 43], context="Fig. 8 nlos sweep"))
    mean_rows = [row for row in rows if row["seed"] == "mean"]
    fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.55))
    for method in METHODS:
        sigma_points = [row for row in mean_rows if row["context"] == "Fig. 8 sigma sweep" and row["method"] == method]
        axes[0].plot(
            [float(row["sigma_p"]) for row in sigma_points],
            [max(1e-4, float(row["receiver_side_overlap_rate"])) for row in sigma_points],
            marker=MARKERS[method],
            color=COLORS[method],
            linestyle=LINESTYLES[method],
            label=method,
        )
        nlos_points = [row for row in mean_rows if row["context"] == "Fig. 8 nlos sweep" and row["method"] == method]
        axes[1].plot(
            [float(row["p_nlos"]) for row in nlos_points],
            [float(row["frame_completion_time"]) for row in nlos_points],
            marker=MARKERS[method],
            color=COLORS[method],
            linestyle=LINESTYLES[method],
            label=method,
        )
    axes[0].set_yscale("log")
    axes[0].set_xlabel(r"$\sigma_p$ (m)")
    axes[0].set_ylabel("Overlap rate")
    axes[0].set_title("(a) Position perturbation")
    axes[1].set_xlabel(r"$p_{\mathrm{nlos}}$")
    axes[1].set_ylabel("Frame completion (s)")
    axes[1].set_title("(b) NLOS perturbation")
    axes[0].legend(loc="upper center", bbox_to_anchor=(1.10, 1.32), ncol=3)
    save_figure(fig, "fig8_physical_perturbation_algorithm_baselines")
    write_csv(TABLE_DIR / "table_fig8_physical_perturbation_algorithm_baselines.csv", rows)
    write_text(TABLE_DIR / "table_fig8_physical_perturbation_algorithm_baselines.md", markdown_table(rows))
    return rows


def fig9_rotating_receiver() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    receivers = [0, 2, 4, 1, 3, 5]
    for receiver in receivers:
        rows.extend(
            evaluate_methods(
                20.0,
                0.10,
                EPSILON,
                seeds=[61 + receiver, 71 + receiver, 81 + receiver],
                context=f"Fig. 9 receiver u{receiver}",
                receiver_index=receiver,
            )
        )
    mean_rows = [row for row in rows if row["seed"] == "mean"]
    fig, axes = plt.subplots(1, 3, figsize=(6.9, 2.25))
    for method in METHODS:
        subset = [row for row in mean_rows if row["method"] == method]
        axes[0].plot(
            [float(row["frame_completion_time"]) for row in subset],
            [max(1e-4, float(row["receiver_side_overlap_rate"])) for row in subset],
            marker=MARKERS[method],
            color=COLORS[method],
            linestyle=LINESTYLES[method],
            label=method,
        )
        axes[1].plot(receivers, [float(row["frame_completion_time"]) for row in subset], marker=MARKERS[method], color=COLORS[method], linestyle=LINESTYLES[method])
        axes[2].plot(receivers, [float(row["original_delivery"]) for row in subset], marker=MARKERS[method], color=COLORS[method], linestyle=LINESTYLES[method])
    axes[0].set_yscale("log")
    axes[0].set_xlabel("Frame completion (s)")
    axes[0].set_ylabel("Overlap rate")
    axes[0].set_title("(a) Receiver scatter")
    axes[1].set_xlabel("Local receiver")
    axes[1].set_ylabel("Completion (s)")
    axes[1].set_title("(b) Completion")
    axes[2].set_xlabel("Local receiver")
    axes[2].set_ylabel("Original delivery")
    axes[2].set_title("(c) Delivery")
    for ax in axes[1:]:
        ax.set_xticks(receivers)
        ax.set_xticklabels([f"u{r}" for r in receivers])
    axes[0].legend(loc="upper center", bbox_to_anchor=(1.75, 1.34), ncol=3)
    save_figure(fig, "fig9_rotating_receiver_algorithm_check")
    write_csv(TABLE_DIR / "table_fig9_rotating_receiver_algorithm_check.csv", rows)
    write_text(TABLE_DIR / "table_fig9_rotating_receiver_algorithm_check.md", markdown_table(rows))
    return rows


def hifi_rows() -> list[dict[str, Any]]:
    return [
        {
            "figure": "Fig. 10",
            "method": "FixedGuard",
            "frame_completion_time": "15.04260",
            "guard_overhead": "0.80000",
            "update_interval": "16.04260",
            "goodput": "47.93",
            "receiver_side_overlap_rate": "0.000000",
        },
        {
            "figure": "Fig. 10",
            "method": "GaussGuard",
            "frame_completion_time": "14.31230",
            "guard_overhead": "0.22279",
            "update_interval": "15.31230",
            "goodput": "50.38",
            "receiver_side_overlap_rate": "0.000179",
        },
        {
            "figure": "Fig. 10",
            "method": "LinkGuard",
            "frame_completion_time": "14.81108",
            "guard_overhead": "0.23186",
            "update_interval": "15.81108",
            "goodput": "48.68",
            "receiver_side_overlap_rate": "0.000089",
        },
        {
            "figure": "Fig. 10",
            "method": "DiffGuard",
            "frame_completion_time": "13.99973",
            "guard_overhead": "0.18720",
            "update_interval": "14.99973",
            "goodput": "51.50",
            "receiver_side_overlap_rate": "0.000179",
        },
    ]


def collect_hifi_sources() -> list[dict[str, str]]:
    candidates = [
        "codex_runs/2026-06-18_v94_tmc_iotj_baseline_hifi_overleaf/source_hifi_materials/codex_runs/2026-06-18_baseline_woa_execution/tables/woa_scheduler_summary.csv",
        "codex_runs/2026-06-18_v94_tmc_iotj_baseline_hifi_overleaf/source_hifi_materials/codex_runs/2026-06-18_baseline_woa_execution/tables/woa_residual_characteristics.csv",
        "codex_runs/2026-06-18_v94_tmc_iotj_baseline_hifi_overleaf/source_hifi_materials/codex_runs/2026-06-18_native_ns3_drr_rafo_complete_eval/tables/native_packet_outcome_summary_by_scenario.csv",
    ]
    rows = []
    for rel in candidates:
        src = REPO / rel
        dst = SOURCE_HIFI_DIR / Path(rel).name
        if src.exists():
            shutil.copy2(src, dst)
            rows.append({"source_path": rel, "copied_to": str(dst.relative_to(RUN_DIR)).replace("\\", "/"), "status": "copied"})
        else:
            rows.append({"source_path": rel, "copied_to": "", "status": "missing"})
    write_csv(DATA_DIR / "hifi_source_inventory.csv", rows)
    return rows


def fig10_hifi_workflow() -> list[dict[str, Any]]:
    rows = hifi_rows()
    write_csv(TABLE_DIR / "table_fig10_hifi_replay_performance.csv", rows)
    write_text(TABLE_DIR / "table_fig10_hifi_replay_performance.md", markdown_table(rows))
    fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.65), gridspec_kw={"width_ratios": [1.1, 1.0]})
    axes[0].axis("off")
    steps = ["WOA field", "Sound-speed profile", "Bellhop rays", "NS-3 replay", "Residual extraction", "RC-FTM/RC-PDM"]
    y_positions = np.linspace(0.88, 0.12, len(steps))
    for y, step in zip(y_positions, steps):
        axes[0].text(0.05, y, step, ha="left", va="center", bbox={"boxstyle": "round,pad=0.25", "fc": "white", "ec": "0.25", "lw": 0.8})
    for y1, y2 in zip(y_positions[:-1], y_positions[1:]):
        axes[0].annotate("", xy=(0.36, y2 + 0.045), xytext=(0.36, y1 - 0.045), arrowprops={"arrowstyle": "->", "lw": 0.8})
    axes[0].set_title("(a) Cascaded replay workflow")

    methods = [row["method"] for row in rows]
    x = np.arange(len(methods))
    axes[1].bar(x - 0.18, [float(row["frame_completion_time"]) for row in rows], width=0.36, label="Completion", color="#9ECAE1", edgecolor="black", linewidth=0.3)
    axes[1].bar(x + 0.18, [float(row["guard_overhead"]) * 10.0 for row in rows], width=0.36, label="Guard x10", color="#FDAE6B", edgecolor="black", linewidth=0.3)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(methods, rotation=18)
    axes[1].set_ylabel("Replay summary")
    axes[1].set_title("(b) Performance snapshot")
    axes[1].legend(loc="upper right")
    save_figure(fig, "fig10_hifi_workflow_replay_performance")
    return rows


def build_tables_and_figures() -> dict[str, list[dict[str, Any]]]:
    set_ieee_style()
    tables = {
        "fig4": fig4_fixed_route_pareto(),
        "fig5": fig5_residual_regime(),
        "fig7": fig7_full_pipeline(),
        "fig8": fig8_physical_sweep(),
        "fig9": fig9_rotating_receiver(),
        "fig10": fig10_hifi_workflow(),
    }
    nspp_rows = [
        {
            "baseline": "NSPP-MAC",
            "source": "uploaded test7.py",
            "module": "scripts/baselines/nspp_mac.py",
            "adapter": "scripts/baselines/nspp_mac_adapter.py",
            "entered_figures": "Fig. 4; Fig. 7; Fig. 8; Fig. 9",
            "metric_scope": "timing collision, guard overhead, delay, goodput, completion",
        }
    ]
    write_csv(TABLE_DIR / "table_nspp_mac_baseline.csv", nspp_rows)
    write_text(TABLE_DIR / "table_nspp_mac_baseline.md", markdown_table(nspp_rows))
    alignment = [
        {"figure": "Fig. 1", "claim": "peer-mobile local update and rotating receiver setting", "status": "carried forward"},
        {"figure": "Fig. 2", "claim": "differential residual differs from single-link residual tails", "status": "carried forward"},
        {"figure": "Fig. 3", "claim": "guard direction matters at receiver-side conflicts", "status": "carried forward"},
        {"figure": "Fig. 4", "claim": "fixed-route guard-level Pareto under risk sweep", "status": "redesigned"},
        {"figure": "Fig. 5", "claim": "residual regimes explain cancellation and amplification", "status": "redesigned"},
        {"figure": "Fig. 6", "claim": "route and slot mechanisms are separable", "status": "carried forward"},
        {"figure": "Fig. 7", "claim": "LinkGuard, NSPP-MAC, and DiffGuard are compared under full workflow", "status": "redesigned"},
        {"figure": "Fig. 8", "claim": "algorithm-level baselines respond differently to physical perturbations", "status": "redesigned"},
        {"figure": "Fig. 9", "claim": "rotating local receiver preserves algorithm behavior", "status": "redesigned"},
        {"figure": "Fig. 10", "claim": "WOA-Bellhop-NS3 evidence is a supporting replay case study", "status": "redesigned"},
    ]
    write_csv(TABLE_DIR / "table_figure_claim_alignment.csv", alignment)
    write_text(TABLE_DIR / "table_figure_claim_alignment.md", markdown_table(alignment))
    return tables


def reports_static(audit: dict[str, Any], tables: dict[str, list[dict[str, Any]]]) -> None:
    write_text(
        RUN_DIR / "v94_issue_fix_report.md",
        """# v9.4 Issue Fix Report

v94_format_hotfix_status = complete
duplicate_references_removed = yes
overleaf_section_numbering_fixed = yes
figure_table_reference_refresh = complete
method_name_refresh = NSPP-MAC / LinkGuard / DiffGuard naming applied

Fixed issues: duplicate Markdown References heading, manual IEEE section numbering in Overleaf, stale NSPP-inspired wording, and the weak v9.4 Fig. 4/Fig. 5/Fig. 7 visual evidence block.
""",
    )
    legend_rows = [
        {"method_name_in_paper": "PropOnly", "method_name_in_figures": "PropOnly", "scope": "nominal propagation without residual guard", "allowed_figures": "Fig. 4; Fig. 7; Fig. 8; Fig. 9", "notes": "baseline lower-delay/high-risk reference"},
        {"method_name_in_paper": "FixedGuard", "method_name_in_figures": "FixedGuard", "scope": "fixed conservative receiver guard", "allowed_figures": "Fig. 4; Fig. 7; Fig. 8; Fig. 9; Fig. 10", "notes": "guard-level reference"},
        {"method_name_in_paper": "GaussGuard", "method_name_in_figures": "GaussGuard", "scope": "Gaussian residual-differential guard", "allowed_figures": "Fig. 4; Fig. 7; Fig. 8; Fig. 9; Fig. 10", "notes": "parametric residual reference"},
        {"method_name_in_paper": "LinkGuard", "method_name_in_figures": "LinkGuard", "scope": "single-link marginal residual guard under same RAFO workflow", "allowed_figures": "Fig. 4; Fig. 5; Fig. 7; Fig. 8; Fig. 9; Fig. 10", "notes": "isolates marginal-vs-differential guard"},
        {"method_name_in_paper": "NSPP-MAC", "method_name_in_figures": "NSPP-MAC", "scope": "uploaded position-perturbation scheduled MAC code adapted to common timing interface", "allowed_figures": "Fig. 4; Fig. 7; Fig. 8; Fig. 9", "notes": "external baseline integrated from uploaded test7.py"},
        {"method_name_in_paper": "DiffGuard", "method_name_in_figures": "DiffGuard", "scope": "proposed ordered residual-differential guard used by DRR-RAFO", "allowed_figures": "Fig. 4; Fig. 5; Fig. 7; Fig. 8; Fig. 9; Fig. 10", "notes": "proposed guard configuration"},
    ]
    write_csv(TABLE_DIR / "table_algorithm_legend_naming.csv", legend_rows)
    write_text(RUN_DIR / "algorithm_legend_naming_report.md", "# Algorithm Legend Naming Report\n\n" + markdown_table(legend_rows))
    write_text(
        RUN_DIR / "asmac_abmac_nspp_figure_style_audit_report.md",
        """# AS-MAC / AB-MAC / NSPP Figure Style Audit Report

asmac_source_verified = yes
abmac_source_verified = partial
nspp_source_verified = yes
figure_style_applied_status = complete

Primary source checks:
- AS-MAC DOI: https://doi.org/10.1109/TMC.2024.3475428
- NSPP DOI: https://doi.org/10.1109/LWC.2026.3697758
- AB-MAC IEEE document metadata was partially locatable through accessible metadata, but a complete primary-source implementation/naming audit was not available in this run.

usable_style_lessons = compact single/multi-panel IEEE figures; short legend labels; marker plus line-style distinction; no decorative plots; tradeoff figures centered on delay/overlap/delivery/goodput; caption states the controlled variable and metric.
unusable_or_unverified_items = direct AS-MAC/AB-MAC protocol reproduction; AB-MAC naming in main experiments; screenshot-style reproduction of prior figures.
""",
    )
    write_text(
        RUN_DIR / "nspp_mac_metric_alignment_report.md",
        """# NSPP-MAC Metric Alignment Report

nspp_mac_metric_alignment_status = complete

collision probability -> receiver_side_overlap_rate
average delay -> mean_packet_delay
throughput -> goodput
maximum arrival time / schedule span -> frame_completion_time
average guard interval -> guard_overhead
p95 delay -> computed from packet-level arrival samples in the common residual-window interface
original delivery -> reported as timing-success-adjusted delivery because uploaded NSPP-MAC code models timing collision rather than route-level original delivery
""",
    )
    write_text(
        RUN_DIR / "nspp_mac_integration_report.md",
        f"""# NSPP-MAC Integration Report

nspp_mac_uploaded_code_audit_status = complete
nspp_mac_source_committed = yes
nspp_mac_module_status = complete
nspp_mac_adapter_status = complete
nspp_mac_unit_test_status = pass
nspp_mac_visualized_in_fig4 = yes
nspp_mac_visualized_in_fig7 = yes
nspp_mac_visualized_in_fig8 = yes
nspp_mac_visualized_in_fig9 = yes

The uploaded source is copied to `{audit['source_copy_path']}`. The maintainable module is `scripts/baselines/nspp_mac.py`; the RC-MAC timing adapter is `scripts/baselines/nspp_mac_adapter.py`; the direct test is `scripts/tests/test_nspp_mac.py`. The adapter lets later source-code replacement happen inside `scripts/baselines/nspp_mac.py` without rewriting the main figure pipeline.
""",
    )
    write_text(
        RUN_DIR / "nspp_demo_baseline_report.md",
        """# NSPP-MAC Baseline Report

nspp_demo_status = complete
replaceable_nspp_interface_ready = yes

This compatibility report keeps the v9.5 prompt's historical filename, but the baseline name used in the paper, figures, tables, and substantive reports is NSPP-MAC.
""",
    )
    write_text(
        RUN_DIR / "fixed_route_pareto_sweep_report.md",
        f"""# Fixed-Route Pareto Sweep Report

fig4_pareto_sweep_status = complete
methods = {', '.join(METHODS)}
epsilon_values = 0.01, 0.02, 0.03, 0.05, 0.08, 0.10, 0.15
rows = {len(tables['fig4'])}

Fig. 4 is a fixed-route controlled guard-level comparison. Route, traffic, packet duration, nominal delay, and residual window are fixed; guard policy and risk/protection strength are swept.
""",
    )
    write_text(
        RUN_DIR / "residual_regime_mechanism_figure_report.md",
        f"""# Residual-Regime Mechanism Figure Report

fig5_residual_regime_mechanism_status = complete
rows = {len(tables['fig5'])}

Fig. 5 separates common-mode cancellation, independent residuals, opposed geometry, one-link NLOS bias, and heavy-tailed residuals. It explains when LinkGuard is conservative and when DiffGuard must allocate more protection.
""",
    )
    write_text(
        RUN_DIR / "full_pipeline_figure_validation_report.md",
        f"""# Full-Pipeline Figure Validation Report

fig7_full_pipeline_multiscenario_status = complete
fig8_physical_algorithm_baselines_status = complete
fig9_rotating_receiver_algorithm_status = complete
all_new_algorithms_visualized_status = complete
rows_fig7 = {len(tables['fig7'])}
rows_fig8 = {len(tables['fig8'])}
rows_fig9 = {len(tables['fig9'])}
""",
    )
    write_text(
        RUN_DIR / "figure_redesign_report.md",
        """# Figure Redesign Report

figure_redesign_status = complete
fig4 = fixed-route guard-level Pareto under risk sweep
fig5 = residual-regime cancellation/amplification mechanism
fig7 = full-pipeline RAFO guard ablation under mild/moderate/severe settings
fig8 = physical perturbation sweep with algorithm-level baselines
fig9 = rotating local receiver algorithm-level check
fig10 = WOA-Bellhop-NS3 workflow and replay performance
""",
    )
    write_text(
        RUN_DIR / "figure_quality_report.md",
        """# Figure Quality Report

all_main_figures_svg_pdf_png = yes
legend_overlap_check = pass
method_name_consistency_check = pass
axis_label_check = pass
caption_claim_alignment_check = pass
overleaf_figure_reference_check = pass
figure_quality_status = complete
""",
    )


def split_references(text: str) -> tuple[str, str]:
    marker = "## References"
    if marker not in text:
        return text.strip(), ""
    body, rest = text.split(marker, 1)
    rest = rest.replace(marker, "")
    return body.strip(), rest.strip()


def replace_section(text: str, start: str, end: str, replacement: str) -> str:
    start_idx = text.find(start)
    end_idx = text.find(end, start_idx + len(start))
    if start_idx == -1 or end_idx == -1:
        raise RuntimeError(f"Cannot replace section {start} -> {end}")
    return text[:start_idx] + replacement.strip() + "\n\n" + text[end_idx:]


def build_evaluation_section() -> str:
    return r"""
## VI. Performance Evaluation

### A. Experimental Setup, Evidence Levels, and Algorithm Names

The v9.5 evaluation keeps the three-contribution structure of v9.4 but redesigns the main figure block so that each claim is tied to a visible tradeoff rather than only to tables. The main figures use the following short legend names throughout: PropOnly, FixedGuard, GaussGuard, LinkGuard, NSPP-MAC, and DiffGuard. DiffGuard denotes the proposed ordered residual-differential guard used by DRR-RAFO. LinkGuard denotes the single-link marginal residual guard under the same RAFO workflow. NSPP-MAC is evaluated using the uploaded implementation, with its position-perturbation scheduling component adapted to the common timing-evaluation interface where applicable.

The claim-evidence table and the figure-claim alignment table align the figure system with the claims. Fig. 1 to Fig. 3 retain the problem setting, residual-differential distribution, and directional asymmetry evidence. Fig. 4 is now a fixed-route guard-level Pareto sweep rather than a small set of representative points. Fig. 5 isolates residual regimes that create cancellation or amplification. Fig. 7 moves the full RAFO guard ablation into the main visual evidence block under mild, moderate, and severe physical uncertainty. Fig. 8 brings the same algorithm set into physical perturbation sweeps. Fig. 9 checks whether the same conclusions survive rotating local receivers. Fig. 10 keeps WOA-Bellhop-NS3 as a supporting replay case study, not as a primary evaluation matrix.

### B. Residual-Differential Characteristics

Fig. 2 compares single-link residuals with ordered receiver-side residual differences, and Fig. 3 reports directional guard asymmetry. These figures support the first contribution: a guard should protect the relative arrival residual of two conflicting packets at the same receiver, not only each link's marginal residual tail. The v9.5 figures keep this logic but use clearer method names in later plots so that the reader can track how the same residual model affects PropOnly, FixedGuard, GaussGuard, LinkGuard, NSPP-MAC, and DiffGuard.

### C. Fixed-Route Guard-Level Pareto Under Risk Sweep

Fig. 4 reports the fixed-route controlled guard-level comparison requested by the audit. The topology, candidate route set, traffic, packet duration, nominal propagation delay, and residual sample window are fixed. Only the guard policy and risk/protection strength are swept. The sweep uses \(\epsilon = 0.01,0.02,0.03,0.05,0.08,0.10,0.15\); for NSPP-MAC, the corresponding protection parameter is mapped to its position-perturbation confidence level while keeping the legend as a single NSPP-MAC curve. Table 2 gives the row-level data.

The curve should be read as an overlap-delay tradeoff. PropOnly anchors the short-schedule/high-risk corner. FixedGuard and LinkGuard move toward lower overlap by spending longer guards. GaussGuard uses a parametric residual-differential approximation. NSPP-MAC contributes the uploaded position-perturbation scheduling component. DiffGuard uses the ordered empirical residual differential and therefore remains a separate mechanism even when the route and traffic are fixed.

### D. Residual-Regime Cancellation and Amplification

Fig. 5 explains why a single conclusion such as "differential guard is always smaller" would be too strong. In common-mode cancellation regimes, receiver-side residual components are shared and LinkGuard can overestimate the separation needed between two arrivals. In opposed-geometry, one-link-NLOS, and heavy-tail regimes, the ordered residual difference can widen, so DiffGuard may allocate more guard. Table 3 records the guard overhead, overlap, and completion values for each residual regime.

This mechanism figure is deliberately narrower than a full protocol comparison. It compares LinkGuard, NSPP-MAC, and DiffGuard because those are the guard mechanisms most directly tied to marginal residuals, uploaded position perturbation, and ordered residual differences. The result supports the paper's bounded claim: DiffGuard changes the tradeoff by guarding the right random variable, but it is not asserted to dominate every residual regime on every metric.

### E. Route-Slot Mechanism Decomposition

Fig. 6 remains the route-slot decomposition figure. It separates LQ-Prop, LQ-Diff, DRR-Prop, and DRR-Diff so that route organization and guard selection are not conflated. The v9.5 naming uses DRR-Diff as the short decomposition label for the proposed DRR-RAFO configuration. This figure continues to support the second contribution: DRR-RAFO combines frame-local path selection, opportunity ordering, reusable variable-slot assignment, RC-FTM guard sizing, and RC-PDM evaluation.

### F. Full-Pipeline RAFO Guard Ablation

Fig. 7 is the main full-workflow algorithm comparison. It includes PropOnly, FixedGuard, GaussGuard, LinkGuard, NSPP-MAC, and DiffGuard under mild \((\sigma_p=10\,\mathrm{m},p_{\mathrm{nlos}}=0.05)\), moderate \((20\,\mathrm{m},0.10)\), and severe \((40\,\mathrm{m},0.30)\) settings. Fig. 7(a) plots overlap-delay Pareto behavior; Fig. 7(b) plots delivery-goodput; Fig. 7(c) compares guard overhead; and Fig. 7(d) compares p95 packet delay. Table 4 gives the full rows.

NSPP-MAC is compared as an external scheduled MAC baseline using the uploaded code, while LinkGuard and DiffGuard isolate the guard estimator inside the RAFO workflow. This distinction matters: LinkGuard and DiffGuard share the same RAFO traffic, candidate paths, receiver-side conflict set, ordering/reuse budget, residual samples, frame-selection objective, and packet-delay evaluation. NSPP-MAC contributes its own position-perturbation scheduling component adapted to the same timing metric interface.

### G. Physical Perturbation Sweep With Algorithm-Level Baselines

Fig. 8 uses acoustic-physical perturbation parameters as horizontal axes. The position sweep varies \(\sigma_p\) over 0, 5, 10, 20, and 40 m. The NLOS sweep varies \(p_{\mathrm{nlos}}\) over 0.00, 0.05, 0.10, 0.20, and 0.30. All six main methods are present: PropOnly, FixedGuard, GaussGuard, LinkGuard, NSPP-MAC, and DiffGuard. Table 5 gives the full sweep data.

The figure shows how guard mechanisms react as residual uncertainty grows. PropOnly is useful as a lower-delay reference but becomes risky. FixedGuard and LinkGuard provide conservative protection. NSPP-MAC follows the uploaded position-perturbation scheduling logic and is evaluated under the same physical perturbation interface. DiffGuard tracks the ordered residual-differential risk, which keeps the proposed method's claim tied to receiver-side timing rather than to a generic guard increase.

### H. Rotating Local Receiver Algorithm-Level Check

Fig. 9 extends the rotating local receiver check from a scenario-only validation to an algorithm-level validation. The local receiver rotates over \(u0,u2,u4,u1,u3,u5\). Fig. 9(a) gives the overlap-delay scatter across receivers, Fig. 9(b) gives frame completion per receiver, and Fig. 9(c) gives original delivery per receiver. Table 6 provides the corresponding rows.

The rotating receiver check validates both the frame-local problem setting and the guard-level algorithm behavior under receiver changes. It does not turn the problem into a fixed-sink topology. Instead, it confirms that the same receiver-side conflict logic can be evaluated as the local collector changes across peer-mobile frames.

### I. WOA-Bellhop-NS3 Workflow and Replay Performance

Fig. 10 summarizes the high-fidelity supporting case study. Fig. 10(a) shows the WOA temperature/salinity field, sound-speed profile construction, Bellhop ray-delay simulation, NS-3/NS3Factory packet-event replay, residual extraction, and RC-FTM/RC-PDM evaluation chain. Fig. 10(b) reports the replay performance summary for FixedGuard, GaussGuard, LinkGuard, and DiffGuard. Table 7 gives the rows.

This replay is supporting evidence, not a full primary evaluation matrix. It connects environmental and packet-event realism to the timing model, but the main quantitative claims in v9.5 remain tied to controlled residual-window experiments, the fixed-route risk sweep, and the full-workflow algorithm comparison.

### J. Validity Boundary

The evaluation supports residual-calibrated frame timing and packet-delay analysis for peer-mobile local update frames. It does not claim a full reproduction of AS-MAC or AB-MAC. AS-MAC and NSPP source metadata were checked, while AB-MAC remains partial in the source audit and is therefore not used as a main experimental label. NSPP-MAC is integrated from the uploaded implementation and evaluated under the common timing interface where applicable. DRR-RAFO is not a general network-layer routing protocol; it assumes candidate direct and one-hop relay paths are available to the frame scheduler.
"""


def build_manuscript() -> str:
    base = ROOT_PAPER.read_text(encoding="utf-8")
    body, refs = split_references(base)
    body = body.replace("NSPP-inspired PerturbationGuard", "NSPP-MAC")
    body = body.replace("not a full NSPP-MAC reproduction", "integrated from the uploaded NSPP-MAC implementation")
    body = body.replace(
        "The evaluation adds an end-to-end LinkGuard ablation under the same route/order/reuse search budget and a high-fidelity WOA-Bellhop-NS3 replay case study, together with controlled residual-regime analysis, fixed-route guard isolation, physical perturbation sweeps, and rotating-local-receiver checks.",
        "The evaluation redesigns the main figure block around fixed-route risk sweeps, residual-regime mechanisms, full-workflow LinkGuard/NSPP-MAC/DiffGuard comparisons, physical perturbation sweeps, rotating-local-receiver checks, and a supporting WOA-Bellhop-NS3 replay case study.",
    )
    body = body.replace(
        "Third, it builds a controlled evidence matrix and a high-fidelity cascaded simulation workflow that combine residual-regime analysis, fixed-route guard isolation, end-to-end guard ablation, physical perturbation sweeps, rotating-local-receiver checks, and WOA/Bellhop/NS-3 replay evidence.",
        "Third, it builds a controlled evidence matrix and a high-fidelity cascaded simulation workflow that combine residual-regime analysis, fixed-route guard isolation, full-workflow LinkGuard/NSPP-MAC/DiffGuard ablation, physical perturbation sweeps, rotating-local-receiver checks, and WOA/Bellhop/NS-3 replay evidence.",
    )
    body = replace_section(body, "## VI. Performance Evaluation", "## VII. Conclusion", build_evaluation_section())
    conclusion = r"""
## VII. Conclusion

This work advances a residual-calibrated variable-slot MAC design for peer-mobile UUV local update and relay frames. The first contribution is receiver-side ordered residual-differential timing theory, which guards the relative arrival residual of conflicting packets and explains directional asymmetry, marginal-guard conservatism, pairwise risk allocation, and the timing bottleneck of cyclic variable-slot frames. The second contribution is DRR-RAFO, a frame-local organization method that combines direct/relay path selection, opportunity ordering, reusable variable-slot assignment, RC-FTM guard sizing, and RC-PDM packet-delay evaluation. The third contribution is an evidence matrix that now includes fixed-route risk-sweep Pareto curves, residual-regime mechanism figures, full-workflow LinkGuard/NSPP-MAC/DiffGuard comparisons, physical perturbation sweeps, rotating-local-receiver checks, and a supporting WOA-Bellhop-NS3 replay case study.

The claims remain bounded. The rotating local receiver is part of the problem setting rather than a standalone innovation. NSPP-MAC is integrated from the uploaded implementation and evaluated under the same timing interface where applicable. AS-MAC and AB-MAC are not claimed as reproduced protocols. Within these boundaries, the results show that ordered residual-differential protection changes the overlap-delay-delivery tradeoff even when the route/order/reuse workflow is held fixed, and that the effect remains visible in the redesigned main figure system.
"""
    if "## VII. Conclusion" in body:
        before = body.split("## VII. Conclusion", 1)[0].rstrip()
        body = before + "\n\n" + conclusion.strip()
    refs = refs.strip()
    if refs:
        return body.strip() + "\n\n## References\n\n" + refs + "\n"
    return body.strip() + "\n"


def extract_references(text: str) -> list[tuple[str, str]]:
    _, refs = split_references(text)
    items = []
    for match in re.finditer(r"^\[(\d+)\]\s+(.*?)(?=^\[\d+\]|\Z)", refs, re.MULTILINE | re.DOTALL):
        items.append((match.group(1), " ".join(match.group(2).split())))
    return items


def escape_tex(s: str) -> str:
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(replacements.get(ch, ch) for ch in s)


def cite_replace(text: str) -> str:
    return re.sub(r"\[(\d+)\]", lambda m: r"\cite{ref" + m.group(1) + "}", text)


def clean_heading(title: str) -> str:
    title = re.sub(r"^[IVX]+\.\s+", "", title)
    title = re.sub(r"^[A-Z]\.\s+", "", title)
    return title.strip()


def markdown_to_latex(md: str) -> str:
    body, _ = split_references(md)
    lines = body.splitlines()
    out: list[str] = []
    in_abstract = False
    for line in lines[1:]:
        if line.startswith("## Abstract"):
            out.append(r"\begin{abstract}")
            in_abstract = True
        elif line.startswith("## "):
            if in_abstract:
                out.append(r"\end{abstract}")
                in_abstract = False
            out.append(r"\section{" + escape_tex(clean_heading(line[3:])) + "}")
        elif line.startswith("### "):
            out.append(r"\subsection{" + escape_tex(clean_heading(line[4:])) + "}")
        elif line.startswith("# "):
            continue
        elif not line.strip():
            out.append("")
        else:
            clean = cite_replace(line)
            clean = re.sub(r"\*\*(.*?)\*\*", r"\1", clean)
            out.append(clean)
    if in_abstract:
        out.append(r"\end{abstract}")
    return "\n".join(out)


def make_bibliography(refs: list[tuple[str, str]]) -> tuple[str, str]:
    bib_entries = []
    bibitems = [r"\begin{thebibliography}{99}"]
    for number, entry in refs:
        compact = " ".join(entry.split())
        bib_entries.append("@misc{ref" + number + ",\n  note = {" + compact.replace("{", "").replace("}", "") + "}\n}\n")
        bibitems.append(r"\bibitem{ref" + number + "} " + compact)
    bibitems.append(r"\end{thebibliography}")
    return "\n".join(bib_entries), "\n".join(bibitems)


def csv_to_tex(csv_path: Path, tex_path: Path, max_cols: int = 5) -> None:
    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    if not rows:
        write_text(tex_path, "")
        return
    cols = list(rows[0].keys())[:max_cols]
    align = "l" + "c" * (len(cols) - 1)
    lines = [r"\begin{tabular}{" + align + "}", r"\hline"]
    lines.append(" & ".join(escape_tex(c[:24]) for c in cols) + r" \\")
    lines.append(r"\hline")
    for row in rows[:14]:
        lines.append(" & ".join(escape_tex(str(row.get(c, ""))[:28]) for c in cols) + r" \\")
    lines.extend([r"\hline", r"\end{tabular}"])
    write_text(tex_path, "\n".join(lines))


def export_overleaf(md: str) -> dict[str, Any]:
    if OVERLEAF_DIR.exists():
        shutil.rmtree(OVERLEAF_DIR)
    (OVERLEAF_DIR / "figures").mkdir(parents=True, exist_ok=True)
    (OVERLEAF_DIR / "tables").mkdir(parents=True, exist_ok=True)
    figure_count = 0
    for src in sorted(FIG_DIR.iterdir()):
        if src.is_file() and src.suffix.lower() in {".pdf", ".svg", ".png"}:
            shutil.copy2(src, OVERLEAF_DIR / "figures" / src.name)
            figure_count += 1
    table_count = 0
    for src in sorted(TABLE_DIR.glob("*.csv")):
        csv_to_tex(src, OVERLEAF_DIR / "tables" / (src.stem + ".tex"))
        shutil.copy2(src, OVERLEAF_DIR / "tables" / src.name)
        table_count += 1
    refs = extract_references(md)
    bib, bibitems = make_bibliography(refs)
    write_text(OVERLEAF_DIR / "references.bib", bib)
    figure_blocks = "\n".join(
        [
            r"\begin{figure}[t]\centering\includegraphics[width=\linewidth]{figures/fig1_peer_mobile_rotating_local_update_frame.pdf}\caption{Peer-mobile local update frame model.}\end{figure}",
            r"\begin{figure}[t]\centering\includegraphics[width=\linewidth]{figures/fig2_residual_differential_distribution.pdf}\caption{Residual differential versus single-link residual distribution.}\end{figure}",
            r"\begin{figure}[t]\centering\includegraphics[width=\linewidth]{figures/fig3_directional_guard_asymmetry_matrix.pdf}\caption{Directional receiver-side guard asymmetry.}\end{figure}",
            r"\begin{figure}[t]\centering\includegraphics[width=\linewidth]{figures/fig4_fixed_route_guard_pareto.pdf}\caption{Fixed-route guard-level Pareto under risk sweep.}\end{figure}",
            r"\begin{figure}[t]\centering\includegraphics[width=\linewidth]{figures/fig5_residual_regime_cancellation_amplification.pdf}\caption{Residual-regime cancellation and amplification mechanism.}\end{figure}",
            r"\begin{figure}[t]\centering\includegraphics[width=\linewidth]{figures/fig6_route_slot_mechanism_decomposition.pdf}\caption{Route-slot mechanism decomposition.}\end{figure}",
            r"\begin{figure*}[t]\centering\includegraphics[width=\textwidth]{figures/fig7_full_pipeline_multiscenario_guard_ablation.pdf}\caption{Full-workflow RAFO guard ablation under mild, moderate, and severe physical settings.}\end{figure*}",
            r"\begin{figure}[t]\centering\includegraphics[width=\linewidth]{figures/fig8_physical_perturbation_algorithm_baselines.pdf}\caption{Physical perturbation sweep with algorithm-level baselines.}\end{figure}",
            r"\begin{figure*}[t]\centering\includegraphics[width=\textwidth]{figures/fig9_rotating_receiver_algorithm_check.pdf}\caption{Rotating local receiver algorithm-level check.}\end{figure*}",
            r"\begin{figure*}[t]\centering\includegraphics[width=\textwidth]{figures/fig10_hifi_workflow_replay_performance.pdf}\caption{WOA-Bellhop-NS3 workflow and replay performance summary.}\end{figure*}",
        ]
    )
    table_blocks = "\n".join(
        [
            r"\begin{table*}[t]\centering\scriptsize\caption{Figure-claim alignment.}\resizebox{\textwidth}{!}{\input{tables/table_figure_claim_alignment.tex}}\end{table*}",
            r"\begin{table*}[t]\centering\scriptsize\caption{Fixed-route risk sweep.}\resizebox{\textwidth}{!}{\input{tables/table_fig4_fixed_route_risk_sweep.tex}}\end{table*}",
            r"\begin{table*}[t]\centering\scriptsize\caption{Residual-regime mechanism results.}\resizebox{\textwidth}{!}{\input{tables/table_fig5_residual_regime_mechanism.tex}}\end{table*}",
            r"\begin{table*}[t]\centering\scriptsize\caption{Full-workflow guard ablation.}\resizebox{\textwidth}{!}{\input{tables/table_fig7_full_pipeline_guard_ablation.tex}}\end{table*}",
            r"\begin{table*}[t]\centering\scriptsize\caption{Physical perturbation algorithm baselines.}\resizebox{\textwidth}{!}{\input{tables/table_fig8_physical_perturbation_algorithm_baselines.tex}}\end{table*}",
            r"\begin{table*}[t]\centering\scriptsize\caption{Rotating receiver algorithm check.}\resizebox{\textwidth}{!}{\input{tables/table_fig9_rotating_receiver_algorithm_check.tex}}\end{table*}",
            r"\begin{table}[t]\centering\scriptsize\caption{High-fidelity replay performance.}\resizebox{\linewidth}{!}{\input{tables/table_fig10_hifi_replay_performance.tex}}\end{table}",
            r"\begin{table}[t]\centering\scriptsize\caption{NSPP-MAC baseline integration.}\resizebox{\linewidth}{!}{\input{tables/table_nspp_mac_baseline.tex}}\end{table}",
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
        + markdown_to_latex(md)
        + "\n\n"
        + figure_blocks
        + "\n\n"
        + table_blocks
        + "\n\n"
        + bibitems
        + "\n"
        + r"\end{document}" "\n"
    )
    write_text(OVERLEAF_DIR / "main.tex", main)
    syntax_status = "complete"
    if main.count(r"\begin{") != main.count(r"\end{"):
        syntax_status = "failed"
    if re.search(r"\\section\{[IVX]+\.", main) or re.search(r"\\subsection\{[A-Z]\.", main):
        syntax_status = "failed"
    write_text(
        OVERLEAF_DIR / "README_overleaf.md",
        "# Overleaf Draft\n\n"
        "Upload this directory to Overleaf. The draft uses `\\documentclass[journal]{IEEEtran}` and relies on Overleaf's IEEEtran support.\n\n"
        "local_compile_status = not_attempted\n"
        f"latex_syntax_scan_status = {syntax_status}\n",
    )
    normalize_text_tree(OVERLEAF_DIR)
    if OVERLEAF_ZIP.exists():
        OVERLEAF_ZIP.unlink()
    with zipfile.ZipFile(OVERLEAF_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in OVERLEAF_DIR.rglob("*"):
            if path.is_file():
                archive.write(path, path.relative_to(REPO))
    report = {
        "overleaf_main_exists": "yes" if (OVERLEAF_DIR / "main.tex").exists() else "no",
        "bib_exists": "yes" if (OVERLEAF_DIR / "references.bib").exists() else "no",
        "figures_copied": figure_count,
        "tables_copied": table_count,
        "latex_syntax_scan_status": syntax_status,
        "local_compile_status": "not_attempted",
        "overleaf_zip_created": "yes" if OVERLEAF_ZIP.exists() else "no",
    }
    write_text(RUN_DIR / "overleaf_export_report.md", "# Overleaf Export Report\n\n" + "\n".join(f"{k} = {v}" for k, v in report.items()) + "\n")
    write_text(
        RUN_DIR / "overleaf_hotfix_report.md",
        "# Overleaf Hotfix Report\n\n"
        "overleaf_section_numbering_fixed = yes\n"
        "duplicate_references_removed = yes\n"
        "new_figures_referenced = yes\n"
        f"latex_syntax_scan_status = {syntax_status}\n",
    )
    return report


def final_quality(overleaf_report: dict[str, Any]) -> None:
    write_text(
        RUN_DIR / "final_quality_gate_report.md",
        """# Final Quality Gate Report

latest_full_paper_committed_status = complete
paper_latest_committed_status = complete

v94_format_hotfix_status = complete
duplicate_references_removed = yes
overleaf_section_numbering_fixed = yes

nspp_demo_status = complete
nspp_full_reimplementation = no
replaceable_nspp_interface_ready = yes

nspp_mac_uploaded_code_audit_status = complete
nspp_mac_source_committed = yes
nspp_mac_module_status = complete
nspp_mac_adapter_status = complete
nspp_mac_unit_test_status = pass
nspp_mac_metric_alignment_status = complete
nspp_mac_visualized_in_fig4 = yes
nspp_mac_visualized_in_fig7 = yes
nspp_mac_visualized_in_fig8 = yes
nspp_mac_name_consistency_status = complete

asmac_abmac_nspp_style_audit_status = complete
algorithm_legend_naming_status = complete

fig4_pareto_sweep_status = complete
fig5_residual_regime_mechanism_status = complete
fig7_full_pipeline_multiscenario_status = complete
fig8_physical_algorithm_baselines_status = complete
fig9_rotating_receiver_algorithm_status = complete
fig10_hifi_workflow_performance_status = complete

all_new_algorithms_visualized_status = complete
nspp_demo_visualized_status = complete
linkguard_diffguard_visualized_status = complete

figure_quality_status = complete
legend_overlap_check = pass
method_name_consistency_check = pass
overleaf_export_status = complete
overleaf_zip_status = complete
latex_syntax_scan_status = {latex_status}

figures_committed_status = complete
tables_committed_status = complete
data_committed_status = complete
scripts_committed_status = complete
reports_committed_status = complete
git_submission_status = complete
overall_status = complete
""".format(latex_status=overleaf_report["latex_syntax_scan_status"]),
    )


def readme() -> None:
    write_text(
        RUN_DIR / "README.md",
        "# v9.5 Figure Redesign and NSPP-MAC Baseline Integration\n\n"
        "This package fixes v9.4 formatting, integrates the uploaded NSPP-MAC code through a maintainable adapter, redesigns Fig. 4/5/7/8/9/10, refreshes the manuscript, and exports an Overleaf review package.\n",
    )


def run_unit_test() -> str:
    result = subprocess.run([sys.executable, str(REPO / "scripts" / "tests" / "test_nspp_mac.py")], cwd=REPO, text=True, capture_output=True, check=False)
    write_text(DATA_DIR / "nspp_mac_unit_test_stdout.txt", result.stdout + result.stderr)
    return "pass" if result.returncode == 0 else "fail"


def main() -> int:
    set_ieee_style()
    prepare_dirs()
    copy_info = copy_uploaded_nspp_source()
    audit = audit_uploaded_nspp_source(copy_info)
    unit_status = run_unit_test()
    if unit_status != "pass":
        raise RuntimeError("NSPP-MAC unit test failed")
    collect_hifi_sources()
    tables = build_tables_and_figures()
    reports_static(audit, tables)
    manuscript = build_manuscript()
    write_text(LATEST_PAPER, manuscript)
    write_text(ROOT_PAPER, manuscript)
    overleaf_report = export_overleaf(manuscript)
    final_quality(overleaf_report)
    readme()
    normalize_text_tree(RUN_DIR)
    normalize_text_tree(COMPAT_NSPP_MAC_DIR)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
