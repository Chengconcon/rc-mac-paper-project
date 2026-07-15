# RDVS-MAC Final-Manuscript Run

This directory contains the final contribution-aligned manuscript, the seven-figure experimental evidence set, and an independently compilable IEEEtran package.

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

## Final Artifacts

- `manuscript/paper_RDVS_Broadcast_TMC_Final_Manuscript.md`: synchronized Markdown manuscript.
- `manuscript/paper_RDVS_Broadcast_TMC_Final_Manuscript.pdf`: compiled IEEEtran manuscript.
- `overleaf/`: modular source with seven main figures and one appendix pipeline figure.
- `RDVS_Broadcast_TMC_Overleaf.zip`: upload-ready Overleaf package.
- `data/`: realization-level, all-edge, scheduled-edge, ablation, scale, and dynamic evidence.
- `reports/`: calibration, contribution, language, figure, format, and reproducibility audits.

The tail parameter is an experimental reliability--cycle calibration parameter, not a formal chance-constraint guarantee. The selected values are `alpha=0.005` for Gaussian-Differential and `alpha=0.03` for RDVS-MAC. Calibration, held-out evaluation, and dynamic realization sets are pairwise disjoint.
