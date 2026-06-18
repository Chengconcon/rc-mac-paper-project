# RC_FTM_PDM_experiment_reframed 改写说明

## 一、本轮为何重构实验章节

本轮任务不是新增方法，也不是扩展 Related Work，而是修正实验章节的证据层级。原 Section VI 已放入 validation-scale 数值结果，但这些结果尚不足以支撑完整 WOA-driven high-fidelity evaluation、seasonal/spatial/compound mismatch robustness、covariance superiority 或 tail-estimator superiority。因此新稿将 Section VI 改为 `Preliminary Validation and Main Evaluation Plan`，把已有结果降级为 preliminary validation，并把正式实验矩阵写清楚。

## 二、当前 validation results 的证据边界

当前 Table III、Fig. 2、Fig. 3 只支持以下初步结论：

- full RC-MAC 相比 nominal variable-slot timing 有 preliminary timing-collision reduction；
- reusable variable slots 相比 equal-slot 和 one-opportunity constrained variants 有初步 frame-length 优势；
- 当前 8-node mesh/cluster/chain validation 提供 feasibility sanity check。

它们不能直接证明 true WOA seasonal/spatial/compound mismatch robustness，也不能证明 covariance term 或 max-tail estimator 单独优于其他 guard 组件。

## 三、如何避免把 preliminary validation 包装成 final WOA result

新稿中删除了 validation table 里的 misleading labels，将原 aligned / seasonal family / spatial family / compound family 改为 `VAL-M2K-A`、`VAL-M2K-B`、`VAL-M5K`、`VAL-C5K`、`VAL-CH2K`、`VAL-CH4K`。Fig. 2 和 Fig. 3 也改用带 `_reframed` 后缀的中性标签 SVG 副本。

Abstract、Introduction contribution 4、Conclusion 均同步降调为：当前已有 validation-scale results，完整 WOA mismatch matrix 是主高保真实验路径，尚需生成并补齐。

## 四、四组正式实验设计

1. **Mechanism validation**：使用 independent Gaussian、positively correlated、negatively correlated、bursty positive、single-outlier、heavy-tailed residual models，比较 nominal、fixed guard、link-level、tail-only、covariance-only、full RC-MAC 以及 max-tail / percentile-tail / hybrid-tail。
2. **WOA replay validation**：生成 aligned WOA replay、Seasonal SSP Mismatch、Spatial SSP Mismatch、Compound Acoustic Mismatch 四类真实 WOA/Bellhop trace。
3. **Scheduling-structure ablation**：比较 proposed reusable variable-slot、equal-slot constrained、one-opportunity constrained、nominal variable-slot、fixed-guard variable-slot。
4. **Scalability and runtime**：扫描 $N=\{4,6,8,12\}$、topology、traffic load、candidate count 和 residual window length，报告 runtime、infeasible-frame ratio、frame length、update interval、packet delay、timing-collision rate 和 selected objective。

## 五、timing collision 与 packet failure 的区分

新稿将主 timing 指标写为 timing-collision rate，定义为 receiver-side arrival overlap 或 arrival-separation violation。packet failure / delivery failure rate 另行定义为 NS-3 packet outcome，可能受 SNR、path loss、packet loss、NLOS 等因素影响，不与 timing collision 混用。

## 六、Table II misleading labels 的处理

Table II 只保留 neutral validation labels，不再把 validation cases 写成真实 seasonal/spatial/compound mismatch。正式 WOA mismatch replay 在 Section VI-E 中作为下一步主实验设计单独说明。

## 七、同步降调位置

- Abstract：从“完整 performance evaluation 已完成”的口吻改为“evaluation framework is organized around WOA-driven replay”。
- Introduction contribution 4：改为 workflow + validation-scale results + required WOA mismatch matrix。
- Conclusion：改为 preliminary evidence + WOA mismatch matrix remains next step。

## 八、保持不变的方法部分

本轮未改 reusable variable-slot periodic TDMA、residual-centered delay、historical timing-observation residual、max-tail default、percentile/hybrid ablation、empirical covariance formula、fallback guard、cyclic two-direction constraints、RC-FTM、RC-PDM、independent control overhead 和 WOA-only 路线。

## 九、References 修复

主文 References 从 [1]-[33] 补齐到 [36]。新增 [34]-[36] 为 NOAA/NCEI WOA23 product、WOA23 Temperature Volume 1、WOA23 Salinity Volume 2。未恢复 Argo、SUNSET、Aqua-Sim、Aqua-Psim 或 real-sea MAC comparison。

## 十、仍需作者补实验的问题

1. 是否已经能生成不同 annual / seasonal / monthly / grid-cell SSP 的 Bellhop trace。
2. first-arrival、strongest-arrival、modem-detected arrival 三种 timing observation 是否都要进入 sensitivity analysis。
3. formal mechanism validation 中 residual stress model 的参数范围是否由现有 trace 估计。
4. direct protocol-level comparison 是否要做，若做需先统一 AB-MAC / AS-MAC / NSPP-MAC 的拓扑、业务和信息假设。
5. scalability matrix 是否先做到 $N=12$，还是先完成 $N=4,6,8$ 的多 seed 稳定性。
