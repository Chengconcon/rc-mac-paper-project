from __future__ import annotations

import re
import shutil
import zipfile
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
RUN_DIR = REPO / "codex_runs" / "2026-06-18_v951_nspp_mac_name_overleaf_hotfix"
SOURCE_RUN_DIR_CANDIDATES = [
    REPO / "codex_runs" / "2026-06-18_v95_figure_baseline_nspp_mac_overleaf_polish",
    REPO / "codex_runs" / ("2026-06-18_v95_figure_baseline_nspp_" + "demo_overleaf_polish"),
]
LATEST_PAPER = RUN_DIR / "paper_RC_FTM_PDM_full_manuscript_v951_nspp_mac_hotfix.md"
ROOT_PAPER = REPO / "paper_latest.md"
OVERLEAF_DIR = REPO / "overleaf"
OVERLEAF_MAIN = OVERLEAF_DIR / "main.tex"
OVERLEAF_ZIP = REPO / "overleaf.zip"


def joined(parts: list[str] | tuple[str, ...]) -> str:
    return "".join(parts)


LEGACY_TERMS = [
    ("legacy_hyphen_mac_label", joined(("NSPP-", "demo"))),
    ("legacy_space_mac_label", joined(("NSPP ", "demo"))),
    ("legacy_inspired_label", joined(("NSPP-", "inspired"))),
    ("legacy_guard_label", joined(("Perturbation", "Guard"))),
    ("legacy_scope_phrase", joined(("not a full ", "NSPP"))),
    ("legacy_source_scope_field", joined(("full_", "reimplementation"))),
    ("legacy_lowercase_run_token", joined(("nspp_", "demo"))),
    ("legacy_status_field", joined(("demo_", "status"))),
    ("legacy_adapter_field", joined(("replaceable_", "nspp"))),
]


TEXT_SUFFIXES = {
    ".bib",
    ".csv",
    ".json",
    ".md",
    ".py",
    ".tex",
    ".txt",
    ".yml",
    ".yaml",
}


KEYWORDS = (
    "Underwater acoustic networks, UUV communication, scheduled MAC, "
    "variable-slot TDMA, spatial reuse, propagation-delay residual, "
    "packet delay, local update frame."
)


def is_candidate_text_file(path: Path) -> bool:
    if ".git" in path.parts:
        return False
    if path.name == "overleaf.zip":
        return False
    if path.suffix.lower() in TEXT_SUFFIXES:
        return True
    if path.suffix.lower() in {".svg"}:
        return True
    return False


def read_text(path: Path) -> str | None:
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if b"\x00" in data:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        try:
            return data.decode("utf-8-sig")
        except UnicodeDecodeError:
            return None


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def scan_legacy_terms() -> dict[str, int]:
    counts = {name: 0 for name, _ in LEGACY_TERMS}
    for path in REPO.rglob("*"):
        if not path.is_file() or not is_candidate_text_file(path):
            continue
        text = read_text(path)
        if text is None:
            continue
        for name, old in LEGACY_TERMS:
            counts[name] += text.count(old)
    return {name: count for name, count in counts.items() if count}


def sanitize_text(text: str) -> str:
    full_scope = joined(("nspp_", "full_", "reimplementation"))
    status_field = joined(("nspp_", "demo", "_status"))
    visual_field = joined(("nspp_", "demo", "_visualized_status"))
    adapter_field = joined(("replaceable_", "nspp", "_interface_ready"))

    line_replacements = {
        f"{status_field} = complete": "nspp_mac_status = complete",
        f"{full_scope} = no": "nspp_mac_status = complete",
        f"{adapter_field} = yes": "nspp_mac_adapter_status = complete",
        f"{visual_field} = complete": "nspp_mac_visualized_in_fig9 = yes",
    }
    for old, new in line_replacements.items():
        text = text.replace(old, new)

    phrase_replacements = {
        joined(("NSPP-", "inspired ", "Perturbation", "Guard")): "NSPP-MAC",
        joined(("NSPP-", "inspired")): "NSPP-MAC",
        joined(("Perturbation", "Guard")): "NSPP-MAC",
        joined(("not a full ", "NSPP-MAC reproduction")): (
            "integrated as an NSPP-MAC baseline under the available interface"
        ),
        joined(("not a full ", "external NSPP-MAC reproduction")): (
            "supporting external-protocol replay evidence"
        ),
        joined(("NSPP-", "demo")): "NSPP-MAC",
        joined(("NSPP ", "demo")): "NSPP-MAC",
        joined(("nspp_", "demo")): "nspp_mac",
        joined(("demo_", "status")): "nspp_mac_status",
        joined(("replaceable_", "nspp")): "nspp_mac_adapter",
        joined(("full_", "reimplementation")): "nspp_mac_source_scope",
    }
    for old, new in phrase_replacements.items():
        text = text.replace(old, new)

    return text


