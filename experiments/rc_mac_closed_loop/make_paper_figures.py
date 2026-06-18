#!/usr/bin/env python3
"""Generate simple paper-ready SVG drafts from closed-loop CSV outputs."""

from __future__ import annotations

import argparse
import html
import math
from pathlib import Path

import utils_metrics as u


COLORS = ["#1f4e79", "#c0504d", "#4f7f3f", "#8064a2", "#7f7f7f", "#f79646"]


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def bar_svg(path: Path, title: str, labels: list[str], values: list[float], ylabel: str) -> None:
    width, height = 760, 360
    left, right, top, bottom = 72, 24, 42, 70
    plot_w = width - left - right
    plot_h = height - top - bottom
    vmax = max(max(values), 1e-9)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{width/2}" y="24" text-anchor="middle" font-family="Arial" font-size="15" font-weight="700">{esc(title)}</text>',
        f'<line x1="{left}" y1="{top+plot_h}" x2="{left+plot_w}" y2="{top+plot_h}" stroke="#222" stroke-width="1"/>',
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top+plot_h}" stroke="#222" stroke-width="1"/>',
        f'<text x="18" y="{top+plot_h/2}" transform="rotate(-90 18 {top+plot_h/2})" text-anchor="middle" font-family="Arial" font-size="12">{esc(ylabel)}</text>',
    ]
    step = plot_w / max(len(values), 1)
    bar_w = step * 0.58
    for i, (label, value) in enumerate(zip(labels, values)):
        x = left + i * step + (step - bar_w) / 2
        h = plot_h * value / vmax
        y = top + plot_h - h
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{h:.1f}" fill="{COLORS[i % len(COLORS)]}"/>')
        parts.append(f'<text x="{x+bar_w/2:.1f}" y="{top+plot_h+18}" text-anchor="middle" font-family="Arial" font-size="10">{esc(label)}</text>')
        parts.append(f'<text x="{x+bar_w/2:.1f}" y="{max(y-5, top+10):.1f}" text-anchor="middle" font-family="Arial" font-size="10">{value:.3f}</text>')
    for tick in range(5):
        val = vmax * tick / 4
        y = top + plot_h - plot_h * tick / 4
        parts.append(f'<line x1="{left-4}" y1="{y:.1f}" x2="{left}" y2="{y:.1f}" stroke="#222"/>')
        parts.append(f'<text x="{left-8}" y="{y+4:.1f}" text-anchor="end" font-family="Arial" font-size="10">{val:.3f}</text>')
    parts.append("</svg>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results-dir", type=Path, default=Path(__file__).parent / "results")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent / "results" / "paper_figures")
    args = parser.parse_args()

    mechanism_dir = args.results_dir / "mechanism_validation_full"
    if not mechanism_dir.exists():
        mechanism_dir = args.results_dir / "mechanism_validation"
    summary_path = mechanism_dir / "summary.csv"
    if summary_path.exists():
        rows = u.read_csv(summary_path)
        filtered = [
            r for r in rows
            if r["topology"] == "chain"
            and r["residual_model"] == "positively_correlated"
            and r["comparison"] == "same_frame"
        ]
        labels = [r["scheme"].replace("full_rc_mac_", "full_").replace("_", "\n") for r in filtered]
        values = [float(r["timing_collision_rate_mean"]) for r in filtered]
        bar_svg(args.output_dir / "fig_mechanism_timing_collision_controlled.svg", "Controlled Residual: Timing-Collision Rate", labels, values, "rate")
    residual_path = mechanism_dir / "residual_characteristics.csv"
    if residual_path.exists():
        rows = u.read_csv(residual_path)
        labels = [r["residual_model"].replace("_", "\n") for r in rows[:8]]
        values = [abs(float(r["pairwise_residual_correlation_mean"])) if r["pairwise_residual_correlation_mean"] not in ("", "nan") and math.isfinite(float(r["pairwise_residual_correlation_mean"])) else 0.0 for r in rows[:8]]
        bar_svg(args.output_dir / "fig_residual_correlation_controlled.svg", "Controlled Residual: Pairwise Correlation Magnitude", labels, values, "|corr|")
    runtime_dir = args.results_dir / "scalability_runtime_full"
    if not runtime_dir.exists():
        runtime_dir = args.results_dir / "scalability_runtime"
    runtime_path = runtime_dir / "runtime_summary.csv"
    if runtime_path.exists():
        rows = u.read_csv(runtime_path)
        grouped: dict[str, list[float]] = {}
        for row in rows:
            grouped.setdefault(str(row["node_count"]), []).append(float(row["computation_time_ms_total"]))
        labels = sorted(grouped, key=lambda x: int(float(x)))
        values = [sum(grouped[label]) / len(grouped[label]) for label in labels]
        bar_svg(args.output_dir / "fig_scalability_runtime_controlled.svg", "Controlled Runtime Sweep", [f"N={label}" for label in labels], values, "total ms")
    print(f"wrote figures under {args.output_dir}")


if __name__ == "__main__":
    main()
