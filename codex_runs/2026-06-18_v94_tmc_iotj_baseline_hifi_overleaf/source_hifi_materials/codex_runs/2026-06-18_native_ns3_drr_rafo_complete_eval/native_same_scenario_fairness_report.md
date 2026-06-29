# Native same-scenario fairness report

Executed native rows use identical base scene JSONs within each scenario and seed, with only the native MAC configuration changed between `nominal` and `fixed_guard`.

| scenario | scheduler | runs | tx packets | rx packets | PDR mean | goodput mean (bps) |
|---|---|---:|---:|---:|---:|---:|
| aligned_benign | fixed_guard | 3 | 132 | 132 | 1 | 150.1866667 |
| aligned_benign | nominal | 3 | 189 | 189 | 1 | 214.3554915 |
| compound_mismatch | fixed_guard | 3 | 306 | 306 | 1 | 346.2900339 |
| compound_mismatch | nominal | 3 | 441 | 441 | 1 | 497.5474318 |
| heavy_tail_stress | fixed_guard | 3 | 306 | 306 | 1 | 346.1790864 |
| heavy_tail_stress | nominal | 3 | 441 | 441 | 1 | 496.9216396 |

Fairness limitation: unsupported DRR-RAFO variants are not compared as native results. Their prior replay-derived packet matrix remains a separate evidence scope.
