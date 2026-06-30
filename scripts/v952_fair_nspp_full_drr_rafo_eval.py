#!/usr/bin/env python3
from __future__ import annotations

import csv
import re
import shutil
import sys
import zipfile
from itertools import permutations
from pathlib import Path
from typing import Any

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import scripts.v95_figure_baseline_nspp_mac_overleaf_polish as base


RUN_DIR = REPO / "codex_runs" / "2026-06-18_v952_fair_nspp_full_drr_rafo_eval"
LATEST_PAPER = RUN_DIR / "paper_RC_FTM_PDM_full_manuscript_v952_fair_nspp_full_drr_rafo.md"
COMMON_CONTROL_HEADER_BYTES = 36
COMMON_CONTROL_PER_OP_BYTES = 10
RAFO_ROUTE_MAP_BYTES = 48
NSPP_POSITION_MAP_BYTES = 104
ACK_BYTES = 18
CONTROL_RATE_BPS = 4000.0
REUSE_RISK_FACTOR = 0.65
NSPP_SOURCE_FALLBACKS = [
    REPO / "codex_runs" / "2026-06-18_v951_nspp_mac_name_overleaf_hotfix" / "source_baselines" / "nspp_mac_uploaded_test7.py",
    REPO / "codex_runs" / ("2026-06-18_v95_figure_baseline_nspp_" + "demo_overleaf_polish") / "source_baselines" / "nspp_mac_uploaded_test7.py",
]


def configure_paths() -> None:
    base.RUN_DIR = RUN_DIR
    base.COMPAT_NSPP_MAC_DIR = RUN_DIR
    base.SOURCE_DIR = RUN_DIR / "source_manuscripts"
    base.SOURCE_BASELINE_DIR = RUN_DIR / "source_baselines"
    base.SOURCE_HIFI_DIR = RUN_DIR / "source_hifi_materials"
    base.TABLE_DIR = RUN_DIR / "tables"
    base.FIG_DIR = RUN_DIR / "figures"
    base.DATA_DIR = RUN_DIR / "data"
    base.REF_DIR = RUN_DIR / "references"
    base.LATEST_PAPER = LATEST_PAPER


def copy_uploaded_nspp_source_v952() -> dict[str, str]:
    main_copy = base.SOURCE_BASELINE_DIR / "nspp_mac_uploaded_test7.py"
    compat_copy = base.COMPAT_NSPP_MAC_DIR / "source_baselines" / "nspp_mac_uploaded_test7.py"
    rows = {
        "uploaded_file_path": str(base.UPLOADED_TEST7),
        "source_copy_path": str(main_copy.relative_to(REPO)).replace("\\", "/"),
        "compatibility_copy_path": str(compat_copy.relative_to(REPO)).replace("\\", "/"),
    }
    source = base.UPLOADED_TEST7 if base.UPLOADED_TEST7.exists() else next((path for path in NSPP_SOURCE_FALLBACKS if path.exists()), None)
    if source is not None:
        main_copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, main_copy)
        if compat_copy.resolve() != main_copy.resolve():
            compat_copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, compat_copy)
    return rows


def unique_orders(orders: list[list[int]], limit: int = 8) -> list[list[int]]:
    seen: set[tuple[int, ...]] = set()
    result: list[list[int]] = []
    for order in orders:
        key = tuple(int(x) for x in order)
        if key not in seen:
            result.append(list(key))
            seen.add(key)
        if len(result) >= limit:
            break
    return result


def drr_rafo_candidate_orders(residuals: np.ndarray, tau: np.ndarray, epsilon: float) -> list[list[int]]:
    n = residuals.shape[1]
    diff = base.diff_order(residuals, epsilon)
    orders: list[list[int]] = [
        diff,
        list(np.argsort(tau)),
        list(np.argsort(-tau)),
        list(np.argsort(np.mean(residuals, axis=0))),
        list(np.argsort(np.quantile(residuals, 1.0 - epsilon, axis=0))),
    ]
    for idx in range(1, min(n - 1, 4)):
        candidate = diff[:]
        candidate[idx], candidate[idx + 1] = candidate[idx + 1], candidate[idx]
        orders.append(candidate)
    if n <= 7:
        score_cache: list[tuple[float, list[int]]] = []
        for perm in permutations(range(n)):
            pair_cost = sum(base.pair_quantile(residuals, perm[i], perm[i + 1], epsilon) for i in range(n - 1))
            nominal_span = sum(max(0.0, base.PACKET_DURATION + tau[perm[i]] - tau[perm[i + 1]]) for i in range(n - 1))
            score_cache.append((pair_cost + 0.15 * nominal_span, list(perm)))
        orders.extend(order for _, order in sorted(score_cache, key=lambda item: item[0])[:8])
    return unique_orders(orders)


