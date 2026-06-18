# 最终图表设计方案_TMC风格

## 图表组织逻辑

参考 AS-MAC / AB-MAC 的组织方式，Section VI 图表按以下顺序展开：

1. 场景与参数；
2. residual phenomenon；
3. collision-delay 主性能；
4. replay scheduler comparison；
5. guard / variable-slot 消融；
6. scalability / runtime sensitivity。

AS-MAC / AB-MAC 在本文中只作为实验组织和图形风格参考，不作为当前 direct baseline。

## 最终主文图

| 图号 | 文件 | 实验问题 | Evidence level |
|---:|---|---|---|
| Fig. 1 | `fig1_scenario_topologies.svg` | 说明 chain、mesh、cluster 场景和复用机会 | schematic |
| Fig. 2 | `fig2_residual_characteristics.svg` | residual 是否存在 tail/correlation 结构 | controlled residual + NS3 timing replay |
| Fig. 3 | `fig3_collision_delay_tradeoff.svg` | RC-MAC 是否在 collision 与 delay 之间取得更好折中 | controlled residual |
| Fig. 4 | `fig4_ns3_scheduler_comparison.svg` | NS3 timing replay 下 same-frame/full-scheduler 表现 | NS3 timing replay |
| Fig. 5 | `fig5_guard_slot_ablation.svg` | guard component 和 reusable variable-slot 是否各有贡献 | controlled residual |
| Fig. 6 | `fig6_runtime_scalability.svg` | scheduler computation time 随节点数变化 | controlled residual runtime |

输出目录：

`experiments/rc_mac_closed_loop/results/paper_figures_final_tmc/`

## 文件与可复现

每张图均输出：

- `.svg`
- `.pdf`
- `.png`
- `fig*_source.csv`

同时输出：

- `final_figure_manifest.md`
- `woa_mismatch_timing_summary.csv`

生成脚本：

`experiments/rc_mac_closed_loop/make_final_tmc_figures.py`

## 图形格式

- 白底；
- Times New Roman / Times；
- 单图或单主题两面板；
- 无 dashboard 标题；
- 图内文本克制；
- legend 使用短名称；
- 黑白打印可通过 marker、线型、空心柱识别；
- caption 明确区分 controlled residual、NS3 timing replay、structure ablation、runtime。

## 主文不用的图

- SNR-only 图：降级为 channel context。
- traffic event count 图：不作为 packet-loss 结果。
- packet delay vs node number 图：降级为补充 sensitivity。
- AS-MAC 多子图草稿：保留追溯，不作为当前主文图。

## WOA mismatch 处理

现有数据可以按 aligned、seasonal、spatial、compound 四类 validation labels 聚合，并已生成：

`woa_mismatch_timing_summary.csv`

但 caption 和正文必须写清楚：这是 NS3Factory validation-case grouping，不是完整 WOA robustness matrix。
