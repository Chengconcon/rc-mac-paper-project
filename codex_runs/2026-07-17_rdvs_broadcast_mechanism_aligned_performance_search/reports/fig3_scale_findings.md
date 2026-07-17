# Fig. 3 Scale Findings

At N=20:

| Method | throughput | AoI | conflict | PDR |
|---|---:|---:|---:|---:|
| Aloha | 0.00319 | 108.97 s | 69.72% | 41.01% |
| Fixed-TDMA | 0.01503 | 54.29 s | 0.78% | 99.35% |
| AST-TDMA scheduling core | 0.00838 | 46.56 s | 5.31% | 95.18% |
| AB-MAC scheduling core | 0.00853 | 46.60 s | 5.32% | 95.18% |
| NSPP-style Gaussian scheduler | 0.01631 | 51.52 s | 1.02% | 99.17% |
| RDVS-MAC | 0.01552 | 53.49 s | 0.95% | 99.36% |

RDVS has lower conflict and higher PDR than NSPP-style for N>=20, but its all-member throughput is lower and its AoI is higher. The scale evidence supports a reliability-oriented operating point, not throughput or AoI dominance. AST-TDMA and AB-MAC cores are nearly coincident in the representative composite condition, confirming that both are aggressive deterministic references. Fixed-TDMA remains competitive at low/moderate scale because its long deterministic frame suppresses conflicts. Aloha becomes collision limited as N grows.
