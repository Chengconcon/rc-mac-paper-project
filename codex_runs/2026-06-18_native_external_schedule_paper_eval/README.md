# Native external-schedule packet evaluation

This run closes the paper-side external-schedule loop:

```text
DRR-RAFO / baseline scheduler
-> external_schedule JSON
-> NS3Factory native packet event loop
-> native packet TX/RX/drop/delay events
-> native packet outcome matrix
-> IEEE-style figures
-> v5 manuscript integration
```

## Execution scope

- Tier-1 mandatory scenarios: `aligned_benign`, `compound_mismatch`, `heavy_tail_stress`.
- Tier-2 expansion completed: `aligned_benign`, `seasonal_mismatch`, `spatial_mismatch`, `compound_mismatch`, `heavy_tail_stress`.
- Schedulers: `nominal`, `fixed_guard`, `tail_only`, `covariance_only`, `full_drr_rafo`.
- Seeds: 5 per scenario.
- Native platform runs: 125.
- Native event rows: 6290.
- Matrix rows: 125.

## Key outputs

- `external_schedule_matrix/`: generated scene/schedule JSON files.
- `native_run_manifest.csv`: platform invocation manifest.
- `tables/native_packet_event_log_normalized.csv`: normalized native events only.
- `tables/native_packet_outcome_matrix.csv`: per scenario/seed/scheduler matrix.
- `tables/native_packet_outcome_summary_by_scheduler.csv`: scheduler-level summary.
- `figures/`: IEEE-style SVG/PDF/PNG figures.
- `native_external_schedule_results_narrative.md`: result interpretation.
- `claim_update_after_native_external_eval.md`: claim boundary update.
- `native_external_final_quality_gate_report.md`: final quality gate.

## Evidence boundary

The matrix is derived from native external-schedule execution. Replay packet rows are not mixed into the native matrix. The platform currently distinguishes route/no-path and channel/native drops, but not same-receiver timing collision or half-duplex conflict subclasses.
