# Experiment Reframing Plan

The evaluation should be reorganized as proposition-driven validation rather than effect demonstration. The experiment question becomes: which mathematical implication is being tested, under which evidence level, and with which claim boundary?

## Proposition-to-Experiment Map

| Proposition | Theoretical implication | Existing experiment | Evidence level | Main / Supplement |
| --- | --- | --- | --- | --- |
| P1 differential residual determines collision guard | Receiver-side separation depends on \(r_i-r_j\), so risk-calibrated guards should use pairwise differential residual tails | Serial RCGuard no-leakage validation; fixed guard versus RCGuard | strong controlled evidence | Main |
| P2 residual compatibility reduces compact scheduling risk | Positively correlated, moderate-tail residual pairs can be compactly scheduled with lower guard/risk | `strong_same_direction_compatible`; compatible-pair adjacency ratio; guard overhead | controlled evidence with boundary | Main |
| P3 directed risk creates ordering opportunity | \(Q(r_i-r_j)\ne Q(r_j-r_i)\) creates order-dependent guard/risk cost | directed versus undirected ablation; Serial-DirectedRiskOrder-RCGuard; `opposite_direction_asymmetric` | mixed evidence; includes worsening case | Main with boundary |
| P4 lower residual-risk can justify nominally longer route | Risk/guard reduction can offset nominal route disadvantage | `burst_tail_with_false_short_route`; `mixed_relay_polarization`; route-gap sweep | strongest route/opportunity evidence | Main |
| P5 isotropic residual-risk leads to degeneration | When risk terms are nearly constant, RAFO should reduce to nominal/guard-oriented scheduling | `uniform_same_direction_control` | strong negative control | Main |
| Lemma 6 finite-sample calibration | Empirical quantile guard can be inflated using a DKW confidence term | optional future window-length / guard-calibration sanity check | not yet complete | Future / Supplement |
| Engineering sanity | The pipeline can ingest WOA-derived residual stress without changing the planner information set | WOA-derived polarization stress | supplementary only | Supplement |

## Main-Text Candidates

- no-leakage check;
- serial RCGuard / risk-calibrated guard result;
- uniform control degeneration;
- false-short-route and mixed-relay evidence;
- route-gap threshold;
- directed-vs-undirected ablation with boundary statement.

## Supplement Candidates

- WOA-derived polarization mini case;
- oracle reference;
- seed-level route instability;
- full per-cycle CSV;
- objective sensitivity grid;
- failure / worsening cases.

## Reframed Evaluation Order

1. Verify causal planning: no-leakage check.
2. Verify Proposition 1: receiver-side differential residual guard.
3. Verify Proposition 5 early: uniform residual field causes natural degeneration.
4. Verify Proposition 4: residual-risk can reject a nominally shorter route.
5. Verify Proposition 3: directed risk provides ordering opportunity but has boundary cases.
6. Verify Proposition 2: residual-delay compatibility supports compact adjacency.
7. Place WOA-derived stress as engineering sanity, not as primary proof.

## Figure/Table Implications

- A main figure should show receiver-side arrival intervals and differential residual guard.
- A main ablation figure should compare Previous-RCGuard-Only, undirected risk, directed risk, and Full-RAFO under the proposition cases.
- A main threshold figure should show the route-gap sweep.
- A table should list propositions, experiments, evidence level, and claim boundaries.
