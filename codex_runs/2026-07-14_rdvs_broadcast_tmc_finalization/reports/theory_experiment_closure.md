# Theory-Experiment Closure

| Research question | Formal mechanism | Evidence | Final conclusion |
|---|---|---|---|
| How is receiver conflict represented? | `Y_ij` jointly maximizes common-receiver and half-duplex requirements, including cycle wrap | Fig. 1, Fig. 3, Fig. 4 | Matched-risk schedules keep scheduling overlap low under E1-E6 |
| Why use residual differences? | paired term `r_ik-r_jk` | Fig. 5(a) | at common ratio 0.95, paired empirical margin is 84.47% below marginal protection |
| Why use empirical tails? | empirical upper quantile in P1 | Fig. 3, Fig. 5(b), E4/E6 in Fig. 4 | empirical fitting changes the risk-cycle point under late multipath and persistent NLOS |
| Why optimize variable slots? | each interval equals a calibrated transition edge | Fig. 6(a)-(c) | empirical slots sharply reduce collision plus half-duplex loss in E4/E6 |
| Why retain cyclic-order optimization? | ATSP over asymmetric transition costs | Fig. 6(d) | residual-order gain rises from about 0.01% in E2/E3 to 0.71% in E4 and 4.04% in E6 |
| Can the method scale? | exact Held-Karp and bounded directed local search | Fig. 7 | exact and heuristic agree for every tested `N<=10` seed; runtime/control are quantified through N=20 |
| What happens when observations disappear? | causal observable history and deterministic/pooled fallback | Fig. 8 | E6 activates fallback and raises age; the return to E1 rebuilds history over the expected sample scale |

The introduction motivates uncertain periodic direct broadcast; the system model formalizes the same transaction; the method solves that model; and every method component has a dedicated evidence panel. The eight figures are sufficient and complementary: Figs. 1-2 define the physical/causal setting, Figs. 3-6 test the statistical and optimization claims, Fig. 7 tests implementation scale, and Fig. 8 tests causal dynamics.
