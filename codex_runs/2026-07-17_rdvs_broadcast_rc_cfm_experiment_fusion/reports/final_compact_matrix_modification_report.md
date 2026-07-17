# RDVS-MAC 最终精简实验矩阵修改与结论报告

## 1. 本轮拍板

Fig.10 对应的两项论文级理论确定为：

1. 基于残差的自适应时隙：从对齐的有向链路残差构造接收窗口转移样本，并以经验尾分位数决定相邻发送节点的保护间隔。
2. 循环顺序调度优化：在同一有向转移成本矩阵上评估有界候选循环顺序，以缩短一个完整全成员广播帧。

旧版“移除经验尾、移除可变时隙、移除接收窗口”等四模块消融属于实现部件消融，不能直接回答两项核心理论各自是否成立。本轮已经替换为严格的 2x2 因子实验。

## 2. 实际执行动作

1. 删除 ALOHA 正式曲线，不在正文或补充材料保留。
2. 六个正式比较对象统一为 Fixed-TDMA、AST-TDMA scheduling core、AB-MAC scheduling core、Marginal-Guard、Gaussian-Differential 和 RDVS-MAC。
3. 将 Marginal-Guard 和 Gaussian-Differential 明确标记为“受控统计模型参照”，不宣称为原论文完整协议复现。
4. E3 调整为平稳、低方差且活跃接收约束稳定的高斯定时不确定性，用于检查 Gaussian-Differential 的模型适配区。
5. 使用 10 个校准种子独立选择风险参数：Marginal-Guard 为 0.03，Gaussian-Differential 为 0.12，RDVS-MAC 为 0.05。
6. 使用另外 10 个评价种子重跑 5--30 节点规模实验、E1--E6 环境实验和 V0--V3 消融实验。
7. 正文指标压缩为 completed all-member throughput、full-pair AoI 和 per-reception PDR。Scheduling conflict 仅保留在 Fig.3 参数校准中。
8. 删除旧的独立顺序/运行时间图和 E1--E6 动态图；运行时间改为表格。
9. 将正文图从 Fig.1--14 压缩为 Fig.1--10，并重编译为 8 页 IEEE 双栏 PDF。

## 3. Fig.10 因子定义

| 变体 | 残差自适应时隙 | 循环顺序优化 | 具体含义 |
|---|---:|---:|---|
| V0 | 否 | 否 | 确定性接收窗口间隔 + 固定 ID 循环 |
| V1 | 是 | 否 | 经验残差时隙 + 固定 ID 循环 |
| V2 | 否 | 是 | 确定性接收窗口间隔 + 优化循环 |
| V3 | 是 | 是 | 完整 RDVS-MAC 联合状态 |

四个变体共享 WOA--Bellhop 链路、控制开销、逐包 SINR/PER 判决、生成时刻、评价种子和 1800 s 时长。因此，V1-V0、V2-V0 和 V3-V1 分别对应时隙因素、确定性成本下的顺序因素和残差成本下的条件性顺序增益。

## 4. Fig.10 主要结论

### 4.1 自适应时隙是一般性主效应

V1 相对 V0 在 E1--E6 中均明显提高 PDR，提升范围约 1.7--25.7 个百分点。全成员广播要求一个源包被其余所有节点同时成功接收，因此单副本可靠性的提升被放大为 completed all-member throughput 的显著提升。

### 4.2 循环顺序是条件性交互效应

V2 在确定性、近对称成本下几乎不改变帧长和吞吐量。这不是顺序理论失效，而是说明没有方向性成本时不存在可利用的排序自由度。

当 V1 产生有向非对称经验成本后，V3 相对 V1 的结果为：

| 场景 | 吞吐量增益 | 数据帧缩短 | 解释 |
|---|---:|---:|---|
| E4 skewed late multipath | 约 9.2% | 约 9.2% | 晚到多径使相邻转移成本具有方向性 |
| E6 persistent NLOS | 约 19.2% | 约 16.0% | 持续 NLOS 形成更强的有向尾部差异 |
| E1--E3、E5 | 约 0 | 约 0 | 成本接近对称，顺序优化没有可提取空间 |

因此，论文应表述为“残差时隙提供一般可靠性，循环顺序在有向残差非对称条件下提供附加效率”，而不是把两者写成两个处处独立增益的模块。

## 5. 外部矩阵结论

### 5.1 网络规模

在 E4 下，RDVS-MAC 在 N=5--30 的吞吐量始终距离该规模最优值不超过 2.5%，并在 N=20 取得最高值 0.01603 broadcast packet/s/node。N=20 时：

- 相对 Gaussian-Differential 提高约 7.9%；
- 相对 Fixed-TDMA 提高约 10.3%；
- PDR 为 99.64%。

AST-TDMA 和 AB-MAC 的确定性时隙未追踪晚到尾部，节点增加后 all-member completion 明显下降。

### 5.2 E1--E6 环境

- E1--E3、E5：三种残差参照的帧长相差不足 0.3 s，性能接近。Marginal-Guard 在部分简单场景略高，说明它是强模型参照，不应包装为较弱外部协议。
- E3：Gaussian-Differential 给出最短平均帧 36.94 s，但其统一校准后的风险点更激进，PDR 为 99.33%，低于 RDVS-MAC 的 99.67%。高斯假设在该场景具有合理适配性，但没有形成吞吐量点态最优。
- E4：RDVS-MAC 取得最高 completed throughput，验证经验配对转移尾部对偏斜晚到多径的价值。
- E6：Gaussian-Differential 吞吐量最高；RDVS-MAC 将 PDR 从 99.36% 提高到 99.60%，但更长保护降低吞吐量。这是所选可靠性工作点的效率边界，应正面表述为可靠性--效率取舍。

## 6. 复杂度

候选循环构造平均运行时间从 N=5 的 1.2 ms 增加到 N=30 的 2.17 s，低于八个广播周期的更新间隔。N=5--8 的精确 Held--Karp 对照中，当前有界搜索在全部评价种子上的最优性差距为 0%。

## 7. 最终图矩阵

| 图号 | 证据角色 |
|---|---|
| Fig.1 | 全成员广播接收窗口与循环事务 |
| Fig.2 | WOA--Bellhop--逐包事件级联平台 |
| Fig.3 | RDVS 单算法参数校准 |
| Fig.4--6 | E4 下规模吞吐量、AoI、PDR |
| Fig.7--9 | E1--E6 下吞吐量、AoI、PDR |
| Fig.10 | 两理论 2x2 因子消融及条件性顺序增益 |

该矩阵的分工是：Fig.3 选择工作点，Fig.4--9 给出外部性能边界，Fig.10 解释性能来自哪个理论。三者互补，不再重复绘制 conflict/interruption，也不再用动态图重复 E1--E6 静态比较。

## 8. 验证状态

- Python 语法检查通过。
- 31 项单元测试全部通过。
- LaTeX、BibTeX 和交叉引用编译通过，无 undefined reference 和 overfull box。
- 最终 PDF 共 8 页，已逐页渲染检查；图表、表格和文字无裁切、重叠或空白尾页。

## 9. 主要成果位置

- PDF：`manuscript/paper_RDVS_Broadcast_Final_Compact_Matrix.pdf`
- Markdown：`manuscript/paper_RDVS_Broadcast_Final_Compact_Matrix.md`
- 原始数据：`data/raw/`
- 汇总数据：`data/summary/`
- 图：`figures/fig1_*.pdf` 至 `figures/fig10_*.pdf`
- Overleaf：`overleaf/`
