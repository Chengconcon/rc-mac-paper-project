# Contribution Decomposition Report

The decomposition compares realized collision-rate changes against Previous-RCGuard-Only. It is a controlled ablation accounting, not a claim that each term is independent or additive in all traffic states.

| scenario | guard only | graph reuse | directed/order | route schedule | label | full gain |
| --- | --- | --- | --- | --- | --- | --- |
| burst_tail_with_false_short_route | 0.00000 | -0.00113 | 0.00313 | 0.00000 | 0.00000 | 0.00200 |
| mild_polarization | 0.00000 | -0.00061 | -0.00052 | 0.00000 | 0.00000 | -0.00113 |
| mixed_relay_polarization | 0.00000 | -0.00417 | 0.00495 | 0.00000 | 0.00000 | 0.00078 |
| opposite_direction_asymmetric | 0.00000 | -0.00078 | 0.00000 | 0.00000 | 0.00000 | -0.00078 |
| strong_same_direction_compatible | 0.00000 | -0.00651 | 0.00703 | 0.00000 | 0.00000 | 0.00052 |
| uniform_same_direction_control | 0.00000 | -0.00043 | 0.00000 | 0.00000 | 0.00000 | -0.00043 |
| woa_derived_polarization_stress | 0.00000 | -0.00113 | 0.00313 | 0.00000 | 0.00000 | 0.00200 |

The main positive pattern is that directed/order information offsets the negative graph-reuse-only behavior in false-short-route, mixed-relay, strong-compatible, and WOA-derived stress cases. Uniform and mild cases remain neutral or negative, preserving the claim boundary.
