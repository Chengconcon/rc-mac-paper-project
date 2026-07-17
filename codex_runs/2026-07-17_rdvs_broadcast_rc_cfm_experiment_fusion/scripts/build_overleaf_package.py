#!/usr/bin/env python3
"""Synchronize final figures and create the clean Overleaf upload archive."""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path


RUN = Path(__file__).resolve().parents[1]
SOURCE_FIGURES = RUN / "figures"
OVERLEAF = RUN / "overleaf"
OVERLEAF_FIGURES = OVERLEAF / "figures"
OVERLEAF_TABLES = OVERLEAF / "tables"
ARCHIVE_BASE = RUN / "RDVS_Broadcast_Final_Compact_Matrix_Overleaf"


def main() -> None:
    OVERLEAF_FIGURES.mkdir(parents=True, exist_ok=True)
    expected_names = (
        "fig1_broadcast_transaction_model.pdf",
        "fig2_woa_bellhop_broadcast_platform.pdf",
        "fig3_rdvs_parameter_calibration.pdf",
        "fig4_network_scale_all_member_throughput_packets_per_s_per_node.pdf",
        "fig5_network_scale_average_aoi_s.pdf",
        "fig6_network_scale_packet_delivery_ratio.pdf",
        "fig7_environment_all_member_throughput_packets_per_s_per_node.pdf",
        "fig8_environment_average_aoi_s.pdf",
        "fig9_environment_packet_delivery_ratio.pdf",
        "fig10_two_factor_ablation.pdf",
    )
    expected = [SOURCE_FIGURES / name for name in expected_names]
    missing = [path.name for path in expected if not path.exists()]
    if missing:
        raise RuntimeError(f"Missing final figure PDFs: {missing}")
    for stale in OVERLEAF_FIGURES.glob("*.pdf"):
        stale.unlink()
    for source in expected:
        shutil.copy2(source, OVERLEAF_FIGURES / source.name)
    required_tables = {
        "table_main_parameters.tex",
        "table_external_baselines.tex",
        "table_complexity.tex",
    }
    present_tables = {path.name for path in OVERLEAF_TABLES.glob("*.tex")}
    if not required_tables.issubset(present_tables):
        raise RuntimeError(f"Missing final tables: {sorted(required_tables - present_tables)}")
    archive = ARCHIVE_BASE.with_suffix(".zip")
    allowed = {".tex", ".bib", ".pdf"}
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for path in sorted(OVERLEAF.rglob("*")):
            if (
                path.is_file()
                and path.suffix.lower() in allowed
                and path.name != "main.pdf"
            ):
                bundle.write(path, path.relative_to(OVERLEAF).as_posix())
    print("[overleaf] synchronized ten main figures and final tables")
    print(f"[overleaf] archive: {archive}")


if __name__ == "__main__":
    main()
