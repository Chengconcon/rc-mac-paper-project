# Final Revision Map

| Current content | Submission treatment |
|---|---|
| Four contributions | Merge into three: residual-differential intervals, directed joint order/interval optimization, and physical packet-level validation |
| Mixed meaning of `epsilon` | Use `rho` only for the external scheduling-risk requirement and `alpha` only for tail estimation |
| Mean selected-cycle transition risk | Calibrate the worst directed transition over all `N(N-1)` ordered pairs and all calibration conditions |
| Normal-approximation UCB | Replace with one-sided 95% seed-block bootstrap UCB using at least 10,000 resamples |
| Eight main figures | Compress to seven main figures |
| Current Fig. 2 pipeline | Move to an appendix/supplementary figure with a causal scientific caption |
| Current full-comparison points | Replace by a 2-by-2 grouped bar figure with seed-level 95% intervals and grayscale hatches |
| Current dynamic figure | Use trailing causal smoothing, true cross-realization confidence bands, and the implemented metric names |
| Exact random-seed identifiers in paper | Retain only in reproducibility artifacts, configuration, README, and logs |
| Four-contribution wording | Rewrite abstract, introduction, method, evaluation, conclusion, and appendices around the same three contributions |
| Wilson/normal UCB language | Replace by the implemented seed-block bootstrap definition |
| `availability` wording | Remove; retain `residual observation ratio` and `fallback activation ratio` |
| Main-text Evidence Scope subsection | Integrate essential interpretation into result discussion and conclusion |
| Fig. 6 scale collision panel | Remove; retain cycle time, runtime, and control overhead |
| Tail-scan PDR panel | Remove; retain cycle time and directed-transition risk |
| Solver gap and control-period sensitivity | Move to appendix tables |

## Hard Freeze Conditions

Final numerical claims are frozen only after every fitted method has at least one `alpha` satisfying

```text
max over calibration conditions and directed edges of seed-block UCB95 <= rho.
```

If no candidate is feasible, the `alpha` grid is extended downward. The external requirement `rho=0.1` is not relaxed.
