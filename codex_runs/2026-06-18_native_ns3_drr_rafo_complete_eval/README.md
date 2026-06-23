# Native NS3 DRR-RAFO complete-eval run

This directory is generated for the prompt in `inferpaper/提示词.md`.

Main outputs:

- `tables/native_run_manifest.csv`
- `tables/native_packet_event_log_normalized.csv`
- `tables/native_packet_outcome_matrix.csv`
- `tables/native_packet_outcome_summary_by_scenario.csv`
- `figures/*.svg`, `figures/*.pdf`, `figures/*.png`
- `paper_RC_FTM_PDM_directed_risk_reframed_v4_native_packet_eval.md`
- `native_complete_quality_gate_report.md`

Status summary:

- Executed native NS3Factory runs: 18
- Unsupported native scheduler records: 36
- Failed native runs: 0

The native subset executes the NS3Factory packet event loop for built-in
`no_mac` and `tdma` schedulers. DRR-RAFO remains a backport target and is not
claimed as native-complete in this run.
