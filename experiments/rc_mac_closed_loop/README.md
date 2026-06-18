# RC-MAC Closed-Loop Experiments

This directory contains the execution-ready experiment scaffold for the RC-MAC paper. It is separate from the earlier `inferpaper/scripts/` validation utilities because this stage needs a reproducible closed loop: configs, fixed seeds, CSV/JSON outputs, manifests, and paper-figure generation from saved results.

The first executable target is a controlled-residual smoke test for mechanism validation. It does not require WOA data, Bellhop, NS-3, matplotlib, or PyYAML. The WOA replay script records dependency status and can run a synthetic smoke proxy only to validate the pipeline; it does not claim true WOA/Bellhop/NS-3 results.

## Layout

- `configs/*.yaml`: JSON-compatible YAML configuration files.
- `run_mechanism_validation.py`: controlled residual models with same-frame and full-scheduler comparisons.
- `run_woa_replay_validation.py`: WOA replay dependency check and smoke proxy.
- `run_structure_ablation.py`: reusable variable-slot structure ablation smoke scaffold.
- `run_scalability_runtime.py`: node/load/candidate/window runtime sweep scaffold.
- `analyze_residual_characteristics.py`: residual distribution, correlation, autocorrelation, differential-tail metrics.
- `make_paper_figures.py`: simple vector SVG generation from saved result CSV files.
- `make_tmc_style_figures.py`: IEEE TMC-style SVG and table drafts from full controlled results.
- `utils_metrics.py`: shared metrics, deterministic residual generation, CSV/JSON helpers.
- `results/`: generated CSV/JSON outputs and manifests.

## Minimal Smoke Run

```powershell
python experiments/rc_mac_closed_loop/run_mechanism_validation.py --config experiments/rc_mac_closed_loop/configs/mechanism_validation.yaml --smoke
python experiments/rc_mac_closed_loop/analyze_residual_characteristics.py --input experiments/rc_mac_closed_loop/results/mechanism_validation/residual_samples.csv
python experiments/rc_mac_closed_loop/make_paper_figures.py --results-dir experiments/rc_mac_closed_loop/results
python experiments/rc_mac_closed_loop/make_tmc_style_figures.py --results-dir experiments/rc_mac_closed_loop/results --output-dir experiments/rc_mac_closed_loop/results/paper_figures_tmc
```

## Evidence Boundary

Smoke outputs are execution checks and early controlled-residual diagnostics. They are not final WOA replay evidence. True WOA replay requires external WOA fields, Bellhop-compatible propagation generation, and NS-3 packet replay outputs.
