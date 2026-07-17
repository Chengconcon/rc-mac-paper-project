# Scenario Mechanism Diagnostics

All four conditions passed every calibration-seed gate.

| Condition | skew | excess kurtosis | |lag-1| | receiver-common variance | common-dominant receivers | common-constraint winner | asymmetry | tail run |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Common-Mode Dominant | 0.025 | -0.009 | 0.009 | 0.995 | 1.000 | 0.017 | 1.130 | 1.106 |
| Compound Persistent-NLOS | 0.614 | 0.922 | 0.352 | 0.436 | 0.000 | 0.005 | 1.069 | 1.372 |
| Gaussian Model-Matched | 0.002 | 0.003 | 0.003 | 0.053 | 0.000 | 0.000 | 1.128 | 1.110 |
| Skewed Late-Multipath | 6.327 | 62.040 | 0.002 | 0.053 | 0.000 | 0.481 | 0.483 | 1.112 |

The common-mode condition has high receiver-common variance but a small common-receiver winning-constraint share. This distinction prevents a variance decomposition from being misreported as a protocol-level frame reduction.