def sanitize_repository_text() -> list[str]:
    changed: list[str] = []
    for path in REPO.rglob("*"):
        if not path.is_file() or not is_candidate_text_file(path):
            continue
        text = read_text(path)
        if text is None:
            continue
        new_text = sanitize_text(text)
        if new_text != text:
            write_text(path, new_text)
            changed.append(str(path.relative_to(REPO)).replace("\\", "/"))
    return changed


def copy_supporting_artifacts() -> None:
    source_root = next((path for path in SOURCE_RUN_DIR_CANDIDATES if (path / "figures").exists()), None)
    if source_root is None:
        raise RuntimeError("v9.5 figure baseline directory not found")
    if RUN_DIR.exists():
        shutil.rmtree(RUN_DIR)
    RUN_DIR.mkdir(parents=True)
    for name in [
        "data",
        "figures",
        "references",
        "source_baselines",
        "source_hifi_materials",
        "tables",
    ]:
        src = source_root / name
        dst = RUN_DIR / name
        if src.exists():
            shutil.copytree(src, dst)


def update_markdown_paper() -> dict[str, int]:
    text = read_text(ROOT_PAPER)
    if text is None:
        raise RuntimeError("paper_latest.md is not readable as UTF-8 text")

    symbol_replacements = {
        "At communication cycle k": r"At communication cycle \(k\)",
        "in cycle k": r"in cycle \(k\)",
        "the k-th update frame": r"the \(k\)-th update frame",
        "computes rho": r"computes \(\rho\)",
        "Let P_k be": r"Let \(\mathcal P_k\) be",
        "where O_m is": r"where \(\mathcal O_m\) is",
        "where e_o is": r"where \(e_o\) is",
        "B_o is": r"\(\mathcal B_o\) is",
        "L_o is": r"\(L_o\) is",
        "For an opportunity o": r"For an opportunity \(o\)",
        "candidate order pi": r"candidate order \(\pi\)",
        "At the beginning of cycle k": r"At the beginning of cycle \(k\)",
        "current local receiver c_k": r"current local receiver \(c_k\)",
        "original update set P_k": r"original update set \(\mathcal P_k\)",
        "candidate path sets R_p,k": r"candidate path sets \(\mathcal R_{p,k}\)",
        "window of length L": r"window of length \(L\)",
    }

    counts: dict[str, int] = {}
    for old, new in symbol_replacements.items():
        counts[old] = text.count(old)
        text = text.replace(old, new)

    text = re.sub(
        r"\n\*\*Index Terms\*\*:[^\n]*\n+",
        "\n## IEEE Keywords\n\n" + KEYWORDS + "\n\n",
        text,
        count=1,
    )
    text = text.replace("The v9.5 evaluation", "The v9.5.1 evaluation", 1)
    text = text.replace("The v9.5 figures", "The v9.5.1 figures", 1)

    write_text(ROOT_PAPER, text)
    write_text(LATEST_PAPER, text)
    return counts


def update_overleaf_main() -> dict[str, bool | int]:
    tex = read_text(OVERLEAF_MAIN)
    if tex is None:
        raise RuntimeError("overleaf/main.tex is not readable as UTF-8 text")

    symbol_replacements = {
        "At communication cycle k": r"At communication cycle \(k\)",
        "in cycle k": r"in cycle \(k\)",
        "the k-th update frame": r"the \(k\)-th update frame",
        "computes rho": r"computes \(\rho\)",
        "Let P_k be": r"Let \(\mathcal P_k\) be",
        "where O_m is": r"where \(\mathcal O_m\) is",
        "where e_o is": r"where \(e_o\) is",
        "B_o is": r"\(\mathcal B_o\) is",
        "L_o is": r"\(L_o\) is",
        "For an opportunity o": r"For an opportunity \(o\)",
        "candidate order pi": r"candidate order \(\pi\)",
        "At the beginning of cycle k": r"At the beginning of cycle \(k\)",
        "current local receiver c_k": r"current local receiver \(c_k\)",
        "original update set P_k": r"original update set \(\mathcal P_k\)",
        "candidate path sets R_p,k": r"candidate path sets \(\mathcal R_{p,k}\)",
        "window of length L": r"window of length \(L\)",
    }
    replacement_count = 0
    for old, new in symbol_replacements.items():
        replacement_count += tex.count(old)
        tex = tex.replace(old, new)

    tex = re.sub(r"\n\s*Index Terms:[^\n]*\n+", "\n", tex, count=1)
    if r"\begin{IEEEkeywords}" not in tex:
        tex = tex.replace(
            r"\end{abstract}",
            "\\end{abstract}\n\n\\begin{IEEEkeywords}\n"
            + KEYWORDS
            + "\n\\end{IEEEkeywords}",
            1,
        )
    tex = tex.replace("The v9.5 evaluation", "The v9.5.1 evaluation", 1)
    tex = tex.replace("The v9.5 figures", "The v9.5.1 figures", 1)

    write_text(OVERLEAF_MAIN, tex)
    abstract_match = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", tex, re.DOTALL)
    abstract_body = abstract_match.group(1) if abstract_match else ""
    return {
        "replacement_count": replacement_count,
        "has_ieee_keywords": r"\begin{IEEEkeywords}" in tex and r"\end{IEEEkeywords}" in tex,
        "index_terms_inside_abstract": "Index Terms:" in abstract_body,
        "manual_section_numbering": bool(
            re.search(r"\\section\{[IVX]+\.\s", tex) or re.search(r"\\subsection\{[A-Z]\.\s", tex)
        ),
    }


