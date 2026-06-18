# Section VI 图文嵌入说明

主稿输出：

`inferpaper/论文完善版_RC_FTM_PDM_experiment_figures_refined.md`

最终图目录：

`experiments/rc_mac_closed_loop/results/paper_figures_final_tmc/`

## 嵌入位置

| 图号 | 文件 | 嵌入小节 | 正文作用 |
|---:|---|---|---|
| Fig. 1 | `fig1_scenario_topologies.svg` | VI-A Experimental Setup | 先说明 chain、mesh、cluster 与 reusable same-slot opportunity。 |
| Fig. 2 | `fig2_residual_characteristics.svg` | VI-B Residual Characteristics | 先展示 residual phenomenon，再进入性能对比。 |
| Fig. 3 | `fig3_collision_delay_tradeoff.svg` | VI-C Timing-Collision and Delay Performance | controlled residual 主性能图，展示 collision-delay tradeoff。 |
| Fig. 4 | `fig4_ns3_scheduler_comparison.svg` | VI-C Timing-Collision and Delay Performance | NS3 timing replay 下 same-frame/full-scheduler 对比。 |
| Fig. 5 | `fig5_guard_slot_ablation.svg` | VI-D Structure Ablation, Scalability, and Boundary | 图形化 guard 与 variable-slot structure 消融。 |
| Fig. 6 | `fig6_runtime_scalability.svg` | VI-D Structure Ablation, Scalability, and Boundary | scheduler runtime sensitivity。 |

## Caption 处理

- Caption 使用英文正式论文口吻。
- Caption 不写内部文件路径。
- Caption 明确 evidence level：
  - controlled residual；
  - NS3Factory timing replay；
  - structure ablation；
  - scheduler runtime。
- traffic event count 没有进入主文 caption。
- AS-MAC / AB-MAC 没有被写成 direct baseline。

## 正文嵌入逻辑

1. VI-A 先解释实验变量和场景，再插入 Fig. 1。
2. VI-B 先解释为什么 residual characterization 必须先于性能评价，再插入 Fig. 2。
3. VI-C 先解释 controlled residual tradeoff，再插入 Fig. 3。
4. VI-C 再解释 NS3 timing replay 的 same-frame/full-scheduler 差异，再插入 Fig. 4。
5. VI-D 先说明 reusable variable-slot 的结构贡献，再插入 Fig. 5。
6. VI-D 最后说明 runtime 的含义和边界，再插入 Fig. 6。

## 未进入主文的图

- `fig_ieee_ns3_replay_snr.svg`：作为 channel context 补充。
- `fig_ieee_ns3_traffic_event_counts.svg`：只作为 implementation check，不是 packet-loss 结果。
- `fig_ieee_packet_delay_node_number.svg`：作为 supplementary scalability/delay 诊断。
- `paper_figures_asmac/` 多子图草稿：保留追溯，不作为当前主文图。

## 边界表达

Boundary 被压缩到 VI-D 末尾，避免压过主结果。保留以下边界：

- packet outcome 不足；
- traffic event implementation check 不是正式 packet-loss experiment；
- AS-MAC / AB-MAC 不是当前 matched baseline；
- WOA mismatch labels 是 timing-replay grouping，不是完整 WOA robustness matrix；
- runtime 是 scheduler computation time。

## 可复现文件

- `fig1_source.csv`
- `fig2_source.csv`
- `fig3_source.csv`
- `fig4_source.csv`
- `fig5_source.csv`
- `fig6_source.csv`
- `woa_mismatch_timing_summary.csv`
- `final_figure_manifest.md`
