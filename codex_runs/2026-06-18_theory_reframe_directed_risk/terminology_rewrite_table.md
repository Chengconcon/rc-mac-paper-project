# Terminology Rewrite Table

This round replaces the potentially ambiguous term "residual polarization" with a theory-facing term that matches the mathematical object used by the scheduler. The preferred expression is **directed residual-risk anisotropy**. It denotes an order-dependent statistical risk structure in receiver-side arrivals; it is not a physical acoustic polarization effect.

| Old term | New term | Chinese rendering | Use location | Retention |
| --- | --- | --- | --- | --- |
| residual polarization | directed residual-risk anisotropy | 有向残差风险各向异性 | theory / model / propositions | primary term |
| link polarization | residual-delay compatibility / asymmetric residual-risk | 残差时延相容性 / 非对称残差风险 | explanation / figure captions | weakened |
| residual guard | risk-calibrated temporal separation | 风险校准时间分离 | model / algorithm | retained but upgraded |
| residual-aware scheduling | residual-risk-aware stochastic frame organization | 残差风险感知随机帧组织 | model / contribution | primary term |
| RAFO | practical solver / frame organizer | 实用求解器 / 帧组织器 | algorithm | retained |
| link quality | posterior delay-risk evidence | 后验时延风险证据 | theory / interface | replaced |
| route switch | risk-cost tradeoff driven relay-opportunity selection | 风险代价权衡驱动的中继机会选择 | analysis | upgraded |

Recommended manuscript usage:

- Use **directed residual-risk anisotropy** when discussing the mathematical structure.
- Use **residual-delay compatibility** when explaining same-direction or highly correlated residual pairs.
- Use **asymmetric residual-risk** when explaining order-dependent pair risk.
- Use **RAFO** only after the optimization problem has been introduced, and define it as a practical solver for the chance-constrained frame organization problem.

Deprecated usage:

- Avoid using "residual polarization" as a headline contribution.
- Avoid "link polarization" except when explaining the historical transition of the project vocabulary.
- Avoid treating pair-type labels as independent evidence of performance; they are descriptive or heuristic tie-breakers in the current evidence base.
