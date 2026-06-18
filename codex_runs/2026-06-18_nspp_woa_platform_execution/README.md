# 2026-06-18 NSPP WOA Platform Execution

1. NSPP-MAC-like chance scheduler implemented? Yes, in `experiments/rc_mac_closed_loop/baselines/nspp_mac_like_chance_scheduler.py`.
2. MILP used? Yes. scipy.optimize.milp is available and used for NSPPChance native schedules.
3. Greedy fallback used? Available; used for explicitly greedy/non-RC closed-form paths, not because MILP was unavailable.
4. NSPP-native node-scale sweep completed? Yes for N=9,16,32,64,128; N=256 is deferred and recorded as runtime blocker.
5. eta sweep completed? Yes for eta=0.90,0.92,0.93,0.95,0.99.
6. packet duration sweep completed? Yes for payload_tx_s=0.1,0.25,0.5,1.0,2.5.
7. unified NSPPChance vs RC-MAC completed? Yes, `unified_with_nspp_summary.csv` includes `star_restricted` and `pairwise_conflict_adapted` modes.
8. WOA adapter read-only? Yes.
9. NS3_Factory rewritten? No. Limited snapshots report no file-count/mtime change.
10. Bellhop case matrix run? Metadata scaffold run completed; Bellhop engine was not executed.
11. NS-3 packet replay run? No safe runner was selected automatically; command templates and blocker were generated.
12. packet outcome obtained? No. No packet event JSON/CSV files were available in adapter raw output.
13. Figures usable in main text? NSPP-native node/delay/throughput, eta tradeoff, packet-duration throughput, and unified NSPP-vs-RC timing figures can be used with baseline qualifiers.
14. Supplement/blockers? Platform adapter manifests, no-touch evidence, and packet-outcome blocker belong in supplement until real NS-3 packet events are obtained.
15. Pushed to GitHub? Pending at report generation; final push is required by this run.
16. Branch and commit: branch `codex/round-nspp-woa-platform-execution`, pre-run HEAD `8749af5`. Final pushed hash should be checked with `git log -1 --oneline` after commit.

Review entry points:

- `nspp_baseline_upgrade_report.md`
- `nspp_experiment_design_report.md`
- `woa_bellhop_ns3_adapter_report.md`
- `packet_outcome_pipeline_report.md`
- `platform_no_touch_report.md`
- `manuscript/paper_RC_FTM_PDM_nspp_woa_platform_updated.md`
