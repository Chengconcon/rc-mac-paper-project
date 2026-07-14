# Baseline Definitions and Fairness

| Method | Own order | Own slots | Residual history | Tail estimator | Purpose |
|---|---:|---:|---:|---|---|
| Fixed-TDMA | fixed | equal deterministic | no | none | conservative external scheduled reference |
| AB-MAC (adapted) | yes | deterministic variable | no | none | deterministic propagation-aware external reference |
| Gaussian-Differential | yes | risk-calibrated variable | yes | Gaussian mean/standard deviation | controlled parametric comparison |
| RDVS-MAC | yes | risk-calibrated variable | yes | empirical upper quantile | complete method |

AB-MAC is adapted only to the same direct all-member transaction and Bellhop link inputs. It derives its own deterministic transition matrix, order, and intervals. Gaussian-Differential shares the physical transition definition, causal history, solver, control duration, and fallback with RDVS-MAC so that their comparison isolates tail estimation. Fixed-TDMA and AB-MAC receive no residual-derived parameter or RDVS order.

The four-method comparison therefore separates external deterministic MAC behavior from the internal statistical-model comparison.