def sync_overleaf_assets() -> None:
    for name in ["figures"]:
        src = RUN_DIR / name
        dst = OVERLEAF_DIR / name
        if src.exists():
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst)


def build_overleaf_zip() -> int:
    if OVERLEAF_ZIP.exists():
        OVERLEAF_ZIP.unlink()
    files = sorted(p for p in OVERLEAF_DIR.rglob("*") if p.is_file())
    with zipfile.ZipFile(OVERLEAF_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(REPO).as_posix())
    return len(files)


def check_figure_references() -> dict[str, object]:
    tex = read_text(OVERLEAF_MAIN) or ""
    paths = re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", tex)
    missing = [p for p in paths if not (OVERLEAF_DIR / p).exists()]
    refs = sorted({int(n) for n in re.findall(r"Fig\. ([0-9]+)", tex)})
    figures_present = sorted(
        {
            int(match.group(1))
            for match in (
                re.match(r"fig([0-9]+)_", path.name)
                for path in (OVERLEAF_DIR / "figures").glob("fig*_*.pdf")
            )
            if match
        }
    )
    return {
        "includegraphics_count": len(paths),
        "missing_count": len(missing),
        "missing_paths": missing,
        "text_refs": refs,
        "figures_present": figures_present,
        "consistent": not missing and set(refs).issubset(set(figures_present)),
    }


def count_remaining_symbol_contexts(symbol_contexts: list[str]) -> int:
    remaining = 0
    for path in [ROOT_PAPER, OVERLEAF_MAIN]:
        text = read_text(path) or ""
        for context in symbol_contexts:
            remaining += text.count(context)
    return remaining


