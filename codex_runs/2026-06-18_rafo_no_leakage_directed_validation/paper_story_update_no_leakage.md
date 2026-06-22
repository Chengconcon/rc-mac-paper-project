# Paper Story Update: No-Leakage Directed RAFO

In peer-mobile UUV relay updates, prior acoustic propagation estimates provide nominal arrival times, while recent propagation residuals provide posterior evidence about link-delay stability and receiver-side scheduling risk. RC-MAC uses this residual evidence to organize the next frame through a directed residual-risk matrix. The planner evaluates candidate relay opportunities, slot ordering, reusable slot grouping, and guard allocation using only historical residual statistics, and the realized residuals are used only for post-schedule evaluation.

中文解释：

在 peer-mobile UUV 多候选中继周期更新中，先验声学传播估计给出名义到达时间，而近期传播残差为链路时延稳定性和接收端调度风险提供后验证据。RC-MAC 通过有向 residual-risk matrix 利用这些残差信息组织下一帧；planner 只使用历史残差统计评价候选中继机会、时隙顺序、可复用时隙分组和保护间隔，当前周期 realized residual 仅用于调度后的事后评估。

Claim boundary:

- Can claim: residual-calibrated slot separation is effective in AB-MAC-consistent serial validation.
- Can claim: no-leakage RAFO is technically viable in controlled route-schedule validation.
- Can claim: directed residual risk can influence route opportunity, order, and guard allocation.
- Can claim: WOA-derived mini case supports pipeline feasibility and supplementary evidence.
- Keep outside the claim: broad WOA/Bellhop/NS-3 packet-level robustness, direct superiority over original AB-MAC/AS-MAC protocols, universal shortest-path dominance, sea-trial validation, and oracle-level implementable performance.
