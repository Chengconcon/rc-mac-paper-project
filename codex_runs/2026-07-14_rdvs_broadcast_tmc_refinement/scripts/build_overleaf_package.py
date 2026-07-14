from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path


RUN = Path(__file__).resolve().parents[1]
SOURCE = RUN / "manuscript" / "paper_RDVS_Broadcast_TMC.md"
OUT = RUN / "overleaf"
FIGURES = RUN / "figures"
TITLE = "Residual-Differential Variable-Slot MAC for Periodic State Broadcast in Mobile UUV Formations"


def prepare_markdown(text: str) -> str:
    text = re.sub(r"^# .+?\n+", "", text, count=1)
    text = re.sub(r"^## [IVX]+\.\s+", "## ", text, flags=re.MULTILINE)
    text = re.sub(r"^### [A-Z]\.\s+", "### ", text, flags=re.MULTILINE)
    return text.replace("(../figures/", "(figures/")


def ieee_transform(tex: str) -> str:
    tex = re.sub(
        r"\\documentclass\[[\s\S]*?\]\{IEEEtran\}",
        r"\\documentclass[10pt,journal,compsoc]{IEEEtran}",
        tex,
        count=1,
    )
    tex = tex.replace("\\begin{document}\n", "\\begin{document}\n\\sloppy\n")
    tex = re.sub(
        r"\\section\{Abstract\}\\label\{abstract\}\s*(.*?)"
        r"\\textbf\{Index Terms:\}\s*(.*?)"
        r"\\section\{Introduction\}(?:\\label\{introduction\})?",
        r"\\begin{abstract}\n\1\\end{abstract}\n\n"
        r"\\begin{IEEEkeywords}\n\2\\end{IEEEkeywords}\n\n"
        r"\\section{Introduction}\\label{introduction}",
        tex,
        count=1,
        flags=re.DOTALL,
    )
    tex = tex.replace("\\begin{figure}\n", "\\begin{figure*}\n")
    tex = tex.replace("\\end{figure}\n", "\\end{figure*}\n")
    tex = re.sub(r"\\includegraphics(\[[^]]*\])?\{figures/", r"\\includegraphics[width=\\textwidth]{figures/", tex)
    tex = tex.replace("\\date{}\n", "")
    return tex


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    out_figures = OUT / "figures"
    out_figures.mkdir(exist_ok=True)

    body = prepare_markdown(SOURCE.read_text(encoding="utf-8"))
    body_path = OUT / "paper_body.md"
    body_path.write_text(body, encoding="utf-8")

    for figure in FIGURES.glob("fig[1-8]_*.pdf"):
        shutil.copy2(figure, out_figures / figure.name)

    subprocess.run(
        [
            "pandoc",
            str(body_path),
            "-s",
            "-f",
            "markdown+tex_math_single_backslash",
            "-t",
            "latex",
            "--shift-heading-level-by=-1",
            "-M",
            f"title={TITLE}",
            "-M",
            "author=Anonymous Authors",
            "-V",
            "documentclass=IEEEtran",
            "-V",
            "classoption=10pt,journal,compsoc",
            "-o",
            str(OUT / "main.tex"),
        ],
        check=True,
    )

    tex_path = OUT / "main.tex"
    tex_path.write_text(ieee_transform(tex_path.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"[overleaf] wrote {tex_path}")


if __name__ == "__main__":
    main()
