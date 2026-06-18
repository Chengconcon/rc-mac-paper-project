#!/usr/bin/env python3
"""Generate IEEE-style single-figure outputs for matched baselines and WOA replay."""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import utils_metrics as u


COLORS = ["#0072BD", "#D95319", "#7E2F8E", "#77AC30", "#4DBEEE", "#A2142F", "#000000"]
MARKERS = ["o", "s", "^", "D", "v", "P", "x"]
MODEL_LABEL = {
    "independent_gaussian": "Ind.",
    "positively_correlated": "Pos.",
    "bursty_positive": "Burst",
    "heavy_tailed": "Heavy",
}
TOPO_LABEL = {"chain": "Chain", "mesh": "Mesh", "local_cluster": "Cluster"}


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "font.size": 8,
            "axes.labelsize": 8,
            "axes.titlesize": 8,
            "legend.fontsize": 6.8,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "axes.linewidth": 0.7,
            "lines.linewidth": 1.05,
            "lines.markersize": 3.8,
            "figure.dpi": 300,
            "savefig.dpi": 300,
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
        }
    )


def avg(rows: list[dict[str, str]], key: str, mult: float = 1.0) -> float:
    vals = []
    for row in rows:
        try:
            vals.append(float(row[key]) * mult)
        except (KeyError, TypeError, ValueError):
            pass
    return u.mean(vals)


def save(fig: plt.Figure, out: Path, stem: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(pad=0.55)
    fig.savefig(out / f"{stem}.svg", bbox_inches="tight")
    fig.savefig(out / f"{stem}.pdf", bbox_inches="tight")
    plt.close(fig)


def plot_native(
    rows: list[dict[str, str]],
    out: Path,
    stem: str,
    schemes: list[str],
    title_prefix: str,
) -> list[dict[str, object]]:
    models = ["independent_gaussian", "positively_correlated", "bursty_positive", "heavy_tailed"]
    source: list[dict[str, object]] = []
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.25))
    for ax, metric, ylabel, mult, panel in [
        (axes[0], "timing_collision_rate_mean", "collision rate (%)", 100.0, "(a) Timing collisions"),
        (axes[1], "mean_packet_delay_s_mean", "mean delay (s)", 1.0, "(b) Packet delay"),
    ]:
        x = list(range(len(models)))
        for i, scheme in enumerate(schemes):
            vals = []
            for model in models:
                sr = [r for r in rows if r["comparison"] == "full_scheduler" and r["scheme"] == scheme and r["residual_model"] == model]
                value = avg(sr, metric, mult)
                vals.append(value)
                source.append({"figure": stem, "panel": panel, "scheme": scheme, "residual_model": model, metric: value, "comparison": "full_scheduler"})
            ax.plot(x, vals, marker=MARKERS[i], color=COLORS[i], markerfacecolor="white", label=scheme)
        ax.set_xticks(x, [MODEL_LABEL[m] for m in models])
        ax.set_ylabel(ylabel)
        ax.set_title(panel, loc="left")
    axes[0].text(0.01, 1.08, title_prefix, transform=axes[0].transAxes, fontsize=8, fontweight="bold")
    axes[1].legend(frameon=True, edgecolor="0.2", fancybox=False, ncol=1)
    save(fig, out, stem)
    u.write_csv(out / f"{stem}_source.csv", source)
    return source


def plot_unified(rows: list[dict[str, str]], out: Path) -> list[dict[str, object]]:
    topologies = ["chain", "mesh", "local_cluster"]
    schemes = ["Nominal", "Fixed", "Link-level", "Gaussian-2sigma", "Full RC-MAC"]
    source: list[dict[str, object]] = []
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.25))
    x = list(range(len(topologies)))
    width = 0.14
    for ax, metric, ylabel, mult, panel in [
        (axes[0], "timing_collision_rate_mean", "collision rate (%)", 100.0, "(a) Timing collisions"),
        (axes[1], "mean_packet_delay_s_mean", "mean delay (s)", 1.0, "(b) Packet delay"),
    ]:
        for i, scheme in enumerate(schemes):
            vals = []
            for topology in topologies:
                sr = [r for r in rows if r["comparison"] == "full_scheduler" and r["scheme"] == scheme and r["topology"] == topology]
                value = avg(sr, metric, mult)
                vals.append(value)
                source.append({"figure": "fig_baseline_unified_peer_mobile", "panel": panel, "scheme": scheme, "topology": topology, metric: value, "comparison": "full_scheduler"})
            ax.bar([v + (i - 2) * width for v in x], vals, width=width, facecolor="white", edgecolor=COLORS[i], linewidth=0.85, label=scheme)
        ax.set_xticks(x, [TOPO_LABEL[t] for t in topologies])
        ax.set_ylabel(ylabel)
        ax.set_title(panel, loc="left")
    axes[1].legend(frameon=True, edgecolor="0.2", fancybox=False, ncol=1)
    save(fig, out, "fig_baseline_unified_peer_mobile")
    u.write_csv(out / "fig_baseline_unified_peer_mobile_source.csv", source)
    return source


