# Packet-Level Matrix Final Evaluation

- Packet-level event extraction: yes for native NS3Factory audit traces (678 rows) and scheduler replay (235200 rows).
- `packet_outcome_matrix.csv`: generated with 150 scenario/scheduler/run rows.
- Scenarios: aligned_benign, seasonal_mismatch, spatial_mismatch, compound_mismatch, heavy_tail_stress.
- Schedulers: nominal, fixed_guard, link_level_guard, tail_only, covariance_only, full_drr_rafo.
- Same-scenario fairness: yes, for the scheduler replay matrix.
- Full DRR-RAFO mean PDR vs nominal: 0.9996 vs 0.9395.
- Full DRR-RAFO timing-collision drops: reduced in the mismatch/stress replay cases, not a universal field claim.
- Fixed guard delay conservatism: Full DRR-RAFO average p95 delay 7.7027 s vs fixed guard 8.2756 s.
- Non-dominant cases: aligned benign and non-timing loss modes remain boundary cases.
- Figures: seven IEEE-style main figures generated as SVG/PDF/PNG and mirrored to `experiments/rc_mac_closed_loop/results/paper_figures_packet_level_ieee/`.
- Manuscript: `paper_RC_FTM_PDM_directed_risk_reframed_v3_packet_eval.md` generated.
- AB-MAC / AS-MAC: structural references only, not direct numerical baselines.
- Field validation: not claimed.
- Next step: either implement DRR-RAFO inside NS3Factory or export native NS-3 per-packet outcomes for every scheduler before claiming complete high-fidelity packet delivery validation.
