# Propositions and Derivations

This document states the proposition system that should drive the revised paper. Each proposition links a mathematical implication to an existing experiment and an explicit claim boundary.

## Proposition 1: Receiver-Side Collision Depends on Differential Residual

**Statement.** For two conflicting transmissions under a fixed scheduling order, the chance-constrained receiver-side separation depends on the upper tail of the differential residual \(r_i-r_j\), not on the marginal residual distribution of either link alone.

**Assumptions.** Opportunities \(e_i\) and \(e_j\) conflict at the receiver or through half-duplex/interference constraints; \(e_i\) is scheduled before \(e_j\); the scheduler knows \(\mathcal F_k\) but not \(r_{\cdot,k}\).

**Derivation / proof sketch.** Receiver-side non-overlap requires

```latex
s_{j,k}-s_{i,k}
\ge
d_i + (\hat{\tau}_{i,k}-\hat{\tau}_{j,k}) + (r_{i,k}-r_{j,k}).
```

Conditioning on \(\mathcal F_k\) gives a one-sided probability constraint. The required stochastic margin is the \(1-\epsilon\) quantile of \((r_i-\mu_i)-(r_j-\mu_j)\). The marginal tail of \(r_i\) alone cannot determine this margin because a correlated residual \(r_j\) may either amplify or cancel the receiver-side interval compression.

**Implication for RAFO.** The guard model should be built from pairwise differential residual histories. Link-level margins are useful diagnostics but are not sufficient as the primary scheduling object.

**Experiment that verifies it.** Serial RCGuard no-leakage validation; Serial RCGuard versus fixed guard; no-leakage serial validation.

**Claim boundary.** This proposition explains guard construction for conflicting ordered pairs. It does not prove that every route/order decision will improve realized collision under finite samples.

## Proposition 2: Residual-Delay Compatibility Reduces Compact Scheduling Risk

**Statement.** If two conflicting opportunities have positively correlated residuals and moderate tails, the differential residual variance and tail can be smaller than the marginal residual magnitudes suggest, reducing the risk of compact adjacent scheduling.

**Assumptions.** Centered residuals have finite second moments and correlation coefficient \(\rho_{ij}\). The upper tail of \(r_i-r_j\) is not dominated by rare burst events beyond the empirical guard window.

**Derivation / proof sketch.** The differential residual variance is

```latex
\mathrm{Var}(r_i-r_j)
=
\sigma_i^2+\sigma_j^2-2\rho_{ij}\sigma_i\sigma_j.
```

For comparable \(\sigma_i\) and \(\sigma_j\), a larger positive \(\rho_{ij}\) reduces the variance of \(r_i-r_j\). When the empirical upper tail follows this reduction, the chance-constrained margin \(g_{i\rightarrow j}^{(\epsilon)}\) also decreases.

**Implication for RAFO.** A frame organizer should prefer residual-delay compatible pairs for compact adjacency or low-risk slot ordering, subject to conflict-graph feasibility.

**Experiment that verifies it.** `strong_same_direction_compatible`; compatible-pair adjacency ratio; guard-overhead comparison.

**Claim boundary.** Correlation alone is not sufficient. Heavy-tail residuals can override variance reduction, so compatibility must be evaluated with tail-aware margins.

## Proposition 3: Differential Residual Tail Asymmetry Creates Ordering Gain

**Statement.** If \(Q_{1-\epsilon}(r_i-r_j)\ne Q_{1-\epsilon}(r_j-r_i)\), then the two scheduling orders have different chance-constrained guards and different residual-risk costs.

**Assumptions.** The ordered differential residuals can be estimated from causal residual histories; the conflict relation allows either order; the frame generator can select or evaluate both orderings.

**Derivation / proof sketch.** For order \(i\rightarrow j\), the required directed margin is

```latex
g_{i\rightarrow j}^{(\epsilon)}
=Q_{1-\epsilon}\left((r_i-\mu_i)-(r_j-\mu_j)\mid\mathcal F_k\right).
```

For the reverse order,

```latex
g_{j\rightarrow i}^{(\epsilon)}
=Q_{1-\epsilon}\left((r_j-\mu_j)-(r_i-\mu_i)\mid\mathcal F_k\right).
```

Skewed or bursty differential residuals can make these quantiles unequal. The lower-margin order creates an ordering opportunity.

**Implication for RAFO.** RAFO should evaluate directed pair risk rather than collapse pair risk into a symmetric scalar whenever order is a decision variable.

**Experiment that verifies it.** Directed versus undirected risk ablation; Serial-DirectedRiskOrder-RCGuard; `opposite_direction_asymmetric` boundary case.

**Claim boundary.** Directed risk can create ordering opportunity, but realized collision improvement is conditional, not universal. The previous ablation recorded a directed-vs-undirected realized-collision worsening in `opposite_direction_asymmetric`, so the claim must remain bounded.

