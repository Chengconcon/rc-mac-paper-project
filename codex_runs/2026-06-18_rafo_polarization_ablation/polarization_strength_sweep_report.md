# Polarization Strength Sweep Report

The sweep tests whether the Full-RAFO route and scheduling response strengthens as the directed/asymmetric residual-risk contrast increases. The `0.0` point is designed to be close to the uniform control, while stronger points create clearer residual-risk contrast.

| strength | Full collision | stable route | gain vs RCGuard | guard overhead | risk-weighted adjacency |
| --- | --- | --- | --- | --- | --- |
| 0.0 | 0.00000 | 29.6% | 0.00139 | 0.01378 | 0.02360 |
| 0.25 | 0.00000 | 100.0% | 0.00139 | 0.01326 | 0.02300 |
| 0.5 | 0.00000 | 100.0% | 0.00139 | 0.01326 | 0.02301 |
| 0.75 | 0.00000 | 100.0% | 0.00139 | 0.01326 | 0.02303 |
| 1.0 | 0.00000 | 100.0% | 0.00208 | 0.01328 | 0.02314 |

The clearest monotone response is route selection: stable-route usage rises from the low-strength mixed regime to full stable-route selection once the residual-risk contrast is present. Collision is already close to zero in several grid points, so collision alone should not be described as strictly monotone.
