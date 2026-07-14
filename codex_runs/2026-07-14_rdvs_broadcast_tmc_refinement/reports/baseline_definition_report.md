# Baseline Definitions and Fairness

All methods receive the same formation geometry, packet size, Bellhop link data, realized held-out residual traces, receiver-event physics, seeds, and cycle count. Only the schedule construction differs.

| Method | Timing uncertainty model | Order | Purpose |
|---|---|---|---|
| Fixed-TDMA | Fixed propagation-safe interval | Fixed | Conventional non-overlapping reference. |
| AB-style Det. | Nominal directed propagation only | Directed deterministic order | External propagation-aware variable-slot reference adapted to the same all-member broadcast transaction. |
| Marginal-Guard | Sum of independent link-wise residual margins | Empirical-cost order | Tests the cost of discarding same-receiver correlation. |
| Gaussian-Differential | Gaussian fit to paired residual differences | Gaussian-cost order | Parametric uncertainty-aware reference. |
| RDVS-MAC | Empirical quantile of paired observable residual differences | Empirical-cost order | Proposed method. |

Gaussian-Differential and RDVS-MAC use separately selected tail indices, 0.03 and 0.05, because Fig. 3 matches their achieved held-out transition risk rather than forcing an unequal-risk comparison at one nominal parameter. Current-cycle residual truth is unavailable to every scheduler.

