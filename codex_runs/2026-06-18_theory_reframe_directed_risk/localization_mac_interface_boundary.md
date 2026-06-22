# Localization-MAC Interface Boundary

## Interface Principle

The covariance output of a localization module can refine the residual-risk estimate, but RAFO is defined over causal residual histories and uncertainty descriptors and does not rely on a specific localization algorithm.

The MAC theory is built on receiver-side stochastic arrivals and directed differential residuals. A localization module is one possible producer of nominal delays, covariance descriptors, or residual observations. It is not a prerequisite for the theory.

## Allowed Inputs to RAFO

Before frame \(k\), RAFO may use:

- historical propagation residuals;
- nominal propagation-delay estimates;
- previous-frame timing observations;
- previous-frame localization covariance or uncertainty descriptors;
- connectivity and conflict information;
- traffic/update demand.

These inputs must belong to \(\mathcal F_k\). Current-frame realized residuals, realized collisions, and realized packet delays are excluded from planning.

## Avoiding Circular Self-Proof

The localization chapter and the MAC chapter should be independently validated:

- localization should be evaluated by localization error, covariance consistency, and ranging/timing residual behavior;
- MAC should be evaluated by no-leakage planning, receiver-side collision, frame length, update delay, guard overhead, and route/order decisions;
- a joint closed-loop experiment can be added as a system-level validation, but it cannot be the only evidence for either chapter.

## Manuscript Boundary

Recommended wording:

```text
RAFO uses causal residual histories and optional uncertainty descriptors. When a localization module provides covariance or bias indicators, these quantities can be incorporated as side information in the residual-risk estimator, provided they are available before the frame is planned.
```

Avoid writing that RAFO requires one specific peer-localization algorithm. Also avoid using MAC performance as the sole proof of localization quality, or localization covariance as the sole proof of MAC robustness.

## Practical Data Flow

1. Localization, synchronization, ranging, or packet timestamping produces nominal delays and residual observations after frame \(k-1\).
2. The MAC organizer builds \(\mathcal F_k\) from these causal outputs.
3. RAFO constructs directed residual-risk estimates and plans frame \(k\).
4. Frame \(k\) executes.
5. Realized timing residuals and packet outcomes update the next information set \(\mathcal F_{k+1}\).

This boundary keeps the two research components coupled at the interface but independent in their core validation.
