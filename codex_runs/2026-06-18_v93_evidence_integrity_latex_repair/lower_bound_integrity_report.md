# Lower-Bound Integrity Report

lower_bound_definition_status = bottleneck_estimate
optimized_below_lower_bound_cases = 0
estimate_above_observed_cases = 1
max_negative_gap = -0.002261
action_taken = renamed
lemma2_evidence_status_after_fix = moderate

The recheck found that the v9.2 column named predicted lower bound was a deterministic timing-bottleneck estimate formed from scheduled starts, nominal propagation, and packet duration. It was not a strict mathematical lower bound on the Monte-Carlo mean frame-completion statistic, which also depends on residual realization and averaging. The manuscript, table, and figure wording are therefore changed from strict lower-bound validation to timing-bottleneck validation.
