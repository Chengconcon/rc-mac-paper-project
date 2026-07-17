# Fig. 4 Mechanism Findings

| Condition | RDVS throughput | NSPP throughput | RDVS conflict | NSPP conflict | RDVS PDR | NSPP PDR |
|---|---:|---:|---:|---:|---:|---:|
| Gaussian Model-Matched | 0.02080 | 0.01897 | 0.301% | 0.736% | 99.661% | 99.226% |
| Common-Mode Dominant | 0.02083 | 0.01902 | 0.291% | 0.728% | 99.668% | 99.236% |
| Skewed Late-Multipath | 0.01184 | 0.01219 | 0.797% | 1.146% | 99.466% | 99.243% |
| Compound Persistent-NLOS | 0.02074 | 0.01937 | 0.313% | 0.643% | 99.645% | 99.319% |

RDVS converts its reliability margin into higher all-member throughput in the common-mode and compound-NLOS conditions. Under skewed late multipath, RDVS remains more reliable but its longer frame yields lower throughput and higher AoI than NSPP-style. In the Gaussian condition, the two estimators have almost identical frame lengths at equal reliability (Fig. 5), but their globally frozen risk points differ; the resulting all-member success gap should not be attributed to a superior Gaussian fit.

AST-TDMA and AB-MAC scheduling cores are the mechanism-sensitive deterministic references. In skewed late multipath their conflict rates rise to roughly 13%, whereas in Gaussian and common-mode conditions they remain near 2.5%. This contrast supports the intended timing-residual stress mechanism without implying full-protocol reproduction.
