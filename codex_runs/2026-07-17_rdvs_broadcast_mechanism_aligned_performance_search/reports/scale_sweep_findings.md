# Scale Sweep Findings

At N=20, RDVS-MAC achieves 0.379 packet/s/node, 50.18 s update interval, 0.60% collision, and 99.35% PDR. AB-MAC scheduling core reaches 0.474 packet/s/node and 43.42 s, but collision rises to 5.88% and PDR falls to 93.97%.

Adverse result: RDVS-MAC does not dominate AB-MAC or AST-TDMA in throughput or update interval beyond N=5. Its protective intervals remain too conservative; its demonstrated scale advantage is lower collision and higher PDR. Aloha becomes collision-limited as N grows, while Fixed-TDMA remains reliable but has long updates.
