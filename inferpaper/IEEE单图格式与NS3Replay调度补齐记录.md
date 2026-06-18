# IEEE单图格式与NS3Replay调度补齐记录

日期：2026-06-18

## 1. 图表理解修正

上一轮把 AS-MAC/ABMAC 风格误解成需要 n×m 多子图拼接。本轮已纠正：当前论文图先按“单图”输出，每个文件只包含一个 boxed axis。图内采用 IEEE 论文常见风格：Times 字体、小字号、轴内 legend、线型/marker 区分方法、白底、细轴线、无 dashboard 式标题。

旧的 `paper_figures_asmac/` 多子图草稿仅保留用于追溯，不再作为当前推荐插图目录。

## 2. 新增单图版脚本与输出

新增脚本：

```powershell
python experiments\rc_mac_closed_loop\make_ieee_single_figures.py
```

输出目录：

```text
experiments/rc_mac_closed_loop/results/paper_figures_ieee_single/
```

生成的单图 SVG/PDF：

- `fig_ieee_collision_rate_residual_model.svg` / `.pdf`
- `fig_ieee_packet_delay_residual_model.svg` / `.pdf`
- `fig_ieee_runtime_node_number.svg` / `.pdf`
- `fig_ieee_packet_delay_node_number.svg` / `.pdf`
- `fig_ieee_ns3_replay_residual_tail.svg` / `.pdf`
- `fig_ieee_ns3_replay_snr.svg` / `.pdf`
- `fig_ieee_ns3_scheduler_collision_rate.svg` / `.pdf`
- `fig_ieee_ns3_scheduler_packet_delay.svg` / `.pdf`
- `fig_ieee_ns3_traffic_event_counts.svg` / `.pdf`
- `ieee_single_source_values.csv`
- `figure_manifest.md`

校验：

- 9 个 SVG 均 XML valid；
- Chrome DOM text-bound 检查 `outsideTexts=0`；
- 9 个 PDF 均已导出。

## 3. 新增NS3 replay调度比较实验

新增脚本：

```powershell
python experiments\rc_mac_closed_loop\run_ns3_replay_scheduler_comparison.py
```

输入：

```text
experiments/rc_mac_closed_loop/results/ns3_factory_replay/ns3_factory_replay_samples.csv
```

输出目录：

```text
experiments/rc_mac_closed_loop/results/ns3_replay_scheduler_comparison/
```

输出文件：

- `replay_samples_downsampled.csv`
- `cycle_metrics.csv`
- `summary.csv`
- `residual_characteristics_by_case.csv`
- `manifest.json`

执行规模：

- 输入场景：30 个 NS3Factory validation scenarios；
- validation cases：VAL-01 至 VAL-06；
- 抽样步长：30 s；
- downsampled replay samples：50,630；
- cycle metrics：16,800；
- summary rows：60；
- residual-characteristics rows：6；
- comparison：`same_frame` 与 `full_scheduler`；
- schemes：nominal、fixed guard、tail-only、covariance-only、full RC-MAC max-tail。

指标抽查：

- timing-collision mean range：0 到 0.03；
- frame-length mean range：13.0015 s 到 16.1085 s；
- mean-packet-delay mean range：7.1511 s 到 8.8597 s。

## 4. 当前实验边界

本轮已补齐“真实 NS3Factory timing residual replay 进入 same-frame / full-scheduler 调度比较”的链路。它比上一轮只做 residual/SNR/multipath 汇总更进一步，可以支撑真实 replay residual 下的 timing-collision 与 delay 对比图。

但 `D:\Desktop\NS3_Factory\results\rc_mac_validation\*_summary_events.json` 当前为空数组，因此仍不能声称已经获得真实 packet delivery/failure outcome。当前 `packet_failure_rate` 在 replay scheduler comparison 中保持为 0，并在 manifest 中明确记录。后续若要补齐 packet-failure claim，需要生成或导入非空 packet event trace。

## 5. 补充：NS3Factory traffic smoke事件链路

已新增并运行 traffic smoke runner：

```powershell
python experiments\rc_mac_closed_loop\run_ns3_factory_traffic_smoke.py --duration 120 --period-s 20 --packet-size 256 --mac aloha
```

输出目录：

```text
experiments/rc_mac_closed_loop/results/ns3_factory_replay/traffic_smoke/
```

关键产物：

- `rcmac_val_01_seed_2026061801_traffic_smoke_summary_events.json`
- `rcmac_val_01_seed_2026061801_traffic_smoke_summary.csv`
- `rcmac_val_01_seed_2026061801_traffic_smoke_summary_rays.json`
- `ns3_factory_traffic_smoke_manifest.json`
- `ns3_factory_traffic_smoke_event_summary.csv`

事件统计：

- event count：644；
- tx：172；
- rx：172；
- mac_backoff：28；
- route_drop：272；
- delivery ratio rx/tx：1.0。

这说明 NS3Factory 的 packet event 链路可以跑通。需要注意：这是复制 validation 场景后人工注入 CBR application 的 smoke run，不是完整正式 packet-loss 矩阵；正式 packet outcome 实验仍需把 application / routing / MAC 设置纳入全部 validation cases。
