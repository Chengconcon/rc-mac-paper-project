# Packet-Level Results Narrative

## 1. Why Packet-Level Validation Is Needed

The v2 manuscript established a timing-risk mechanism, but a MAC paper also needs packet-outcome evidence. This run therefore builds a packet-attempt matrix over the available WOA/Bellhop/NS-3 replay residuals and keeps native NS-3 packet events as a separate audit table.

## 2. Scenario And Fairness Setup

The comparison uses the same residual trace, packet IDs, offered load, update period, topology, and no-leakage planning rule for every scheduler in a scenario. The available NS3Factory validation replay has five seeds per scenario; no additional seeds are invented.

## 3. Baseline Comparison On PDR

| scenario | Nominal PDR | Fixed PDR | Full DRR-RAFO PDR | Full-Nominal | Full p95 delay |
| --- | --- | --- | --- | --- | --- |
| aligned_benign | 0.9376 | 1.0000 | 0.9995 | 0.0619 | 7.7028 |
| seasonal_mismatch | 0.9435 | 1.0000 | 0.9997 | 0.0562 | 7.7025 |
| spatial_mismatch | 0.9365 | 1.0000 | 1.0000 | 0.0635 | 7.7024 |
| compound_mismatch | 0.9401 | 1.0000 | 0.9993 | 0.0592 | 8.2517 |
| heavy_tail_stress | 0.9400 | 1.0000 | 0.9997 | 0.0598 | 7.1539 |

Across the selected scenarios, Full DRR-RAFO has mean PDR 0.9996 versus nominal 0.9395 in the scheduler packet replay. The gain is concentrated in mismatch and stress cases; benign aligned cases should be read as a boundary case rather than a promised improvement.

## 4. Drop Reason Analysis

The controlled drop mechanism is receiver-side timing collision, including same-receiver and half-duplex conflict classes. Route, queue, timeout, and channel drops are retained as standardized fields, but the available replay does not expose native per-packet route/channel losses for the RAFO schedulers.

## 5. Delay And Update Interval Tradeoff

Fixed guard is deliberately conservative and often reduces timing collisions with longer frames. Full DRR-RAFO keeps average p95 delay 7.7027 s versus fixed guard 8.2756 s across the scenario summary, showing the intended delay-risk tradeoff rather than unconditional domination.

## 6. Timing Collision Vs Packet Delivery Connection

Fig. `fig_timing_collision_vs_pdr_tradeoff` makes the connection explicit: packet delivery changes only through realized timing-conflict outcomes in this replay. It should not be described as independent sea-trial packet delivery evidence.

## 7. Residual-Risk Route-Switch Packet Outcome

The heavy-tail stress proxy uses the lowest-SNR compound chain validation case. The route-switch figure is a packet-outcome view of the stress boundary; detailed route-selection evidence remains in the earlier RAFO no-leakage and polarization ablation artifacts.

## 8. Runtime And Practicality

Runtime is scheduler runtime only and does not include Bellhop preprocessing or NS-3 simulation. Full DRR-RAFO is slower than nominal/fixed baselines but remains in the millisecond-scale range in this replay.

## 9. Boundary

This run does not establish direct superiority over AB-MAC or AS-MAC, field robustness, or native NS-3 implementation of DRR-RAFO. Non-timing packet losses remain outside the controllable scope of the scheduler replay.
