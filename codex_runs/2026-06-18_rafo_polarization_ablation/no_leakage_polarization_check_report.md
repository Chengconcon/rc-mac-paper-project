# No-Leakage Polarization Check Report

planner_uses_realized_residual = false
leakage_behavior_check_passed = true
polarization_planner_signature_check_passed = true

`plan_scheme(...)` signature: `(scheme: 'str', opp_map: 'dict[str, rafo.TransmissionOpportunity]', matrix: 'rafo.ResidualRiskMatrix', hist_quality: 'dict[str, float]') -> 'tuple[rafo.PlannedFrame, rafo.ConflictGraph, str, str]'`.

The behavior check uses one history-derived directed residual-risk matrix and changes the current realized residual vector. Implementable planner choices remain unchanged; realized evaluation changes only after planning (`collision_a=0.000000`, `collision_b=0.000000`).
