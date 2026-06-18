# AS-MAC格式图表与NS3Factory正式实验记录

日期：2026-06-17

> 2026-06-18 修正：本文件中的 `paper_figures_asmac/` 多子图输出是上一轮误解用户需求后的草稿。当前推荐使用 `experiments/rc_mac_closed_loop/results/paper_figures_ieee_single/` 中的单图版 IEEE 风格图。

## 1. 本轮目标

本轮处理两个问题：

1. 旧实验结果图不符合 IEEE 论文视觉格式，需要参考 AS-MAC/ABMAC 的多子图、log 轴、内嵌图例、Times 字体和紧凑子图标注重画。
2. 接入 `D:\Desktop\NS3_Factory` 中已有 WOA23、Bellhop 和 NS-3 结果，继续推进正式实验，不能再停留在 synthetic WOA proxy。

## 2. 已新增脚本

- `experiments/rc_mac_closed_loop/make_asmac_style_figures.py`
  - 从 full controlled results 和 NS3Factory replay characteristics 生成 AS-MAC 风格 SVG。
  - 风格约束：Times New Roman / Times，小字号，白底，黑色细轴线，log y-axis，轴内 legend，子图编号置于每个 panel 下方。
- `experiments/rc_mac_closed_loop/import_ns3_factory_replay.py`
  - 只读扫描 `D:\Desktop\NS3_Factory\results\rc_mac_validation`。
  - 导出逐样本 residual、按场景汇总指标和资产 manifest。
- `experiments/rc_mac_closed_loop/run_ns3_factory_smoke.py`
  - 复制一个 NS3Factory validation scene 到 ASCII staging 路径运行，避免中文路径被 C++ argv 错误解码。
  - 原始 `NS3_Factory` 工程不被覆盖，结果复制回当前 MAC 项目。

## 3. 已执行命令

```powershell
python experiments\rc_mac_closed_loop\make_asmac_style_figures.py
python experiments\rc_mac_closed_loop\import_ns3_factory_replay.py
python D:\Desktop\NS3_Factory\tools\bellhop_runner.py --env-prefix D:\Desktop\NS3_Factory\data\bellhop\dimension5_18n150e_deep_env --output-json experiments\rc_mac_closed_loop\results\ns3_factory_replay\bellhop_dimension5_deep_env_arrivals_reparsed.json --output-grid experiments\rc_mac_closed_loop\results\ns3_factory_replay\bellhop_dimension5_deep_env_grid_reparsed.json
python experiments\rc_mac_closed_loop\run_ns3_factory_smoke.py --duration 120
```

另外用系统 Chrome/Playwright 将 AS-MAC 风格 SVG 导出为 PDF。

## 4. AS-MAC风格图表输出

目录：`experiments/rc_mac_closed_loop/results/paper_figures_asmac/`

- `fig_asmac_style_scalability_grid.svg`
- `fig_asmac_style_scalability_grid.pdf`
- `fig_asmac_style_mechanism_comparison.svg`
- `fig_asmac_style_mechanism_comparison.pdf`
- `fig_asmac_style_ns3_factory_replay.svg`
- `fig_asmac_style_ns3_factory_replay.pdf`
- `asmac_style_source_values.csv`

校验结果：

- 3 个 SVG 均通过 XML 解析。
- Chrome DOM 渲染检查：3 个 SVG 的 `outsideTexts` 均为 0。
- PDF 导出成功。
- Playwright 截图 API 在本机等待截图阶段超时，因此本轮没有保存 PNG 截图；SVG/PDF 文件本身已完成结构和 DOM 检查。

## 5. NS3Factory正式实验接入结果

导入目录：`experiments/rc_mac_closed_loop/results/ns3_factory_replay/`

- `ns3_factory_replay_samples.csv`
- `ns3_factory_replay_characteristics.csv`
- `ns3_factory_asset_manifest.json`
- `ns3_factory_replay_notes.md`
- `bellhop_dimension5_deep_env_arrivals_reparsed.json`
- `bellhop_dimension5_deep_env_grid_reparsed.json`
- `smoke_run/`

导入规模：

- NS3 validation scenarios：30
- link/time samples：1,494,830
- WOA23 NetCDF files：3
- Bellhop `.arr` files：5
- Bellhop arrivals JSON files：5
- Bellhop 重解析 arrival components：97,757

NS3 smoke：

- scene：`rcmac_val_01_seed_2026061801`
- duration：120 s
- node count：8
- edge count：28
- transmission model：Bellhop
- measurement engine：default_measurement_engine
- returncode：0
- copied summary：`experiments/rc_mac_closed_loop/results/ns3_factory_replay/smoke_run/rcmac_val_01_seed_2026061801_smoke_summary.csv`

## 6. 当前结论边界

本轮已经不再是 synthetic WOA proxy：真实 WOA/Bellhop/NS-3 归档结果已经导入，Bellhop `.arr` 已重解析，NS3Factory 可执行程序也完成 smoke run。

但当前正式 replay 图仍是 NS3Factory 既有 validation scenarios 的结果汇总，不等同于完成所有最终论文实验矩阵。后续若要写成最终 robustness claim，还需要在相同 AS-MAC 风格图模板下继续补齐：

- matched AS-MAC / ABMAC protocol baseline 或明确说明只做风格参考；
- packet-level failure / delivery outcome 与 timing collision 的分离统计；
- WOA aligned / seasonal / spatial / compound 四类 replay 下的 full scheduler comparison；
- same-frame timing comparison 与 full scheduler comparison 的成对图表。
