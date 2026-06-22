# Directed Pair Risk Report

1. directed risk implemented: true.
2. `i before j` and `j before i` can differ: true. In this asymmetric sanity case, `guard_i_before_j=0.080599` and `guard_j_before_i=0.052870`.
3. serial sequence optimization uses directed risk: true. `Serial-DirectedRiskOrder-RCGuard` calls `ResidualRiskMatrix.directed_sequence_risk(...)`.
4. same-slot compatibility remains conflict-graph based: true. `ConflictGraph.compatible(...)` is undirected and independent of directed guard sizing.

The directed calculation uses `z_i_to_j(t) = (r_i(t)-mean_i) - (r_j(t)-mean_j)` and separately evaluates the reverse order.
