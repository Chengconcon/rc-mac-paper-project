# RAFO Residual Polarization Ablation

branch = codex/round-rafo-polarization-ablation
base_branch = codex/round-rafo-no-leakage-directed-validation
commit = created after these reports are generated; final session summary lists the pushed hash

This run answers whether residual polarization provides scheduling gain beyond residual-calibrated guard sizing. Residual polarization is defined here as historical directed residual-risk structure and link-delay compatibility evidence. It is a scheduler-side statistical descriptor, not a physical polarization phenomenon.

No-leakage status: `planner_uses_realized_residual = false`; all recorded checks passed = `true`.

## Main Evidence

| scenario | Previous collision | Full collision | Undirected collision | Full gain vs RCGuard | stable route | mode route |
| --- | --- | --- | --- | --- | --- | --- |
| uniform_same_direction_control | 0.00035 | 0.00078 | 0.00104 | -0.00043 | 2.6% | S:A,D:A |
| mild_polarization | 0.00069 | 0.00182 | 0.00260 | -0.00113 | 10.5% | S:A,D:A |
| strong_same_direction_compatible | 0.00312 | 0.00260 | 0.00365 | 0.00052 | 100.0% | S:B,D:B |
| opposite_direction_asymmetric | 0.00156 | 0.00234 | 0.00156 | -0.00078 | 4.4% | S:A,D:A |
| mixed_relay_polarization | 0.00312 | 0.00234 | 0.00339 | 0.00078 | 100.0% | S:B,D:B |
| burst_tail_with_false_short_route | 0.00226 | 0.00026 | 0.00026 | 0.00200 | 100.0% | S:B,D:B |
| woa_derived_polarization_stress | 0.00226 | 0.00026 | 0.00026 | 0.00200 | 100.0% | S:B,D:B |

## Required Answers

