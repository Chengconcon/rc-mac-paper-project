# RC-FTM/PDM 实验章节定稿改写说明

## 1. 本轮输出

- 主稿新文件：`inferpaper/论文完善版_RC_FTM_PDM_experiment_section_finalized.md`
- 保留旧稿：`inferpaper/论文完善版_RC_FTM_PDM_experiment_execution_ready.md`
- 本轮没有覆盖旧论文文件。

## 2. 主稿结构改动

- 摘要已从“WOA 驱动评估路径/后续矩阵”改为“controlled residual + NS3Factory timing replay 已完成”的结果型表述。
- Introduction 第 4 条贡献已改为两级评估贡献：controlled residual 实验和 NS3Factory WOA/Bellhop/NS-3 timing-residual replay。
- Section VI 重写为 4 个小节：
  - `A. Experimental Setup`
  - `B. Residual Characteristics`
  - `C. Timing-Collision and Delay Performance`
  - `D. Structure Ablation, Scalability, and Boundary`
- Conclusion 已改为结果型结论，并显式保留 packet delivery、AS-MAC/AB-MAC matched baseline、完整 WOA mismatch matrix 的边界。

## 3. 使用的实验证据

- controlled mechanism：`mechanism_validation_full/summary.csv` 和 `residual_characteristics.csv`
- structure ablation：`structure_ablation_full/summary.csv`
- scalability/runtime：`scalability_runtime_full/runtime_summary.csv`
- NS3Factory replay：`ns3_factory_replay/ns3_factory_replay_characteristics.csv`
- NS3 replay scheduler comparison：`ns3_replay_scheduler_comparison/summary.csv` 和 `residual_characteristics_by_case.csv`
- IEEE 单图来源：`paper_figures_ieee_single/ieee_single_source_values.csv` 和 `figure_manifest.md`

## 4. 关键量化结论

- controlled full-scheduler 中，full RC-MAC 相对 nominal 的 timing-collision reduction 为 0.00-34.29 percentage points，均值 17.94 pp；排除 zero residual 后为 8.93-34.29 pp，均值 20.92 pp。
- controlled full RC-MAC 的 mean timing-collision rate 为 2.21%，nominal 为 20.15%。
- fixed guard 更保守：mean timing-collision rate 为 0.43%，但相对 full RC-MAC 增加 0.182 s delay 和 0.395 s frame length。
- link-level guard 同样更保守：mean timing-collision rate 为 1.00%，但相对 full RC-MAC 增加 0.151 s delay 和 0.319 s frame length。
- covariance-only 不是普遍优势：相对 full RC-MAC 平均多 1.48 pp timing collision，并增加 0.113 s delay。
- NS3 replay full-scheduler 中，nominal timing-collision rate 为 2.76%，full RC-MAC 为 0.01%，平均下降 2.74 pp。
- NS3 replay full-scheduler 的 frame-length mean 范围为 13.0015-16.1085 s，mean-packet-delay 范围为 7.1511-8.8597 s。
- runtime sweep 中，medium/candidate 8/window 5 的 per-cycle computation mean 从 N=4 的 1.439 ms 增至 N=12 的 3.823 ms；该 runtime 不是 Bellhop/NS-3 全仿真时间。

## 5. 图表处理

核心图控制在 6 张单图：

- residual-tail replay characteristics
- controlled collision rate under residual models
- controlled packet delay under residual models
- NS3 replay scheduler collision rate
- NS3 replay scheduler packet delay
- runtime versus node number

SNR 图、traffic event count 图、packet delay versus node number 图降级为补充诊断图，不进入主结果链条。

## 6. 已删除或降级的表述

- 删除旧过渡稿口吻。
- 删除内部工程资产口吻。
- 删除脚本执行记录口吻。
- 删除把 synthetic proxy 写成正式 WOA replay 的风险。
- traffic smoke 只保留在边界说明，不作为主结果。

## 7. 保留的边界

- NS3Factory 原 validation event JSON 为空，正式 packet delivery/failure matrix 未完成。
- traffic smoke 不是正式 packet-loss 实验。
- replay scheduler comparison 是 timing residual replay scheduling comparison。
- matched AS-MAC/AB-MAC baselines 未完成。
- aligned/seasonal/spatial/compound 全 WOA mismatch matrix 未完成。
- covariance-only/max-tail superiority 不能写成普遍结论。
- runtime 只代表 scheduler 计算时间，不代表 Bellhop/NS-3 全链路运行时间。

## 8. 后续最少补齐项

- 用相同拓扑、控制更新规则、信息可见性和 packet-delay accounting 执行 AS-MAC/AB-MAC matched baselines。
- 生成正式 packet delivery/failure outcome matrix。
- 补齐 aligned、seasonal、spatial、compound WOA mismatch matrix。
- 将 6 张单图转入最终 LaTeX 图注和编号。
- 若要宣称 packet-loss robustness，需要把 packet outcome 与 timing residual 分开统计。
