| physical_or_engineering_cause | how_it_is_injected_in_platform | effect_on_quantile_estimation_error | expected_effect_on_overlap_and_delivery |
| --- | --- | --- | --- |
| matched residual window | same estimated and test residual statistics | increases Q_est/Q_true mismatch for ordered differential residuals | higher overlap risk and lower delivery as mismatch grows |
| residual staleness | slightly older historical residual window | increases Q_est/Q_true mismatch for ordered differential residuals | higher overlap risk and lower delivery as mismatch grows |
| sound-speed profile mismatch | estimated profile differs from test profile | increases Q_est/Q_true mismatch for ordered differential residuals | higher overlap risk and lower delivery as mismatch grows |
| UUV geometry variation | relative geometry changes between residual windows | increases Q_est/Q_true mismatch for ordered differential residuals | higher overlap risk and lower delivery as mismatch grows |
| NLOS burst | test window adds bursty one-link NLOS delay | increases Q_est/Q_true mismatch for ordered differential residuals | higher overlap risk and lower delivery as mismatch grows |
| multipath-structure change | test window adds heavier multipath excess delay | increases Q_est/Q_true mismatch for ordered differential residuals | higher overlap risk and lower delivery as mismatch grows |
| insufficient residual samples and timestamp drift | short historical sample with mean and tail drift | increases Q_est/Q_true mismatch for ordered differential residuals | higher overlap risk and lower delivery as mismatch grows |
