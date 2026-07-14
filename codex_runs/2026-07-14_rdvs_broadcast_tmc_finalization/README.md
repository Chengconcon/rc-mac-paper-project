# RDVS Broadcast TMC Finalization

This run contains the final risk-constrained direct-broadcast study.

## Reproduce

From the repository root:

```powershell
$run = 'codex_runs/2026-07-14_rdvs_broadcast_tmc_finalization'
python "$run/scripts/run_broadcast_experiment_matrix.py" `
  --config "$run/configs/broadcast_experiment.json" `
  --output-dir "$run/data"
python "$run/scripts/analyze_broadcast_results.py"
python "$run/scripts/plot_broadcast_paper_figures.py"
python "$run/scripts/build_overleaf_package.py"
```

Run model tests with:

```powershell
python -m pytest "$run/tests" -q
```

## Formal artifacts

- `manuscript/paper_RDVS_Broadcast_TMC_Final.md`: reviewable Markdown manuscript.
- `overleaf/`: clean modular IEEEtran project using BibTeX.
- `overleaf/main.pdf`: locally compiled paper.
- `figures/`: eight final figures in PDF, SVG, and PNG formats.
- `data/`: calibration, evaluation, ablation, scale, and dynamic CSV data.
- `reports/`: theory/evidence, baseline, format, and claim audits.
- `reproducibility_manifest.json`: seeds, inputs, scripts, and output inventory.

Calibration, evaluation, and dynamic seeds are pairwise disjoint. The experiment models one-hop periodic all-member broadcast; every node transmits once per cycle and all peers are intended receivers.