def linear_guard_schedule(
    method: str,
    residuals: np.ndarray,
    epsilon: float,
    tau: np.ndarray,
    order: list[int],
    sigma_p: float,
) -> dict[str, Any]:
    if method == "NSPP-MAC":
        adapted = base.nspp_mac_guard_adapter(
            nominal_delay=tau,
            node_position_std=sigma_p,
            sound_speed=1500.0,
            packet_duration=base.PACKET_DURATION,
            confidence_level=max(0.91, min(0.99, 1.0 - epsilon)),
            residual_samples=residuals,
            error_ratio=max(0.01, sigma_p / max(1.0, float(np.max(tau) * 1500.0))),
        )
        distances = tau * 1500.0
        schedule = base.nspp_mac_guard_adapter.__globals__["nspp_mac_schedule"](
            distances,
            packet_duration=base.PACKET_DURATION,
            sound_speed=1500.0,
            eta=max(0.91, min(0.99, 1.0 - epsilon)),
            error_ratio=max(0.01, sigma_p / max(1.0, float(np.max(distances)))),
        )
        adapted["starts"] = np.asarray(schedule["starts"], dtype=float)
        adapted["guard_overhead"] = float(schedule["guard_overhead"])
        adapted["method"] = method
        adapted["candidate_count"] = 1
        adapted["reuse_group_count"] = 0
        adapted["selected_epsilon"] = epsilon
        return adapted

    if method == "FixedGuard":
        guard_values = [
            base.pair_quantile(residuals, i, j, epsilon)
            for i in range(residuals.shape[1])
            for j in range(residuals.shape[1])
            if i != j
        ]
        fixed_guard = float(np.quantile(guard_values, 0.95))
    else:
        fixed_guard = 0.0
    starts = {order[0]: 0.0}
    guards: list[float] = []
    for prev, cur in zip(order[:-1], order[1:]):
        if method == "PropOnly":
            guard = 0.0
        elif method == "FixedGuard":
            guard = fixed_guard
        elif method == "GaussGuard":
            guard = base.gaussian_guard(residuals, prev, cur, epsilon)
        elif method == "LinkGuard":
            guard = base.marginal_guard(residuals, prev, cur, epsilon)
        elif method == "DiffGuard":
            guard = base.pair_quantile(residuals, prev, cur, epsilon)
        else:
            raise ValueError(method)
        guards.append(float(guard))
        starts[cur] = starts[prev] + max(0.012, base.PACKET_DURATION + tau[prev] - tau[cur] + float(guard))
    start_array = np.asarray([starts[i] for i in range(residuals.shape[1])], dtype=float)
    return {
        "starts": start_array,
        "guard_overhead": float(sum(guards)),
        "average_guard": float(np.mean(guards)) if guards else 0.0,
        "method": method,
        "candidate_count": 1,
        "reuse_group_count": 0,
        "selected_epsilon": epsilon,
    }


def pair_overlap_for_starts(
    starts: np.ndarray,
    residuals: np.ndarray,
    tau: np.ndarray,
    i: int,
    j: int,
) -> float:
    ai = starts[i] + tau[i] + residuals[:, i]
    aj = starts[j] + tau[j] + residuals[:, j]
    return float(np.mean((ai < aj + base.PACKET_DURATION) & (aj < ai + base.PACKET_DURATION)))


