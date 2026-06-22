# Route Nominal Gap Sweep Report

The route-gap sweep changes only the nominal B-route disadvantage. It checks whether route switching is driven by residual compatibility evidence rather than hard-coded route preference.

| B extra nominal delay (s) | stable B-route | collision | frame length | objective | threshold |
| --- | --- | --- | --- | --- | --- |
| 0.0 | 100.0% | 0.00000 | 0.1999 | 2.032 | 0.08 |
| 0.02 | 100.0% | 0.00000 | 0.1872 | 2.245 | 0.08 |
| 0.05 | 100.0% | 0.00000 | 0.1872 | 2.584 | 0.08 |
| 0.08 | 87.9% | 0.00208 | 0.1986 | 2.915 | 0.08 |
| 0.12 | 19.6% | 0.00521 | 0.2681 | 3.119 | 0.08 |
| 0.18 | 0.0% | 0.00521 | 0.2912 | 3.147 | 0.08 |

The tested route-switch threshold is 0.08 s. Full-RAFO strongly prefers the stable route below that point, becomes mixed near the threshold, and returns to the nominal shorter route when the nominal disadvantage is too large.
