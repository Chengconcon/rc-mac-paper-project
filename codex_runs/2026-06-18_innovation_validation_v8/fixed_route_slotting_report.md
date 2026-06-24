# Fixed-Route Slotting Report

The experiment keeps topology, routes, original packets, hop attempts, packet duration, nominal propagation delays, and residual samples fixed. Only slot order and guard construction differ.

Residual samples combine projected position perturbation and non-negative heavy-tailed NLOS bias. Receiver-side overlap is estimated with Monte Carlo arrival intervals.

Representative setting: `sigma_p = 20 m`, `p_nlos = 0.10`, `epsilon = 0.05`.

Diff guard overlap rate = `0.0069`.
Diff guard reduces guard overhead versus Fixed by `55.9%`.
Diff guard reduces frame completion time versus Fixed by `28.4%`.
Diff guard reduces mean delay versus Fixed by `20.8%`.
Diff guard reduces frame completion time versus Gaussian by `25.6%`.
Diff guard reduces frame completion time versus Marginal by `33.6%`.

fixed_route_slotting_status = complete
