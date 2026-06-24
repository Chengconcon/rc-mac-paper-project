# Final Experiment Design Lock Report

Final method set: Nominal, Fixed guard, LQ-route, LQ-PS, Tail-only, Cov-only, Rand-RAFO, and Full DRR-RAFO.

Final scenario set: aligned benign, seasonal mismatch, spatial mismatch, compound mismatch, and heavy-tail stress.

Final metric set: original-packet delivery, hop-level PDR, route-failed originals, delay, guard overhead, frame length, goodput, and runtime.

The design does not add more baselines because the final set separates direct scheduling, conservative guard, link-quality route choice, propagation-aware slotting, single-proxy residual ablations, randomized candidate organization, and the proposed coupled objective.

The platform is not extended because the remaining question is the paper-side scheduling comparison under a fixed native external-schedule interface.

Main-text results should use the main matrix and the two sensitivity sweeps. Detailed per-run files can remain supplementary.

experiment_design_status = locked
