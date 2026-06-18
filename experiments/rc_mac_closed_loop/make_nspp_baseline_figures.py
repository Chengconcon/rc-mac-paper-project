#!/usr/bin/env python3
"""Generate NSPP-style baseline figures for native and unified comparisons."""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import utils_metrics as u


COLORS = ["#0072BD", "#D95319", "#7E2F8E", "#77AC30", "#4DBEEE", "#A2142F"]
MARKERS = ["o", "s", "^", "D", "v", "P"]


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


def save(fig: plt.Figure, out: Path, stem: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(pad=0.55)
    fig.savefig(out / f"{stem}.svg", bbox_inches="tight")
    fig.savefig(out / f"{stem}.pdf", bbox_inches="tight")
    plt.close(fig)


def f(row: dict[str, str], key: str) -> float:
    try:
        return float(row.get(key, "nan"))
    except ValueError:
        return math.nan


def source_and_plot(
    rows: list[dict[str, str]],
    out: Path,
    stem: str,
    x_key: str,
    y_key: str,
    xlabel: str,
    ylabel: str,
    schemes: list[str],
    source_extra: dict[str, object] | None = None,
) -> list[dict[str, object]]:
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    source: list[dict[str, object]] = []
    source_extra = source_extra or {}
    for i, scheme in enumerate(schemes):
        sr = [r for r in rows if r["scheme"] == scheme]
        sr = sorted(sr, key=lambda r: f(r, x_key))
        xs = [f(r, x_key) for r in sr]
        ys = [f(r, y_key) for r in sr]
        if not xs:
            continue
        ax.plot(xs, ys, marker=MARKERS[i % len(MARKERS)], color=COLORS[i % len(COLORS)], markerfacecolor="white", label=scheme)
        for row, x, y in zip(sr, xs, ys):
            item = {"figure": stem, "scheme": scheme, x_key: x, y_key: y}
            item.update(source_extra)
            for optional in ("eta", "payload_tx_s", "offered_load_lambda", "node_count", "adaptation_mode", "topology"):
                if optional in row:
                    item[optional] = row[optional]
            source.append(item)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.legend(frameon=True, edgecolor="0.2", fancybox=False)
    save(fig, out, stem)
    u.write_csv(out / f"{stem}_source.csv", source)
    return source


def eta_tradeoff(rows: list[dict[str, str]], out: Path) -> list[dict[str, object]]:
    schemes = [r["scheme"] for r in rows if r["scheme"].startswith("NSPPChance")]
    schemes = sorted(set(schemes), key=lambda s: f(next(r for r in rows if r["scheme"] == s), "eta"))
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    source: list[dict[str, object]] = []
    xs = []
    ys = []
    labels = []
    for scheme in schemes:
        sr = [r for r in rows if r["scheme"] == scheme]
        if not sr:
            continue
        delay = sum(f(r, "mean_end_to_end_latency_s_mean") for r in sr) / len(sr)
        coll = sum(f(r, "collision_probability_mean") * 100.0 for r in sr) / len(sr)
        analytical = sum(f(r, "analytical_collision_probability_mean") * 100.0 for r in sr) / len(sr)
        empirical = sum(f(r, "empirical_collision_probability_mean") * 100.0 for r in sr) / len(sr)
        eta = sr[0].get("eta", "")
        xs.append(delay)
        ys.append(coll)
        labels.append(eta)
        source.append({"figure": "fig_nspp_eta_collision_delay_tradeoff", "scheme": scheme, "eta": eta, "mean_latency_s": delay, "collision_probability_percent": coll, "analytical_collision_probability_percent": analytical, "empirical_collision_probability_percent": empirical})
    ax.plot(xs, ys, marker="o", color=COLORS[0], markerfacecolor="white")
    for x, y, label in zip(xs, ys, labels):
        ax.text(x, y, str(label), fontsize=6.4, ha="left", va="bottom")
    ax.set_xlabel("mean latency (s)")
    ax.set_ylabel("collision probability (%)")
    save(fig, out, "fig_nspp_eta_collision_delay_tradeoff")
    u.write_csv(out / "fig_nspp_eta_collision_delay_tradeoff_source.csv", source)
    return source


def order_search(rows: list[dict[str, str]], out: Path) -> list[dict[str, object]]:
    if not rows:
        return []
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    source: list[dict[str, object]] = []
    sr = sorted(rows, key=lambda r: f(r, "node_count"))
    xs = [f(r, "node_count") for r in sr]
    frame = [f(r, "frame_length_s_mean") for r in sr]
    empirical = [f(r, "empirical_collision_probability_mean") * 100.0 for r in sr]
    ax.plot(xs, frame, marker="o", color=COLORS[0], markerfacecolor="white", label="frame length")
    ax.set_xlabel("node number")
    ax.set_ylabel("frame length (s)")
    ax2 = ax.twinx()
    ax2.plot(xs, empirical, marker="s", color=COLORS[1], markerfacecolor="white", label="empirical collision")
    ax2.set_ylabel("collision probability (%)")
    for row, x, y, e in zip(sr, xs, frame, empirical):
        source.append(
            {
                "figure": "fig_nspp_order_search_boundary",
                "scheme": row.get("scheme", "NSPPChance-OrderSearch-eta093"),
                "node_count": x,
                "frame_length_s_mean": y,
                "empirical_collision_probability_percent": e,
                "order_count_evaluated_mean": row.get("order_count_evaluated_mean", ""),
                "order_strategy": row.get("order_strategy", ""),
            }
        )
    lines, labels = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines + lines2, labels + labels2, frameon=True, edgecolor="0.2", fancybox=False, loc="best")
    save(fig, out, "fig_nspp_order_search_boundary")
    u.write_csv(out / "fig_nspp_order_search_boundary_source.csv", source)
    return source


