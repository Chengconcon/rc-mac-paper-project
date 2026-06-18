#!/usr/bin/env python3
"""Build paper-facing Section VI figures from validation aggregate data."""

from __future__ import annotations

import csv
import html
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SUMMARY = ROOT / "experiment_validation_outputs" / "demand_aware_candidate_validation_allseed_case_baseline_summary.csv"
OUT_DIR = ROOT / "paper_assets" / "section_vi"
FIG_DIR = OUT_DIR / "figures"
TABLE_DIR = OUT_DIR / "tables"


CASE_LABELS = {
    "VAL_01": "Mesh 2 km\naligned",
    "VAL_02": "Mesh 2 km\nseasonal",
    "VAL_03": "Mesh 5 km\nspatial",
    "VAL_04": "Cluster 5 km\ncompound",
    "VAL_05": "Chain 2 km\nseasonal",
    "VAL_06": "Chain 4 km\ncompound",
}

BASELINE_LABELS = {
    "nominal": "Nominal",
    "fixed_guard": "Fixed guard",
    "link_level": "Link-level",
    "full_rc_mac": "Full RC-MAC",
    "full_rc_mac_equal_slot": "Equal-slot",
    "full_rc_mac_one_opportunity": "One-opportunity",
}

COLORS = {
    "nominal": "#8f2d56",
    "fixed_guard": "#2f6f8f",
    "link_level": "#6a994e",
    "full_rc_mac": "#1f2937",
    "full_rc_mac_equal_slot": "#c2410c",
    "full_rc_mac_one_opportunity": "#7c3aed",
}


def read_summary() -> dict[str, dict[str, dict[str, float | str]]]:
    if not SUMMARY.exists():
        raise FileNotFoundError(f"Missing summary file: {SUMMARY}")
    grouped: dict[str, dict[str, dict[str, float | str]]] = {}
    with SUMMARY.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            converted: dict[str, float | str] = {}
            for key, value in row.items():
                if value == "":
                    converted[key] = value
                else:
                    try:
                        converted[key] = float(value)
                    except ValueError:
                        converted[key] = value
            case_id = str(converted["case_id"])
            baseline = str(converted["baseline"])
            grouped.setdefault(case_id, {})[baseline] = converted
    return grouped


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def text(x: float, y: float, value: str, size: int = 12, anchor: str = "middle", weight: str = "400") -> str:
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-family="Arial, Helvetica, sans-serif" '
        f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="#111827">{esc(value)}</text>'
    )


def multiline_label(x: float, y: float, label: str, size: int = 11) -> list[str]:
    lines = label.split("\n")
    out = []
    for idx, line in enumerate(lines):
        out.append(text(x, y + idx * (size + 2), line, size=size))
    return out


def axis_lines(x0: float, y0: float, width: float, height: float) -> list[str]:
    return [
        f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0 + height}" stroke="#374151" stroke-width="1"/>',
        f'<line x1="{x0}" y1="{y0 + height}" x2="{x0 + width}" y2="{y0 + height}" stroke="#374151" stroke-width="1"/>',
    ]


def y_ticks(x0: float, y0: float, height: float, max_value: float, suffix: str, count: int = 5) -> list[str]:
    out = []
    for i in range(count + 1):
        value = max_value * i / count
        y = y0 + height - (value / max_value) * height if max_value else y0 + height
        out.append(f'<line x1="{x0 - 5}" y1="{y:.1f}" x2="{x0}" y2="{y:.1f}" stroke="#374151" stroke-width="1"/>')
        out.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x0 + 640}" y2="{y:.1f}" stroke="#e5e7eb" stroke-width="1"/>')
        label = f"{value:.1f}{suffix}" if suffix else f"{value:.1f}"
        out.append(text(x0 - 10, y + 4, label, size=10, anchor="end"))
    return out