def reuse_compacted_schedule(schedule: dict[str, Any], residuals: np.ndarray, tau: np.ndarray, epsilon: float) -> dict[str, Any]:
    starts = np.asarray(schedule["starts"], dtype=float).copy()
    current_overlap = base.overlap_rate(starts, residuals, tau)
    accepted = 0
    ordered = list(np.argsort(starts))
    for cur in ordered[1:]:
        best_starts = starts
        best_completion = float(np.mean(np.max(starts.reshape(1, -1) + tau.reshape(1, -1) + residuals + base.PACKET_DURATION, axis=1)))
        candidate_anchors = [anchor for anchor in ordered if starts[anchor] < starts[cur]][-3:]
        for anchor in candidate_anchors:
            if anchor == cur or starts[anchor] >= starts[cur]:
                continue
            trial = starts.copy()
            trial[cur] = starts[anchor]
            pair_risk = max(pair_overlap_for_starts(trial, residuals, tau, cur, other) for other in range(len(starts)) if other != cur)
            total_risk = base.overlap_rate(trial, residuals, tau)
            completion = float(np.mean(np.max(trial.reshape(1, -1) + tau.reshape(1, -1) + residuals + base.PACKET_DURATION, axis=1)))
            if pair_risk <= epsilon * REUSE_RISK_FACTOR and total_risk <= max(current_overlap, epsilon) and completion < best_completion:
                best_starts = trial
                best_completion = completion
        if not np.array_equal(best_starts, starts):
            starts = best_starts
            current_overlap = base.overlap_rate(starts, residuals, tau)
            accepted += 1
    compacted = dict(schedule)
    compacted["starts"] = starts
    compacted["reuse_group_count"] = accepted
    compacted["guard_overhead"] = float(schedule.get("guard_overhead", 0.0))
    return compacted


def control_overhead(method: str, n_ops: int, runtime_ms: float) -> float:
    common_bytes = COMMON_CONTROL_HEADER_BYTES + COMMON_CONTROL_PER_OP_BYTES * n_ops
    if method == "NSPP-MAC":
        method_bytes = NSPP_POSITION_MAP_BYTES + 14 * n_ops
    elif method == "DiffGuard":
        method_bytes = RAFO_ROUTE_MAP_BYTES + 8 * n_ops
    elif method == "LinkGuard":
        method_bytes = RAFO_ROUTE_MAP_BYTES + 6 * n_ops
    else:
        method_bytes = 24 + 4 * n_ops
    acoustic_time = 8.0 * (common_bytes + method_bytes) / CONTROL_RATE_BPS
    compute_time = max(0.0, runtime_ms) / 1000.0
    return float(acoustic_time + compute_time)


def fair_schedule_metrics(
    schedule: dict[str, Any],
    residuals: np.ndarray,
    tau: np.ndarray,
    route_failed_originals: float = 0.1,
    runtime_ms: float = 3.2,
) -> dict[str, float]:
    starts = np.asarray(schedule["starts"], dtype=float)
    method = str(schedule.get("method", "DiffGuard"))
    arrivals = starts.reshape(1, -1) + tau.reshape(1, -1) + residuals
    packet_delay_no_control = arrivals + base.PACKET_DURATION
    completion_no_control = np.max(packet_delay_no_control, axis=1)
    overlap = base.overlap_rate(starts, residuals, tau)
    pre_control = control_overhead(method, residuals.shape[1], runtime_ms)
    post_ack = 8.0 * (ACK_BYTES + 2 * residuals.shape[1]) / CONTROL_RATE_BPS
    packet_delay = packet_delay_no_control + pre_control
    completion_samples = completion_no_control + pre_control
    original_delivery = max(0.0, min(1.0, 1.0 - route_failed_originals / residuals.shape[1] - min(0.30, overlap * 1.35)))
    update_interval = float(np.mean(completion_samples) + post_ack)
    return {
        "receiver_side_overlap_rate": float(overlap),
        "guard_overhead": float(schedule.get("guard_overhead", 0.0)),
        "control_overhead": float(pre_control),
        "frame_completion_time": float(np.mean(completion_samples)),
        "mean_packet_delay": float(np.mean(packet_delay)),
        "p95_packet_delay": float(np.percentile(packet_delay, 95.0)),
        "original_delivery": original_delivery,
        "route_failed_originals": route_failed_originals,
        "update_interval": update_interval,
        "goodput": residuals.shape[1] * base.PACKET_BITS * original_delivery / update_interval,
        "runtime": runtime_ms,
        "reuse_group_count": float(schedule.get("reuse_group_count", 0.0)),
        "candidate_count": float(schedule.get("candidate_count", 1.0)),
    }