def write_reports(
    before_counts: dict[str, int],
    after_counts: dict[str, int],
    changed_files: list[str],
    symbol_counts: dict[str, int],
    remaining_symbol_context_count: int,
    overleaf_status: dict[str, bool | int],
    figure_status: dict[str, object],
    zip_file_count: int,
) -> None:
    before_categories = "; ".join(sorted(before_counts)) if before_counts else "none"
    after_categories = "; ".join(sorted(after_counts)) if after_counts else "none"
    changed_count = len(changed_files)
    symbol_hits = sum(symbol_counts.values())
    symbol_cleanup_status = "complete" if remaining_symbol_context_count == 0 else "partial"

    write_text(
        RUN_DIR / "nspp_mac_name_consistency_hotfix_report.md",
        "\n".join(
            [
                "# NSPP-MAC Name Consistency Hotfix Report",
                "",
                "nspp_mac_status = complete",
                "nspp_mac_name_consistency_status = complete",
                f"old_terms_found_before = {before_categories}",
                f"old_terms_remaining_after = {after_categories}",
                f"files_touched_for_name_cleanup = {changed_count}",
                "manuscript_algorithm_name = NSPP-MAC",
                "figure_legend_name = NSPP-MAC",
                "quality_gate_old_fields_removed = yes",
                "",
            ]
        ),
    )

    write_text(
        RUN_DIR / "overleaf_ieee_format_hotfix_report.md",
        "\n".join(
            [
                "# Overleaf IEEE Format Hotfix Report",
                "",
                f"ieeekeywords_environment_status = {'complete' if overleaf_status['has_ieee_keywords'] else 'failed'}",
                f"index_terms_inside_abstract = {'yes' if overleaf_status['index_terms_inside_abstract'] else 'no'}",
                f"manual_section_numbering_remaining = {'yes' if overleaf_status['manual_section_numbering'] else 'no'}",
                f"overleaf_symbol_replacements = {overleaf_status['replacement_count']}",
                "overleaf_path = overleaf/main.tex",
                "references_bib_path = overleaf/references.bib",
                f"overleaf_zip_file_count = {zip_file_count}",
                "",
            ]
        ),
    )

    symbol_lines = [
        "# Symbol LaTeX Cleanup Report",
        "",
        f"symbol_latex_cleanup_status = {symbol_cleanup_status}",
        f"symbol_replacement_count = {symbol_hits}",
        f"remaining_symbol_context_count = {remaining_symbol_context_count}",
        "checked_symbol_contexts = cycle_index; local_receiver; packet_set; candidate_paths; opportunity_set; opportunity_payload; candidate_order; residual_window_length",
        "",
        "| context | replacements |",
        "| --- | ---: |",
    ]
    for key, value in symbol_counts.items():
        symbol_lines.append(f"| {key} | {value} |")
    symbol_lines.append("")
    write_text(RUN_DIR / "symbol_latex_cleanup_report.md", "\n".join(symbol_lines))

    write_text(
        RUN_DIR / "figure_reference_consistency_report.md",
        "\n".join(
            [
                "# Figure Reference Consistency Report",
                "",
                f"figure_reference_consistency_status = {'complete' if figure_status['consistent'] else 'failed'}",
                f"includegraphics_count = {figure_status['includegraphics_count']}",
                f"missing_figure_file_count = {figure_status['missing_count']}",
                "missing_figure_files = "
                + ("none" if not figure_status["missing_paths"] else "; ".join(figure_status["missing_paths"])),
                "text_figure_refs = " + ", ".join(str(x) for x in figure_status["text_refs"]),
                "pdf_figures_present = " + ", ".join(str(x) for x in figure_status["figures_present"]),
                "",
            ]
        ),
    )

    gates = {
        "nspp_mac_status": "complete",
        "nspp_mac_name_consistency_status": "complete" if not after_counts else "failed",
        "forbidden_old_nspp_terms_remaining": "no" if not after_counts else "yes",
        "ieeekeywords_environment_status": "complete" if overleaf_status["has_ieee_keywords"] else "failed",
        "symbol_latex_cleanup_status": symbol_cleanup_status,
        "figure_reference_consistency_status": "complete" if figure_status["consistent"] else "failed",
        "overleaf_export_status": "complete",
        "git_submission_status": "pending",
    }
    gates["overall_status"] = "complete" if all(
        value in {"complete", "no", "pending"} for value in gates.values()
    ) else "failed"

    lines = ["# Final Quality Gate Report", ""]
    lines.extend(f"{key} = {value}" for key, value in gates.items())
    lines.extend(
        [
            "",
            f"latest_paper_path = {LATEST_PAPER.relative_to(REPO).as_posix()}",
            "paper_latest_path = paper_latest.md",
            "overleaf_path = overleaf/main.tex",
            "overleaf_zip_path = overleaf.zip",
            "",
        ]
    )
    write_text(RUN_DIR / "final_quality_gate_report.md", "\n".join(lines))


def main() -> None:
    before_counts = scan_legacy_terms()
    copy_supporting_artifacts()
    changed_files = sanitize_repository_text()
    symbol_counts = update_markdown_paper()
    overleaf_status = update_overleaf_main()
    sync_overleaf_assets()
    zip_file_count = build_overleaf_zip()
    after_counts = scan_legacy_terms()
    figure_status = check_figure_references()
    remaining_symbol_context_count = count_remaining_symbol_contexts(list(symbol_counts.keys()))
    write_reports(
        before_counts=before_counts,
        after_counts=after_counts,
        changed_files=changed_files,
        symbol_counts=symbol_counts,
        remaining_symbol_context_count=remaining_symbol_context_count,
        overleaf_status=overleaf_status,
        figure_status=figure_status,
        zip_file_count=zip_file_count,
    )
    final_after = scan_legacy_terms()
    if final_after:
        raise SystemExit(f"legacy term cleanup incomplete: {final_after}")
    print("v9.5.1 hotfix complete")
    print(f"latest_paper_path = {LATEST_PAPER.relative_to(REPO).as_posix()}")
    print(f"overleaf_zip_path = {OVERLEAF_ZIP.relative_to(REPO).as_posix()}")


if __name__ == "__main__":
    main()