def grouped_bar_panel(
    x0: float,
    y0: float,
    width: float,
    height: float,
    cases: list[str],
    baselines: list[str],
    values: dict[tuple[str, str], float],
    max_value: float,
    y_suffix: str,
    title: str,
    y_label: str,
) -> list[str]:
    out: list[str] = []
    out.append(text(x0 + width / 2, y0 - 30, title, size=16, weight="700"))
    out.append(text(x0 - 55, y0 + height / 2, y_label, size=12, anchor="middle"))
    out.extend(axis_lines(x0, y0, width, height))
    out.extend(y_ticks(x0, y0, height, max_value, y_suffix))
    group_w = width / len(cases)
    bar_gap = 3.0
    bar_w = min(18.0, (group_w - 16) / len(baselines) - bar_gap)
    for ci, case_id in enumerate(cases):
        group_x = x0 + ci * group_w
        start = group_x + (group_w - (bar_w + bar_gap) * len(baselines)) / 2
        for bi, baseline in enumerate(baselines):
            value = values[(case_id, baseline)]
            bar_h = 0 if max_value == 0 else value / max_value * height
            x = start + bi * (bar_w + bar_gap)
            y = y0 + height - bar_h
            out.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" '
                f'fill="{COLORS[baseline]}" rx="1"/>'
            )
        out.extend(multiline_label(group_x + group_w / 2, y0 + height + 20, CASE_LABELS[case_id], size=10))
    return out


def legend(x: float, y: float, labels: list[str]) -> list[str]:
    out: list[str] = []
    cursor = x
    for baseline in labels:
        label = BASELINE_LABELS[baseline]
        out.append(f'<rect x="{cursor:.1f}" y="{y - 10:.1f}" width="12" height="12" fill="{COLORS[baseline]}" rx="1"/>')
        out.append(text(cursor + 18, y, label, size=11, anchor="start"))
        cursor += 18 + max(70, len(label) * 7)
    return out


def build_collision_delay_figure(data: dict[str, dict[str, dict[str, float | str]]], cases: list[str]) -> str:
    baselines = ["nominal", "fixed_guard", "link_level", "full_rc_mac"]
    collision = {
        (case_id, baseline): float(data[case_id][baseline]["collision_rate_mean"]) * 100.0
        for case_id in cases
        for baseline in baselines
    }
    delay = {
        (case_id, baseline): float(data[case_id][baseline]["mean_packet_delay_s_mean"])
        for case_id in cases
        for baseline in baselines
    }
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="920" height="620" viewBox="0 0 920 620">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        text(460, 32, "Collision-delay comparison across validation configurations", size=18, weight="700"),
    ]
    out.extend(legend(145, 60, baselines))
    out.extend(
        grouped_bar_panel(
            95,
            105,
            760,
            180,
            cases,
            baselines,
            collision,
            max_value=3.0,
            y_suffix="%",
            title="(a) Collision rate",
            y_label="Collision",
        )
    )
    out.extend(
        grouped_bar_panel(
            95,
            380,
            760,
            170,
            cases,
            baselines,
            delay,
            max_value=16.0,
            y_suffix=" s",
            title="(b) Mean packet delay",
            y_label="Delay",
        )
    )
    out.append("</svg>")
    return "\n".join(out)


def build_slot_benefit_figure(data: dict[str, dict[str, dict[str, float | str]]], cases: list[str]) -> str:
    baselines = ["full_rc_mac_equal_slot", "full_rc_mac_one_opportunity"]
    values: dict[tuple[str, str], float] = {}
    for case_id in cases:
        full_frame = float(data[case_id]["full_rc_mac"]["frame_length_s_mean"])
        values[(case_id, "full_rc_mac_equal_slot")] = float(data[case_id]["full_rc_mac_equal_slot"]["frame_length_s_mean"]) - full_frame
        values[(case_id, "full_rc_mac_one_opportunity")] = (
            float(data[case_id]["full_rc_mac_one_opportunity"]["frame_length_s_mean"]) - full_frame
        )
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="920" height="380" viewBox="0 0 920 380">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        text(460, 34, "Frame-length penalty when reusable variable slots are constrained", size=18, weight="700"),
    ]
    out.extend(legend(230, 66, baselines))
    out.extend(
        grouped_bar_panel(
            95,
            105,
            760,
            190,
            cases,
            baselines,
            values,
            max_value=18.0,
            y_suffix=" s",
            title="Validation all-seed mean frame penalty relative to full RC-MAC",
            y_label="Penalty",
        )
    )
    out.append("</svg>")
    return "\n".join(out)


