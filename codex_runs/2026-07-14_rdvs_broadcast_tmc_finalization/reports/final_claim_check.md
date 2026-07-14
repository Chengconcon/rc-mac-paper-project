# Final Claim Check

## Quantitative claims verified from final CSV files

- Selected risk parameters: Gaussian `0.0001`, RDVS `0.005`.
- Worst calibration UCB95: Gaussian `9.29%`, RDVS `8.68%`.
- E4 RDVS versus Gaussian cycle reduction: `4.89%`.
- E6 RDVS versus Gaussian cycle reduction: `4.40%`.
- E4 RDVS overlap/PDR: `0.096% / 84.95%`.
- E6 RDVS overlap/PDR: `0.615% / 52.05%`.
- Common-mode endpoint margin reduction versus marginal guard: `84.47%`.
- Residual-order gain: E2 `0.01%`, E3 `0.02%`, E4 `0.71%`, E6 `4.04%`.
- Exact/heuristic measured gap for tested `N<=10`: `0%`.

## Scope and language

- The paper claims risk-controlled MAC scheduling for direct periodic all-member broadcast.
- Packet loss is separated into scheduling-induced loss and channel/SINR/PER loss.
- The empirical model is described through its measured risk-cycle operating points.
- Fallback is described as deterministic/pooled protective behavior with measured dynamic recovery.
- The manuscript contains no performance claim for routing, relaying, synchronization, node election, or packet priority.
- AB-MAC is explicitly labeled adapted at first definition and in every legend.
