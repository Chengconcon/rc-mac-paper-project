# Figure Caption Plan

| figure file | main message | x-axis | y-axis | included schedulers | claim supported | claim not supported | main/supplement |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fig_packet_pdr_by_scenario | PDR comparison across WOA/Bellhop/NS-3 scenarios | scenario | PDR | all six | bounded packet-outcome replay claim | field validation or AB/AS-MAC superiority | main |
| fig_packet_drop_reason_breakdown | Loss reasons under selected schedulers | scheduler | drop count | nominal/fixed/full | timing-risk drop decomposition | non-timing channel proof | main |
| fig_packet_delay_percentiles | p95 delay tradeoff | scenario | p95 delay | nominal/fixed/tail/full | delay-risk tradeoff | universal delay dominance | main |
| fig_timing_collision_vs_pdr_tradeoff | Timing collision and PDR relation | timing drops per packet | PDR | all six | proxy-to-outcome link in replay | independent field PDR proof | main |
| fig_guard_overhead_frame_length | Guard overhead and frame length | guard overhead | frame length | all six | fixed-guard conservatism | best guard in every case | main |
| fig_route_switch_packet_outcome | Stress-case packet outcome view | scheduler | PDR/p95 delay | selected | stress boundary outcome | full route proof | main |
| fig_runtime_packet_eval | Scheduler runtime | scheduler | runtime | all six | practicality | Bellhop/NS-3 runtime | main |
