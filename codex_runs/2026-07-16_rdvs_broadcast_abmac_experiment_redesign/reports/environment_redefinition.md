# Environment Redefinition

The formal evaluation uses physical mechanism names throughout.

| Family | Controlled mechanism | Use |
|---|---|---|
| Baseline | weak stationary light-tail timing mismatch | initialization and recovery |
| Composite Residual Family $E(\eta)$ | continuous late-ray activation, NLOS persistence/excess, receiver-common timing, and slow drift | node-count and severity sweeps |
| Common-Mode | receiver-common timing error plus weak link noise | mechanism isolation |
| Gaussian | independent light-tail residuals | estimator reference |
| Late-Multipath | Bellhop-spread-scaled Markov late arrivals | mechanism isolation |
| Persistent-NLOS | persistent link excess delay plus receiver-common bursts | mechanism isolation |

All main comparisons hold geometry, packet size, rate, target SNR (20 dB), and PER law fixed. Severity changes timing residuals only; the evaluator disables any residual-dependent received-power penalty. The dynamic sequence is Baseline, Late-Multipath, Persistent-NLOS, and Baseline, with slow drift and moving geometry throughout.
