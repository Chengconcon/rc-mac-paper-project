# NSPP Monte Carlo Validation Report

## Scope

The NSPPChance native star-topology baseline now reports analytical and Monte Carlo collision probabilities separately. The primary `collision_probability` field used by the refreshed figures is the empirical receiver-side scheduled-neighbor overlap rate when Monte Carlo trials are enabled.

Configuration: `monte_carlo_trials=200`, `position_perturbation_mode=gaussian_2d`.

## Eta Sweep

| Scheme | eta | analytical | empirical | gap |
|---|---:|---:|---:|---:|
| NSPPChance-eta090 | 0.9 | 0.1000 | 0.1002 | +0.0002 |
| NSPPChance-eta092 | 0.92 | 0.0800 | 0.0792 | -0.0008 |
| NSPPChance-eta093 | 0.93 | 0.0700 | 0.0697 | -0.0003 |
| NSPPChance-eta095 | 0.95 | 0.0500 | 0.0496 | -0.0004 |
| NSPPChance-eta099 | 0.99 | 0.0100 | 0.0100 | +0.0000 |

Answer: the empirical collision probabilities are close to `1-eta` in the star-topology native sweep. This confirms that the chance guard is being validated by perturbation sampling rather than copied from the formula. The residual gap is small across eta values in this controlled Gaussian setting.

## Node Number Effect

For `NSPPChance-eta093`:

| N | analytical | empirical | gap |
|---:|---:|---:|---:|
| 128 | 0.0700 | 0.0693 | -0.0007 |
| 16 | 0.0700 | 0.0681 | -0.0019 |
| 32 | 0.0700 | 0.0697 | -0.0003 |
| 64 | 0.0700 | 0.0697 | -0.0003 |
| 9 | 0.0700 | 0.0740 | +0.0040 |

Answer: node count affects frame length, delay, and throughput, while the per-neighbor empirical collision rate remains close to the chance target because the perturbation model and guard quantile are stationary across N. Any claim about network-wide probability of at least one collision should be separated from this per-pair probability.

## Fairness Boundary

Full RC-MAC restricted and NSPPChance remain comparable only as matched-input timing baselines. NSPPChance is a star-topology Gaussian perturbation baseline; Full RC-MAC restricted is a peer-mobile residual-calibrated timing baseline projected into this native comparison. The comparison is useful for guard behavior and timing cost, not for claiming superiority over the original NSPP-MAC protocol.

## Figure Placement

Main-text safe: empirical collision vs node count, eta collision-delay tradeoff, and unified NSPP-vs-RC timing comparison, all with NSPP-MAC-like qualifiers. Supplement: packet-duration throughput, order-search boundary, and any table that exposes solver internals.
