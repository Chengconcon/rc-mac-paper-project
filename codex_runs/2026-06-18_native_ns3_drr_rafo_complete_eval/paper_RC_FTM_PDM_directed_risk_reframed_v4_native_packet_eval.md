# RC-FTM/PDM with Directed Residual-Risk-Aware Frame Optimization: Native Packet-Evaluation Update

## Claim boundary

This revision separates three evidence scopes: analytical scheduler design, replay-derived packet-attempt matrix evaluation, and native NS3Factory packet-event execution. The new native execution is a built-in MAC subset because the current NS3Factory binary has no native DRR-RAFO scheduler. Therefore the paper can claim that the native event path has been exercised for the available `no_mac` and `tdma` MACs, while DRR-RAFO remains a documented backport target.

## Native subset results

| scenario | native MAC | runs | tx packets | rx packets | PDR mean | mean delay (s) | goodput (bps) |
|---|---|---:|---:|---:|---:|---:|---:|
| aligned_benign | tdma | 3 | 132 | 132 | 1 | 0.8094829621 | 150.1866667 |
| aligned_benign | no_mac | 3 | 189 | 189 | 1 | 0.8100621323 | 214.3554915 |
| compound_mismatch | tdma | 3 | 306 | 306 | 1 | 0.8558082516 | 346.2900339 |
| compound_mismatch | no_mac | 3 | 441 | 441 | 1 | 0.8493053197 | 497.5474318 |
| heavy_tail_stress | tdma | 3 | 306 | 306 | 1 | 2.690400066 | 346.1790864 |
| heavy_tail_stress | no_mac | 3 | 441 | 441 | 1 | 2.688103787 | 496.9216396 |

## How this changes the manuscript

The results section should now state that native NS3Factory packet events are available for a subset of built-in MAC configurations. The DRR-RAFO packet-level advantages remain supported by the replay-derived packet-attempt matrix from the previous round, not by a completed native DRR-RAFO implementation. The native subset is still useful because it verifies the extraction, aggregation, and IEEE figure pipeline against real NS3Factory `_events.json` records.

## Backport-ready integration path

To upgrade this into a complete native DRR-RAFO result, NS3Factory must accept a `drr_rafo` MAC protocol and a frame-schedule object generated before packet attempts. The adapter must expose `plan_frame(...) -> FrameSchedule`, restrict residual history to pre-frame observations, and emit scheduler decision events.

## Text to avoid

- Do not claim direct superiority over AS-MAC, AB-MAC, CARP, DBR, VBF, or HydroCast without matched implementations.
- Do not call replay-derived packet outcomes native NS3Factory outcomes.
- Do not describe the native subset as field validation.
