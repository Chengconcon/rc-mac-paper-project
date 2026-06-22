# Directed Residual-Risk Main Manuscript Run

## Run Identity

- Base branch required by prompt: `codex/round-theory-reframe-directed-risk`
- Working branch: `codex/round-directed-risk-main-manuscript`
- Main output manuscript: `paper_RC_FTM_PDM_directed_risk_reframed.md`
- Report directory: `codex_runs/2026-06-18_directed_risk_main_manuscript/`
- Commit: recorded in the final response after commit and push

## Twelve Required Answers

1. **What is the reconstructed central problem?**
   The paper now targets an acoustic-mismatch-aware peer-mobile UUV relay update scenario. The problem is not generic MAC improvement, but how a scheduled MAC should choose among candidate relay-frame organizations when nominal delay costs are similar but receiver-side residual risks differ.

2. **What is the core structural proposition?**
   Directed residual-risk anisotropy can provide scheduling gain beyond risk-calibrated guard sizing when candidate relay opportunities exhibit heterogeneous, directed, or asymmetric receiver-side residual risk.

3. **What term replaces the older internal wording?**
   The main term is `directed residual-risk anisotropy`. The older wording is mentioned only once in the manuscript to clarify why it is not used as a heading or contribution.

4. **What is the model-level collision object?**
   The receiver-side collision object is the ordered differential residual `tilde r_i - tilde r_j` for evaluated pair `(i,j)`, not the marginal residual of one link.

5. **What is Lemma 1?**
   Lemma 1 states the pairwise separation condition. If the start-time separation satisfies the bias-corrected nominal interval plus a quantile guard for the ordered differential residual, the pairwise receiver-side chance constraint is satisfied.

6. **How are the prior propositions condensed?**
   They are condensed into Proposition 1 on directed anisotropy and scheduling degrees of freedom, Proposition 2 on a nominally longer relay being justified by residual-risk reduction, and Proposition 3 on natural degeneration under isotropic residual risk. The empirical quantile finite-sample guard is moved to a discussion/appendix-level note.

7. **What is the RAFO role?**
   RAFO is a residual-aware frame optimizer over a finite candidate set. It builds ordered conflict pairs, computes residual quantile guards, solves frame timing, evaluates packet delay, and selects the minimum objective candidate. It is not claimed as globally optimal underwater MAC.

8. **How are AS-MAC and AB-MAC used?**
   They are structural references for IEEE-style scheduled underwater MAC reasoning and figure style. They are not used as direct protocol-level performance baselines in the current evidence chain.

9. **What does current evaluation support?**
   Current evidence supports controlled residual mechanism validation and NS3Factory WOA/Bellhop/NS-3 timing-residual replay scheduling comparisons. It supports a delay-risk tradeoff claim, not packet-delivery superiority.

10. **What remains unsupported?**
   Matched AS-MAC/AB-MAC protocol comparisons, packet-level delivery/failure matrices, field validation, and claims of universal RAFO superiority remain unsupported.

11. **Which figure path should the manuscript use?**
   Use `experiments/rc_mac_closed_loop/results/paper_figures_ieee_single/`. The older multi-panel AS-MAC-style directory is retained only for traceability.

12. **What is the next experimental action?**
   Complete a matched packet-outcome matrix using NS3Factory event traces, then run aligned, seasonal, spatial, and compound replay cases under same-frame and full-scheduler comparisons.

## Output Files

- `paper_RC_FTM_PDM_directed_risk_reframed.md`
- `reference_audit_and_gap_report.md`
- `reference_insertion_plan.md`
- `figure_table_plan.md`
- `evaluation_text_plan.md`
- `math_consistency_check.md`
- `claim_boundary_checklist.md`
- `next_round_action_items.md`
- `updated_results_manifest.md`

## Validation Performed

- Local materials, prior theory documents, old manuscript, reference tables, and experiment manifests were read.
- Web spot-checks were performed for AS-MAC, AB-MAC, NOAA WOA23, chance-constrained programming, DKW, and a suspicious 2026 WCL citation.
- `git status` and `git diff --stat` are run before commit.
