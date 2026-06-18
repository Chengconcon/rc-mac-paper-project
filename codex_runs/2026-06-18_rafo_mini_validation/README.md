
# RAFO Mini Validation Run

Output directory: `codex_runs/2026-06-18_rafo_mini_validation/`.

## Answers Required by the Prompt

1. RAFO implemented: yes. Core implementation is `experiments/rc_mac_closed_loop/residual_aware_frame_organizer.py`.
2. Residual enters the objective: yes. `ResidualRiskMatrix` contributes `residual_collision_risk` inside the frame objective, not only guard allocation.
3. Serial slot optimization effective: yes in controlled full-conflict serial settings. Mean collision rate falls from `0.0983` for `Serial-Nominal`, `0.0131` for `Serial-FixedGuard`, and `0.0077` for `Serial-GaussianGuard` to `0.0027` for `Serial-RCGuard-Full`, with mean delay changing from `1.0033` s to `1.0192` s.
4. Frame scheduling optimization effective: yes in the controlled route-schedule case. `Full-RAFO` selects `S:B,D:B`, while nominal route-then-schedule remains at `S:A,D:A`.
5. Residual-aware scheduling changes route/order/reuse structure: yes. `ResidualAware-RouteSchedule` and `Full-RAFO` choose the stable relay-B route in this mini scenario (`stable_B_route_ratio=1.0` for `Full-RAFO`) while preserving graph reuse (`reuse_ratio_mean=0.25`).
6. WOA-derived mini case completed: yes. The run includes a `WOA-native/Bellhop-adapter benign` case and a `WOA-derived plus WOA-stress mismatch` case.
7. Results suitable for main text: RAFO model definition, the controlled serial slot-optimization result, and the controlled frame-organization result.
8. Results suitable only as route validation or supplement: WOA mini mismatch results, because they demonstrate pipeline feasibility and boundary handling rather than broad end-to-end WOA robustness.
9. Current branch and commit hash: branch `codex/round-rafo-mini-validation`; current source commit before final packaging `be340ef`; working tree dirty when this report was generated: `yes`. The final pushed commit is reported in the conversation and GitHub branch head because this file is part of that final commit.

## Main Figures

- `figures/fig_rafo_serial_slot_optimization.pdf`
- `figures/fig_rafo_frame_scheduling_optimization.pdf`
- `figures/fig_rafo_route_schedule_selection.pdf`
- `figures/fig_rafo_woa_mini_case.pdf`
