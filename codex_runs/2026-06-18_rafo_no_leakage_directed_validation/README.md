# RAFO No-Leakage Directed Validation

branch = codex/round-rafo-no-leakage-directed-validation
base_branch = codex/round-rafo-mini-validation
commit = current generated source base de26a57; final pushed commit is the GitHub branch head reported after commit.

## Required Answers

1. Future residual leakage removed: yes. `no_leakage_check_report.md` records `planner_uses_realized_residual = false`.
2. Planning stage uses current residual: no. Planning uses nominal delay, tx duration, candidate opportunities, conflict graph, and history-derived directed risk.
3. Directed residual pair risk implemented: yes. `directed_pair_risk_report.md` shows asymmetric guards for `i->j` and `j->i`.
4. Serial slot optimization still effective under no-leakage: yes. Mean collision changes from `0.0971` nominal and `0.0120` fixed guard to `0.0038` for `Serial-RCGuard-Full`.
5. Directed ordering effective: partially. It lowers planned frame length from `0.3248` to `0.3022` s and lowers directed risk, but realized collision is `0.0051` versus `0.0038` for fixed order; it is a useful planning lever, not a universal realized-collision improvement.
6. Frame scheduling optimization still effective under no-leakage: yes. `Full-RAFO` selects `S:B,D:B` with stable-B route ratio `1.0` and collision `0.0012` versus `0.2486` for no-residual reuse and `0.0759` for fixed-guard reuse.
7. Full-RAFO versus Oracle gap: Full collision `0.0012`; Oracle upper-bound collision `0.0000`. Oracle uses realized residual and is not an implementable planner.
8. WOA mini same opportunity set: yes. Every WOA scheme records `same_candidate_opportunity_universe=true`; stress-case Full-RAFO collision is `0.0000`.
9. Objective sensitivity supports default weights: yes in this grid. The implementation default `gamma=14` lies between tested values `12` and `16`; both neighboring settings with `eta=0.7`, `lambda=0.35` select `S:B,D:B` / `S:B,D:B`, and `0` of `60` grid points degrade to the nominal `S:A,D:A` route.
10. Multi-seed stability: yes for the controlled frame and WOA mini outcomes; see `multiseed_stability_report.md` for CI and failure-seed counts.
11. Main-text candidates: no-leakage planning/evaluation separation, directed risk definition, serial no-leakage guard result, and controlled frame no-leakage result.
12. Supplement candidates: WOA same-opportunity mini case, objective sensitivity grid, oracle gap, and multi-seed stability tables.
13. Branch and commit: branch `codex/round-rafo-no-leakage-directed-validation`, base `codex/round-rafo-mini-validation`; final commit is available from the pushed branch head.
