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
ARCHIVE_BASE = RUN / "RDVS_Broadcast_TMC_Overleaf"


def main() -> None:
    OVERLEAF_FIGURES.mkdir(parents=True, exist_ok=True)
    expected = sorted(SOURCE_FIGURES.glob("fig[1-8]_*.pdf"))
    if len(expected) != 8:
        raise RuntimeError(f"Expected exactly eight final PDFs, found {len(expected)}")
    for stale in OVERLEAF_FIGURES.glob("fig*.pdf"):
        stale.unlink()
    for source in expected:
        shutil.copy2(source, OVERLEAF_FIGURES / source.name)
    archive = ARCHIVE_BASE.with_suffix(".zip")
    allowed = {".tex", ".bib", ".pdf"}
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for path in sorted(OVERLEAF.rglob("*")):
            if path.is_file() and path.suffix.lower() in allowed:
                bundle.write(path, path.relative_to(OVERLEAF).as_posix())
    print(f"[overleaf] synchronized {len(expected)} figures")
    print(f"[overleaf] archive: {archive}")


if __name__ == "__main__":
    main()
