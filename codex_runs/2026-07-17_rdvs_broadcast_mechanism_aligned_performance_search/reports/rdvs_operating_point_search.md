# RDVS Operating-Point Search

Stage A scanned alpha = 0.005, 0.01, 0.02, 0.03, 0.05, 0.08, 0.1, 0.12, 0.15, 0.18, 0.2, 0.25, 0.3 at H=192, minimum samples=24, K=4, and 10 ms fallback margin for both empirical and Gaussian estimators. Stage B used staged coordinate search over H, minimum samples, K, and fallback margin, followed by a fine alpha search around the reliability boundary.

The frozen rule is PDR >= 99.0%, scheduling conflict <= 1.0%, then maximum all-member throughput; candidates within 1% throughput are resolved by lower AoI and then lower overhead.

| Method | alpha | H | H_min | K | margin |
|---|---:|---:|---:|---:|---:|
| RDVS-MAC | 0.040 | 48 | 12 | 8 | 0 ms |
| NSPP-style | 0.140 | 192 | 12 | 8 | 0 ms |

The coarse RDVS grid placed the feasible point at alpha=0.03. Fine calibration showed alpha=0.045 just exceeded the 1% conflict ceiling, while alpha=0.04 remained feasible; the latter was frozen. The scan extends to alpha=0.30 and contains the throughput/AoI reversal, so the selected point is not a search-boundary artifact.
