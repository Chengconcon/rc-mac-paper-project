# Theory Reframe: Directed Residual-Risk RAFO

branch = codex/round-theory-reframe-directed-risk  
base_branch = codex/round-rafo-polarization-ablation  
commit = created after this report generation; final session summary lists the pushed hash

## 1. Latest Research Scenario

The paper should now target an **acoustic-mismatch-aware peer-mobile UUV relay update scenario**. It is a small peer-mobile UUV network with periodic state/ranging/task updates, multiple candidate relay opportunities, close nominal route costs, and heterogeneous receiver-side propagation residual risk.

## 2. Why "Residual Polarization" Is No Longer the Main Term

"Residual polarization" can be confused with a physical acoustic polarization phenomenon. The primary theory term is now **directed residual-risk anisotropy**. It denotes order-dependent statistical residual risk in receiver-side arrivals.

## 3. Core Mathematical Object

The core object is the ordered differential residual:

```latex
\Delta r_{i\rightarrow j,k}
=
(r_{i,k}-\mu_{i,k})-(r_{j,k}-\mu_{j,k}),
```

and the associated chance-constrained guard:

```latex
g_{i\rightarrow j,k}^{(\epsilon)}
=
Q_{1-\epsilon}(\Delta r_{i\rightarrow j,k}\mid\mathcal F_k).
```

## 4. Core Propositions

1. Receiver-side collision depends on differential residual.
2. Residual-delay compatibility reduces compact scheduling risk.
3. Differential residual tail asymmetry creates ordering gain.
4. Residual-risk reduction can justify a nominally longer relay opportunity.
5. Residual-risk isotropy causes natural degeneration.
6. Optional finite-sample empirical quantile guard links guard calibration to residual-history length.

## 5. RAFO and the Proposition Model

RAFO is a practical solver for the chance-constrained frame organization problem. It uses causal residual histories to estimate directed residual-risk matrices, generate candidate frames, assign risk-calibrated guards, evaluate route/order/reuse/guard objectives, and output the next-frame schedule. It approximates the combinatorial problem and is not claimed globally optimal.

## 6. Reinterpretation of Current Experiments

Existing experiments should be read as proposition checks:

- no-leakage check verifies causal planning;
- serial RCGuard validates pairwise differential residual guard;
- uniform control verifies natural degeneration;
- false-short-route and mixed-relay validate risk-cost route selection;
- directed-vs-undirected ablation validates ordering opportunity with boundary cases;
- WOA-derived stress is supplementary pipeline evidence.

## 7. Results Suitable for Main Text

- no-leakage planning/evaluation separation;
- receiver-side interval and risk-calibrated guard;
- uniform control degeneration;
- false-short-route / mixed-relay evidence;
- route-gap threshold;
- directed-vs-undirected comparison with the worsening case disclosed.

## 8. Results That Require Boundaries

- directed risk is conditional, not universally better;
- graph reuse alone may be harmful;
- pair-type labels are descriptors or tie-breakers, not independently proven performance drivers;
- WOA-derived stress is supplementary, not sea-trial proof;
- oracle references are not implementable planners.

## 9. Localization-MAC Interface Boundary

RAFO does not depend on a specific localization algorithm. Localization covariance can refine residual-risk estimates when it is previous-frame causal side information. The MAC core uses historical propagation residuals and directed residual-risk statistics. Localization and MAC chapters should be independently validated; joint closed-loop evaluation is system-level evidence only.

## 10. Next Priority

The next round should restructure the manuscript rather than expand experiments. Priority actions are:

1. rewrite the introduction and system model around peer-mobile relay updates;
2. insert the receiver-side chance-constrained model before RAFO;
3. map evaluation figures to propositions;
4. add only a small finite-sample/window-length guard calibration check if needed.

## Key Files

- `terminology_rewrite_table.md`
- `theory_model_section_draft.md`
- `propositions_and_derivations.md`
- `optimization_problem_formulation.md`
- `rafo_solver_mapping.md`
- `experiment_reframing_plan.md`
- `claim_boundary_and_risk_control.md`
- `localization_mac_interface_boundary.md`
- `paper_top_level_design.md`
- `manuscript_ready_paragraphs.md`
- `contribution_rewrite.md`
- `next_round_research_plan.md`
