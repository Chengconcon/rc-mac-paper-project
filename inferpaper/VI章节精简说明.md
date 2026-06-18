# VI章节精简说明

## 一、为什么原 VI 小节过多

`experiment_reframed` 版本将 preliminary validation 与 main evaluation plan 区分开，这是正确方向。但 A-I 九个小节读起来像实验计划书，正式论文中会稀释主线，也容易让读者觉得实验尚未进入执行状态。因此本轮将 VI 收敛为四个小节，并把细碎计划合并到更像论文实验章节的结构中。

## 二、新 VI 四小节结构

`experiment_execution_ready` 版本采用：

1. **A. Experimental Setup**：场景、参数、WOA/Bellhop/NS-3 replay workflow、compared schemes、metrics、因果残差约束。
2. **B. Residual Characteristics**：先证明 residual trace 有结构，包括 bias、time series、autocorrelation、pairwise correlation、differential residual、tail / burst。
3. **C. Collision-Delay Performance and Ablations**：合并主性能、guard ablation、same-frame timing comparison、full scheduler comparison 和 variable-slot structure ablation。
4. **D. Scalability, Runtime, and Discussion**：合并 node/load/candidate/window sweep、runtime、validity boundary，以及 AB-MAC / AS-MAC 的锚点定位。

## 三、哪些内容被合并

- 原 A workflow、B setup、H metrics 合并到 Experimental Setup。
- 原 D mechanism validation、E WOA replay validation 的 residual-first 逻辑合并到 Residual Characteristics。
- 原 C preliminary results、F structure ablation 和 guard variants 合并到 Collision-Delay Performance and Ablations。
- 原 G scalability 和 I validity boundary 合并到 Scalability, Runtime, and Discussion。

## 四、哪些 preliminary 内容保留

保留 Table III 的 validation-scale 数字，但明确标注为 internal preliminary evidence。它只支持 full RC-MAC 相比 nominal timing 的初步 timing-collision reduction 和 reusable variable-slot 的初步 frame-length benefit，不支持 final WOA robustness、covariance superiority 或 tail superiority。

## 五、哪些图暂时移除

新 VI 中移除了当前 Fig. 1、Fig. 2、Fig. 3 的直接图像引用。它们保留在资源目录中作为 archived / preliminary 工程验证图，但不作为最终投稿图。正式实验完成后再统一重绘 TMC 风格图。

## 六、正式实验完成后如何回写

1. 将 Residual Characteristics 小节替换为真实 WOA mismatch residual 结果和控制 residual 诊断结果。
2. 将 Collision-Delay Performance and Ablations 小节补入 same-frame 和 full scheduler 两套结果。
3. 将 Scalability 小节补入节点数、候选帧数、window length 和 control overhead sweep。
4. 用新 paper-ready figures 替换当前 archived 图。
5. 保持 timing collision 与 packet failure 分离，不把 NS-3 packet loss 误写成 timing overlap。
