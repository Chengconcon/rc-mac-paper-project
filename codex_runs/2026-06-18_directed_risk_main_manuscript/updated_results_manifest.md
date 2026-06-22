# Updated Results Manifest

## Manuscript Outputs

- `paper_RC_FTM_PDM_directed_risk_reframed.md`
- `codex_runs/2026-06-18_directed_risk_main_manuscript/README.md`
- `codex_runs/2026-06-18_directed_risk_main_manuscript/reference_audit_and_gap_report.md`
- `codex_runs/2026-06-18_directed_risk_main_manuscript/reference_insertion_plan.md`
- `codex_runs/2026-06-18_directed_risk_main_manuscript/figure_table_plan.md`
- `codex_runs/2026-06-18_directed_risk_main_manuscript/evaluation_text_plan.md`
- `codex_runs/2026-06-18_directed_risk_main_manuscript/math_consistency_check.md`
- `codex_runs/2026-06-18_directed_risk_main_manuscript/claim_boundary_checklist.md`
- `codex_runs/2026-06-18_directed_risk_main_manuscript/next_round_action_items.md`

## Experiment Artifacts Used

### IEEE Single Figures

Directory: `experiments/rc_mac_closed_loop/results/paper_figures_ieee_single/`

- `fig_ieee_collision_rate_residual_model.svg` / `.pdf`
- `fig_ieee_packet_delay_residual_model.svg` / `.pdf`
- `fig_ieee_runtime_node_number.svg` / `.pdf`
- `fig_ieee_packet_delay_node_number.svg` / `.pdf`
- `fig_ieee_ns3_replay_residual_tail.svg` / `.pdf`
- `fig_ieee_ns3_replay_snr.svg` / `.pdf`
- `fig_ieee_ns3_scheduler_collision_rate.svg` / `.pdf`
- `fig_ieee_ns3_scheduler_packet_delay.svg` / `.pdf`
- `fig_ieee_ns3_traffic_event_counts.svg` / `.pdf`

Validation from local manifest:

- 9 SVG files are XML-valid.
- Chrome DOM text-bound check reports `outsideTexts=0`.
- 9 PDF exports exist.

### NS3Factory Timing-Residual Replay Scheduler Comparison

Directory: `experiments/rc_mac_closed_loop/results/ns3_replay_scheduler_comparison/`

- `replay_samples_downsampled.csv`
- `cycle_metrics.csv`
- `summary.csv`
- `residual_characteristics_by_case.csv`
- `manifest.json`

Local manifest values:

- Scenarios: 30.
- Downsampled samples: 50,630.
- Cycle metrics: 16,800.
- Summary rows: 60.
- Uses real WOA/Bellhop/NS-3 timing residuals.
- Packet delivery/failure outcome is not claimed because NS3Factory event traces are incomplete.

### NS3Factory Traffic Smoke

Directory: `experiments/rc_mac_closed_loop/results/ns3_factory_replay/traffic_smoke/`

- Event count: 644.
- TX count: 172.
- RX count: 172.
- MAC backoff count: 28.
- Route drop count: 272.
- RX/TX ratio: 1.0.

Boundary: this is an engineering event-chain smoke check, not a formal packet-delivery matrix.

### Superseded Multi-Panel Drafts

Directory: `experiments/rc_mac_closed_loop/results/paper_figures_asmac/`

Status: retained for traceability only. The current manuscript should use single-panel IEEE-style figures.
