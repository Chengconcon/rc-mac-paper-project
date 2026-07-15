# All-Edge Versus Scheduled-Edge Report

All-edge statistics summarize the complete directed transition-cost matrix. Scheduled-edge statistics summarize the N transitions executed by the optimized cyclic order. Because the selected cyclic edges can change between propagation realizations, the two max-statistic columns use different statistic sets and are reported separately rather than interpreted as nested confidence bounds.

| Condition | Method | Scheduled-edge upper (%) | All-edge upper (%) |
|---|---|---:|---:|
| E4 | Fixed-TDMA | 60.83 | 70.33 |
| E6 | Fixed-TDMA | 85.00 | 89.00 |
| E4 | AB-MAC (adapted) | 84.17 | 85.17 |
| E6 | AB-MAC (adapted) | 96.50 | 97.33 |
| E4 | Gaussian-Differential | 7.67 | 11.50 |
| E6 | Gaussian-Differential | 6.17 | 6.33 |
| E4 | RDVS-MAC | 10.17 | 11.00 |
| E6 | RDVS-MAC | 9.00 | 8.50 |
