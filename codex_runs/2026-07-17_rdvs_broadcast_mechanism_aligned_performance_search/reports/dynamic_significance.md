# Dynamic Significance

Inference is paired at the seed level. Curves use trailing, never centered, smoothing.

| Phase | condition | metric | online-frozen | 95% CI |
|---:|---|---|---:|---:|
| 1 | Gaussian Model-Matched | all_member_throughput_packets_per_s_per_node | -0.00043 | [-0.00056, -0.00031] |
| 1 | Gaussian Model-Matched | mean_aoi_at_cycle_end_s | 0.02037 | [0.01042, 0.03072] |
| 1 | Gaussian Model-Matched | scheduling_conflict_rate | 0.00089 | [0.00066, 0.00114] |
| 1 | Gaussian Model-Matched | packet_delivery_ratio | -0.00089 | [-0.00114, -0.00065] |
| 2 | Skewed Late-Multipath | all_member_throughput_packets_per_s_per_node | 0.00410 | [0.00388, 0.00430] |
| 2 | Skewed Late-Multipath | mean_aoi_at_cycle_end_s | 12.65372 | [11.99811, 13.38174] |
| 2 | Skewed Late-Multipath | scheduling_conflict_rate | -0.05284 | [-0.05455, -0.05128] |
| 2 | Skewed Late-Multipath | packet_delivery_ratio | 0.04498 | [0.04401, 0.04604] |
| 3 | Compound Persistent-NLOS | all_member_throughput_packets_per_s_per_node | 0.00264 | [0.00211, 0.00322] |
| 3 | Compound Persistent-NLOS | mean_aoi_at_cycle_end_s | 27.05780 | [26.14943, 27.87369] |
| 3 | Compound Persistent-NLOS | scheduling_conflict_rate | -0.02903 | [-0.03024, -0.02789] |
| 3 | Compound Persistent-NLOS | packet_delivery_ratio | 0.02900 | [0.02782, 0.03017] |
| 4 | Gaussian Model-Matched | all_member_throughput_packets_per_s_per_node | -0.00401 | [-0.00431, -0.00369] |
| 4 | Gaussian Model-Matched | mean_aoi_at_cycle_end_s | 11.86720 | [11.31143, 12.32837] |
| 4 | Gaussian Model-Matched | scheduling_conflict_rate | -0.00309 | [-0.00356, -0.00271] |
| 4 | Gaussian Model-Matched | packet_delivery_ratio | 0.00309 | [0.00271, 0.00356] |

Online history reduces conflict and improves PDR/throughput during late-multipath and persistent-NLOS phases, but longer schedules increase cycle-end AoI. After returning to Gaussian residuals, the history window remains conservative over the observed 30-cycle recovery phase. This hysteresis is supplementary and prevents an unqualified all-metric online-adaptation claim.
