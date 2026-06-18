# Execution Summary

Branch: `codex/round-baseline-woa-execution`.

Completed:

- Re-ran legacy final figure generator and confirmed six figures reproduced.
- Added and ran `make_final_tmc_figures_matplotlib.py`.
- Implemented matched baseline modules under `experiments/rc_mac_closed_loop/baselines/`.
- Ran `run_matched_baseline_comparison.py` and generated four required summary CSVs.
- Added and ran `run_woa_robustness_matrix.py`.
- Added and ran `make_baseline_woa_figures.py`.
- Generated Section VI updated manuscript with matched baselines and WOA timing-replay matrix.

Headline numbers:

- ASSeq-Nominal: 22.697% collision, 3.8777 s delay.
- ASSeq-RCGuard: 2.057% collision, 3.3569 s delay.
- ABVar-Nominal: 23.828% collision, 4.4548 s delay.
- ABVar-RCGuard: 2.670% collision, 3.8912 s delay.
- WOA timing replay Nominal: 2.757% collision, 8.0059 s delay.
- WOA timing replay Full RC-MAC: 0.013% collision, 7.6086 s delay.

Boundary:

The WOA run is timing replay only because formal packet outcome data were not found. Traffic-smoke event files remain implementation checks.
