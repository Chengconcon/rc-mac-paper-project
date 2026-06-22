# Contribution Rewrite

## Contribution 1: Receiver-Side Stochastic Arrival Model

**What is new.** The paper models scheduled underwater MAC feasibility through receiver-side random arrival intervals for peer-mobile UUV relay updates. Each opportunity has a planned start time, nominal propagation delay, current residual, and packet duration. Receiver-side collision is treated as interval overlap, and the pairwise non-overlap condition leads directly to a chance-constrained separation rule.

**Why it matters.** In long-delay acoustic channels, transmitter-side slot separation can be misleading. The receiver sees propagation-delay residuals, and nominally separated transmissions can compress into a collision. This model gives the paper a physical and probabilistic foundation before any algorithm is introduced.

**Experiment that verifies it.** Serial RCGuard no-leakage validation and fixed-guard comparisons verify that residual-calibrated receiver-side guards reduce collision risk relative to nominal or fixed margins.

**Claim boundary.** The model supports pairwise guard design. It does not by itself prove that every higher-level route/order decision improves realized collision.

## Contribution 2: Directed Residual-Risk Margin and Anisotropy

**What is new.** The paper derives the ordered differential residual margin

```latex
g_{i\rightarrow j,k}^{(\epsilon)}
=
Q_{1-\epsilon}\left((r_i-\mu_i)-(r_j-\mu_j)\mid \mathcal F_k\right)
```

and identifies directed residual-risk anisotropy when the margin differs between \(i\rightarrow j\) and \(j\rightarrow i\).

**Why it matters.** This object explains why pairwise residual history can influence slot order and compact scheduling beyond marginal link-quality measures. It also explains why a symmetric pair-risk score can lose information when scheduling order is a decision variable.

**Experiment that verifies it.** Directed pair risk sanity checks, directed-versus-undirected ablation, and `strong_same_direction_compatible` / `opposite_direction_asymmetric` controlled cases.

**Claim boundary.** Directed risk creates an ordering opportunity, not a universal improvement guarantee. The previous ablation includes a directed-vs-undirected worsening case and must remain visible.

## Contribution 3: RAFO as a Causal Frame Organization Solver

**What is new.** RAFO is a practical solver that uses causal residual histories to jointly evaluate relay opportunity selection, slot order, reusable slot grouping, and risk-calibrated guard allocation. It approximates the chance-constrained frame organization problem through bounded candidate generation and objective-based selection.

**Why it matters.** Peer-mobile UUV updates are not well represented by fixed chain scheduling or fully connected broadcast slot tightening. RAFO targets the multi-candidate relay update setting where residual-risk tradeoffs can make a nominally longer relay opportunity more reliable than a nominally shorter one.

**Experiment that verifies it.** The residual-risk route ablations, false-short-route scenario, mixed-relay scenario, route-gap threshold sweep, no-leakage check, and uniform control degeneration.

**Claim boundary.** RAFO is not globally optimal, not oracle-driven, not a universal underwater MAC protocol, and not a direct AB-MAC / AS-MAC competitor.
