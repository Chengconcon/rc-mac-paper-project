#!/usr/bin/env python3
"""Analyze residual characteristics from closed-loop residual sample CSV files."""

from __future__ import annotations

import argparse
from pathlib import Path

import utils_metrics as u


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path(__file__).parent / "results" / "mechanism_validation" / "residual_samples.csv")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    rows = u.read_csv(args.input)
    converted: list[dict[str, object]] = []
    for row in rows:
        converted.append(
            {
                "cycle": int(float(row["cycle"])),
                "topology": row["topology"],
                "node_count": int(float(row["node_count"])),
                "link_id": row["link_id"],
                "residual_model": row["residual_model"],
                "delay_residual_s": float(row["delay_residual_s"]),
                "timing_observed": int(float(row.get("timing_observed", "1") or 1)),
                "packet_failure": int(float(row.get("packet_failure", "0") or 0)),
            }
        )
    out = args.output or args.input.with_name("residual_characteristics_from_analysis.csv")
    u.write_csv(out, u.residual_characteristics(converted))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
