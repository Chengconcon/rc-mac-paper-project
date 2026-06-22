# Updated Results Manifest

## Commands Run

- `python -m py_compile experiments/rc_mac_closed_loop/residual_aware_frame_organizer.py`
- `python -m py_compile experiments/rc_mac_closed_loop/check_rafo_no_leakage.py`
- `python -m py_compile experiments/rc_mac_closed_loop/test_directed_pair_risk.py`
- `python -m py_compile experiments/rc_mac_closed_loop/run_rafo_serial_no_leakage_validation.py experiments/rc_mac_closed_loop/run_rafo_frame_no_leakage_validation.py experiments/rc_mac_closed_loop/run_rafo_woa_same_opportunity_case.py experiments/rc_mac_closed_loop/run_rafo_objective_sensitivity.py`
- `python experiments/rc_mac_closed_loop/check_rafo_no_leakage.py`
- `python experiments/rc_mac_closed_loop/test_directed_pair_risk.py`
- `python experiments/rc_mac_closed_loop/run_rafo_serial_no_leakage_validation.py`
- `python experiments/rc_mac_closed_loop/run_rafo_frame_no_leakage_validation.py`
- `python experiments/rc_mac_closed_loop/run_rafo_woa_same_opportunity_case.py`
- `python experiments/rc_mac_closed_loop/run_rafo_objective_sensitivity.py`
- `python experiments/rc_mac_closed_loop/build_rafo_no_leakage_directed_reports.py`

## Key Tables

- `tables/no_leakage_check.csv`
- `tables/directed_pair_risk_sanity.csv`
- `tables/serial_no_leakage_cycle_metrics.csv`
- `tables/serial_no_leakage_summary.csv`
- `tables/serial_directed_order_summary.csv`
- `tables/frame_no_leakage_cycle_metrics.csv`
- `tables/frame_no_leakage_summary.csv`
- `tables/frame_no_leakage_route_counts.csv`
- `tables/woa_same_opportunity_cycle_metrics.csv`
- `tables/woa_same_opportunity_summary.csv`
- `tables/woa_same_opportunity_residual_stats.csv`
- `tables/multiseed_serial_summary.csv`
- `tables/multiseed_frame_summary.csv`
- `tables/multiseed_woa_summary.csv`
- `tables/objective_sensitivity_summary.csv`

## Figures

- `figures/fig_rafo_no_leakage_serial_tradeoff.pdf`
- `figures/fig_rafo_directed_serial_ordering.pdf`
- `figures/fig_rafo_no_leakage_frame_optimization.pdf`
- `figures/fig_rafo_no_leakage_route_selection.pdf`
- `figures/fig_rafo_oracle_gap.pdf`
- `figures/fig_rafo_same_opportunity_woa_mini.pdf`
- `figures/fig_rafo_objective_sensitivity.pdf`
