# Causality and Leakage Report

Result: PASS.

The scheduler receives only cycles \(q-H,\ldots,q-1\). Current-cycle residuals are generated after schedule construction and are used only by packet settlement. Mutation tests show that changing the held-out residual does not change the current schedule. All dynamic rolling means are trailing rather than centered.

Evidence: test_scheduler_uses_history_only, test_current_residual_no_leakage, and scripts/run_broadcast_experiment_matrix.py.
