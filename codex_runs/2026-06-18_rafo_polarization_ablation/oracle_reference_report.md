# Oracle Reference Report

The `Oracle-Polarization-UpperBound` scheme name is retained for continuity, but the interpretation is restricted. The oracle uses current realized residuals and therefore is not implementable. Because it selects by realized collision and delay, it is a realized-collision lower-bound/reference, not an objective upper-bound.

| scenario | uses realized residual | implementable | objective upper-bound | collision lower-bound | Full collision gap | Full objective gap |
| --- | --- | --- | --- | --- | --- | --- |
| burst_tail_with_false_short_route | true | false | false | true | 0.00026 | -1.098 |
| mild_polarization | true | false | false | true | 0.00182 | -0.0028 |
| mixed_relay_polarization | true | false | false | true | 0.00234 | -0.5070 |
| opposite_direction_asymmetric | true | false | false | true | 0.00234 | -0.0035 |
| strong_same_direction_compatible | true | false | false | true | 0.00260 | -0.5252 |
| uniform_same_direction_control | true | false | false | true | 0.00078 | -0.0004 |
| woa_derived_polarization_stress | true | false | false | true | 0.00026 | -1.098 |

If Full-RAFO has lower objective value than the oracle in a row, that does not contradict the oracle interpretation: the oracle was not optimizing the same implementable objective.
