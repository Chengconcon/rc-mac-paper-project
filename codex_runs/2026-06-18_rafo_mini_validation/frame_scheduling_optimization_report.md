
# Frame Scheduling Optimization Report

The frame validation uses nodes S, A, B, C, D, and G with candidate relay opportunities through A or B. A has lower nominal delay but heavier residual tail; B has slightly larger nominal delay but more stable residuals.

| Scheme | Route Mode | Reuse Ratio | Frame Length (s) | Collision Rate | Residual Risk Cost | Objective |
|---|---|---:|---:|---:|---:|---:|
| `BestNominalDelay-RouteThenSchedule` | `S:A,D:A` | 0.2500 | 0.2560 | 0.2450 | 0.1321 | 3.5359 |
| `Full-RAFO` | `S:B,D:B` | 0.2500 | 0.1929 | 0.0025 | 0.0193 | 2.0320 |
| `GraphReuse-FixedGuard` | `S:A,D:A` | 0.2500 | 0.2680 | 0.0700 | 0.1321 | 3.5665 |
| `GraphReuse-NoResidual` | `S:A,D:A` | 0.2500 | 0.2560 | 0.2450 | 0.1321 | 3.5359 |
| `ResidualAware-RouteSchedule` | `S:B,D:B` | 0.2500 | 0.1979 | 0.0000 | 0.0196 | 2.0427 |
| `ResidualAware-Sequence` | `S:A,D:A` | 0.2500 | 0.2885 | 0.0075 | 0.1321 | 3.6307 |
| `RouteThen-RCGuard` | `S:A,D:A` | 0.0000 | 0.2309 | 0.0075 | 0.1544 | 3.9156 |
| `ShortestPath-Serial-TDMA` | `S:A,D:A` | 0.0000 | 0.2010 | 0.0350 | 0.1778 | 4.1515 |


Residual-aware organization changes the selected relay opportunity: nominal route-then-schedule remains on `S:A,D:A`, while `ResidualAware-RouteSchedule` selects `S:B,D:B` and `Full-RAFO` selects `S:B,D:B`. This demonstrates that residual evidence is not merely a post-hoc guard; it changes route opportunity and frame organization in this controlled case.

The result is a controlled mini validation; universal shortest-path dominance is outside the claim boundary.
