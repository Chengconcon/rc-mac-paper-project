# Theory-Experiment Consistency

| Research element | Formal object | Evidence | Result and boundary |
|---|---|---|---|
| Receiver-window protection | Continuous-cycle arrival intervals, common-receiver and next-transmitter constraints | Fig. 3-5; three-cycle packet settlement | Matched-risk schedules keep overlap low; severe propagation loss can still reduce reception ratio independently of overlap. |
| Residual differencing | Paired residual difference in the transition sample | Fig. 5(a) | Common receiver effects cancel strongly in E2-E6; the whole cycle may remain limited by next-transmitter half duplex. |
| Empirical tail model | Empirical upper quantile of observable, aligned residual samples | Fig. 3 and Fig. 5 | Empirical and Gaussian models are calibrated to comparable held-out risk. The empirical model occupies a shorter-cycle intermediate point in E4/E6, not a universal reliability optimum. |
| Joint variable slots and cyclic order | Fixed-order cyclic sum and ATSP over directed transition costs | Fig. 6 | Geometry-driven ordering dominates stable regimes; residual-driven order gain rises to 4.04% in persistent NLOS. |
| Practical scaling | Exact/heuristic scheduling, control model, fallback | Fig. 7 | Runtime and control cost are reported through 20 nodes; stationary complete histories do not trigger fallback. |
| Mobile causal adaptation | Quasi-static-per-cycle geometry, one-cycle reporting delay, observable histories | Fig. 8 | Missing observations trigger fallback in severe NLOS and create a measurable recovery-history cost after the environment returns to E1. |

The manuscript is closed around one transaction: direct periodic all-member broadcast. It does not use routing, relaying, packet priority, or spatial reuse to explain the reported gains.

