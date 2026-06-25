# Full Manuscript Scenario-Theory V9

This workspace restores the full RC-FTM/RC-PDM manuscript base and closes the scenario, theory, residual-characterization, and rotating-local-receiver evidence requested for v9.

Executed commands:

- `py -3.12 experiments/rc_mac_closed_loop/run_full_manuscript_scenario_theory_v9.py --base-run codex_runs/2026-06-18_innovation_validation_v8 --output codex_runs/2026-06-18_full_manuscript_scenario_theory_v9`
- `py -3.12 experiments/rc_mac_closed_loop/characterize_residual_differentials_v9.py --input codex_runs/2026-06-18_full_manuscript_scenario_theory_v9 --output codex_runs/2026-06-18_full_manuscript_scenario_theory_v9`
- `py -3.12 experiments/rc_mac_closed_loop/run_rotating_receiver_check_v9.py --input codex_runs/2026-06-18_full_manuscript_scenario_theory_v9 --output codex_runs/2026-06-18_full_manuscript_scenario_theory_v9/rotating_local_receiver_check`
- `py -3.12 experiments/rc_mac_closed_loop/write_full_manuscript_tables_v9.py --input codex_runs/2026-06-18_full_manuscript_scenario_theory_v9 --output codex_runs/2026-06-18_full_manuscript_scenario_theory_v9/tables`
- `py -3.12 experiments/rc_mac_closed_loop/plot_full_manuscript_figures_v9.py --input codex_runs/2026-06-18_full_manuscript_scenario_theory_v9 --output codex_runs/2026-06-18_full_manuscript_scenario_theory_v9/figures`
