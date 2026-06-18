#!/usr/bin/env python3
"""Generate matplotlib versions of the six final TMC-style figures."""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import make_final_tmc_figures as src


LABEL = {
    **src.SCHEME_LABEL,
    "same_frame": "same-frame",
    "full_scheduler": "full-scheduler",
}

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
            "legend.fontsize": 7,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "axes.linewidth": 0.7,
            "lines.linewidth": 1.1,
            "lines.markersize": 4.0,
            "figure.dpi": 300,
            "savefig.dpi": 300,
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


def save(fig: plt.Figure, out: Path, stem: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(pad=0.55)
    fig.savefig(out / f"{stem}.svg", bbox_inches="tight")
    fig.savefig(out / f"{stem}.pdf", bbox_inches="tight")
    plt.close(fig)


def scenario_source() -> list[dict[str, object]]:
    return [
        {"item": "link", "topology": "Chain", "u": 0, "v": 1, "reuse_pair": 0},
        {"item": "link", "topology": "Chain", "u": 1, "v": 2, "reuse_pair": 0},
        {"item": "link", "topology": "Chain", "u": 2, "v": 3, "reuse_pair": 0},
        {"item": "link", "topology": "Chain", "u": 3, "v": 4, "reuse_pair": 0},
        {"item": "reuse_pair", "topology": "Chain", "u": 0, "v": 2, "reuse_pair": 1},
        {"item": "reuse_pair", "topology": "Chain", "u": 2, "v": 4, "reuse_pair": 1},
        {"item": "link", "topology": "Mesh", "u": 0, "v": 1, "reuse_pair": 0},
        {"item": "link", "topology": "Mesh", "u": 1, "v": 2, "reuse_pair": 0},
        {"item": "link", "topology": "Mesh", "u": 0, "v": 3, "reuse_pair": 0},
        {"item": "link", "topology": "Mesh", "u": 1, "v": 3, "reuse_pair": 0},
        {"item": "link", "topology": "Mesh", "u": 1, "v": 4, "reuse_pair": 0},
        {"item": "link", "topology": "Mesh", "u": 2, "v": 4, "reuse_pair": 0},
        {"item": "link", "topology": "Mesh", "u": 3, "v": 4, "reuse_pair": 0},
        {"item": "link", "topology": "Mesh", "u": 4, "v": 5, "reuse_pair": 0},
        {"item": "link", "topology": "Mesh", "u": 2, "v": 5, "reuse_pair": 0},
        {"item": "reuse_pair", "topology": "Mesh", "u": 0, "v": 4, "reuse_pair": 1},
        {"item": "reuse_pair", "topology": "Mesh", "u": 1, "v": 5, "reuse_pair": 1},
        {"item": "link", "topology": "Cluster", "u": 0, "v": 1, "reuse_pair": 0},
        {"item": "link", "topology": "Cluster", "u": 0, "v": 2, "reuse_pair": 0},
        {"item": "link", "topology": "Cluster", "u": 0, "v": 3, "reuse_pair": 0},
        {"item": "link", "topology": "Cluster", "u": 1, "v": 2, "reuse_pair": 0},
        {"item": "link", "topology": "Cluster", "u": 2, "v": 3, "reuse_pair": 0},
        {"item": "link", "topology": "Cluster", "u": 1, "v": 4, "reuse_pair": 0},
        {"item": "link", "topology": "Cluster", "u": 3, "v": 5, "reuse_pair": 0},
        {"item": "link", "topology": "Cluster", "u": 4, "v": 5, "reuse_pair": 0},
        {"item": "reuse_pair", "topology": "Cluster", "u": 1, "v": 3, "reuse_pair": 1},
        {"item": "reuse_pair", "topology": "Cluster", "u": 4, "v": 5, "reuse_pair": 1},
    ]


def draw_networks(out: Path) -> list[dict[str, object]]:
    coords = {
        "Chain": [(0.08, 0.5), (0.3, 0.5), (0.52, 0.5), (0.74, 0.5), (0.92, 0.5)],
        "Mesh": [(0.16, 0.25), (0.48, 0.18), (0.80, 0.28), (0.24, 0.72), (0.56, 0.65), (0.86, 0.78)],
        "Cluster": [(0.50, 0.18), (0.25, 0.44), (0.50, 0.48), (0.74, 0.43), (0.34, 0.75), (0.66, 0.75)],
    }
    rows = scenario_source()
    fig, axes = plt.subplots(1, 3, figsize=(6.4, 1.9))
    for ax, topology in zip(axes, ["Chain", "Mesh", "Cluster"]):
        ax.set_title(topology)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        for row in [r for r in rows if r["topology"] == topology and r["item"] == "link"]:
            a = coords[topology][int(row["u"])]
            b = coords[topology][int(row["v"])]
            ax.plot([a[0], b[0]], [a[1], b[1]], color="0.25", linewidth=0.8)
        for row in [r for r in rows if r["topology"] == topology and r["item"] == "reuse_pair"]:
            a = coords[topology][int(row["u"])]
            b = coords[topology][int(row["v"])]
            ax.plot([a[0], b[0]], [a[1], b[1]], color=COLORS[1], linewidth=0.8, linestyle="--")
        for idx, (x, y) in enumerate(coords[topology], 1):
            ax.scatter([x], [y], s=28, facecolors="white", edgecolors=COLORS[0], linewidths=0.9, zorder=3)
            ax.text(x, y, str(idx), ha="center", va="center", fontsize=6.2)
        for spine in ax.spines.values():
            spine.set_linewidth(0.7)
    save(fig, out, "fig1_scenario_topologies")
    for topology, pts in coords.items():
        for idx, (x, y) in enumerate(pts, 1):
            rows.append({"item": "node", "topology": topology, "node": idx, "x_norm": x, "y_norm": y})
    src.write_csv(out / "fig1_source.csv", rows)
    return rows


def fig2(out: Path, ns3_chars: list[dict[str, str]], ctrl_chars: list[dict[str, str]]) -> list[dict[str, object]]:
    mismatch_order = ["aligned", "seasonal", "spatial", "compound"]
    residual_p95 = src.group_avg(ns3_chars, ("mismatch_label",), "abs_delay_residual_p95_s", 1000.0)
    nlos = src.group_avg(ns3_chars, ("mismatch_label",), "nlos_fraction", 100.0)
    ray = src.group_avg(ns3_chars, ("mismatch_label",), "ray_delay_spread_p95_s", 1.0)
    model_order = ["independent_gaussian", "positively_correlated", "bursty_positive", "heavy_tailed"]
    corr = src.group_avg(ctrl_chars, ("residual_model",), "pairwise_residual_correlation_mean", 1.0)
    diff = src.group_avg(ctrl_chars, ("residual_model",), "differential_residual_p95_s", 1000.0)
    rows: list[dict[str, object]] = []
    fig, axes = plt.subplots(1, 2, figsize=(6.2, 2.2))
    vals = [residual_p95.get((label,), math.nan) for label in mismatch_order]
    axes[0].bar(range(len(vals)), vals, width=0.56, facecolor="white", edgecolor=COLORS[0], linewidth=0.9)
    axes[0].set_ylabel("residual p95 (ms)")
    axes[0].set_xticks(range(len(vals)), [label[:4].title() for label in mismatch_order])
    axes[0].set_title("(a) Replay residual tail", loc="left")
    for label, value in zip(mismatch_order, vals):
        rows.append({"panel": "replay_residual", "mismatch_label": label, "abs_residual_p95_ms": value, "nlos_percent": nlos.get((label,), math.nan), "ray_spread_p95_s": ray.get((label,), math.nan)})
    y = [diff.get((model,), math.nan) for model in model_order]
    axes[1].plot(range(len(model_order)), y, marker="o", color=COLORS[1], markerfacecolor="white")
    axes[1].set_ylabel("diff. p95 (ms)")
    axes[1].set_xticks(range(len(model_order)), [src.MODEL_LABEL[m] for m in model_order])
    axes[1].set_title("(b) Differential residual tail", loc="left")
    for model, value in zip(model_order, y):
        rows.append({"panel": "controlled_differential_tail", "residual_model": model, "differential_residual_p95_ms": value, "pairwise_correlation": corr.get((model,), math.nan)})
    save(fig, out, "fig2_residual_characteristics")
    src.write_csv(out / "fig2_source.csv", rows)
    return rows


def fig3(out: Path, mechanism: list[dict[str, str]]) -> list[dict[str, object]]:
    models = {"independent_gaussian", "positively_correlated", "bursty_positive", "heavy_tailed"}
    schemes = ["nominal", "fixed_guard", "link_level", "tail_only", "covariance_only", "full_rc_mac_max_tail"]
    filtered = [r for r in mechanism if r["comparison"] == "full_scheduler" and r["residual_model"] in models]
    rows: list[dict[str, object]] = []
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    for i, scheme in enumerate(schemes):
        sr = [r for r in filtered if r["scheme"] == scheme]
        delay = src.avg([src.f(r, "mean_packet_delay_s_mean") for r in sr])
        collision = src.avg([src.f(r, "timing_collision_rate_mean") * 100.0 for r in sr])
        frame = src.avg([src.f(r, "frame_length_s_mean") for r in sr])
        ax.plot(delay, collision, marker=MARKERS[i], color=COLORS[i], markerfacecolor="white", linestyle="None", label=src.SCHEME_LABEL[scheme])
        rows.append({"scheme": scheme, "delay_s": delay, "timing_collision_percent": collision, "frame_length_s": frame, "selected_models": "independent_gaussian;positively_correlated;bursty_positive;heavy_tailed"})
    ax.set_xlabel("mean packet delay (s)")
    ax.set_ylabel("collision rate (%)")
    ax.legend(frameon=True, edgecolor="0.2", fancybox=False)
    save(fig, out, "fig3_collision_delay_tradeoff")
    src.write_csv(out / "fig3_source.csv", rows)
    return rows


def fig4(out: Path, scheduler: list[dict[str, str]]) -> list[dict[str, object]]:
    schemes = ["nominal", "fixed_guard", "tail_only", "covariance_only", "full_rc_mac_max_tail"]
    comps = ["same_frame", "full_scheduler"]
    rows: list[dict[str, object]] = []
    fig, axes = plt.subplots(1, 2, figsize=(6.35, 2.25))
    for ax, (value_key, mult, ylabel, panel) in zip(
        axes,
        [
            ("timing_collision_rate_mean", 100.0, "collision rate (%)", "(a) Timing collisions"),
            ("mean_packet_delay_s_mean", 1.0, "mean delay (s)", "(b) Packet delay"),
        ],
    ):
        x = range(len(schemes))
        width = 0.35
        for j, comp in enumerate(comps):
            vals = []
            for scheme in schemes:
                sr = [r for r in scheduler if r["scheme"] == scheme and r["comparison"] == comp]
                value = src.avg([src.f(r, value_key) * mult for r in sr])
                vals.append(value)
                rows.append({"panel": panel, "scheme": scheme, "comparison": comp, value_key: value})
            ax.bar([v + (j - 0.5) * width for v in x], vals, width=width, facecolor="white", edgecolor=COLORS[j], linewidth=0.9, label=LABEL[comp])
        ax.set_ylabel(ylabel)
        ax.set_xticks(list(x), [src.SHORT_SCHEME_LABEL[s] for s in schemes])
        ax.set_title(panel, loc="left")
    axes[1].legend(frameon=True, edgecolor="0.2", fancybox=False)
    save(fig, out, "fig4_ns3_scheduler_comparison")
    src.write_csv(out / "fig4_source.csv", rows)
    return rows


def fig5(out: Path, structure: list[dict[str, str]]) -> list[dict[str, object]]:
    schemes = ["nominal", "fixed_guard", "full_rc_mac_max_tail", "equal_slot_constrained", "one_opportunity_constrained"]
    frame = src.group_avg(structure, ("scheme",), "frame_length_s_mean", 1.0)
    delay = src.group_avg(structure, ("scheme",), "mean_packet_delay_s_mean", 1.0)
    coll = src.group_avg(structure, ("scheme",), "timing_collision_rate_mean", 100.0)
    rows: list[dict[str, object]] = []
    fig, axes = plt.subplots(1, 2, figsize=(6.35, 2.25))
    x = range(len(schemes))
    for j, (metric, values, color) in enumerate([("frame", frame, COLORS[0]), ("delay", delay, COLORS[1])]):
        vals = [values.get((scheme,), math.nan) for scheme in schemes]
        axes[0].bar([v + (j - 0.5) * 0.34 for v in x], vals, width=0.34, facecolor="white", edgecolor=color, linewidth=0.9, label=metric)
        for scheme, value in zip(schemes, vals):
            rows.append({"panel": "frame_delay", "scheme": scheme, "metric": metric, "value": value})
    axes[0].set_ylabel("time (s)")
    axes[0].set_xticks(list(x), [src.SHORT_SCHEME_LABEL[s] for s in schemes])
    axes[0].set_title("(a) Frame and delay", loc="left")
    vals = [coll.get((scheme,), math.nan) for scheme in schemes]
    axes[1].bar(list(x), vals, width=0.52, facecolor="white", edgecolor=COLORS[3], linewidth=0.9)
    axes[1].set_ylabel("collision rate (%)")
    axes[1].set_xticks(list(x), [src.SHORT_SCHEME_LABEL[s] for s in schemes])
    axes[1].set_title("(b) Timing collisions", loc="left")
    axes[0].legend(frameon=True, edgecolor="0.2", fancybox=False)
    for scheme, value in zip(schemes, vals):
        rows.append({"panel": "collision", "scheme": scheme, "metric": "timing_collision_percent", "value": value})
    save(fig, out, "fig5_guard_slot_ablation")
    src.write_csv(out / "fig5_source.csv", rows)
    return rows


def fig6(out: Path, runtime: list[dict[str, str]]) -> list[dict[str, object]]:
    rows = [r for r in runtime if r["traffic_load"] == "medium" and r["candidate_count"] == "8" and r["window"] == "5"]
    node_order = [4, 6, 8, 12]
    topologies = ["chain", "mesh", "local_cluster"]
    grouped = src.group_avg(rows, ("topology", "node_count"), "computation_time_ms_mean", 1.0)
    source_rows: list[dict[str, object]] = []
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    for i, topology in enumerate(topologies):
        vals = [grouped.get((topology, str(n)), math.nan) for n in node_order]
        ax.plot(node_order, vals, marker=MARKERS[i], color=COLORS[i], markerfacecolor="white", label=src.TOPOLOGY_LABEL[topology])
        for n, value in zip(node_order, vals):
            source_rows.append({"topology": topology, "node_count": n, "computation_time_ms_mean": value, "traffic_load": "medium", "candidate_count": 8, "window": 5})
    ax.set_xlabel("number of UUVs")
    ax.set_ylabel("runtime (ms)")
    ax.legend(frameon=True, edgecolor="0.2", fancybox=False)
    save(fig, out, "fig6_runtime_scalability")
    src.write_csv(out / "fig6_source.csv", source_rows)
    return source_rows


def write_manifest(out: Path, records: list[tuple[str, int]]) -> None:
    lines = [
        "# Matplotlib Final Figure Manifest",
        "",
        "Generated by `python experiments/rc_mac_closed_loop/make_final_tmc_figures_matplotlib.py`.",
        "",
        "| Figure | SVG | PDF | Source CSV | Source rows |",
        "|---|---|---|---|---:|",
    ]
    for stem, count in records:
        fig_no = stem.split("_", 1)[0]
        lines.append(f"| {fig_no} | `{stem}.svg` | `{stem}.pdf` | `{fig_no}_source.csv` | {count} |")
    lines.extend(
        [
            "",
            "Boundary: Fig. 2 and Fig. 4 use imported timing-replay evidence and are not a complete WOA robustness matrix. Traffic-smoke packet events are not used.",
        ]
    )
    (out / "matplotlib_figure_manifest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, default=Path(__file__).parent / "results")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent / "results" / "paper_figures_final_tmc_mpl")
    args = parser.parse_args()
    style()
    results = args.results_dir
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    mechanism = src.read_csv(results / "mechanism_validation_full" / "summary.csv")
    ctrl_chars = src.read_csv(results / "mechanism_validation_full" / "residual_characteristics.csv")
    structure = src.read_csv(results / "structure_ablation_full" / "summary.csv")
    runtime = src.read_csv(results / "scalability_runtime_full" / "runtime_summary.csv")
    ns3_chars = src.read_csv(results / "ns3_factory_replay" / "ns3_factory_replay_characteristics.csv")
    scheduler = src.read_csv(results / "ns3_replay_scheduler_comparison" / "summary.csv")
    records = [
        ("fig1_scenario_topologies", len(draw_networks(out))),
        ("fig2_residual_characteristics", len(fig2(out, ns3_chars, ctrl_chars))),
        ("fig3_collision_delay_tradeoff", len(fig3(out, mechanism))),
        ("fig4_ns3_scheduler_comparison", len(fig4(out, scheduler))),
        ("fig5_guard_slot_ablation", len(fig5(out, structure))),
        ("fig6_runtime_scalability", len(fig6(out, runtime))),
    ]
    write_manifest(out, records)
    print(f"Wrote matplotlib figures to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