def unified_nspp(rows: list[dict[str, str]], out: Path) -> list[dict[str, object]]:
    topologies = ["chain", "mesh", "local_cluster"]
    schemes = ["Full RC-MAC", "NSPPChance-eta092", "NSPPChance-eta093", "NSPPChance-eta099"]
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    source: list[dict[str, object]] = []
    x = list(range(len(topologies)))
    for i, scheme in enumerate(schemes):
        vals = []
        for topology in topologies:
            sr = [
                r
                for r in rows
                if r["comparison"] == "full_scheduler"
                and r["scheme"] == scheme
                and r["topology"] == topology
                and r.get("adaptation_mode", "native_rc_mac") in {"native_rc_mac", "pairwise_conflict_adapted"}
            ]
            value = sum(f(r, "mean_packet_delay_s_mean") for r in sr) / len(sr) if sr else math.nan
            vals.append(value)
            source.append({"figure": "fig_unified_nspp_vs_rcmac", "scheme": scheme, "topology": topology, "mean_packet_delay_s_mean": value, "adaptation_mode": "native_rc_mac_or_pairwise_conflict_adapted"})
        ax.plot(x, vals, marker=MARKERS[i], color=COLORS[i], markerfacecolor="white", label=scheme)
    ax.set_xticks(x, ["Chain", "Mesh", "Cluster"])
    ax.set_ylabel("mean delay (s)")
    ax.legend(frameon=True, edgecolor="0.2", fancybox=False)
    save(fig, out, "fig_unified_nspp_vs_rcmac")
    u.write_csv(out / "fig_unified_nspp_vs_rcmac_source.csv", source)
    return source


def write_manifest(out: Path, generated: dict[str, int]) -> None:
    lines = ["# NSPP Baseline Figure Manifest", "", "| Figure | SVG/PDF | Source CSV | Rows |", "|---|---|---|---:|"]
    for stem, count in generated.items():
        lines.append(f"| `{stem}` | `{stem}.svg` / `{stem}.pdf` | `{stem}_source.csv` | {count} |")
    (out / "figure_manifest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, default=Path(__file__).parent / "results")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent / "results" / "paper_figures_nspp_baseline")
    args = parser.parse_args()
    style()
    native = args.results_dir / "nspp_native_comparison"
    matched = args.results_dir / "matched_baseline_comparison"
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    node_rows = u.read_csv(native / "nspp_node_scale_summary.csv")
    eta_rows = u.read_csv(native / "nspp_eta_sweep_summary.csv")
    duration_rows = u.read_csv(native / "nspp_packet_duration_summary.csv")
    order_rows = u.read_csv(native / "nspp_order_search_summary.csv") if (native / "nspp_order_search_summary.csv").exists() else []
    unified_rows = u.read_csv(matched / "unified_with_nspp_summary.csv")
    node_schemes = ["Modified-TDMA", "Polling", "NSPPChance-eta092", "NSPPChance-eta093", "NSPPChance-eta099", "Full RC-MAC restricted"]
    generated = {
        "fig_nspp_native_collision_vs_nodes": len(source_and_plot(node_rows, out, "fig_nspp_native_collision_vs_nodes", "node_count", "collision_probability_mean", "node number", "collision probability", node_schemes, {"metric_scale": "fraction"})),
        "fig_nspp_native_delay_vs_nodes": len(source_and_plot(node_rows, out, "fig_nspp_native_delay_vs_nodes", "node_count", "mean_end_to_end_latency_s_mean", "node number", "mean latency (s)", node_schemes)),
        "fig_nspp_native_throughput_vs_nodes": len(source_and_plot(node_rows, out, "fig_nspp_native_throughput_vs_nodes", "node_count", "effective_throughput_packets_s_mean", "node number", "throughput (packets/s)", node_schemes)),
        "fig_nspp_eta_collision_delay_tradeoff": len(eta_tradeoff(eta_rows, out)),
        "fig_nspp_packet_duration_throughput": len(source_and_plot(duration_rows, out, "fig_nspp_packet_duration_throughput", "payload_tx_s", "effective_throughput_packets_s_mean", "packet duration (s)", "throughput (packets/s)", ["Modified-TDMA", "NSPPChance-eta093", "Full RC-MAC restricted"])),
        "fig_nspp_order_search_boundary": len(order_search(order_rows, out)),
        "fig_unified_nspp_vs_rcmac": len(unified_nspp(unified_rows, out)),
    }
    write_manifest(out, generated)
    print(f"Wrote NSPP baseline figures to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