def plot_woa(rows: list[dict[str, str]], out: Path, metric: str, ylabel: str, mult: float, stem: str) -> list[dict[str, object]]:
    labels = ["aligned", "seasonal", "spatial", "compound"]
    schemes = ["Nominal", "Fixed", "Link-level", "Gaussian-2sigma", "Full RC-MAC"]
    source: list[dict[str, object]] = []
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    x = list(range(len(labels)))
    for i, scheme in enumerate(schemes):
        vals = []
        for label in labels:
            sr = [r for r in rows if r["comparison"] == "full_scheduler" and r["scheme"] == scheme and r["mismatch_label"] == label]
            value = avg(sr, metric, mult)
            vals.append(value)
            source.append({"figure": stem, "scheme": scheme, "mismatch_label": label, metric: value, "comparison": "full_scheduler", "timing_replay_only": True})
        ax.plot(x, vals, marker=MARKERS[i], color=COLORS[i], markerfacecolor="white", label=scheme)
    ax.set_xticks(x, [v[:4].title() for v in labels])
    ax.set_ylabel(ylabel)
    ax.legend(frameon=True, edgecolor="0.2", fancybox=False)
    save(fig, out, stem)
    u.write_csv(out / f"{stem}_source.csv", source)
    return source


def write_manifest(out: Path, generated: dict[str, int], gaps: list[str]) -> None:
    lines = [
        "# Baseline and WOA Figure Manifest",
        "",
        "| Figure | SVG/PDF | Source CSV | Source rows |",
        "|---|---|---|---:|",
    ]
    for stem, count in generated.items():
        lines.append(f"| `{stem}` | `{stem}.svg` / `{stem}.pdf` | `{stem}_source.csv` | {count} |")
    if gaps:
        lines.extend(["", "## Gaps", ""])
        lines.extend(f"- {gap}" for gap in gaps)
    (out / "figure_manifest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, default=Path(__file__).parent / "results")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent / "results" / "paper_figures_baseline_woa")
    args = parser.parse_args()
    style()
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    baseline = args.results_dir / "matched_baseline_comparison"
    woa = args.results_dir / "woa_robustness_matrix"
    generated: dict[str, int] = {}
    gaps: list[str] = []
    if (baseline / "native_asmac_style_summary.csv").exists():
        rows = u.read_csv(baseline / "native_asmac_style_summary.csv")
        generated["fig_baseline_native_as_chain"] = len(plot_native(rows, out, "fig_baseline_native_as_chain", ["ASSeq-Nominal", "ASSeq-Fixed", "ASSeq-Link", "ASSeq-RCGuard", "Full RC-MAC restricted"], "ASSeq-like chain baseline"))
    else:
        gaps.append("native_asmac_style_summary.csv missing")
    if (baseline / "native_abmac_style_summary.csv").exists():
        rows = u.read_csv(baseline / "native_abmac_style_summary.csv")
        generated["fig_baseline_native_ab_formation"] = len(plot_native(rows, out, "fig_baseline_native_ab_formation", ["ABVar-Nominal", "ABVar-Fixed", "ABVar-Link", "ABVar-RCGuard", "Full RC-MAC restricted"], "ABVar-like formation baseline"))
    else:
        gaps.append("native_abmac_style_summary.csv missing")
    if (baseline / "unified_peer_mobile_summary.csv").exists():
        rows = u.read_csv(baseline / "unified_peer_mobile_summary.csv")
        generated["fig_baseline_unified_peer_mobile"] = len(plot_unified(rows, out))
    else:
        gaps.append("unified_peer_mobile_summary.csv missing")
    if (woa / "woa_scheduler_summary.csv").exists():
        rows = u.read_csv(woa / "woa_scheduler_summary.csv")
        generated["fig_woa_matrix_timing_collision"] = len(plot_woa(rows, out, "timing_collision_rate_mean", "collision rate (%)", 100.0, "fig_woa_matrix_timing_collision"))
        generated["fig_woa_matrix_delay"] = len(plot_woa(rows, out, "mean_packet_delay_s_mean", "mean delay (s)", 1.0, "fig_woa_matrix_delay"))
    else:
        gaps.append("woa_scheduler_summary.csv missing")
    if gaps:
        (out / "gap_and_blockers.md").write_text("\n".join(f"- {gap}" for gap in gaps) + "\n", encoding="utf-8")
    write_manifest(out, generated, gaps)
    print(f"Wrote baseline/WOA figures to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

