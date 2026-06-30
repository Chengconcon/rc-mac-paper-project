# Fair-Cost Result Summary Report

| metric | nspp_mac_better | diffguard_better | ties | comparisons |
| --- | --- | --- | --- | --- |
| receiver_side_overlap_rate | 17 | 9 | 0 | 26 |
| guard_overhead | 6 | 20 | 0 | 26 |
| control_overhead | 0 | 26 | 0 | 26 |
| frame_completion_time | 0 | 26 | 0 | 26 |
| mean_packet_delay | 0 | 26 | 0 | 26 |
| p95_packet_delay | 0 | 26 | 0 | 26 |
| route_failed_originals | 0 | 19 | 7 | 26 |
| update_interval | 0 | 26 | 0 | 26 |
| runtime | 19 | 0 | 7 | 26 |
| original_delivery | 14 | 12 | 0 | 26 |
| goodput | 0 | 26 | 0 | 26 |


interpretation = NSPP-MAC remains a strong receiver-overlap baseline in several cases, but it no longer appears as a free timing-only curve; DiffGuard is evaluated as DRR-RAFO frame selection and should be interpreted through fair-cost delay-risk-delivery tradeoffs.
