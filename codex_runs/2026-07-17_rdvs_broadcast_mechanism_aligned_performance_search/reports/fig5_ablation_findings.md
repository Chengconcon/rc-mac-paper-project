# Fig. 5 Ablation Findings

All interval estimators are selected on calibration seeds under the same PDR/conflict constraints and then evaluated on independent seeds.

- Common-mode cancellation: empirical differential shortens the marginal frame by 0.004%. This is negligible and does not support a standalone cancellation contribution.
- Distribution assumption: empirical and Gaussian frames differ by less than 0.1% in Gaussian and compound-NLOS conditions. Under late multipath, empirical quantiles shorten the Gaussian frame by 1.00%, below the prespecified 3-5% mechanism target.
- Directed order: residual-aware order shortens the geometry frame by 0.20% at the high asymmetry level, below the prespecified 10% target.

Consequent manuscript decision: keep empirical upper-quantile slot calibration as the method's assumption-relaxation mechanism; remove common-mode cancellation and directed order search from the headline contributions. The order may remain an implementation detail or supplementary boundary, but the main method uses a deterministic candidate order and optimizes slot lengths.
