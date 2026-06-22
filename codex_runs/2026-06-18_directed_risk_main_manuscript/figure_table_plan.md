# Figure and Table Plan

## Main Figures

Use single-panel IEEE-style files from:

`experiments/rc_mac_closed_loop/results/paper_figures_ieee_single/`

| Order | File | Manuscript role | Caption boundary |
|---:|---|---|---|
| Fig. 1 | `fig_ieee_ns3_replay_residual_tail.svg` / `.pdf` | Shows residual-tail variation in imported NS3Factory timing replay | Timing residual replay, not packet-delivery result |
| Fig. 2 | `fig_ieee_collision_rate_residual_model.svg` / `.pdf` | Controlled residual mechanism: timing collision rate | Controlled residual experiment, not WOA result |
| Fig. 3 | `fig_ieee_packet_delay_residual_model.svg` / `.pdf` | Controlled residual mechanism: packet delay | Controlled scheduler output |
| Fig. 4 | `fig_ieee_ns3_scheduler_collision_rate.svg` / `.pdf` | NS3Factory timing-residual replay scheduler comparison | Timing-collision comparison only |
| Fig. 5 | `fig_ieee_ns3_scheduler_packet_delay.svg` / `.pdf` | NS3Factory timing-residual replay packet-delay comparison | Delay under replay timing residuals |
| Fig. 6 | `fig_ieee_runtime_node_number.svg` / `.pdf` | Scheduler computation time versus node number | Scheduler runtime, not NS-3 or Bellhop runtime |

## Deferred Figures

| File | Reason |
|---|---|
| `fig_ieee_ns3_replay_snr.svg` / `.pdf` | Useful channel-context diagnostic, optional supplement |
| `fig_ieee_ns3_traffic_event_counts.svg` / `.pdf` | Engineering smoke check only; do not use as delivery-ratio result |
| `fig_ieee_packet_delay_node_number.svg` / `.pdf` | Supplemental scale/delay diagnostic |
| `paper_figures_asmac/*` | Superseded multi-panel draft style; keep only for traceability |

## Main Tables

| Table | Section | Purpose |
|---|---|---|
| Table I | Related Work | Structural propositions in scheduled underwater MAC studies |
| Table II | System Model | Notation for delays, residuals, guards, pair sets, and objectives |
| Table III | Evaluation | Evidence boundary and supported claims |

## Figure Style Requirements

- Use one boxed axis per figure.
- Use Times New Roman / Times-like serif fonts.
- Keep legends inside the axis only when they do not occlude curves.
- Avoid dashboard titles inside the figure.
- Use concise axis labels and IEEE-style captions in the manuscript.
- Keep SVG/PDF pairs together for review.
