# Paper Story Update: Residual Polarization

A polarization ablation separates residual-calibrated guard sizing from residual-informed scheduling. The previous RCGuard-only variant keeps the route and frame structure fixed and adapts only the guard. In contrast, polarization-aware RAFO uses historical directed residual-risk evidence to prefer delay-compatible link orders and avoid asymmetric high-risk link adjacencies. The gain is expected to be small in uniformly correlated residual fields and more visible in acoustically mismatched or asymmetric relay opportunities.

Suggested main-text claim:

Residual polarization can provide scheduling gain beyond guard sizing when candidate links exhibit directed or asymmetric residual-risk structure.

Evidence to cite:

- In `burst_tail_with_false_short_route`, Full-RAFO selects the stable route in 100.0% of cycles and reduces collision by 0.00200 against Previous-RCGuard-Only.
- In `uniform_same_direction_control`, the route change remains small at 2.6% and the gain is -0.00043, so the method does not force a route change when residual fields are nearly uniform.
- The route-gap sweep gives a tested switching threshold of 0.08 s for the B-route nominal delay disadvantage.

Claim boundary:

- Residual polarization is not always beneficial.
- Full-RAFO should not be described as universally dominating shortest path.
- These experiments do not establish superiority over original AB-MAC or AS-MAC.
- WOA-derived stress is supplementary pipeline evidence, not real sea-trial evidence.
- Oracle results are references that use realized residuals and are not implementable.
