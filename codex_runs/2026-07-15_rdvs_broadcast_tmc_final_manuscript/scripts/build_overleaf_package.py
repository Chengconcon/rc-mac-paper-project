#!/usr/bin/env python3
"""Synchronize final figures and create the clean Overleaf upload archive."""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path


RUN = Path(__file__).resolve().parents[1]
SOURCE_FIGURES = RUN / "figures"
SOURCE_TABLES = RUN / "tables"
OVERLEAF = RUN / "overleaf"
OVERLEAF_FIGURES = OVERLEAF / "figures"
OVERLEAF_TABLES = OVERLEAF / "tables"
ARCHIVE_BASE = RUN / "RDVS_Broadcast_TMC_Overleaf"


def main() -> None:
    OVERLEAF_FIGURES.mkdir(parents=True, exist_ok=True)
    expected = sorted(SOURCE_FIGURES.glob("fig[1-7]_*.pdf"))
    appendix = SOURCE_FIGURES / "appendix_broadcast_evaluation_pipeline.pdf"
    if len(expected) != 7 or not appendix.exists():
        raise RuntimeError(
            f"Expected seven main PDFs and one appendix PDF, found {len(expected)}"
        )
    for stale in OVERLEAF_FIGURES.glob("*.pdf"):
        stale.unlink()
    for source in [*expected, appendix]:
        shutil.copy2(source, OVERLEAF_FIGURES / source.name)
    OVERLEAF_TABLES.mkdir(parents=True, exist_ok=True)
    for stale in OVERLEAF_TABLES.glob("*.tex"):
        stale.unlink()
    for source in sorted(SOURCE_TABLES.glob("*.tex")):
        shutil.copy2(source, OVERLEAF_TABLES / source.name)
    archive = ARCHIVE_BASE.with_suffix(".zip")
    allowed = {".tex", ".bib", ".pdf"}
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for path in sorted(OVERLEAF.rglob("*")):
            if path.is_file() and path.suffix.lower() in allowed:
                bundle.write(path, path.relative_to(OVERLEAF).as_posix())
    print("[overleaf] synchronized seven main figures, appendix figure, and tables")
    print(f"[overleaf] archive: {archive}")


if __name__ == "__main__":
    main()
