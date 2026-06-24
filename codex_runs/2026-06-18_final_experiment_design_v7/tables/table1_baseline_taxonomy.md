| Method | External inspiration | Route selection | Slot/order policy | Guard policy | Uses link quality | Uses directed residual risk | Purpose |
|---|---|---|---|---|---|---|---|
| Nominal | Classical direct scheduling | Nominal direct path | Stable offered order | None | No | No | Lower-bound direct schedule |
| Fixed | Conservative scheduled MAC | Safe relay when needed | Stable offered order | Large fixed guard | No | No | Reliability through conservatism |
| LQ-route | Channel-aware routing | Route availability proxy | Stable offered order | Small fixed guard | Yes | No | Tests route quality alone |
| LQ-PS | Propagation-aware slotting | Route availability proxy | Nominal propagation-aware slots | Small propagation margin | Yes | No | Tests link quality plus slot sizing |
| Tail | Residual-tail guard | Partial tail proxy | Stable offered order | Tail guard only | No | Partial | Ablates tail without full coupling |
| Cov | Uncertainty-aware scheduling | Covariance proxy | Stable offered order | Moderate fixed guard | No | Partial | Ablates covariance proxy |
| Rand | Randomized candidate organization | Random candidate route | Random route/order/reuse | Comparable DRR-RAFO guard | No | No | Tests candidate pool without optimization |
| DRR-RAFO | This work | Directed residual-risk route choice | Joint route/order/reuse organization | Pairwise residual-risk guard | No | Yes | Proposed method |
