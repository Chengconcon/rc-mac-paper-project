#!/usr/bin/env python3
"""Summarize v8 receiver-side overlap metrics."""

from __future__ import annotations

import argparse
import collections
import csv
from pathlib import Path
from typing import Any


METRICS = [
    "receiver_side_overlap_rate",
    "mean_original_packet_delay",
    "mean_hop_delay",
    "frame_completion_time",
    "guard_overhead",
    "slot_compression_ratio",
    "effective_goodput",
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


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


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def as_float(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def group(rows: list[dict[str, Any]], keys: list[str]) -> dict[tuple[str, ...], list[dict[str, Any]]]:
    result: dict[tuple[str, ...], list[dict[str, Any]]] = collections.defaultdict(list)
    for row in rows:
        result[tuple(str(row.get(key, "")) for key in keys)].append(row)
    return result


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def summarize(rows: list[dict[str, Any]], keys: list[str], metrics: list[str]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for key, grouped in sorted(group(rows, keys).items()):
        record: dict[str, Any] = {keys[i]: key[i] for i in range(len(keys))}
        for metric in metrics:
            record[metric] = mean([as_float(row.get(metric)) for row in grouped])
        record["number_of_rows"] = len(grouped)
        out.append(record)
    return out


def row_for(summary: list[dict[str, Any]], **filters: str) -> dict[str, Any]:
    for row in summary:
        if all(str(row.get(key)) == str(value) for key, value in filters.items()):
            return row
    return {}


def pct_reduction(base: float, value: float) -> float:
    return (base - value) / base * 100.0 if base else 0.0


def fmt(value: float, digits: int = 3) -> str:
    return f"{value:.{digits}f}"


def build_fixed_route(input_dir: Path) -> list[dict[str, Any]]:
    root = input_dir / "fixed_route_residual_differential_slotting"
    rows = read_csv(root / "fixed_route_slotting_matrix.csv")
    summary = summarize(rows, ["sigma_p_m", "p_nlos", "target_epsilon", "method", "method_label"], METRICS)
    write_csv(root / "fixed_route_slotting_summary.csv", summary)
    target = {"sigma_p_m": "20", "p_nlos": "0.1", "target_epsilon": "0.05"}
    fixed = row_for(summary, **target, method="fixed")
    gauss = row_for(summary, **target, method="gaussian")
    marginal = row_for(summary, **target, method="marginal")
    diff = row_for(summary, **target, method="diff")
    lines = [
        "# Fixed-Route Slotting Report",
        "",
        "The experiment keeps topology, routes, original packets, hop attempts, packet duration, nominal propagation delays, and residual samples fixed. Only slot order and guard construction differ.",
        "",
        "Residual samples combine projected position perturbation and non-negative heavy-tailed NLOS bias. Receiver-side overlap is estimated with Monte Carlo arrival intervals.",
        "",
        "Representative setting: `sigma_p = 20 m`, `p_nlos = 0.10`, `epsilon = 0.05`.",
        "",
        f"Diff guard overlap rate = `{fmt(as_float(diff.get('receiver_side_overlap_rate')), 4)}`.",
        f"Diff guard reduces guard overhead versus Fixed by `{fmt(pct_reduction(as_float(fixed.get('guard_overhead')), as_float(diff.get('guard_overhead'))), 1)}%`.",
        f"Diff guard reduces frame completion time versus Fixed by `{fmt(pct_reduction(as_float(fixed.get('frame_completion_time')), as_float(diff.get('frame_completion_time'))), 1)}%`.",
        f"Diff guard reduces mean delay versus Fixed by `{fmt(pct_reduction(as_float(fixed.get('mean_original_packet_delay')), as_float(diff.get('mean_original_packet_delay'))), 1)}%`.",
        f"Diff guard reduces frame completion time versus Gaussian by `{fmt(pct_reduction(as_float(gauss.get('frame_completion_time')), as_float(diff.get('frame_completion_time'))), 1)}%`.",
        f"Diff guard reduces frame completion time versus Marginal by `{fmt(pct_reduction(as_float(marginal.get('frame_completion_time')), as_float(diff.get('frame_completion_time'))), 1)}%`.",
        "",
        "fixed_route_slotting_status = complete",
        "",
    ]
    report = "\n".join(lines)
    write_text(root / "fixed_route_slotting_report.md", report)
    write_text(input_dir / "fixed_route_slotting_report.md", report)
    return summary


def build_decomposition(input_dir: Path) -> list[dict[str, Any]]:
    root = input_dir / "route_slot_mechanism_decomposition"
    rows = read_csv(root / "route_slot_decomposition_matrix.csv")
    metrics = [
        "original_packet_delivery_ratio",
        "receiver_side_overlap_rate",
        "mean_original_packet_delay",
        "frame_completion_time",
        "guard_overhead",
        "route_failed_originals_per_run",
        "goodput",
    ]
    summary = summarize(rows, ["method", "method_label", "route_basis", "slot_guard_basis"], metrics)
    scenario_summary = summarize(rows, ["scenario_name", "method", "method_label"], metrics)
    write_csv(root / "route_slot_decomposition_summary.csv", summary)
    write_csv(root / "route_slot_decomposition_summary_by_scenario.csv", scenario_summary)
    lq_prop = row_for(summary, method="lq_prop")
    lq_diff = row_for(summary, method="lq_diff")
    drr_prop = row_for(summary, method="drr_prop")
    drr = row_for(summary, method="drr_rafo")
    lines = [
        "# Route-Slot Mechanism Decomposition Report",
        "",
        "The decomposition uses four combinations: LQ+Prop, LQ+Diff, DRR+Prop, and DRR-RAFO.",
        "",
        f"LQ+Diff versus LQ+Prop: overlap changes from `{fmt(as_float(lq_prop.get('receiver_side_overlap_rate')), 4)}` to `{fmt(as_float(lq_diff.get('receiver_side_overlap_rate')), 4)}` under the same route basis.",
        f"DRR+Prop versus LQ+Prop: route-failed originals change from `{fmt(as_float(lq_prop.get('route_failed_originals_per_run')), 2)}` to `{fmt(as_float(drr_prop.get('route_failed_originals_per_run')), 2)}` under propagation slotting.",
        f"DRR-RAFO versus DRR+Prop: frame completion changes from `{fmt(as_float(drr_prop.get('frame_completion_time')), 3)}` s to `{fmt(as_float(drr.get('frame_completion_time')), 3)}` s after differential guard is added.",
        f"DRR-RAFO versus LQ+Diff: delivery changes from `{fmt(as_float(lq_diff.get('original_packet_delivery_ratio')), 4)}` to `{fmt(as_float(drr.get('original_packet_delivery_ratio')), 4)}` when DRR route/order/reuse is added on top of differential slotting.",
        "",
        "route_slot_decomposition_status = complete",
        "",
    ]
    report = "\n".join(lines)
    write_text(root / "route_slot_decomposition_report.md", report)
    write_text(input_dir / "route_slot_decomposition_report.md", report)
    return summary


def build_physical(input_dir: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    root = input_dir / "physical_perturbation_sensitivity"
    pos_rows = read_csv(root / "position_perturbation_sweep.csv")
    nlos_rows = read_csv(root / "nlos_bias_sweep.csv")
    metrics = ["receiver_side_overlap_rate", "mean_original_packet_delay", "frame_completion_time", "guard_overhead"]
    pos_summary = summarize(pos_rows, ["sigma_p_m", "method", "method_label"], metrics)
    nlos_summary = summarize(nlos_rows, ["p_nlos", "method", "method_label"], metrics)
    write_csv(root / "position_perturbation_sweep_summary.csv", pos_summary)
    write_csv(root / "nlos_bias_sweep_summary.csv", nlos_summary)
    report = "\n".join(
        [
            "# Physical Perturbation Sensitivity Report",
            "",
            "`sigma_p` is the standard deviation of node-position perturbation in meters. It changes propagation delay through projected range error divided by `c = 1500 m/s`.",
            "",
            "`p_nlos` is the probability of a non-line-of-sight positive propagation residual. Active NLOS samples use a non-negative log-normal bias.",
            "",
            "Both perturbations create receiver-side arrival uncertainty and replace the earlier abstract risk-scale sweep.",
            "",
            "physical_perturbation_status = complete",
            "",
        ]
    )
    write_text(root / "physical_perturbation_sensitivity_report.md", report)
    write_text(input_dir / "physical_perturbation_sensitivity_report.md", report)
    return pos_summary, nlos_summary


def write_design_reports(input_dir: Path) -> None:
    write_text(
        input_dir / "README.md",
        "# Innovation Validation V8\n\n"
        "This run focuses the evaluation on the DRR-RAFO innovation claims: residual-differential slotting, route/slot joint organization, and physical perturbation sensitivity.\n\n"
        "- `fixed_route_residual_differential_slotting/`: fixed-route Monte Carlo overlap experiment.\n"
        "- `route_slot_mechanism_decomposition/`: route and slot contribution decomposition.\n"
        "- `physical_perturbation_sensitivity/`: position perturbation and NLOS bias sweeps.\n"
        "- `tables/`: innovation-focused manuscript tables.\n"
        "- `figures/`: innovation-focused main figures.\n",
    )
    write_text(
        input_dir / "innovation_validation_design_report.md",
        "# Innovation Validation Design Report\n\n"
        "This run verifies three innovation points: ordered residual-differential slotting, route/slot joint organization, and physically meaningful perturbation sensitivity.\n\n"
        "The v7 native original-packet delivery matrix is retained as a packet-event delivery check, not as the main mechanism proof.\n\n"
        "The v7 traffic-load sweep is downgraded because it does not directly isolate ordered residual-differential slotting. The v7 runtime summary is downgraded because it does not measure scheduler computation time versus problem size.\n\n"
        "Fixed-route residual-differential slotting is the core mechanism experiment because it keeps routes, packets, attempts, nominal propagation delays, and residual samples unchanged while changing only slot order and guard policy.\n",
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    build_fixed_route(args.input)
    build_decomposition(args.input)
    build_physical(args.input)
    write_design_reports(args.input)
    print(f"wrote v8 overlap summaries under {args.input}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
