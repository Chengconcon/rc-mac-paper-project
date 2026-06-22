# Polarization Ablation Report

The ablation keeps the opportunity set, traffic demand, residual history window, nominal delay inputs, and conflict-graph inputs fixed across schemes. Implementable planners use history-derived risk matrices only; current-cycle realized residuals are reserved for evaluation.

| scenario | Previous collision | Full collision | Undirected collision | Full gain vs RCGuard | stable route | mode route |
| --- | --- | --- | --- | --- | --- | --- |
| uniform_same_direction_control | 0.00035 | 0.00078 | 0.00104 | -0.00043 | 2.6% | S:A,D:A |
| mild_polarization | 0.00069 | 0.00182 | 0.00260 | -0.00113 | 10.5% | S:A,D:A |
| strong_same_direction_compatible | 0.00312 | 0.00260 | 0.00365 | 0.00052 | 100.0% | S:B,D:B |
| opposite_direction_asymmetric | 0.00156 | 0.00234 | 0.00156 | -0.00078 | 4.4% | S:A,D:A |
| mixed_relay_polarization | 0.00312 | 0.00234 | 0.00339 | 0.00078 | 100.0% | S:B,D:B |
| burst_tail_with_false_short_route | 0.00226 | 0.00026 | 0.00026 | 0.00200 | 100.0% | S:B,D:B |
| woa_derived_polarization_stress | 0.00226 | 0.00026 | 0.00026 | 0.00200 | 100.0% | S:B,D:B |

Interpretation:

- `burst_tail_with_false_short_route` and `woa_derived_polarization_stress` support the positive scheduling-gain claim: residual-risk evidence steers Full-RAFO toward the stable route and lowers collision rate beyond guard sizing.
- `mixed_relay_polarization` supports the route-opportunity claim: Full-RAFO chooses a different relay opportunity than fixed-route baselines.
- `uniform_same_direction_control` is the required negative control: Full-RAFO stays mostly on the nominal route and has no positive scheduling gain.
- `mild_polarization` and `opposite_direction_asymmetric` are boundary cases. They should be discussed as evidence that polarization-aware scheduling is conditional, not automatic.
