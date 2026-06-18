# 2026-06-18 NSPP Platform Consolidation

1. NSPP empirical collision completed? Yes. `simulate_position_perturbation_collisions(...)` was added and the native runner now outputs analytical and empirical collision fields with 200 Monte Carlo trials.
2. Is the NSPP optimizer still fixed-order? Yes. It is a `scipy.optimize.milp-backed fixed-order chance scheduler`, not a full ordering MILP.
3. Was order-search added? Yes. `NSPPChance-OrderSearch-eta093` runs as a bounded N<=16 boundary baseline.
4. Did Bellhop really run? Yes. `bellhopcxx.exe` ran in the repository output directory and produced `.arr` plus arrivals JSON.
5. Did NS-3 packet replay really run? Yes. `ns3_factory_demo.exe` ran a smoke replay through an ASCII path alias with outputs redirected into this repository.
6. Was packet outcome obtained? Yes, for the smoke replay only: packet_count=6, delivered=6, failed=0, delivery_ratio=1.0.
7. Was Section VI reordered? Yes. See `manuscript/paper_RC_FTM_PDM_sectionVI_consolidated.md`.
8. Main-text results: controlled residual figures, matched timing baselines with qualifiers, NSPP empirical eta/node timing figures with qualifiers, WOA/Bellhop/NS-3 timing replay, ablation/runtime.
9. Supplement-only results: bounded NSPP order search, solver internals, Bellhop/NS-3 adapter plumbing, and smoke-test packet outcome until a full packet matrix is run.
10. Branch and commit hash: branch `codex/round-nspp-platform-consolidation`; pre-commit HEAD `54450aa`. Final pushed commit is reported after commit/push because a commit cannot embed its own final hash.

Review entry points:

- `nspp_monte_carlo_validation_report.md`
- `nspp_ordering_boundary_report.md`
- `platform_real_run_report.md`
- `section_vi_consolidation_report.md`
- `updated_results_manifest.md`
