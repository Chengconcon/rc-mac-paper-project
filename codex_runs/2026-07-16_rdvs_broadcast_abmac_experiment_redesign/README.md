# RDVS-MAC AB-MAC-Style Experiment Redesign

This run rebuilds the RDVS-MAC evaluation around standard MAC metrics, complete external protocol transactions, continuous residual severity, and mechanism-isolation experiments. It does not overwrite the 2026-07-15 run.

## Main Evidence

- `figures/fig1_broadcast_scenario.*`: broadcast transaction and directed transition cost.
- `figures/fig2_tail_parameter_sweep.*`: tail parameter versus update interval and collision.
- `figures/fig3_protocol_scale_sweep.*`: full-protocol formation-size sweep.
- `figures/fig4_residual_severity_sweep.*`: full-protocol continuous-severity sweep.
- `figures/fig5_interval_order_ablation.*`: interval-estimator and order-selection ablations.
- `manuscript/paper_RDVS_Broadcast_ABMAC_Style_Experiments.pdf`: compiled nine-page IEEEtran manuscript.
- `RDVS_Broadcast_ABMAC_Style_Experiments_Overleaf.zip`: upload-ready source package.

The main protocol metrics are network throughput, average update interval, collision rate, and packet delivery ratio. Aloha and Fixed-TDMA are complete transactions. AST-TDMA and AB-MAC are explicitly named scheduling cores because their original controller rotation and recovery procedures are not reproduced.

## Reproduce

From this directory:

```powershell
python scripts/run_abmac_style_experiments.py
python scripts/run_dynamic_experiment.py
python scripts/run_supplementary_experiments.py
python scripts/analyze_abmac_style_results.py
python scripts/plot_abmac_style_figures.py
python scripts/plot_supplementary_figures.py
python -m pytest -q
```

Compile `overleaf/main.tex` with `pdflatex`, `bibtex`, and two final `pdflatex` passes. The configuration and disjoint seed sets are in `configs/broadcast_experiment.json`; realization-level and summarized outputs are in `data/raw/` and `data/summary/`.

## Result Boundary

Both tail estimators select `alpha=0.10`, the tested update-interval boundary. RDVS-MAC preserves approximately 99.3% PDR and below 0.7% collision across the severity sweep, but its protective intervals reduce throughput and increase update interval relative to the AB-MAC scheduling core. Online history improves Persistent-NLOS collision and PDR over frozen history, but the improvement does not persist in Late-Multipath; the dynamic trace is therefore supplementary rather than a main contribution.
