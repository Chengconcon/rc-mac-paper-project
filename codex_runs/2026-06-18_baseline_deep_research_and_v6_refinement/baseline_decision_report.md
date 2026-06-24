# Baseline Decision Report

## Question

Does the current literature contain a true direct same-scenario baseline for DRR-RAFO under the external-schedule native packet evaluation?

## Result

```text
direct_baseline_status = not_found
internal_baseline_status = added
```

No screened paper satisfies all direct-baseline criteria at once. The closest scheduling MAC papers are strong adjacent references, especially AS-MAC and recent propagation-aware AUV scheduling work. The closest route/relay papers are CARP/E-CARP, channel-aware cooperative routing, link-quality routing, and HydroCast/DBR/VBF/GEDAR families. They are not drop-in external-schedule baselines because their original meanings depend on routing control flow, geographic/depth decisions, AUV-assisted collection, route discovery, energy state, or opportunistic forwarding rather than a fixed paper-side route/order/reuse/guard frame schedule.

## Implemented Case B Baseline

The internal baseline added in this round is:

```text
channel_quality_route_only
```

It uses route availability / link-quality risk proxy to choose routes and a small fixed guard (`0.025 s`). It intentionally does not use:

- directed residual-risk differential tails;
- pairwise chance guard calibration;
- RAFO's full route/order/reuse/guard objective;
- any claim of reproducing CARP, E-CARP, HydroCast, DBR, VBF, or AS-MAC.

## Native Result With Baseline

The new baseline was run only for the missing 25 cases:

```text
5 scenarios x 5 seeds x 1 scheduler = 25 native runs
failures = 0
native event rows for added baseline = 1180
combined hop-level matrix rows = 150
combined native event rows = 7470
```

Scheduler-level results with original-packet delivery:

| scheduler | original-packet delivery | hop-level PDR | route-failed original packets/run | mean guard (s) | goodput (bps) |
|---|---:|---:|---:|---:|---:|
| nominal | 0.6000 | 0.6000 | 4.80 | 0.000 | 1355.29 |
| channel_quality_route_only | 0.8333 | 0.8607 | 2.00 | 0.025 | 1865.56 |
| tail_only | 0.9267 | 0.9450 | 0.88 | 0.070 | 1876.54 |
| covariance_only | 0.9000 | 0.9193 | 1.20 | 0.050 | 1897.37 |
| fixed_guard | 1.0000 | 1.0000 | 0.00 | 0.160 | 1694.21 |
| full_drr_rafo | 1.0000 | 1.0000 | 0.00 | 0.055 | 2050.44 |

## Interpretation

The internal route-only baseline improves over nominal but does not close the gap to Full DRR-RAFO in the current native matrix. This means the observed route/no-path native evidence is not explained solely by a simple link-quality route choice. However, the platform still does not expose timing-collision, same-receiver collision, or half-duplex subclasses, so claims about those subclasses remain theoretical or controlled schedule-generation evidence rather than native subclass evidence.
