# Native figure caption plan

- `fig_native_packet_pdr_by_scenario`: Native built-in MAC packet delivery ratio by validation scenario.
- `fig_native_drop_reason_breakdown`: Native event failure/defer reason counts.
- `fig_native_packet_delay_percentiles`: Native packet delay percentiles from NS3Factory `rx` events.
- `fig_native_timing_collision_vs_pdr_tradeoff`: Native defer/drop pressure versus PDR.
- `fig_native_guard_overhead_frame_length`: TDMA guard/frame parameter footprint.
- `fig_native_route_switch_packet_outcome`: Route/drop outcome counts by scenario and native MAC.
- `fig_native_runtime_eval`: Wall-clock runtime for native NS3Factory executions.

Each figure is exported as SVG, PDF, and PNG in both the run directory and the
paper figure mirror. Captions must state that the plots are a native built-in
MAC subset because DRR-RAFO is not yet registered as a native NS3Factory MAC.
