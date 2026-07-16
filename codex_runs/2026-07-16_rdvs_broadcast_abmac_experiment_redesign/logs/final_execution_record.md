# Final Execution Record

## Experiment Completion

- Tail calibration: 140 calibration runs and 20 held-out runs.
- Formation-size comparison: 300 runs.
- Residual-severity comparison: 300 runs.
- Interval-estimator ablation: 160 runs.
- Order-selection ablation: 160 runs.
- Dynamic trace: 10 paired seeds, three methods, and 160 cycles per seed-method pair.
- Supplementary checks: exact--heuristic paired gap through 10 nodes, solver runtime through 50 nodes, 40/50-node protocol runs, control-period sweep, PHY sensitivity, late-activation sweep, and all-destination success summaries.

## Verification

- Model and metric tests: 26 passed after removing obsolete risk-calibration tests.
- Exact--heuristic gap: 0% in all paired `N=4,6,8,10` realizations.
- Main PDF: 9 pages, US Letter.
- Fonts: embedded, no Type 3.
- Overleaf ZIP: independently extracted and compiled to the same 9-page PDF.
- Visual inspection: all pages rendered at 130 dpi; no clipping, overlap, or unreadable legends.
- Dynamic decision: supplementary only because paired improvement was not persistent in both Late-Multipath and Persistent-NLOS.

The repository root contains historical run directories with duplicate test-module names, so a root-wide pytest collection is not a supported test target. The isolated command `python -m pytest -q tests` passes for this run.
