# RAFO Solver Mapping

## Solver Positioning

RAFO should be described as a practical solver for the chance-constrained combinatorial frame organization problem, not as the theoretical idea itself. The theoretical idea is the receiver-side stochastic arrival model and the resulting directed residual-risk anisotropy. RAFO operationalizes that model under finite computation, finite residual history, and causal planning.

RAFO approximates the chance-constrained combinatorial frame organization problem. It is not proven globally optimal, and the current evidence should not claim global optimality.

## Solver Inputs

RAFO uses only causal inputs before frame \(k\):

- candidate transmission opportunities \(\mathcal E_k\);
- nominal delay estimates \(\hat{\tau}_{e,k}\);
- packet or aggregate transmission durations \(d_e\);
- traffic/update demand \(\mathcal D_k\);
- conflict graph \(\mathcal G_k^c\);
- historical residual windows \(r_{e,t}, t<k\);
- objective weights \(\alpha,\beta,\gamma,\eta,\lambda\);
- optional previous-frame uncertainty descriptors.

Current-frame realized residuals are excluded from implementable planning and are used only for post-schedule evaluation.

## RAFO Pipeline

1. **Collect causal residual history.** The organizer collects historical propagation residuals and nominal delay records from previous frames.
2. **Construct candidate transmission opportunities.** The organizer builds route/opportunity alternatives for each update demand.
3. **Build conflict graph.** Same transmitter, same receiver, half-duplex, relay precedence, and explicit interference constraints define same-slot compatibility.
4. **Estimate directed residual-risk matrix.** For each pair, RAFO computes ordered differential residual samples \(z_{i\rightarrow j}(t)=(r_i(t)-\mu_i)-(r_j(t)-\mu_j)\), quantile margins, covariance-like statistics, burst ratios, and pair descriptors.
5. **Generate candidate frames.** Candidate frames vary relay opportunity, slot order, reusable slot grouping, and guard allocation.
6. **Assign risk-calibrated guards.** Ordered conflicting pairs receive \(g_{i\rightarrow j,k}^{(\epsilon)}\) from causal residual history.
7. **Evaluate objective.** RAFO evaluates frame length, delay, directed residual risk, guard overhead, and route cost.
8. **Output next-frame schedule.** The minimum-objective feasible candidate is selected.
9. **Evaluate realized residual after execution.** The realized current-frame residual updates future histories and evaluates collision/delay outcomes.

## Mapping to Optimization Variables

| Optimization element | RAFO implementation role |
| --- | --- |
| \(x_e\), opportunity selection | candidate route/opportunity selection |
| \(y_{e,\ell}\), reusable slot assignment | conflict-graph grouping and reuse candidate generation |
| \(z_{ij}\), ordered relation | residual-risk sequence ordering |
| \(s_{\ell,k}\), start time | frame timing model / guard-based slot timing |
| \(g_{i\rightarrow j,k}\), temporal separation | directed quantile residual guard |
| \(\Psi_{\mathrm{risk}}\) | directed risk matrix and risk-weighted adjacency cost |
| \(C_{\mathrm{route}}\) | route/opportunity cost or route-change penalty |

## No-Leakage Property

The implementable RAFO planner is a causal map:

```latex
\Pi_k=\pi(\mathcal F_k).
```

The no-leakage validation already shows `planner_uses_realized_residual = false`. In manuscript terms, this should be stated as a design property of the solver and then verified empirically by the no-leakage check.

## Solver Complexity and Practicality

The exact chance-constrained frame organization problem is combinatorial because route selection, ordering, reuse grouping, and guard allocation interact. RAFO handles this by bounded candidate generation and objective-based selection. Complexity is therefore controlled by the number of candidate opportunities, generated frames, residual-window size, and conflict-pair count. The algorithm is suitable as a frame organizer for small peer-mobile UUV teams, where candidate relay opportunities are limited and updates are periodic.

## Evidence Boundary

RAFO is a practical organizer with controlled validation evidence. It should not be described as:

- globally optimal;
- universally collision-minimizing;
- superior to original AB-MAC or AS-MAC;
- dependent on a specific localization algorithm;
- able to use oracle current-frame residuals in implementation.
