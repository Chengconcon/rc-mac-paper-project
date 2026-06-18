
# Paper Story Update Suggestion

Suggested positive formulation:

In peer-mobile UUV relay updates, prior acoustic propagation estimates provide nominal arrival times, while recent propagation residuals provide posterior evidence about link-delay stability and receiver-side scheduling risk. RC-MAC uses this residual evidence to organize the next frame: it evaluates candidate relay opportunities, slot ordering, reusable slot grouping, and guard allocation through a residual-risk matrix, and selects the frame with lower timing-collision risk and update delay.

Chinese explanation:

在 peer-mobile UUV 多候选中继周期更新中，先验声学传播估计给出名义到达时间，而近期传播残差为链路时延稳定性和接收端调度风险提供后验证据。RC-MAC 利用这种残差信息组织下一帧，在候选中继机会、时隙顺序、可复用时隙分组和保护间隔之间进行联合评价，并选择较低碰撞风险和较低更新时延的帧结构。

Recommended manuscript boundary:

The proposed residual-aware frame organization route is technically viable in controlled serial, controlled route-schedule, and WOA-derived mini mismatch settings.

Keep the boundary away from whole-paper rewrite claims, broad WOA robustness claims, direct AB-MAC/AS-MAC protocol-superiority claims, universal shortest-path dominance claims, and sea-trial validation claims.
