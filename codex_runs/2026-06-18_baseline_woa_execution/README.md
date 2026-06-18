# 2026-06-18 Baseline WOA Execution

1. Final figures code reproduced? Yes. `python experiments/rc_mac_closed_loop/make_final_tmc_figures.py` reproduced six legacy SVG/PDF/PNG figures with source CSV.
2. Matplotlib figures generated? Yes. `paper_figures_final_tmc_mpl/` contains six SVG/PDF figures and `fig*_source.csv` files.
3. NS3 same-frame/full-scheduler collision identical reasonable/fixed? It is reasonable under the current timing-replay guard-adequacy metric, not a CSV reuse bug. Both modes recompute collision, but collision checking is independent of the scheduler frame-length factor. This is documented as a modeling boundary, not patched.
4. AS-MAC-like baseline implemented? Yes. `ASSeq-Nominal`, `ASSeq-Fixed`, `ASSeq-Link`, and `ASSeq-RCGuard` are implemented as matched sequence-slot timing baselines.
5. AB-MAC-like baseline implemented? Yes. `ABVar-Nominal`, `ABVar-Fixed`, `ABVar-Link`, and `ABVar-RCGuard` are implemented as matched deterministic variable-slot timing baselines.
6. NSPP-like Gaussian baseline implemented? Yes. `Gaussian-1sigma`, `Gaussian-2sigma`, and `Gaussian-3sigma` exist; `Gaussian-2sigma` is used in matched and WOA comparisons.
7. Matched baseline comparison run? Yes. Four required summary CSVs and the manifest are in `experiments/rc_mac_closed_loop/results/matched_baseline_comparison/` and copied to `tables/`.
8. WOA robustness matrix run? Partially. The runner audited WOA/Bellhop/NS-3 assets and ran the maximum imported timing replay submatrix. It marks `timing_replay_only=true` and `full_matrix_completed=false`.
9. Packet outcome obtained? No. Formal NS-3 packet delivery/failure outcomes were not available in the imported schema; traffic-smoke event files were not used as packet evidence.
10. Which results can enter manuscript? Controlled residual figures, matplotlib final figures, matched ASSeq/ABVar/Gaussian timing baselines with explicit "like" qualifiers, and WOA/Bellhop/NS-3 timing replay can enter. Packet delivery, throughput, and full WOA robustness claims cannot enter yet.

Key outputs:

- Figures: `figures/`
- Tables/source CSVs: `tables/`
- Updated manuscript: `manuscript/paper_RC_FTM_PDM_baseline_woa_updated.md`
