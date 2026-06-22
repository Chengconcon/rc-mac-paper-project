# Frame No-Leakage Validation Report

1. no-leakage Full-RAFO still changes route opportunity: yes, `Full-RAFO` selects `S:B,D:B`, while nominal route-then-schedule selects `S:A,D:A`.
2. stable-B route ratio remains high: `1.0` for Full-RAFO versus `0.0` for nominal route-then-schedule.
3. timing collision remains lower than no-residual and fixed-guard reuse: Full `0.0012`, no-residual `0.2486`, fixed-guard `0.0759`.
4. Oracle gap: Full objective `2.0463`, Oracle objective `3.4542`; Oracle collision `0.0000`.
5. Claim boundary: this is controlled mini validation, not broad packet-level robustness.
