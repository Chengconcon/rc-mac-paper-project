# Execution Summary

Base branch: `codex/round-baseline-woa-execution`.
Current branch: `codex/round-nspp-woa-platform-execution`.

This round upgrades the previous Gaussian sigma guard baseline into an NSPP-MAC-like chance-constrained non-fixed-slot scheduler, adds an NSPP-native star-topology experiment suite, connects NSPPChance to the unified peer-mobile residual comparison, and adds a read-only WOA/Bellhop/NS-3 platform adapter scaffold.

Current gaps from the previous round:

- Gaussian-2sigma was only a sigma guard baseline.
- WOA results were timing replay only.
- Packet outcome was unavailable.

New outputs:

- `results/nspp_native_comparison/`
- `results/paper_figures_nspp_baseline/`
- `results/woa_bellhop_ns3_case_matrix/`
- `results/ns3_factory_adapted/`

Key N=64 native averages:

| Scheme | Collision (%) | Latency (s) | Throughput (pkt/s) | Compute (ms) |
|---|---:|---:|---:|---:|
| Modified-TDMA | 0.484 | 17.1400 | 0.6369 | 0.0006 |
| Polling | 0.100 | 121.0061 | 0.3435 | 0.0541 |
| NSPPChance-eta092 | 8.000 | 16.3098 | 0.5888 | 1.6806 |
| NSPPChance-eta093 | 7.000 | 16.3267 | 0.5952 | 1.6210 |
| NSPPChance-eta099 | 1.000 | 16.5294 | 0.6336 | 1.6557 |
| Full RC-MAC restricted | 0.058 | 16.7558 | 0.6396 | 0.0914 |
