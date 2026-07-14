# RDVS Broadcast TMC Refinement

This run contains the journal manuscript, reproducible experiment matrix, processed data, figures, and an independent Overleaf package for RC-BFM and RDVS-MAC.

## Reproduce

```powershell
python scripts/run_broadcast_experiment_matrix.py
python scripts/analyze_broadcast_results.py
python scripts/plot_broadcast_paper_figures.py
python -m pytest tests -q
python scripts/build_overleaf_package.py
```

Run the commands from this directory. The formal experiment uses the persisted WOA-Bellhop source input under `source_inputs`. The packet-level evaluator settles all intended receptions across previous, target, and next cycle copies; only the target cycle contributes metrics.

## Main artifacts

- `manuscript/paper_RDVS_Broadcast_TMC.md`: journal manuscript source.
- `overleaf/main.tex` and `overleaf/main.pdf`: standalone IEEE journal package and compiled paper.
- `figures/fig1_*.pdf` through `figures/fig8_*.pdf`: final vector figures.
- `data/`: run-level and summarized CSV evidence.
- `reports/`: model-fix, calibration, consistency, claim, compile, and dynamic-adaptation reports.
- `experiment_manifest.json`: high-level experiment semantics.
