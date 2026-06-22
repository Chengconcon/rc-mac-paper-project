# Baseline Definition And Fairness

| baseline_name | theory_role | uses_residual_history_or_not | uses_directed_pair_risk_or_not | uses_covariance_or_not | guard_policy | fairness_constraints |
| --- | --- | --- | --- | --- | --- | --- |
| Nominal scheduler | same peer-mobile relay update scheduler | no | no | no | nominal | same WOA/Bellhop/NS3 residual trace, traffic, packet IDs, update period, and no-leakage rule |
| Fixed guard | same peer-mobile relay update scheduler | no | no | no | fixed_guard | same WOA/Bellhop/NS3 residual trace, traffic, packet IDs, update period, and no-leakage rule |
| Link-level residual guard | same peer-mobile relay update scheduler | yes | no | no | link_level | same WOA/Bellhop/NS3 residual trace, traffic, packet IDs, update period, and no-leakage rule |
| Tail-only residual guard | same peer-mobile relay update scheduler | yes | yes | no | tail_only | same WOA/Bellhop/NS3 residual trace, traffic, packet IDs, update period, and no-leakage rule |
| Covariance-only risk proxy | same peer-mobile relay update scheduler | yes | no | yes | covariance_only | same WOA/Bellhop/NS3 residual trace, traffic, packet IDs, update period, and no-leakage rule |
| Full DRR-RAFO | same peer-mobile relay update scheduler | yes | yes | yes | full_rc_mac_max_tail | same WOA/Bellhop/NS3 residual trace, traffic, packet IDs, update period, and no-leakage rule |

All rows share the same topology, WOA/Bellhop/NS-3 replay residuals, offered packet workload, packet IDs, update budget, and post-hoc evaluation rule. Current-cycle realized residuals are excluded from implementable planning.