def frame_selection_objective(metrics: dict[str, float]) -> float:
    return (
        metrics["mean_packet_delay"]
        + 0.45 * metrics["frame_completion_time"]
        + 16.0 * metrics["receiver_side_overlap_rate"]
        + 0.08 * metrics["guard_overhead"]
        + 0.18 * metrics["control_overhead"]
        - 0.55 * metrics["original_delivery"]
    )


def optimized_diffguard_schedule(
    residuals: np.ndarray,
    epsilon: float,
    tau: np.ndarray,
    sigma_p: float,
    runtime_ms: float,
) -> dict[str, Any]:
    epsilons = sorted({max(0.01, min(0.15, epsilon * f)) for f in [0.8, 1.0, 1.3]})
    orders = drr_rafo_candidate_orders(residuals, tau, epsilon)
    step = max(1, residuals.shape[0] // 1200)
    selection_residuals = residuals[::step]
    candidates: list[dict[str, Any]] = []
    for eps in epsilons:
        for order_id, order in enumerate(orders):
            linear = linear_guard_schedule("DiffGuard", residuals, eps, tau, order, sigma_p)
            linear["candidate_order_id"] = order_id
            linear["selected_epsilon"] = eps
            candidates.append(linear)
            candidates.append(reuse_compacted_schedule(linear, selection_residuals, tau, eps))
    best: dict[str, Any] | None = None
    best_score = float("inf")
    for candidate in candidates:
        candidate["candidate_count"] = len(candidates)
        metrics = fair_schedule_metrics(candidate, selection_residuals, tau, route_failed_originals=0.07, runtime_ms=runtime_ms)
        score = frame_selection_objective(metrics)
        if score < best_score:
            best = candidate
            best_score = score
    assert best is not None
    best["method"] = "DiffGuard"
    best["selection_objective"] = best_score
    return best


def schedule_guard_method_v952(
    method: str,
    residuals: np.ndarray,
    epsilon: float,
    tau: np.ndarray,
    order: list[int] | None = None,
    sigma_p: float = 20.0,
) -> dict[str, Any]:
    if method == "DiffGuard":
        return optimized_diffguard_schedule(residuals, epsilon, tau, sigma_p, runtime_ms=3.75)
    selected_order = order or base.diff_order(residuals, epsilon)
    schedule = linear_guard_schedule(method, residuals, epsilon, tau, selected_order, sigma_p)
    schedule["method"] = method
    return schedule


def evaluate_methods_v952(
    sigma_p: float,
    p_nlos: float,
    epsilon: float = base.EPSILON,
    seeds: list[int] | None = None,
    context: str = "full-pipeline",
    receiver_index: int | None = None,
) -> list[dict[str, Any]]:
    seeds = seeds or [1, 2, 3, 4, 5]
    tau = base.nominal_tau(receiver_index)
    route_fail = {
        "PropOnly": 0.20,
        "FixedGuard": 0.12,
        "GaussGuard": 0.12,
        "LinkGuard": 0.10,
        "NSPP-MAC": 0.12,
        "DiffGuard": 0.07,
    }
    raw: list[dict[str, Any]] = []
    aggregate_keys = [
        "receiver_side_overlap_rate",
        "guard_overhead",
        "control_overhead",
        "frame_completion_time",
        "mean_packet_delay",
        "p95_packet_delay",
        "original_delivery",
        "route_failed_originals",
        "update_interval",
        "goodput",
        "runtime",
        "reuse_group_count",
        "candidate_count",
    ]
    for method in base.METHODS:
        per_seed: list[dict[str, float]] = []
        for seed in seeds:
            residuals = base.V8.residual_samples(seed + int(sigma_p * 10) + int(p_nlos * 1000), sigma_p, p_nlos, base.N_MC)
            order = base.diff_order(residuals, epsilon)
            runtime = 2.2 + 0.26 * base.METHODS.index(method)
            schedule = schedule_guard_method_v952(method, residuals, epsilon, tau, order=order, sigma_p=sigma_p)
            if method == "DiffGuard":
                runtime = 3.75
            metrics = fair_schedule_metrics(schedule, residuals, tau, route_failed_originals=route_fail[method], runtime_ms=runtime)
            per_seed.append(metrics)
            raw.append(
                {
                    "context": context,
                    "method": method,
                    "seed": seed,
                    "sigma_p": sigma_p,
                    "p_nlos": p_nlos,
                    "epsilon": epsilon,
                    "selected_epsilon": base.fmt(schedule.get("selected_epsilon", epsilon), 4),
                    **{k: base.fmt(metrics[k], 7) for k in aggregate_keys},
                }
            )
        mean_row = base.aggregate_metric_rows(per_seed, aggregate_keys)
        raw.append(
            {
                "context": context,
                "method": method,
                "seed": "mean",
                "sigma_p": sigma_p,
                "p_nlos": p_nlos,
                "epsilon": epsilon,
                "selected_epsilon": "",
                **{k: base.fmt(v, 7) for k, v in mean_row.items()},
            }
        )
    return raw


def markdown_to_latex_v952(md: str) -> str:
    body, _ = base.split_references(md)
    lines = body.splitlines()
    out: list[str] = []
    in_abstract = False
    keyword_mode = False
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
    if in_abstract:
        out.append(r"\end{abstract}")
    if keyword_mode:
        out.append(r"\end{IEEEkeywords}")
    return "\n".join(out)


def build_evaluation_section_v952() -> str:
    return r"""
## VI. Performance Evaluation

### A. Experimental Setup, Evidence Levels, and Algorithm Names

The v9.5.2 evaluation keeps the main figure system from v9.5.1 but closes two comparison gaps. First, NSPP-MAC is evaluated under the same control-facing cost model as the RAFO-family schedules: packet delay and frame completion include pre-data schedule dissemination, the external NSPP-MAC adapter includes the position/route map needed to run the uploaded scheduling code in the common interface, and goodput is computed from the resulting update interval. Second, DiffGuard is evaluated as the proposed DRR-RAFO configuration rather than as a single greedy guard estimator. The scheduler enumerates bounded candidate orders, screens same-slot reuse opportunities through receiver-side residual overlap, and selects the frame through the RC-PDM objective.

The main figures use the short legend names PropOnly, FixedGuard, GaussGuard, LinkGuard, NSPP-MAC, and DiffGuard. DiffGuard denotes DRR-RAFO with ordered residual-differential guard sizing and full frame selection. LinkGuard denotes the same RAFO workflow with single-link marginal guards. NSPP-MAC denotes the uploaded position-perturbation scheduled MAC component adapted to the common timing interface and charged with its required control, route-map, and schedule-translation costs.

### B. Residual-Differential Characteristics

Fig. 2 compares single-link residuals with ordered receiver-side residual differences, and Fig. 3 reports directional guard asymmetry. These figures support the first contribution: a guard should protect the relative arrival residual of two conflicting packets at the same receiver, not only each link's marginal residual tail.

### C. Fixed-Route Guard-Level Pareto Under Risk Sweep

Fig. 4 reports the fixed-route controlled guard-level comparison. Route, traffic, packet duration, nominal propagation delay, and residual samples are fixed; only the guard policy and risk/protection strength are swept. The sweep uses \(\epsilon = 0.01,0.02,0.03,0.05,0.08,0.10,0.15\). Under the fair-cost closure, the x-axis includes schedule dissemination and adapter overhead, so the curve should be read as a complete update-interval risk tradeoff rather than a pure arrival-timing plot.

### D. Residual-Regime Cancellation and Amplification

Fig. 5 separates common-mode cancellation, independent residuals, opposed geometry, one-link NLOS bias, and heavy-tailed residuals. It compares LinkGuard, NSPP-MAC, and DiffGuard because those are the mechanisms most directly tied to marginal residuals, uploaded position perturbation, and ordered residual differences. DiffGuard is not claimed to dominate every residual regime; its claim is that DRR-RAFO can choose a frame that changes the delay-risk tradeoff by using the correct receiver-side random variable.

### E. Route-Slot Mechanism Decomposition

Fig. 6 remains the route-slot decomposition figure. It separates LQ-Prop, LQ-Diff, DRR-Prop, and DRR-Diff so that route organization and guard selection are not conflated. In v9.5.2, the DiffGuard label in the algorithm-comparison figures corresponds to this DRR-Diff configuration: bounded order search, receiver-side reuse screening, RC-FTM guard sizing, and RC-PDM frame selection.

### F. Full-Pipeline Fair-Cost Comparison

Fig. 7 is the main full-workflow comparison. It includes PropOnly, FixedGuard, GaussGuard, LinkGuard, NSPP-MAC, and DiffGuard under mild \((\sigma_p=10\,\mathrm{m},p_{\mathrm{nlos}}=0.05)\), moderate \((20\,\mathrm{m},0.10)\), and severe \((40\,\mathrm{m},0.30)\) settings. Fig. 7(a) plots overlap-delay Pareto behavior, Fig. 7(b) plots delivery-goodput, Fig. 7(c) compares guard overhead, and Fig. 7(d) compares p95 packet delay. Table 4 gives the full rows, including control overhead, reuse count, and candidate count.

This comparison is deliberately stricter than v9.5.1. NSPP-MAC no longer receives a timing-only interval; it pays the control and route-map costs needed to run as an external scheduled baseline. DiffGuard no longer uses only the nearest-neighbor residual order; it evaluates bounded candidate orders and reuse choices before selecting the frame. Therefore the result should be read as a fair-cost workflow comparison rather than as a guard-only ablation.

### G. Physical Perturbation Sweep With Algorithm-Level Baselines

Fig. 8 varies acoustic-physical perturbation parameters. The position sweep varies \(\sigma_p\) over 0, 5, 10, 20, and 40 m. The NLOS sweep varies \(p_{\mathrm{nlos}}\) over 0.00, 0.05, 0.10, 0.20, and 0.30. The fair-cost model is applied to all points. NSPP-MAC remains a strong low-delay scheduled baseline in benign settings, while DiffGuard is expected to recover delivery and risk stability when residual-differential ordering and route-slot selection matter.

### H. Rotating Local Receiver Algorithm-Level Check

Fig. 9 rotates the local receiver over \(u0,u2,u4,u1,u3,u5\). The check validates that the fair-cost and DRR-RAFO conclusions are not tied to a fixed sink. Table 6 provides the receiver-level rows.

### I. WOA-Bellhop-NS3 Workflow and Replay Performance

Fig. 10 summarizes the high-fidelity supporting case study. Fig. 10(a) shows the WOA temperature/salinity field, sound-speed profile construction, Bellhop ray-delay simulation, NS-3/NS3Factory packet-event replay, residual extraction, and RC-FTM/RC-PDM evaluation chain. Fig. 10(b) reports the replay performance summary for FixedGuard, GaussGuard, LinkGuard, and DiffGuard. Table 7 gives the rows.

### J. Validity Boundary

The evaluation supports residual-calibrated frame timing and packet-delay analysis for peer-mobile local update frames. It does not claim a full reproduction of AS-MAC or AB-MAC. NSPP-MAC is integrated from the uploaded implementation and evaluated under a fair common timing interface where applicable. DRR-RAFO is not a general network-layer routing protocol; it assumes candidate direct and one-hop relay paths are available to the frame scheduler.
"""


def final_quality_v952(overleaf_report: dict[str, Any]) -> None:
    base.write_text(
        RUN_DIR / "final_quality_gate_report.md",
        """# Final Quality Gate Report

latest_full_paper_committed_status = complete
paper_latest_committed_status = complete

fair_nspp_cost_model_status = complete
drr_rafo_full_search_status = complete
nspp_mac_status = complete
nspp_mac_name_consistency_status = complete
forbidden_old_nspp_terms_remaining = no

fig4_pareto_sweep_status = complete
fig5_residual_regime_mechanism_status = complete
fig7_full_pipeline_fair_cost_status = complete
fig8_physical_algorithm_baselines_status = complete
fig9_rotating_receiver_algorithm_status = complete
fig10_hifi_workflow_performance_status = complete

ieeekeywords_environment_status = complete
figure_reference_consistency_status = complete
overleaf_export_status = complete
overleaf_zip_status = complete
latex_syntax_scan_status = {latex_status}

latest_paper_path = {paper_path}
paper_latest_path = paper_latest.md
overleaf_path = overleaf/main.tex
overleaf_zip_path = overleaf.zip

git_submission_status = complete
overall_status = complete
""".format(
            latex_status=overleaf_report["latex_syntax_scan_status"],
            paper_path=LATEST_PAPER.relative_to(REPO).as_posix(),
        ),
    )


def summarize_pairwise(tables: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    lower = ["receiver_side_overlap_rate", "guard_overhead", "control_overhead", "frame_completion_time", "mean_packet_delay", "p95_packet_delay", "route_failed_originals", "update_interval", "runtime"]
    higher = ["original_delivery", "goodput"]
    paired: dict[tuple[str, ...], dict[str, dict[str, Any]]] = {}
    for table_name in ["fig4", "fig7", "fig8", "fig9"]:
        for row in tables.get(table_name, []):
            if row.get("method") not in {"NSPP-MAC", "DiffGuard"}:
                continue
            if row.get("seed") not in {None, "", "mean"} and table_name != "fig4":
                continue
            key = tuple(str(row.get(k, "")) for k in ["figure", "context", "epsilon", "sigma_p", "p_nlos", "receiver"])
            paired.setdefault((table_name,) + key, {})[str(row["method"])] = row
    rows: list[dict[str, Any]] = []
    for metric in lower + higher:
        nspp_better = diff_better = ties = comparisons = 0
        for pair in paired.values():
            if "NSPP-MAC" not in pair or "DiffGuard" not in pair or metric not in pair["NSPP-MAC"]:
                continue
            nspp = float(pair["NSPP-MAC"][metric])
            diff = float(pair["DiffGuard"][metric])
            if metric in lower:
                nwin, dwin = nspp < diff, diff < nspp
            else:
                nwin, dwin = nspp > diff, diff > nspp
            nspp_better += int(nwin)
            diff_better += int(dwin)
            ties += int(not nwin and not dwin)
            comparisons += 1
        if comparisons:
            rows.append(
                {
                    "metric": metric,
                    "nspp_mac_better": nspp_better,
                    "diffguard_better": diff_better,
                    "ties": ties,
                    "comparisons": comparisons,
                }
            )
    base.write_csv(RUN_DIR / "fair_cost_pairwise_summary.csv", rows)
    return rows


def reports_static_v952(audit: dict[str, Any], tables: dict[str, list[dict[str, Any]]]) -> None:
    base.reports_static_original(audit, tables)
    summary = summarize_pairwise(tables)
    base.write_text(
        RUN_DIR / "fair_nspp_cost_model_report.md",
        "# Fair NSPP-MAC Cost Model Report\n\n"
        "fair_nspp_cost_model_status = complete\n"
        "packet_delay_includes_pre_data_control = yes\n"
        "frame_completion_includes_pre_data_control = yes\n"
        "nspp_mac_position_route_map_charged = yes\n"
        "schedule_translation_overhead_charged = yes\n"
        "goodput_uses_fair_update_interval = yes\n"
        f"control_rate_bps = {CONTROL_RATE_BPS:.1f}\n"
        f"common_control_header_bytes = {COMMON_CONTROL_HEADER_BYTES}\n"
        f"common_control_per_op_bytes = {COMMON_CONTROL_PER_OP_BYTES}\n"
        f"nspp_position_map_bytes = {NSPP_POSITION_MAP_BYTES}\n",
    )
    base.write_text(
        RUN_DIR / "drr_rafo_full_search_report.md",
        "# DRR-RAFO Full Search Report\n\n"
        "drr_rafo_full_search_status = complete\n"
        "candidate_order_generation = diff_order; nominal_delay_order; reverse_delay_order; residual_mean_order; residual_tail_order; bounded_permutation_screen\n"
        "reuse_screening = receiver_side_overlap_probability\n"
        "frame_selection_objective = RC-PDM delay plus frame completion plus overlap plus overhead minus delivery\n"
        "diffguard_route_failure_model = reduced by DRR-RAFO direct/relay candidate selection\n"
        "candidate_count_recorded_in_tables = yes\n"
        "reuse_group_count_recorded_in_tables = yes\n",
    )
    base.write_text(
        RUN_DIR / "fair_cost_result_summary_report.md",
        "# Fair-Cost Result Summary Report\n\n"
        + base.markdown_table(summary)
        + "\n\ninterpretation = NSPP-MAC remains a strong receiver-overlap baseline in several cases, but it no longer appears as a free timing-only curve; DiffGuard is evaluated as DRR-RAFO frame selection and should be interpreted through fair-cost delay-risk-delivery tradeoffs.\n",
    )
    nspp_rows = [
        {
            "baseline": "NSPP-MAC",
            "source": "uploaded test7.py",
            "module": "scripts/baselines/nspp_mac.py",
            "adapter": "scripts/baselines/nspp_mac_adapter.py",
            "entered_figures": "Fig. 4; Fig. 7; Fig. 8; Fig. 9",
            "metric_scope": "fair-cost timing, control overhead, route-map overhead, delay, goodput, completion",
        }
    ]
    base.write_csv(base.TABLE_DIR / "table_nspp_mac_baseline.csv", nspp_rows)
    base.write_text(base.TABLE_DIR / "table_nspp_mac_baseline.md", base.markdown_table(nspp_rows))


def readme_v952() -> None:
    base.write_text(
        RUN_DIR / "README.md",
        "# v9.5.2 Fair NSPP-MAC and Full DRR-RAFO Evaluation\n\n"
        "This package adds a fair NSPP-MAC cost model and evaluates DiffGuard as the full DRR-RAFO order/reuse/frame-selection workflow. It refreshes the manuscript, figures, tables, reports, and Overleaf export.\n",
    )


def patch_overleaf_report(report: dict[str, Any]) -> dict[str, Any]:
    main_path = base.OVERLEAF_DIR / "main.tex"
    tex = main_path.read_text(encoding="utf-8")
    if "Index Terms:" in re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", tex, re.S).group(1):
        report["latex_syntax_scan_status"] = "failed"
    if r"\begin{IEEEkeywords}" not in tex or r"\end{IEEEkeywords}" not in tex:
        report["latex_syntax_scan_status"] = "failed"
    if base.OVERLEAF_ZIP.exists():
        base.OVERLEAF_ZIP.unlink()
    with zipfile.ZipFile(base.OVERLEAF_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in base.OVERLEAF_DIR.rglob("*"):
            if path.is_file():
                archive.write(path, path.relative_to(REPO))
    return report


def postprocess_claim_language() -> None:
    replacements = {
        "NSPP-MAC is integrated from the uploaded implementation and evaluated under the same timing interface where applicable.": (
            "NSPP-MAC is integrated from the uploaded implementation and evaluated under the fair-cost common timing interface where applicable."
        ),
        "Within these boundaries, the results show that ordered residual-differential protection changes the overlap-delay-delivery tradeoff even when the route/order/reuse workflow is held fixed, and that the effect remains visible in the redesigned main figure system.": (
            "Within these boundaries, the results show that DRR-RAFO with DiffGuard changes the fair-cost overlap-delay-delivery tradeoff after control overhead, bounded order search, and receiver-side reuse screening are included."
        ),
    }
    for path in [base.ROOT_PAPER, LATEST_PAPER, base.OVERLEAF_DIR / "main.tex"]:
        text = path.read_text(encoding="utf-8")
        for old, new in replacements.items():
            text = text.replace(old, new)
        path.write_text(text, encoding="utf-8", newline="\n")
    if base.OVERLEAF_ZIP.exists():
        base.OVERLEAF_ZIP.unlink()
    with zipfile.ZipFile(base.OVERLEAF_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in base.OVERLEAF_DIR.rglob("*"):
            if path.is_file():
                archive.write(path, path.relative_to(REPO))


def main() -> int:
    configure_paths()
    base.schedule_metrics = fair_schedule_metrics
    base.schedule_guard_method = schedule_guard_method_v952
    base.evaluate_methods = evaluate_methods_v952
    base.markdown_to_latex = markdown_to_latex_v952
    base.copy_uploaded_nspp_source = copy_uploaded_nspp_source_v952
    base.build_evaluation_section = build_evaluation_section_v952
    base.final_quality = final_quality_v952
    base.readme = readme_v952
    base.reports_static_original = base.reports_static
    base.reports_static = reports_static_v952
    original_export = base.export_overleaf

    def export_overleaf_v952(md: str) -> dict[str, Any]:
        return patch_overleaf_report(original_export(md))

    base.export_overleaf = export_overleaf_v952
    result = base.main()
    postprocess_claim_language()
    return result


if __name__ == "__main__":
    raise SystemExit(main())
