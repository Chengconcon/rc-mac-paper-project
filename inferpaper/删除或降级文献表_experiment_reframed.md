# 删除或降级文献表 experiment_reframed

## 一、保持删除

| 文献/材料 | 当前处理 | 原因 |
|---|---|---|
| Argo GDAC | 不进入正式 References | 本轮仍为 WOA-only evaluation path，未恢复 Argo extension |
| SUNSET Framework | 不进入正式 References | 当前实验不使用 SUNSET 作为执行平台 |
| Aqua-Sim | 不进入正式 References | 当前实验不使用 Aqua-Sim |
| Aqua-Psim | 不进入正式 References | 当前实验不使用 Aqua-Psim |
| real-sea MAC comparison | 不进入正式 References | 当前结果是 validation-scale replay，不是真实海试 |

## 二、降级使用

| 文献/材料 | 新处理 | 可恢复条件 |
|---|---|---|
| AB-MAC | 参数和结构锚点 | 若做 direct protocol-level comparison，需匹配拓扑、业务、控制帧和信息假设 |
| AS-MAC | 参数和 packet-delay / scheduling-order 锚点 | 若做 direct comparison，需统一 AUV-assisted 假设与本文 peer-mobile 假设 |
| NSPP-MAC / Jin WCL | uncertainty-aware scheduled MAC 背景与建模锚点 | 若做 baseline，需明确位置扰动模型与本文 residual-history guard 的输入差异 |
| WOA statistical extension | 不单独进入主文 | 若后续设计环境不确定性统计放大实验，可作为扩展 case |

## 三、本轮不恢复的原因

本轮目标是把当前 Section VI 从 preliminary validation 与 final result 混合的状态拉回可执行实验体系，而不是扩大 reference surface。恢复通用仿真平台或真实海试文献会暗示已经完成跨平台或 field comparison，不符合当前证据边界。
