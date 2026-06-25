#!/usr/bin/env python3
"""Characterize residual differentials for the v9 manuscript."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import Any

import numpy as np

sys.path.append(str(Path(__file__).resolve().parent))
from run_innovation_validation_v8 import EVENTS, residual_samples  # noqa: E402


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


def markdown_table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(str(item) for item in row) + " |")
    return "\n".join(lines) + "\n"


def quantile(values: np.ndarray, epsilon: float = 0.05) -> float:
    return max(0.0, float(np.quantile(values, 1.0 - epsilon)))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.output / "residual_characterization"
    residuals = residual_samples(seed=1, sigma_p_m=20.0, p_nlos=0.10)
    selected = residuals[:, [0, 1, 2, 3, 4, 5]]
    labels = [f"o{i}" for i in range(selected.shape[1])]

    sample_rows = []
    for idx in range(min(2500, residuals.shape[0])):
        sample_rows.append(
            {
                "sample_index": idx,
                "r_i": residuals[idx, 0],
                "r_j": residuals[idx, 1],
                "z_i_to_j": residuals[idx, 0] - residuals[idx, 1],
                "z_j_to_i": residuals[idx, 1] - residuals[idx, 0],
            }
        )
    write_csv(root / "residual_differential_distribution_samples.csv", sample_rows)

    matrix_rows = []
    for i, li in enumerate(labels):
        row: dict[str, Any] = {"from_to": li}
        for j, lj in enumerate(labels):
            if i == j:
                row[lj] = 0.0
            else:
                gij = quantile(selected[:, i] - selected[:, j])
                gji = quantile(selected[:, j] - selected[:, i])
                row[lj] = gij - gji
        matrix_rows.append(row)
    write_csv(root / "directional_guard_asymmetry_matrix.csv", matrix_rows)

    table_rows = []
    for i, j in [(0, 1), (0, 2), (1, 4), (2, 5), (3, 4), (4, 5)]:
        ri = selected[:, i]
        rj = selected[:, j]
        diff = ri - rj
        var_i = float(np.var(ri, ddof=1))
        var_j = float(np.var(rj, ddof=1))
        cov = float(np.cov(ri, rj, ddof=1)[0, 1])
        var_diff = float(np.var(diff, ddof=1))
        marginal_guard = max(0.0, float(np.quantile(ri, 0.975) - np.quantile(rj, 0.025)))
        diff_guard = quantile(diff)
        change = (marginal_guard - diff_guard) / marginal_guard * 100.0 if marginal_guard else 0.0
        interpretation = "positive covariance compresses differential spread" if change >= 0 else "ordered differential tail is larger"
        table_rows.append(
            {
                "Pair": f"o{i}->o{j}",
                "Var(r_i)": f"{var_i:.8f}",
                "Var(r_j)": f"{var_j:.8f}",
                "Cov(r_i,r_j)": f"{cov:.8f}",
                "Var(r_i-r_j)": f"{var_diff:.8f}",
                "Marginal guard": f"{marginal_guard:.6f}",
                "Diff guard": f"{diff_guard:.6f}",
                "Reduction or increase": f"{change:.2f}%",
                "Interpretation": interpretation,
            }
        )
    table_dir = args.output / "tables"
    write_csv(table_dir / "table_residual_correlation_and_diff_variance.csv", table_rows)
    write_text(
        table_dir / "table_residual_correlation_and_diff_variance.md",
        markdown_table(list(table_rows[0]), [[row[key] for key in table_rows[0]] for row in table_rows]),
    )
    write_text(
        args.output / "residual_differential_characterization_report.md",
        "# Residual Differential Characterization Report\n\n"
        "Residual samples were generated with `sigma_p = 20 m`, `p_nlos = 0.10`, and a shared receiver-side component. The output includes a residual differential distribution sample, a directional guard asymmetry matrix, and the residual covariance table required by the manuscript.\n\n"
        "residual_characterization_status = complete\n",
    )
    print(f"wrote residual characterization under {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