## Proposition 4: Residual-Risk Reduction Can Justify a Nominally Longer Relay Opportunity

**Statement.** A nominally longer relay opportunity can be selected rationally when its reduction in residual-risk and guard cost exceeds its nominal delay penalty and route-change cost.

**Assumptions.** Candidate frames \(\Pi_A\) and \(\Pi_B\) satisfy the same demand coverage. \(\Pi_A\) is nominally shorter, while \(\Pi_B\) has lower directed residual-risk and/or guard overhead. The frame objective is

```latex
J(\Pi)=
\alpha T_{\mathrm{frame}}(\Pi)
+\beta \bar D(\Pi)
+\gamma \Psi_{\mathrm{risk}}(\Pi)
+\eta G_{\mathrm{guard}}(\Pi)
+\lambda C_{\mathrm{route}}(\Pi).
```

**Derivation / proof sketch.** Selecting \(\Pi_B\) is justified when

```latex
\gamma[
\Psi_{\mathrm{risk}}(\Pi_A)-\Psi_{\mathrm{risk}}(\Pi_B)]
+
\eta[
G_{\mathrm{guard}}(\Pi_A)-G_{\mathrm{guard}}(\Pi_B)]
>
\alpha \Delta T_{\mathrm{nominal}}
+
\beta \Delta \bar D
+
\lambda \Delta C_{\mathrm{route}}.
```

The left-hand side is the risk and guard reduction gained by avoiding the nominally shorter but residual-risky route. The right-hand side is the nominal timing, delay, and route-change penalty.

**Implication for RAFO.** Route/opportunity selection should be integrated with directed residual-risk evaluation rather than fixed before guard sizing.

**Experiment that verifies it.** `burst_tail_with_false_short_route`; `mixed_relay_polarization`; route nominal gap sweep.

**Claim boundary.** The result does not imply universal shortest-path rejection. The route-gap sweep gives the tested range over which residual-risk reduction can overcome nominal disadvantage.

## Proposition 5: Natural Degeneration Under Residual-Risk Isotropy

**Statement.** If relevant conflicting pairs have approximately equal directed risk margins and candidate frames have similar risk costs, residual-risk-aware frame organization degenerates toward nominal or guard-oriented scheduling.

**Assumptions.** For all relevant conflicting ordered pairs,

```latex
g_{i\rightarrow j}^{(\epsilon)} \approx g_0,
```

and for candidate frames \(\Pi_a,\Pi_b\),

```latex
\Psi_{\mathrm{risk}}(\Pi_a)\approx \Psi_{\mathrm{risk}}(\Pi_b).
```

Nominal frame length, delay, and route cost remain the dominant objective terms.

**Derivation / proof sketch.** If the residual-risk terms are approximately constant over the feasible candidate set, then they cancel in pairwise objective comparisons. The optimizer reduces to a nominal or guard-oriented scheduler.

**Implication for RAFO.** RAFO should not force route switching or aggressive order changes under isotropic residual fields.

**Experiment that verifies it.** `uniform_same_direction_control`; Full-RAFO route-change ratio remains small; no positive scheduling gain under a uniform residual field.

**Claim boundary.** Degeneration is expected only when the residual-risk evidence is sufficiently uniform relative to nominal objective terms and finite-sample noise.

## Lemma 6: Finite-Sample Empirical Quantile Guard

**Statement.** A finite residual-history window can be converted into a conservative empirical guard by inflating the empirical quantile according to a distribution-free DKW confidence term.

**Assumptions.** The residual samples in the window are treated as conditionally representative for the next-frame residual distribution. The empirical distribution of \(\Delta r_{i\rightarrow j}\) is \(\hat F_n\).

**Derivation / proof sketch.** The Dvoretzky-Kiefer-Wolfowitz inequality gives

```latex
\Pr\left(\sup_x |\hat F_n(x)-F(x)|>\xi\right)
\le 2e^{-2n\xi^2}.
```

With confidence \(1-\delta\),

```latex
\xi_n(\delta)=\sqrt{\frac{\ln(2/\delta)}{2n}}.
```

A finite-sample guard can be written as

```latex
\hat g_{i\rightarrow j}^{(\epsilon,\delta)}
=
\hat Q_{1-\epsilon+\xi_n(\delta)}
(\Delta r_{i\rightarrow j}).
```

**Implication for RAFO.** Guard calibration can be tied to residual-history length and confidence rather than treated purely as an empirical tuning knob.

**Experiment that verifies it.** Not yet a main experiment. A minimal window-length / guard-calibration sanity check is a suitable next-round addition.

**Claim boundary.** The lemma gives a conservative calibration sketch under representativeness assumptions. It is not a proof of distribution-free optimal scheduling.
