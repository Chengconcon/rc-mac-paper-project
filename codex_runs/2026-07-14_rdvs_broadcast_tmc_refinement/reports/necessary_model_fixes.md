# Necessary Model and Evidence Fixes

The following changes are frozen for this refinement:

- Evaluate at least three consecutive cycle copies and retain the middle cycle, so wrap-around reception, interference, overlap, and half duplex are represented.
- Treat \([s_j-T_{\rm sw},s_j+T_p]\) as node \(j\)'s unavailable receive interval.
- Update directed residual history only after successful packet reception or successful preamble detection; otherwise insert a missing value.
- Ignore missing samples in quantile fitting and record transition fallback frequency.
- Calibrate Gaussian-Differential and Empirical-Differential separately to a common held-out transition-risk requirement.
- Add Marginal-Guard as an independent-tail protection model.
- Evaluate fixed, deterministic-optimal, Gaussian-optimal, and empirical-optimal orders on one empirical cost matrix.
- Rename reliable broadcast throughput to aggregate delivered-reception goodput and add all-destination broadcast success ratio.
- Keep “Mobile” in the title by running a minimal quasi-static-per-cycle moving-formation trajectory.
- Replace censored failure CCDF with recovery and fallback evidence; no uncensored-duration claim will be made from right-censored bursts.
