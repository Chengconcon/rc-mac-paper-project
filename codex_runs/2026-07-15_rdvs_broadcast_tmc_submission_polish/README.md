# RDVS-MAC Submission-Polish Run

This directory contains the all-directed-edge risk recalibration, seven-figure paper revision, and independently compilable IEEEtran package.

## Reproduce

From this directory:

```powershell
python scripts/run_broadcast_experiment_matrix.py
python scripts/analyze_broadcast_results.py
python scripts/plot_broadcast_paper_figures.py
python -m pytest -q
python scripts/build_overleaf_package.py
```

Compile `overleaf/main.tex` with BibTeX and two final pdfLaTeX passes.

## Formal Artifacts

- `manuscript/paper_RDVS_Broadcast_TMC_Final.md`: synchronized Markdown manuscript.
- `manuscript/paper_RDVS_Broadcast_TMC_Submission.pdf`: compiled 10-page submission PDF.
- `overleaf/`: modular IEEEtran source with seven main figures and one appendix figure.
- `data/`: raw realization, directed-edge, summary, ablation, scale, and dynamic CSV evidence.
- `reports/`: contribution, risk, asymmetry, baseline, language, figure, format, and reproducibility audits.

The fixed scheduling-risk requirement is `rho=0.1`. Selected tail parameters are `alpha=0.005` for Gaussian-Differential and `alpha=0.03` for RDVS-MAC. Calibration, evaluation, and dynamic realization sets are pairwise disjoint.
