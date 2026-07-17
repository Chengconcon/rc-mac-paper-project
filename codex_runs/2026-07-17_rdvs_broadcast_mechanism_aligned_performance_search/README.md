# RDVS-MAC Mechanism-Aligned Performance Search

This run calibrates, freezes, and independently evaluates RDVS-MAC for periodic one-hop all-member state broadcast. It uses a WOA--Bellhop-informed link database and a continuous-time packet event layer with adjacent-cycle settlement, half-duplex conflicts, receiver-window overlap, SINR capture, PER, and no-arrival outcomes.

## Main Evidence

- `figures/fig1_broadcast_transaction_model.*`: transaction and control-aware cycle.
- `figures/fig2_pareto_operating_points.*`: AoI--scheduling-conflict Pareto calibration.
- `figures/fig3_scale_transaction_metrics.*`: six-method formation-size sweep.
- `figures/fig4_mechanism_specific_comparison.*`: four frozen residual conditions.
- `figures/fig5_mechanism_ablation.*`: equal-reliability mechanism boundaries.
- `supplementary/figures/figS1_continuous_severity.*`: continuous residual severity.
- `supplementary/figures/figS2_causal_dynamic_adaptation.*`: causal dynamic response.
- `supplementary/figures/figS3_scheduler_runtime.*`: scheduler runtime.

The formal metrics are all-member broadcast throughput, average full-pair AoI, scheduling-conflict rate, and per-reception PDR. Receiver-copy throughput, frame length, and control overhead are diagnostic or supplementary.

## Frozen Protocol

- Traffic generation: one latest-state packet per node every 45 s; 1800-s evaluation.
- Calibration/evaluation/dynamic seeds: three disjoint sets of ten.
- RDVS-MAC: tail parameter 0.04, history 48, minimum samples 12, update every 8 cycles, no extra fallback margin.
- NSPP-style: tail parameter 0.14, history 192, minimum samples 12, update every 8 cycles, no extra fallback margin.
- Aloha: 42-s backoff window selected only on calibration seeds.

## Reproduce

From this directory:

```powershell
python scripts/run_mechanism_aligned_experiments.py --stage all --workers 8
python scripts/run_mechanism_ablation.py --workers 8
python scripts/run_mechanism_supplementary.py --workers 8
python scripts/run_dynamic_experiment.py --workers 8
python scripts/plot_mechanism_aligned_figures.py
python scripts/build_mechanism_reports.py
python -m pytest -q tests
```

Compile `overleaf/main.tex` with `pdflatex`, `bibtex`, and two final `pdflatex` passes. The final paper is `manuscript/paper_RDVS_Broadcast_Mechanism_Aligned_Performance_Search.pdf`; the upload-ready source is `RDVS_Broadcast_Mechanism_Aligned_Performance_Search_Overleaf.zip`.

## Evidence Boundary

RDVS-MAC provides a modest reliability margin over the Gaussian robust scheduler, but does not dominate throughput or AoI across scale and residual condition. Common-mode cancellation and residual-aware order selection produce negligible standalone frame reductions in the tested formation. Those negative findings are retained in Fig. 5 and `reports/final_claims_boundary.md`.
