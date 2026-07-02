# Residual Mismatch Cause Explanation Report

etaq_physical_cause_explanation_complete = yes
etaq_definition = |Q_est(Z)-Q_true(Z)|/max(Q_true(Z), delta), using Q_{1-epsilon_star}(Z)
etaq_is_diagnostic_not_direct_environment_input = yes
residual_mismatch_sources_table_created = yes
| physical_or_engineering_cause | how_it_is_injected_in_platform | effect_on_quantile_estimation_error | expected_effect_on_overlap_and_delivery |
| --- | --- | --- | --- |
| matched residual window | same estimated and test residual statistics | increases Q_est/Q_true mismatch for ordered differential residuals | higher overlap risk and lower delivery as mismatch grows |
| residual staleness | slightly older historical residual window | increases Q_est/Q_true mismatch for ordered differential residuals | higher overlap risk and lower delivery as mismatch grows |
| sound-speed profile mismatch | estimated profile differs from test profile | increases Q_est/Q_true mismatch for ordered differential residuals | higher overlap risk and lower delivery as mismatch grows |
| UUV geometry variation | relative geometry changes between residual windows | increases Q_est/Q_true mismatch for ordered differential residuals | higher overlap risk and lower delivery as mismatch grows |
| NLOS burst | test window adds bursty one-link NLOS delay | increases Q_est/Q_true mismatch for ordered differential residuals | higher overlap risk and lower delivery as mismatch grows |
| multipath-structure change | test window adds heavier multipath excess delay | increases Q_est/Q_true mismatch for ordered differential residuals | higher overlap risk and lower delivery as mismatch grows |
| insufficient residual samples and timestamp drift | short historical sample with mean and tail drift | increases Q_est/Q_true mismatch for ordered differential residuals | higher overlap risk and lower delivery as mismatch grows |
