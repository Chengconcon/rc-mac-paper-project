# Selected Figures for Manuscript

This list selects the single-panel IEEE-style figures that should enter the current manuscript revision. Multi-panel AS-MAC-style drafts are treated as superseded layout experiments.

## Selected core figures

| Order | File | Suggested manuscript role |
|---:|---|---|
| 1 | `fig_ieee_ns3_replay_residual_tail.svg` / `.pdf` | Residual characteristics from imported NS3Factory timing replay. |
| 2 | `fig_ieee_collision_rate_residual_model.svg` / `.pdf` | Controlled timing-collision comparison under residual models. |
| 3 | `fig_ieee_packet_delay_residual_model.svg` / `.pdf` | Controlled packet-delay comparison under residual models. |
| 4 | `fig_ieee_ns3_scheduler_collision_rate.svg` / `.pdf` | NS3 replay scheduler timing-collision comparison. |
| 5 | `fig_ieee_ns3_scheduler_packet_delay.svg` / `.pdf` | NS3 replay scheduler packet-delay comparison. |
| 6 | `fig_ieee_runtime_node_number.svg` / `.pdf` | Scheduler computation time versus node number. |

## Deferred diagnostic figures

| File | Status |
|---|---|
| `fig_ieee_ns3_replay_snr.svg` / `.pdf` | Supplementary channel-context diagnostic. |
| `fig_ieee_ns3_traffic_event_counts.svg` / `.pdf` | Engineering implementation check only; not a packet-loss result. |
| `fig_ieee_packet_delay_node_number.svg` / `.pdf` | Supplementary scale/delay diagnostic. |

## Evidence boundary for captions

- Controlled figures should be captioned as controlled residual experiments, not WOA replay results.
- NS3 scheduler figures should be captioned as timing residual replay scheduling comparisons, not packet-delivery experiments.
- Runtime figure should be captioned as scheduler computation time, not Bellhop or NS-3 simulation runtime.
- Traffic-event counts should not be used in the main manuscript result chain.
