# Objective Sensitivity Report

The sweep covers `gamma_residual_risk=[4,8,12,16,20]`, `eta_guard_overhead=[0.3,0.7,1.1]`, and `lambda_route=[0.1,0.35,0.7,1.2]`.

1. Full-RAFO does not depend on a single weight combination in this grid: all `60` grid points select the stable-B route mode.
2. The most sensitive axis in this grid is residual-risk weight only in magnitude of objective, not route mode.
3. Weight regions degrading to nominal route: `0` grid points.
4. Default weights are reasonable for the controlled mini case because implementation `gamma=14` is bracketed by tested `gamma=12` and `gamma=16`; both neighboring settings at `eta=0.7`, `lambda=0.35` select stable-B with collision `0.0000` and `0.0000`.
5. The sweep should be reported as sensitivity/supporting evidence rather than as a universal optimal-weight proof.