def write_tables(data: dict[str, dict[str, dict[str, float | str]]], cases: list[str]) -> None:
    rows = []
    for case_id in cases:
        nom = data[case_id]["nominal"]
        full = data[case_id]["full_rc_mac"]
        eq = data[case_id]["full_rc_mac_equal_slot"]
        one = data[case_id]["full_rc_mac_one_opportunity"]
        full_frame = float(full["frame_length_s_mean"])
        rows.append(
            {
                "case_id": case_id,
                "validation_configuration": CASE_LABELS[case_id].replace("\n", ", "),
                "collision_drop_vs_nominal_pp": f"{(float(nom['collision_rate_mean']) - float(full['collision_rate_mean'])) * 100.0:.4f}",
                "frame_overhead_vs_nominal_s": f"{float(full['frame_length_s_mean']) - float(nom['frame_length_s_mean']):.4f}",
                "delay_overhead_vs_nominal_s": f"{float(full['mean_packet_delay_s_mean']) - float(nom['mean_packet_delay_s_mean']):.4f}",
                "equal_slot_frame_penalty_s": f"{float(eq['frame_length_s_mean']) - full_frame:.4f}",
                "one_opportunity_frame_penalty_s": f"{float(one['frame_length_s_mean']) - full_frame:.4f}",
                "full_update_interval_s": f"{float(full['update_interval_s_mean']):.4f}",
                "full_infeasible_packet_rate": f"{float(full['infeasible_packet_rate_mean']):.6f}",
                "full_infeasible_cycle_rate": f"{float(full['infeasible_cycle_rate_mean']):.6f}",
            }
        )
    csv_path = TABLE_DIR / "section_vi_validation_deltas.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    md_path = TABLE_DIR / "section_vi_validation_deltas.md"
    headers = list(rows[0].keys())
    with md_path.open("w", encoding="utf-8") as handle:
        handle.write("| " + " | ".join(headers) + " |\n")
        handle.write("|" + "|".join(["---"] * len(headers)) + "|\n")
        for row in rows:
            handle.write("| " + " | ".join(row[h] for h in headers) + " |\n")


def write_readme() -> None:
    readme = OUT_DIR / "README.md"
    readme.write_text(
        "\n".join(
            [
                "# Section VI Paper Assets",
                "",
                "This directory contains paper-facing assets generated from the all-seed validation summary.",
                "It is not a dashboard and does not include raw cycle-level diagnostics.",
                "",
                "## Figures",
                "",
                "- `figures/fig_vi_collision_delay_tradeoff.svg`: compares collision rate and mean packet delay for nominal, fixed-guard, link-level, and full RC-MAC baselines.",
                "- `figures/fig_vi_variable_slot_benefit.svg`: shows the frame-length penalty of equal-slot and one-opportunity constraints relative to full RC-MAC.",
                "",
                "## Tables",
                "",
                "- `tables/section_vi_validation_deltas.csv`: compact deltas used by Table III.",
                "- `tables/section_vi_validation_deltas.md`: Markdown copy of the same deltas.",
                "",
                "Manuscript boundary: these assets support validation-scale claims only. They do not establish covariance superiority, tail-estimator superiority, true mismatch robustness, or node-count scalability.",
                "",
            ]
        ),
        encoding="utf-8",
    )


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    data = read_summary()
    cases = sorted(CASE_LABELS)
    missing = [case_id for case_id in cases if case_id not in data]
    if missing:
        raise ValueError(f"Missing cases in summary: {missing}")
    (FIG_DIR / "fig_vi_collision_delay_tradeoff.svg").write_text(
        build_collision_delay_figure(data, cases),
        encoding="utf-8",
    )
    (FIG_DIR / "fig_vi_variable_slot_benefit.svg").write_text(
        build_slot_benefit_figure(data, cases),
        encoding="utf-8",
    )
    write_tables(data, cases)
    write_readme()
    print(f"Wrote Section VI paper assets to {OUT_DIR}")


if __name__ == "__main__":
    main()
