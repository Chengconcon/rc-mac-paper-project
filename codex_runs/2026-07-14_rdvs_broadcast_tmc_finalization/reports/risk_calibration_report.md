# Matched Risk Calibration

- Gaussian-Differential selects `epsilon=0.0001`: worst-regime transition-risk UCB95 `9.29%`, mean receiver overlap `0.112%`, and mean continuous cycle `31.821 s`.
- RDVS-MAC selects `epsilon=0.005`: worst-regime transition-risk UCB95 `8.68%`, mean receiver overlap `0.161%`, and mean continuous cycle `31.070 s`.

The held-out 10% UCB requirement gives both tail estimators a common risk criterion. The numerical indices differ because Gaussian extrapolation and an empirical upper quantile map the same index to different tail coverage.
