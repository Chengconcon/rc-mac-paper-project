# Baseline Definition Report

LQ-PS uses route availability as a link-quality proxy and sizes slots from nominal propagation delay plus a small margin. It is not a reproduction of any named propagation-aware MAC.

Rand-RAFO uses the same candidate route pool and a comparable guard family as DRR-RAFO, but randomizes route, order, and reuse decisions with deterministic seeds. It does not optimize the directed residual-risk objective.

The remaining baselines retain their v6 definitions.

lq_ps_status = complete
rand_rafo_status = complete
