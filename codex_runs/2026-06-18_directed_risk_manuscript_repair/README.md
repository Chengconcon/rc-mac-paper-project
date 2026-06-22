# Directed Residual-Risk Manuscript Repair

branch = codex/round-directed-risk-manuscript-repair
base_branch = codex/round-directed-risk-main-manuscript
commit = recorded in final response after push

## Required Answers

1. **Was a v2 manuscript generated?**
   Yes. The new file is `paper_RC_FTM_PDM_directed_risk_reframed_v2.md`.

2. **What changed relative to v1?**
   v2 fixes Lemma 1 formula signs, compresses the contribution list from four to three, rewrites Proposition 2 with `Pi_A` as nominally shorter/riskier and `Pi_B` as longer/safer, maps experiment names to theory names, inserts three concept-figure placeholders, and reorganizes Evaluation by Lemma/Propositions.

3. **Is Lemma 1 fixed?**
   Yes. All displayed forms now include explicit plus signs among duration, nominal delay difference, mean correction difference, and guard.

4. **Are contributions now three?**
   Yes. They are receiver-side stochastic arrival/guard model, directed residual-risk anisotropy/propositions, and RAFO as a causal solver.

5. **Is Evaluation proposition-driven?**
   Yes. Section VI now follows Lemma 1, Proposition 3, Proposition 2, Proposition 1, NS3Factory timing-residual replay, and runtime.

6. **Were three concept figures generated?**
   Yes. They are in `codex_runs/2026-06-18_directed_risk_manuscript_repair/figures/`.

7. **Are reference gaps still present?**
   Yes. The 2026 WCL robust scheduled MAC citation remains candidate-only. Bellhop is now covered by the Porter and Bucker Gaussian beam tracing reference, but final paper formatting should still verify exact publisher style.

8. **Is packet-level matrix still incomplete?**
   Yes. Packet-level delivery/failure and matched AS-MAC/AB-MAC protocol baselines remain future work.

9. **Is claim boundary safe?**
   Yes. v2 avoids packet-delivery superiority, direct AS-MAC/AB-MAC superiority, sea-trial validation, oracle implementability, and global optimality.

10. **human_intervention_status**
   `ready_for_understanding_review`

11. **Next most important work**
   Human author should now read the v2 paper logic end to end, decide whether the conceptual figures and proposition-driven Evaluation are sufficient, then prioritize packet-level matrix completion and final reference verification.

## Outputs

- `paper_RC_FTM_PDM_directed_risk_reframed_v2.md`
- `math_repair_report.md`
- `evaluation_rewrite_report.md`
- `experiment_theory_name_mapping.md`
- `figure_concept_plan.md`
- `reference_repair_report.md`
- `human_intervention_gate_report.md`
- `claim_boundary_recheck.md`
- `updated_results_manifest.md`
- three SVG concept figures under `figures/`
