# Math Consistency Check

## Delay and Residual Definitions

- `hat tau_{e,k}` is the nominal propagation delay.
- `mu_{e,k}` is the causal conditional residual mean estimated from `F_{e,k}`.
- `bar tau_{e,k}=hat tau_{e,k}+mu_{e,k}` is the bias-corrected nominal delay.
- `r_{e,k}=tau_{e,k}^{act}-hat tau_{e,k}` is the raw residual.
- `tilde r_{e,k}=r_{e,k}-mu_{e,k}` is the centered residual.

Status: closed in manuscript.

## Arrival Interval

The receiver-side arrival interval is written as:

`[s_o + bar tau_{e_o,k} + tilde r_{e_o,k}, s_o + bar tau_{e_o,k} + tilde r_{e_o,k} + d_o]`.

Status: closed in manuscript.

## Pairwise Chance Constraint

For ordered pair `(i,j)`, collision risk depends on:

`Z_{i->j,k}=tilde r_{i,k}-tilde r_{j,k}`.

If `Pr{Z_{i->j,k} > g_{i->j,k}^{epsilon}} <= epsilon`, then the pairwise chance constraint is satisfied by:

`s_j-s_i >= d_i + (bar tau_i - bar tau_j) + g_{i->j,k}^{epsilon}`.

Status: closed in manuscript.

## Frame-Level Risk

The manuscript uses pairwise allocation:

`sum_{(i,j) in B(Pi_k)} epsilon_ij <= epsilon_frame`.

The union bound then controls evaluated receiver-side timing collisions at frame level.

Status: closed in manuscript.

## B(Pi)

`B(Pi_k)` is defined as ordered conflicting pairs in adjacent, near-adjacent, cyclic-boundary, and reusable groups needing risk evaluation. Same-slot unsafe conflicts must be screened before timing guards.

Status: closed in manuscript.

## Psi_risk vs G_guard

- `G_guard(Pi_k)` is the set of quantile guards used in timing constraints.
- `Psi_risk(Pi_k)` is a scalar risk or tail-severity objective used to rank candidate frames.

Status: closed in manuscript.

## Propositions

- Proposition 1 merges variance/covariance and asymmetric quantile effects into directed scheduling degrees of freedom.
- Proposition 2 gives the route-switch inequality for a nominally longer relay being justified by residual-risk reduction.
- Proposition 3 gives degeneration when `g_{i->j} approx g0` and `Psi_risk(Pi_a) approx Psi_risk(Pi_b)`.

Status: closed in manuscript.

## Remaining Mathematical Risks

1. Empirical quantile reliability under dependent residual windows is not fully formalized. The manuscript keeps DKW as a discussion/appendix note.
2. Conflict-graph correctness is assumed before RAFO guard timing. Same-slot unsafe reuse cannot be corrected by pairwise guards.
3. Objective weights `lambda_r`, `lambda_g`, `lambda_max`, and `lambda_c` require calibration in the final experiment section.
