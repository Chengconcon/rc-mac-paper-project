# No-Leakage Check Report

planner_uses_realized_residual = false
leakage_behavior_check_passed = true
static_signature_check_passed = true

The planning interface `plan_frame(...)` and the candidate generation interface `candidate_set(...)` do not accept a current realized residual vector. The behavioral check keeps the same history-derived residual-risk matrix and candidate frames while replacing the current residual vector; the selected route, frame mode, slot structure, and planned starts remain unchanged.