1. Residual polarization can provide scheduling gain beyond RCGuard-only when candidate links have directed or asymmetric residual-risk structure. The clearest controlled cases are `burst_tail_with_false_short_route` with Full gain 0.00200 and `mixed_relay_polarization` with Full gain 0.00078. It is not an always-on gain.
2. Full-RAFO-Polarization outperforms Previous-RCGuard-Only in the targeted asymmetric and false-short-route settings under no-leakage planning. It does not universally outperform RCGuard-only; the uniform control has gain -0.00043.
3. Directed pair risk is useful, but the realized-collision evidence is conditional. It improves the mixed relay and WOA-derived stress cases, while `opposite_direction_asymmetric` records a directed-vs-undirected realized-collision worsening that must stay visible.
4. Link-level residual magnitude is not a sufficient general replacement for pairwise directed risk. It can help some burst-tail cases, but it misses pair ordering and compatibility structure and degrades in mixed/asymmetric cases.
5. The uniform same-direction control naturally stays close to the nominal route: Full stable-route selection is 2.6% and the gain is -0.00043.
6. In asymmetric fields the planner changes route opportunity and frame organization. Full selects the stable B route in 100.0% of `burst_tail_with_false_short_route` cycles and 100.0% of `mixed_relay_polarization` cycles.
7. The contribution decomposition is relative to the realized collision-rate baseline and is not a full causal proof. The dominant positive term in successful cases is the directed/order plus route-schedule path, while basic graph reuse alone is often negative.
8. In the tested grid, the nominal B-route delay disadvantage that Full-RAFO can still overcome is about 0.08 s. Above that grid point, stable B-route selection collapses.
9. Main controlled scenarios use 20 seeds. Sweep points use 5 seeds per grid point. Failure seeds: none observed. Route switch instability seeds: mild_polarization/Full-RAFO-Polarization/seed=20260618, mild_polarization/Full-RAFO-Polarization/seed=20260620, mild_polarization/Full-RAFO-Polarization/seed=20260621, mild_polarization/Full-RAFO-Polarization/seed=20260622, mild_polarization/Full-RAFO-Polarization/seed=20260623, mild_polarization/Full-RAFO-Polarization/seed=20260624, mild_polarization/Full-RAFO-Polarization/seed=20260627, mild_polarization/Full-RAFO-Polarization/seed=20260631, mild_polarization/Full-RAFO-Polarization/seed=20260634, mild_polarization/Full-RAFO-Polarization/seed=20260635, mild_polarization/Full-RAFO-Polarization/seed=20260636, mild_polarization/Full-RAFO-Polarization/seed=20260637, mild_polarization/RAFO-PolarizationRouteSchedule/seed=20260618, mild_polarization/RAFO-PolarizationRouteSchedule/seed=20260620, mild_polarization/RAFO-PolarizationRouteSchedule/seed=20260621, mild_polarization/RAFO-PolarizationRouteSchedule/seed=20260622, mild_polarization/RAFO-PolarizationRouteSchedule/seed=20260623, mild_polarization/RAFO-PolarizationRouteSchedule/seed=20260624, mild_polarization/RAFO-PolarizationRouteSchedule/seed=20260627, mild_polarization/RAFO-PolarizationRouteSchedule/seed=20260631, mild_polarization/RAFO-PolarizationRouteSchedule/seed=20260634, mild_polarization/RAFO-PolarizationRouteSchedule/seed=20260635, mild_polarization/RAFO-PolarizationRouteSchedule/seed=20260636, mild_polarization/RAFO-PolarizationRouteSchedule/seed=20260637, opposite_direction_asymmetric/Full-RAFO-Polarization/seed=20260618, opposite_direction_asymmetric/Full-RAFO-Polarization/seed=20260624, opposite_direction_asymmetric/Full-RAFO-Polarization/seed=20260631, opposite_direction_asymmetric/Full-RAFO-Polarization/seed=20260635, opposite_direction_asymmetric/RAFO-PolarizationRouteSchedule/seed=20260618, opposite_direction_asymmetric/RAFO-PolarizationRouteSchedule/seed=20260624, opposite_direction_asymmetric/RAFO-PolarizationRouteSchedule/seed=20260631, opposite_direction_asymmetric/RAFO-PolarizationRouteSchedule/seed=20260635, uniform_same_direction_control/Full-RAFO-Polarization/seed=20260618, uniform_same_direction_control/Full-RAFO-Polarization/seed=20260620, uniform_same_direction_control/Full-RAFO-Polarization/seed=20260622, uniform_same_direction_control/Full-RAFO-Polarization/seed=20260623, uniform_same_direction_control/Full-RAFO-Polarization/seed=20260635, uniform_same_direction_control/RAFO-PolarizationRouteSchedule/seed=20260618, uniform_same_direction_control/RAFO-PolarizationRouteSchedule/seed=20260620, uniform_same_direction_control/RAFO-PolarizationRouteSchedule/seed=20260622, uniform_same_direction_control/RAFO-PolarizationRouteSchedule/seed=20260623, uniform_same_direction_control/RAFO-PolarizationRouteSchedule/seed=20260635.
10. The WOA-derived mini case is supplementary evidence only. In `woa_derived_stress`, Full collision is 0.00052 with stable-route selection 100.0%.
11. Results suitable for main text: no-leakage check, controlled ablation, uniform control boundary, false-short-route gain, route-gap threshold, and the limited WOA-derived stress sanity check.
12. Results that should remain supplementary: full per-cycle CSVs, seed-level route instability details, oracle reference, WOA-derived mini tables, and sensitivity sweeps.
13. Forbidden claims remain: residual polarization is always beneficial; Full-RAFO universally dominates shortest path; Full-RAFO outperforms original AB-MAC or AS-MAC; WOA-derived stress is real sea-trial evidence; oracle results are implementable.

## Contribution Snapshot

| scenario | graph reuse | directed/order | route schedule | label | full gain |
| --- | --- | --- | --- | --- | --- |
| burst_tail_with_false_short_route | -0.00113 | 0.00313 | 0.00000 | 0.00000 | 0.00200 |
| mild_polarization | -0.00061 | -0.00052 | 0.00000 | 0.00000 | -0.00113 |
| mixed_relay_polarization | -0.00417 | 0.00495 | 0.00000 | 0.00000 | 0.00078 |
| opposite_direction_asymmetric | -0.00078 | 0.00000 | 0.00000 | 0.00000 | -0.00078 |
| strong_same_direction_compatible | -0.00651 | 0.00703 | 0.00000 | 0.00000 | 0.00052 |
| uniform_same_direction_control | -0.00043 | 0.00000 | 0.00000 | 0.00000 | -0.00043 |
| woa_derived_polarization_stress | -0.00113 | 0.00313 | 0.00000 | 0.00000 | 0.00200 |

## Directed Worsening Cases

| scenario | Full minus Undirected collision | Full | Undirected |
| --- | --- | --- | --- |
| opposite_direction_asymmetric | 0.00078 | 0.00234 | 0.00156 |

## Figures

- `figures/fig_rafo_polarization_ablation_tradeoff.pdf`
- `figures/fig_rafo_polarization_route_change.pdf`
- `figures/fig_rafo_directed_vs_undirected_risk.pdf`
- `figures/fig_rafo_polarization_pair_usage.pdf`
- `figures/fig_rafo_polarization_strength_sweep.pdf`
- `figures/fig_rafo_route_nominal_gap_sweep.pdf`
- `figures/fig_rafo_contribution_decomposition.pdf`
- `figures/fig_rafo_woa_polarization_mini.pdf`
