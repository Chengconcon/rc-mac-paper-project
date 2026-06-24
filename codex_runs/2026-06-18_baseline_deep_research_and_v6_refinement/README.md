# Baseline Deep Research And V6 Refinement

This run closes the post-native-evaluation refinement round.

## Scope

- Performed ScanSci PDF installation and coverage audit.
- Screened 35 candidate papers.
- Mapped at least 12 high-quality relevant scheduling/routing papers.
- Found no verified direct same-scenario baseline.
- Added the internal `channel_quality_route_only` baseline.
- Ran only the new 25 native external-schedule cases.
- Built original-packet delivery matrices.
- Regenerated baseline/original-packet figures.
- Generated v6 submission draft.

## Main Outputs

- `baseline_deep_research_protocol.md`
- `baseline_candidate_paper_table.csv`
- `high_quality_baseline_literature_map.md`
- `scansci_pdf_extraction_notes.md`
- `baseline_decision_report.md`
- `evidence_layering_and_claim_boundary.md`
- `figure_update_after_baseline_research.md`
- `final_quality_gate_report.md`
- `tables/native_original_packet_outcome_matrix.csv`
- `tables/native_original_packet_outcome_matrix_with_channel_quality_baseline.csv`
- `figures/`
- `figures_with_baseline/`
- `paper_RC_FTM_PDM_directed_risk_reframed_v6_submission_draft.md`

## Key Results

| scheduler | original-packet delivery | hop-level PDR |
|---|---:|---:|
| nominal | 0.6000 | 0.6000 |
| channel_quality_route_only | 0.8333 | 0.8607 |
| tail_only | 0.9267 | 0.9450 |
| covariance_only | 0.9000 | 0.9193 |
| fixed_guard | 1.0000 | 1.0000 |
| full_drr_rafo | 1.0000 | 1.0000 |

## Claim Boundary

The native matrix supports route/no-path and packet delay-risk claims. It does not directly prove timing-collision, same-receiver collision, or half-duplex subclass reduction because the current external-schedule platform does not expose those subclasses.
