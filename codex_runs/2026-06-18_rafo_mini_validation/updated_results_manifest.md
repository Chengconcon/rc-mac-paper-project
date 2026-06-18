
# Updated Results Manifest

## Code

- `experiments/rc_mac_closed_loop/residual_aware_frame_organizer.py`
- `experiments/rc_mac_closed_loop/run_rafo_serial_validation.py`
- `experiments/rc_mac_closed_loop/run_rafo_frame_validation.py`
- `experiments/rc_mac_closed_loop/run_rafo_woa_mini_case.py`
- `experiments/rc_mac_closed_loop/build_rafo_mini_validation_reports.py`

## Result Tables

- `tables/serial_validation_cycle_metrics.csv`
- `tables/serial_validation_summary.csv`
- `tables/serial_validation_pair_risk_snapshot.csv`
- `tables/frame_validation_cycle_metrics.csv`
- `tables/frame_validation_summary.csv`
- `tables/woa_mini_case_cycle_metrics.csv`
- `tables/woa_mini_case_summary.csv`
- `tables/woa_mini_case_residual_stats.csv`

## Figures

- `figures/fig_rafo_serial_slot_optimization.pdf`
- `figures/fig_rafo_frame_scheduling_optimization.pdf`
- `figures/fig_rafo_route_schedule_selection.pdf`
- `figures/fig_rafo_woa_mini_case.pdf`

## Validation Commands

- `python -m py_compile experiments\rc_mac_closed_loop\residual_aware_frame_organizer.py experiments\rc_mac_closed_loop\run_rafo_serial_validation.py experiments\rc_mac_closed_loop\run_rafo_frame_validation.py experiments\rc_mac_closed_loop\run_rafo_woa_mini_case.py`
- `python experiments\rc_mac_closed_loop\run_rafo_serial_validation.py`
- `python experiments\rc_mac_closed_loop\run_rafo_frame_validation.py`
- `python experiments\rc_mac_closed_loop\run_rafo_woa_mini_case.py`
- `python experiments\rc_mac_closed_loop\build_rafo_mini_validation_reports.py`

## Boundary

This run proves technical viability in controlled and WOA-derived mini settings. Broad protocol reproduction and broad WOA/Bellhop/NS-3 packet-matrix robustness remain outside this mini validation.
