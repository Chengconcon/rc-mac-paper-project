## I. 引言

水下无线传感器网络（UWSNs）在海洋环境监测、资源勘探与水下目标探测等任务中发挥着关键作用。高精度的节点位置信息是网络数据有效处理的基础前提\[\]，直接决定了协同感知、编队控制与路由优化等上层功能的可靠性\[\]\[\]。然而，由于无线电信号在水下衰减严重，全球导航卫星系统（GNSS）无法直接应用于水下环境\[\]。长期以来，水下定位主要依赖预先部署的长/短基线（LBL/SBL）系统。随着任务场景逐渐向深远海拓展，特别是在隐蔽侦察、区域拒止与反潜对抗等高动态任务中，传统固定锚点架构暴露出部署周期长、迁移困难、单点失效即致全网瘫痪等致命缺陷。在此背景下，水下对等互定位（Peer-to-Peer Localization, P2PL）作为一种去中心化、高生存力的新范式应运而生：多个移动节点（如 UUV）仅凭相互间的声学测距约束，通过互定位算法维持网络的相对几何构型并实时推算各自轨迹\[\]。

Underwater wireless sensor networks (UWSNs) play a critical role in marine environmental monitoring, resource exploration, and many other applications. In such scenarios, accurate node localization is essential for effective data processing and directly determines the reliability of higher-level functions such as cooperative sensing, formation control, and routing optimization \[\]\[\]. Because radio signals suffer severe attenuation underwater, the Global Navigation Satellite System (GNSS) cannot be directly deployed in underwater environments \[\]. Traditionally, underwater localization relies on pre-deployed long/short baseline (LBL/SBL) systems. As missions increasingly expand into deep and distant seas—particularly high-mobility scenarios such as covert reconnaissance, anti-access/area-denial (A2/AD) operations, and anti-submarine warfare—fixed-anchor architectures expose fatal drawbacks: long deployment cycles, poor mobility, and catastrophic network failure upon anchor loss. Against this backdrop, Peer-to-Peer Localization (P2PL) has emerged as a decentralized, high-survivability paradigm: a network of mobile nodes (e.g., UUVs) maintains its relative geometric configuration and estimates individual trajectories solely through mutual acoustic ranging constraints \[\].

**Legacy English (v3):** Underwater wireless sensor networks (UWSNs) play a critical role in marine environmental monitoring, resource exploration, and many other applications. In such scenarios, accurate node localization is essential for effective data processing. Because radio signals suffer severe attenuation underwater, the Global Navigation Satellite System (GNSS) cannot be directly used in underwater environments. Although pre-deployed long-baseline and short-baseline systems can provide localization support, they become impractical in highly dynamic missions such as covert reconnaissance, anti-access/area-denial (A2/AD), and anti-submarine warfare, where mobile and rapidly deployable sensor platforms are required. In this context, using Unmanned Underwater Vehicles (UUVs) as mobile sensing nodes and localizing them through relative geometric constraints becomes a reasonable alternative.

---

当前水下无线传感器网络（UWSNs）中的定位方法大致可分为非测距（Range-free）与测距（Range-based）两大类\[\]。前者依赖网络连通性等粗粒度信息，实现成本低但精度有限\[\]\[\]\[\]；后者则依托接收信号强度（RSS）、到达角（AOA）或到达时间（TOA）等观测构建精细几何约束\[\]，其中 TOA 因在水声信道中具备良好距离分辨率而被广泛采用\[\]\[\]。然而，上述方法大多面向静态水声网络设计，未能充分挖掘移动节点的本体运动信息。UUV 搭载的惯性导航系统（INS）可持续提供高频的航位推算（Dead-Reckoning, DR）输出——这正是 P2PL 的关键机遇：利用节点间的水声测距约束校正 DR 累积漂移，同时以 DR 短时高稳定性填补 NLOS 造成的测量断链。这种"DR ＋ 互相定位"的异构信息闭环耦合机制，构成了高动态水下集群实现鲁棒导航的技术基石。

Existing localization methods for underwater sensor networks can be broadly classified as range-free or range-based \[\]. The former relies on coarse-grained connectivity information, offering low cost but limited accuracy \[\]\[\]\[\], while the latter exploits RSS, AOA, or TOA measurements to construct fine-grained geometric constraints \[\], among which TOA is favored for its superior range resolution in acoustic channels \[\]\[\]. However, these methods are largely designed for static networks and do not exploit the onboard motion information of mobile nodes. The inertial navigation systems (INS) carried by UUVs continuously supply high-rate Dead-Reckoning (DR) outputs—a key opportunity for P2PL: acoustic ranging constraints between nodes correct DR cumulative drift, while DR short-term stability bridges the measurement gaps caused by NLOS blockages. This closed-loop coupling of heterogeneous information—DR and mutual acoustic ranging—forms the technical cornerstone for robust navigation of high-mobility underwater swarms.

**Legacy English (v3):** Currently, nodes localization methods according to their relative geometric position can be broadly classified into range-free and range-based \[\].The former relies on connectivity of USNs, offering lower costs with limited accuracy \[\]\[\]\[\] while the latter uses received data of node including Received Signal Strength (RSS), Angle of Arrival (AOA), or Time of Arrival (TOA) \[\] and so on. Due to above methods are all mostly proposed according to UWSNs with fixed nodes thus its localization performance still need to be improved in UWSNs with its all nodes to be the UUV. Since Inertial Navigation Systems (INSs) carried in UUV can provide its continuous Dead-Reckoning (DR) information, it is intuitive that fusing UUV's DR and localization together may enhance the localization accuracy itself.

---

然而，现有移动节点定位方法在真实复杂水声环境中面临三重物理–信息失配，导致系统性失效。**失配一（物理模型）**：海水的温度与盐度梯度导致声速剖面（SSP）分层，声波沿非线性曲线路径传播；若强制采用等声速直线模型，将在观测方程中引入固有的系统性偏置\[\]。**失配二（环境干扰）**：障碍物遮挡引发严重的非视距（NLOS）传播，产生具有确定性正偏置的测距异常，致使标准高斯滤波器发散\[\]。**失配三（信息特性）**：水声带宽极窄、洋流干扰剧烈，声学测量高度稀疏且 DR 漂移严重\[\]\[\]；传统单步滤波机制缺乏多帧历史轨迹的联合约束，既无法精准隔离持续 NLOS 偏置，也无法有效桥接测量断链期，极易导致轨迹快速发散\[\]。

Existing mobile-node localization methods suffer from three categories of physical-information mismatch in realistic underwater environments, causing systematic failures. **Mismatch I (physical model)**: temperature and salinity gradients produce Sound Speed Profile (SSP) stratification, causing acoustic waves to travel along nonlinear curved paths; forcing a straight-line constant-speed model introduces inherent systematic bias into the observation equations \[\]. **Mismatch II (environmental interference)**: obstacle occlusions induce severe Non-Line-of-Sight (NLOS) propagation with deterministic positive range bias, causing standard Gaussian filters to diverge \[\]. **Mismatch III (information characteristics)**: extremely narrow acoustic bandwidth and strong ocean-current disturbances lead to highly sparse measurements and heavy DR drift \[\]\[\]; single-step filtering lacks the joint multi-frame historical constraint needed to isolate persistent NLOS bias or bridge measurement outages, causing rapid trajectory divergence \[\].

**Legacy English (v3):** Although lots of UUV localization methods with DR-Aided have been proposed, their performance is still unstable in complex underwater environments. These unstable performances are stemmed from three factors. The one is the Sound Speed Profile (SSP) stratification induced by pressure and temperature gradients at varying ocean depths, making sound waves propagate along nonlinear ray paths rather than straight-line ray path used in some traditional methods. The second one is the severe NLOS propagation induced by environmental interferences, for example navigating complex terrains or physical obstacle occlusions, leading traditional Gaussian filtering algorithms to diverging. The last one is the DR unreliable induced by narrow acoustic bandwidth and ocean current disturbances, resulting in sparse measurements and accumulating drift. One can find that second factors mainly caused by single-step predictions missing related to localization filter of UUV, while last factors are mainly caused by error of single-step predictions related to localization filter of UUV. Thus, introducing multi-step predictions framework which work well in Unmanned aerial vehicle area maybe an optional to handle above factors. Moreover, embedding SSP stratification which is more suitable for underwater sound field environments in those framework may further enhance the localization accuracy of UUV definitely.

---

受此分析驱动，本文提出一种面向复杂水声环境的 P2PL 统一框架，将非线性 SSP 射线声程物理模型、显式非负偏置稀疏建模与移动视界估计（MHE）三项代价滑窗融合为一体。针对该联合优化问题的高度非凸性，我们直接从声线映射函数的二阶泰勒展开出发，将其局部 Hessian 的最大正特征值与最小负特征值幅值作为曲率界，构造非线性量测函数的凸二次上包络与凹二次下包络，并借助 epigraph 变换与旋转 SOC 标准化，将每轮迭代的原始非凸子问题无损重构为标准序列 SOCP，形成基于 Hessian 特征值上下界的 SOCP-MHE 求解框架。

Motivated by the above analysis, this paper proposes a unified P2PL framework for complex underwater acoustic environments, integrating a nonlinear SSP ray-length physical observation model, explicit nonnegative sparse bias modeling, and a Moving Horizon Estimation (MHE) three-term sliding-window cost. To address the intrinsic non-convexity of the joint optimization, we start directly from a second-order Taylor expansion of the ray-length mapping, using the largest positive eigenvalue and the magnitude of the most negative eigenvalue of the local Hessian as curvature bounds to construct convex quadratic upper and concave quadratic lower envelopes of the nonlinear measurement function. Combined with epigraph reformulation and rotated second-order cone normalization, each iterative sub-problem is losslessly reduced to a standard sequential SOCP, yielding an SOCP-MHE solver based on Hessian eigenvalue bounds.

**Legacy English (v3):** Inspired by the above observations, we propose a novel Peer-to-Peer UUV Localization (P2PL) framework that unifies nonlinear SSP ray-length sensing, explicit positive-bias modeling, and moving-horizon trajectory reconstruction. Specifically, the localization objective contains three coupled components: an arrival term linking the current window to the inherited prior, a process term enforcing multi-step kinematic consistency, and a robust measurement term equipped with nonnegative auxiliary bias variables to capture the positive NLOS/multipath distortion together with its temporal sparsity. Since the measurement term jointly embeds nonlinear ray bending and explicit bias variables, the resulting optimization problem is intrinsically non-convex. Rather than collapsing the observation model to a purely first-order tangent plane, we start from a second-order local expansion and use the largest and smallest eigenvalues of the local Hessian to construct quadratic upper and lower bounds, leading to an SOCP-MHE solver with Hessian eigenvalue bounds.

### A. 贡献

本文的主要贡献总结如下：

1\) **提出了面向复杂水声环境的 P2PL-MHE 统一建模框架。** 针对三重物理–信息失配：引入非线性 SSP 射线声程模型弃用直线等声速假设，以 MHE 三项代价滑窗——到达代价、过程代价与鲁棒量测代价——联合优化，从闭环系统角度同步实现无锚漂移抑制、DR 运动学锚定与 NLOS 偏置分离，将三重失配的修正纳入统一目标函数。

2\) **构建了显式非负偏置 + L1 稀疏惩罚的鲁棒量测代价。** 针对水下多径必然引起的正向偏置问题，在量测代价中引入非负辅助变量 $b_{ij,t}\ge0$ 显式吸收 NLOS 正偏置，并结合 L1 正则化项 $\lambda b_{ij,t}$ 精确刻画偏置在时域中阵发出现的强稀疏特性；L1 次梯度门限机制使算法对微小高斯噪声钝化、对大幅 NLOS 异常敏锐，无需先验分类即可完成偏置的自动分离与重构。

3\) **设计了基于 Hessian 特征值界的三步序列 SOCP 凸化算法。** 在局部工作点直接提取 Hessian 的最大正特征值 $\lambda^+$ 与最小负特征值幅值 $\lambda^-$，构造非线性量测函数的二次上下包络，保留主导二阶曲率信息同时避免完整谱分解的额外复杂度；随后经 epigraph 变换与辅助松弛变量 $s_{ij,t}$，将每一迭代子问题规范化为标准旋转 SOC，形成可高效求解的序列 SOCP（式 (24)）。

The main contributions of this paper are summarized as follows:

1\) **We propose a unified P2PL-MHE modeling framework for complex underwater acoustic environments.** To address the three-fold physical-information mismatch, we incorporate a nonlinear SSP ray-length observation model to replace the straight-line constant-speed assumption, and jointly optimize three cost terms within an MHE sliding window—arrival, process, and robust measurement costs. This closed-loop formulation simultaneously achieves anchor-free drift suppression, DR kinematic anchoring, and NLOS bias separation, integrating the correction of all three mismatches into a single unified objective.

2\) **We construct a robust measurement cost with explicit nonnegative bias variables and L1 sparse regularization.** To handle the positive range bias inevitably induced by underwater multipath, we introduce a nonnegative auxiliary variable $b_{ij,t}\ge0$ to explicitly absorb NLOS bias, coupled with an L1 regularization term $\lambda b_{ij,t}$ that accurately captures the temporally bursty sparsity of the bias. The L1 subgradient thresholding mechanism desensitizes the algorithm to small Gaussian noise while remaining sensitive to large NLOS anomalies, achieving automatic bias separation and reconstruction without prior channel classification.

3\) **We design a three-step sequential SOCP convexification algorithm based on Hessian eigenvalue bounds.** At each local working point, we extract the largest positive eigenvalue $\lambda^+$ and the magnitude of the most negative eigenvalue $\lambda^-$ of the Hessian to construct quadratic upper and lower envelopes of the nonlinear measurement function, retaining dominant second-order curvature information while avoiding full spectral decomposition. Combined with epigraph reformulation and a per-edge auxiliary slack variable $s_{ij,t}$, each iterative sub-problem is normalized into a standard rotated second-order cone, forming a sequence of efficiently solvable SOCP subproblems (Eq. (24)).

**Legacy English (v3) — Contributions:**

1\) We propose a novel Peer to Peer UUV Localization (P2PL) framework in which nonlinear ray-length sound field are employed. Moreover, error between position estimation of UUV and its measurement value, mean square error between position estimation of UUV and its multi-step predictions, and positive ray-length measurement bias induced by multi-path of underwater are all involved in proposed framework.

2\) In proposed framework, a positive ray-length measurement bias induced by multi-path channel of underwater is considered and a L1-norm penalty is also employed to constraint the time sparsity of NLOS in the entire measurement window, leading to high localization accuracy of UUV.

3) We develop an efficient iterative algorithm based on Hessian eigenvalue bounds for the highly non-convex ray-length localization problem. By extracting the largest positive eigenvalue and the magnitude of the most negative eigenvalue of the local Hessian, we build quadratic upper and lower bounds that retain the dominant second-order curvature information while avoiding the complexity of a full-spectrum treatment. Combined with epigraph reformulation and second-order cone constraints, the original non-convex problem is converted into a sequence of efficiently solvable SOCP subproblems.

### B. 文章组织

本文剩余部分结构如下：第三节建立水下对等互定位系统模型，推导非线性 SSP 射线声程观测方程；第四节构建含显式 NLOS 偏置的 MHE 联合优化目标，并推导基于 Hessian 特征值界的 SOCP-MHE 迭代算法；第五节通过多场景蒙特卡洛仿真验证所提方法的优越性与鲁棒性；第六节总结全文并展望未来研究方向。

The remainder of this paper is organized as follows. Section III establishes the peer-to-peer underwater localization system model and derives the nonlinear SSP ray-length observation equations. Section IV formulates the MHE joint optimization objective with explicit NLOS bias variables and derives the SOCP-MHE iterative algorithm based on Hessian eigenvalue bounds. Section V validates the superiority and robustness of the proposed method through multi-scenario Monte Carlo simulations. Section VI concludes the paper and outlines future research directions.

**Legacy English (v3):** The remainder of this paper is organized as follows. Section III introduces the peer-to-peer underwater localization model together with the nonlinear SSP ray-length observation mechanism. Section IV formulates the MHE objective with explicit NLOS bias variables and then derives the SOCP-MHE algorithm based on Hessian eigenvalue bounds. Section V validates the superiority and robustness of the proposed method through multi-metric simulations under complex acoustic scenarios. Finally, Section VI concludes the paper and discusses future work.

## II. 相关工作

水下节点定位的研究核心是在 GNSS 受限的环境下，高效融合网络几何约束与节点运动信息。早期工作大多假设网络中存在可信的固定锚点，通过引入信息冗余与几何拓扑提升定位精度。基于滤波的经典估计方法因其计算效率高、实现简单而率先被广泛研究：Huang 等人\[\]提出了适用于噪声协方差未知场景的自适应扩展卡尔曼滤波（EKF）定位方法；赵等人\[\]将联邦学习框架与 EKF 相结合，实现了多 UUV 协作系统的高精度实时定位；Xu 等人\[\]则从队形可观测性角度揭示了编队几何结构对定位精度的内在影响。然而，上述工作均基于理想 LOS 信道假设，难以应对真实水声环境中不可避免的 NLOS 传播。

The fundamental challenge of underwater node localization is to efficiently fuse network geometric constraints with node motion information in GNSS-denied environments. Early studies mostly assumed the existence of reliable fixed anchors and improved localization accuracy through information redundancy and geometric topology. Classic filter-based methods were among the first to be widely investigated due to their computational efficiency: Huang et al. \[\] proposed an adaptive EKF method capable of maintaining accuracy under unknown noise covariance; Zhao et al. \[\] combined federated learning with EKF to achieve high-precision real-time localization in multi-UUV cooperative systems; Xu et al. \[\] analyzed how formation geometry affects observability and thus localization accuracy. However, these works all rely on ideal LOS channel assumptions and therefore struggle to handle the inevitable NLOS propagation in realistic underwater acoustic environments.

**Legacy English (v3):** The core of Peer to Peer UUV Localization is that given all UUVs motion equations, one can employ UUV with known location to localize that UUV with unknown location. Early studies have revealed that employing information redundancy and geometric topology of UWSN with anchor node, one can improve localization accuracy of UUV. Huang et al. \[\] proposed an adaptive Extended Kalman Filter (EKF) localization method that achieve good localization accuracy even the noise covariance matrix unknown. Zhao et al. \[\] designed a federated learning framework suitable for multi-UUV cooperative systems, in which EKF algorithm is embedded to achieve high-precision real-time underwater localization. Xu et al. \[\] explored the relationship between localization accuracy of UUV and its formation geometric topology. Due to these works are mostly based on ideal LOS channel assumptions, thus hard to extend the scenes with lots of NLOS channel.

---

在实际复杂海域中，NLOS 传播是引发定位性能退化的主要干扰源\[\]。现有 NLOS 缓解方法主要沿两条路线展开：**识别–剔除路线**通过统计检验或残差门限识别 NLOS 量测并将其丢弃，仅利用剩余 LOS 数据求解\[\]\[\]\[\]，但在稀疏连接的水声网络中极易导致约束不足进而定位失败；**鲁棒估计路线**则保留所有量测并通过调整观测权重抑制 NLOS 影响：赵等人\[\]利用改进卡尔曼滤波器降低 NLOS 量测的权重；Hammes 等人\[\]引入基于 Huber 损失的自适应滤波器；Ghari 等人\[\]采用最大相关熵准则（MCC）通过核函数度量 LOS / NLOS 距离间的相似度进行位置估计；Geng 等人\[\]将高斯混合模型（GMM）嵌入贝叶斯框架完成 TOA 定位。值得特别指出的是：上述单步滤波器本质上依赖当前或前一时刻状态预测的准确性，在遭遇强洋流或通信断链时缺乏多帧历史信息的联合约束与交叉验证，既无法精准隔离持续 NLOS 偏置，也无法桥接长时测量空白，极易引发系统发散。

In realistic complex ocean environments, NLOS propagation is the dominant source of localization performance degradation \[\]. Existing NLOS mitigation approaches follow two main lines: **identify-and-discard** methods use statistical tests or residual thresholds to detect and remove NLOS measurements, relying solely on the remaining LOS data \[\]\[\]\[\]; however, in sparsely connected underwater acoustic networks, this approach easily leads to under-determined systems and localization failure. **Robust estimation** methods retain all measurements and suppress NLOS influence through adaptive weighting: Zhao et al. \[\] used an improved Kalman filter to down-weight NLOS measurements; Hammes et al. \[\] introduced a Huber-loss-based adaptive filter; Ghari et al. \[\] applied the Maximum Correntropy Criterion (MCC) to measure LOS/NLOS distance similarity via a kernel function; Geng et al. \[\] embedded a Gaussian Mixture Model (GMM) into a Bayesian framework for TOA-based localization. Crucially, all these single-step estimators fundamentally rely on the accuracy of the current or immediately preceding state prediction. Under strong ocean currents or communication outages, they lack the multi-frame joint constraint and cross-validation needed to either precisely isolate sustained NLOS bias or bridge extended measurement gaps, making system divergence highly likely.

**Legacy English (v3):** Lots of methods related to UUV localization in complex ocean environment with NLOS propagation are proposed now. Those methods are roughly classified two categories. The one is that identifies NLOS measurements firstly and then discards it, relying only LOS channel data to localize UUV. Due to effect induced by the undercurrent and reef, the LOS channel may occur on and off in real ocean environment, which makes this method suffer poor localization accuracy. The other one is that employs a new localization model in which LOS channel data is embedded with the high weight while NLOS channel data is embedded with the light weight. For example, Zhao et al. \[\] mitigated the impact induced by NLOS channel data by using an improved Kalman filter. Hammes et al. \[\] introduced an adaptive filter based on the Huber method to handle NLOS issues. Ghari et al. \[\] employed the statistic similarities on UUV position between the LOS channel data and NLOS channel data to suppress the unfavorable effect induced by NLOS channel data, leading to high accuracy UUV position estimation. Geng et al. \[\] embedded Gaussian Mixture Model (GMM) model into UUV localization framework and proposed a UUV localization method based on TOA. The above works have in common that single-step filtering estimators is employed to amend the measurements, thus those method's performance heavily rely on the accuracy of the current or immediately preceding state prediction, while strong ocean currents or possessing only low-precision inertial navigation may deteriorate the performance of single-step filtering estimators, reducing the accuracy of those methods in return.

---

此外，水下声速分层引起的声线弯曲是另一重要误差来源。在等梯度 SSP 条件下，实际声波沿圆弧路径传播，基于 TOA 的量测值对应的是弧长路径而非欧氏直线距离\[\]\[\]；若忽略这一物理效应而沿用线性声场模型，会在观测方程中引入固有系统性偏置，并随着动态估计过程的推进逐步累积，最终导致定位发散\[\]\[\]。因此，如何在动态 P2PL 框架中精确嵌入非线性射线声程模型并同步抑制 NLOS 偏置，是本文所要解决的核心问题。

In addition to NLOS interference, sound ray bending induced by underwater SSP stratification is another critical error source. Under an iso-gradient SSP, acoustic waves propagate along circular arc paths, so TOA-based measurements correspond to arc-length path lengths rather than Euclidean distances \[\]\[\]. Ignoring this physical effect and using a linear sound-field model introduces inherent systematic bias into the observation equations; this bias accumulates progressively during dynamic estimation, ultimately causing localization divergence \[\]\[\]. Therefore, accurately embedding a nonlinear ray-length model within a dynamic P2PL framework while simultaneously suppressing NLOS bias is the core problem addressed in this paper.

**Legacy English (v3):** In addition, sound ray bending induced by underwater sound speed stratification is the another factor may deteriorate the performance of UUV localization due to traditional UUV localization model more constructed on linear sound field instead of nonlinear sound field. For example, TOA measurements correspond to the curved path length (Raylength) rather than the Euclidean distance \[\]\[\]. Ignoring those mismatch tends to introduce inherent systemic biases into the observation equations, moreover, those systemic biases may gradually accumulate with dynamic UUV position estimation, lead to localization divergence \[\]\[\].

## III. System Model and Problem Formulation

在上述 UWSNs 应用场景中，由于 GNSS 受限且缺乏预配置的绝对参考锚点，UUV 若仅凭自身惯性导航系统（INS）进行航位推算（DR），位置误差将随时间无界积累。为抑制这一累积漂移，本文考虑由 $M$ 个移动节点（UUV）组成的对等网络，索引为 $i \in \{1,\ldots,M\}$，以离散时间步 $t$ 运行。网络拓扑由无向图 $\mathcal{G}_{t} = (\mathcal{V}, \mathcal{E}_{t})$ 描述，其中 $\mathcal{V} = \{1,\ldots,M\}$ 为节点集合，$\mathcal{E}_{t}$ 为 $t$ 时刻的声学测量边集。每个 UUV 的深度 $z_{i,t}$ 可由深度传感器直接获取，而二维水平坐标 $\mathbf{p}_{i,t}$ 需借助节点间的声学量测进行协同估计。将全部节点坐标堆叠为全局状态向量可得式 (1)；结合各 UUV 搭载的 INS 提供的 DR 运动学信息，可建立如式 (2)–(3) 所示的全局运动学方程。

In the considered underwater sensor network, UUVs operating without GNSS or pre-deployed absolute anchors suffer unbounded position error accumulation if relying solely on their onboard INS for Dead-Reckoning (DR). To suppress this cumulative drift, we consider a peer network of $M$ mobile UUVs indexed by $i \in \{1,\ldots,M\}$ running at discrete time step $t$. The network topology is described by an undirected graph $\mathcal{G}_{t} = (\mathcal{V}, \mathcal{E}_{t})$, where $\mathcal{V} = \{1,\ldots,M\}$ is the node set and $\mathcal{E}_{t}$ denotes the set of acoustic measurement edges at time $t$. Each UUV's depth $z_{i,t}$ is directly obtained from onboard depth sensors, while the two-dimensional horizontal coordinate $\mathbf{p}_{i,t}$ must be cooperatively estimated from inter-node acoustic measurements. Stacking all node coordinates into a global state vector yields Eq. (1); combining the DR kinematic information supplied by each UUV's onboard INS gives the global kinematic equation in Eqs. (2)–(3).

**Legacy English (v3):** Consider $M$ mobile nodes (UUVs) indexed by $i \in \left\{ 1,\ldots,M \right\}$, operating at a generic discrete time step $t$. The network topology of those UUVs is represented by an undirected graph $\mathcal{G}_{t} = \left( \mathcal{V,}\mathcal{E}_{t} \right)$. Here, $\mathcal{V =}\left\{ 1,\ldots,M \right\}$ is the set of mobile nodes, and $\mathcal{E}_{t}$ is the set of available measurement edges among the UUVs at the current time $t$. Given the $i$-th UUV, its depth $z_{i,t}$ can be obtained directly by depth sensors, while its two-dimensional horizontal coordinate $\mathbf{p}_{i,t}$ needs to be estimated using the measurements from other UUVs. By stacking the two-dimensional coordinates of all nodes into a global state vector, one can obtain:

$$
\mathbf{x}_{t} \triangleq \lbrack \mathbf{p}_{1,t}^{\mathsf{T}},\ldots,\mathbf{p}_{M,t}^{\mathsf{T}}\rbrack^{\mathsf{T}} \in \mathbb{R}^{2M}.\quad\ (1)
$$

In addition, one can employ the inertial navigation information of each UUV to model its kinematic equation, which can be described as:

$$
\mathbf{p}_{i,t} = \mathbf{p}_{i,t - 1} + \mathbf{v}_{i,t - 1}\Delta t + \mathbf{w}_{i,t - 1},\quad\quad \mathbf{w}_{i,t - 1} \sim \mathcal{N}\left( \mathbf{0},\mathbf{Q}_{i} \right).\quad(2)
$$

Where $\Delta t$ is the sampling period and $\mathbf{v}_{i,t - 1}$ is the $i$-th UUV's velocity at $(t - 1)$-th time. Let $\mathbf{u}_{t - 1} = \left\lbrack \mathbf{v}_{1,t - 1}\Delta t;\ldots;\mathbf{v}_{M,t - 1}\Delta t \right\rbrack\ $, the global kinematic description of all UUVs can be derived as:

$$
\mathbf{x}_{t} = \mathbf{x}_{t - 1} + \mathbf{u}_{t - 1} + \mathbf{w}_{t - 1},\quad\quad \mathbf{w}_{t - 1} \sim \mathcal{N}(\mathbf{0},\mathbf{Q}),\ \mathbf{Q} = \text{blkdiag}\left( \mathbf{Q}_{1},\ldots,\mathbf{Q}_{M} \right).\quad(3)
$$

![1770280174769](media/media/image1.png){width="3.3441404199475064in" height="1.687270341207349in"}

### B. 基于 SSP 的弧长观测模型

传统的等声速直线传播模型已无法满足真实海洋环境的定位精度需求。海水温压梯度导致声速剖面（SSP）分层，声波沿弯曲射线路径传播，基于 TOA 测量得到的实际传播声程（Ray-length）远大于收发节点间的欧氏距离。为消除此物理失配引入的固有偏置，本文引入基于等梯度 SSP 的非线性射线声程闭式模型替代直线假设，如图 1 所示。

The conventional constant-speed straight-line propagation model can no longer satisfy the localization accuracy requirements of realistic ocean environments. Temperature and pressure gradients in seawater induce Sound Speed Profile (SSP) stratification, causing acoustic waves to propagate along curved ray paths; consequently, the actual ray-length measured via TOA substantially exceeds the Euclidean distance between transmitter and receiver. To eliminate the inherent bias introduced by this physical mismatch, we adopt a closed-form nonlinear ray-length model under the iso-gradient SSP, replacing the straight-line assumption (see Fig. 1).

**Legacy English (v3):** To capture the bending propagation of sound waves underwater, we employ a nonlinear ray-length sound-field model to describe the UUV observation equation.

---

![图 1 声线弧长模型](media/media/image2.png){alt="1770280129405" width="3.112924321959755in" height="1.738682195975503in"}

Specifically, under the iso-gradient SSP model, the sound speed $c(z)$ varies linearly with depth $z$ as follows:

$$
c(z) = c_0 + \tau z,\quad\quad c_0 > 0.\quad(4)
$$

Where $c_0$ is the sound speed at the reference depth, and $\tau$ is the sound speed gradient. Based on Snell\'s law and acoustic ray geometry, we can derive a closed-form acoustic path length expression (5) between the $i$-th UUV and $j$-th UUV according to the nonlinear ray propagation of acoustic in underwater (see Appendix A for details).

$$
\ell_{ij,t} = \ell\left( \mathbf{p}_{i,t},z_{i,t},\mathbf{p}_{j,t},z_{j,t};\tau,c_0 \right) = \left| \frac{\left( c_0 + \tau z_{j,t} \right)\,\left( \vartheta_{j,ij,t} - \vartheta_{i,ij,t} \right)}{\tau \cos\left( \vartheta_{j,ij,t} \right)} \right|.\quad(5)
$$

Where the intermediate variables $\vartheta_{i,ij,t}\ $, $\vartheta_{j,ij,t}\ $are determined exclusively by the horizontal distance:

$$
r_{ij,t} \triangleq \parallel \mathbf{p}_{i,t} - \mathbf{p}_{j,t}\parallel _{2}.\quad(6)
$$

and depth $\ z_{j,t}$ , $z_{i,t}$:

$$
\vartheta_{i,ij,t} = \beta_{0,ij,t} - \alpha_{0,ij,t},\quad\quad\vartheta_{j,ij,t} = \beta_{0,ij,t} + \alpha_{0,ij,t}.\quad(7)
$$

$$
\beta_{0,ij,t} \triangleq \arctan\left( \frac{z_{j,t} - z_{i,t}}{r_{ij,t}} \right),\quad\quad\alpha_{0,ij,t} \triangleq \arctan\left( \frac{\tau\, r_{ij,t}}{2c_0 + \tau\left( z_{i,t} + z_{j,t} \right)} \right).\quad(8)
$$

In addition, due to the multi-path of underwater channel, the UUV true position may always fall behind its measured sequence, thus the measurement $y_{ij,t}$ between the $i$-th UUV and $j$-th UUV at time $t$ can be modeled as:

$$
y_{ij,t} = \ell_{ij,t} + b_{ij,t} + v_{ij,t},\quad\quad v_{ij,t} \sim \mathcal{N}\left( 0,\sigma^{2} \right).\quad(9)
$$

Where $b_{ij,t} \geq 0\ $represents the positive bias between the $i$-th UUV and $j$-th UUV induced by NLOS propagation channel.

### C. Problem Formulation

基于上述 SSP 非线性射线声程观测方程与 NLOS 正偏置特性，定位问题兼具高度非线性与时域稀疏双重挑战。为此，本文引入移动视界估计（MHE）框架，在滑动窗口 $[k_0, k]$ 内对所有节点的状态轨迹进行联合重构。完整目标函数由三项代价组成：到达代价、过程代价和量测代价。

The SSP-based nonlinear ray-length observation equation combined with the NLOS positive-bias characteristic presents a dual challenge of high nonlinearity and temporal sparsity. To address this, we introduce the Moving Horizon Estimation (MHE) framework, which jointly reconstructs all node state trajectories within a sliding window $[k_0, k]$. The complete objective function consists of three cost terms: an arrival cost, a process cost, and a measurement cost.

**Legacy English (v3):** Obviously, the measurement model incorporating nonlinear SSP ray-length and NLOS bias, which based on realistic ocean scenarios, makes the entire localization problem highly nonlinear and spatio-temporally sparse. To tackle this physical mismatch, we introduce the Moving Horizon Estimation (MHE) framework to reconstruct the state estimation process. Specifically, we formulate the joint UUV positions estimation as a nonlinear programming problem, in which its objective function consists of three cost items within a sliding window:

---

$$
J_{k}(\mathbf{X}) = \underbrace{\Psi\left( \mathbf{x}_{k_{0}} \right)}_{\text{Arrival Cost}} + \underbrace{\sum_{t = k_{0} + 1}^{k}L_{proc}\left( \mathbf{w}_{t - 1} \right)}_{\text{Process Cost}} + \underbrace{\sum_{t = k_{0}}^{k}L_{\text{meas},t}}_{\text{Measurement Cost}}\quad(10)
$$

其中，对任意向量 $\mathbf{e}$ 和对称正定矩阵 $\mathbf{W}$，本文记加权二次型范数为 $\lVert \mathbf{e} \rVert_{\mathbf{W}}^{2} \triangleq \mathbf{e}^{\mathsf{T}}\mathbf{W}\mathbf{e}$。

Here and in the sequel, for any vector $\mathbf{e}$ and any symmetric positive-definite matrix $\mathbf{W}$, we denote the weighted quadratic norm by $\lVert \mathbf{e} \rVert_{\mathbf{W}}^{2} \triangleq \mathbf{e}^{\mathsf{T}}\mathbf{W}\mathbf{e}$.

**到达代价（Arrival Cost）**：利用窗口内的最新量测信息回溯重估窗口起始时刻的节点位置，最小化重估值与上一窗口先验值之间的加权偏差，实现历史轨迹的回溯校正，从而抑制无锚条件下的全局累积漂移。

**Arrival Cost:** This term leverages the latest measurements within the window to retrospectively re-estimate node positions at the window's starting time, minimizing the weighted deviation between the re-estimated state and the prior inherited from the previous window. This backward correction suppresses global cumulative drift in the absence of absolute anchors.

**Legacy English (v3):** This item is designed to minimize the residual error between the position re-estimation of the UUV at the starting time of the current window and its historical prior value. By using the latest measurements to perform backward corrections, this item smoothly connects the new and historical state trajectories, aiming to suppress the global system drift induced by the absence of absolute anchors:

---

$$
\Psi\left( \mathbf{x}_{k_{0}} \right) = \parallel \mathbf{x}_{k_{0}} - \hat{\mathbf{x}}_{\text{anc}} \parallel^2_{\mathbf{P}_{0}^{- 1}}\quad(11)
$$

- 其中，$\mathbf{x}_{k_{0}}$为回溯重估的窗口起点估计值，$\hat{\mathbf{x}}_{\text{anc}}$ 为上一窗口的先验值，$\mathbf{P}_{0}$ 为对应的先验协方差矩阵。

  Where $\mathbf{x}_{k_{0}}\ $is the estimated position of starting point bounded via retro-correction, $\hat{\mathbf{x}}_{\text{anc}}\ $is the soft-prior value inherited from the marginalization of the previous window, and $\mathbf{P}_{0}\ $is the corresponding prior covariance matrix.

**过程代价（Process Cost）**：最小化当前优化轨迹与基于运动学方程推算的多步预测轨迹之间的加权偏差，利用 UUV 自身的强运动学约束，在声学通信稀疏或短时中断时维持状态演化的连续性与稳定性。

**Process Cost:** This term minimizes the weighted deviation between the optimized trajectory and the multi-step forward prediction derived from UUV kinematics. By exploiting the strong kinematic constraint inherent to UUV motion, it maintains the continuity and stability of state evolution even when acoustic communications are sparse or temporarily interrupted.

**Legacy English (v3):** This cost is designed to minimize the mean square error between the actual optimized estimation trajectory and the multi-step forward prediction trajectory based on UUV kinematics. By using the strong kinematic restriction of UUV itself, it maintains the continuity and stability of UUV motion trajectory even when acoustic communications are sparse and severe:

---

$$
L_{proc}\left( \mathbf{w}_{t - 1} \right) = \parallel \mathbf{x}_{t} - \mathbf{x}_{t - 1} - \mathbf{u}_{t - 1} \parallel^2_{\mathbf{Q}^{- 1}}\quad(12)
$$

其中，$\mathbf{x}_{t}$为当前优化时间步的状态估计，而$(\mathbf{x}_{t - 1} + \mathbf{u}_{t - 1})$为基于前一时刻状态与运动学驱动的前向轨迹预测值；$\mathbf{Q}$为过程噪声的协方差矩阵。

Where $\mathbf{x}_{t}$ is the UUV state estimation at the optimization step $t$, and $(\mathbf{x}_{t - 1} + \mathbf{u}_{t - 1})$ acts as the predictive trajectory derived from the state and kinematic input at the previous step $t - 1$; $\mathbf{Q}$ represents the process noise covariance matrix.

**量测代价（Measurement Cost）**：标准 MHE 框架通常采用 L-2 范数最小化量测残差，但平方损失对重尾异常值极度敏感，极易因个别剧烈 NLOS 偏差而引致状态估计的整体偏移。鉴于水声多径效应必然产生的正向偏置，本文设计了鲁棒的量测代价函数：以残差绝对值（L-1 范数）替代传统 L-2 范数以增强对重尾噪声的耐受性；同时，显式引入非负辅助变量 $b_{ij,t}\ge0$ 吸收 NLOS 正偏置，并结合 L-1 正则化项 $\lambda b_{ij,t}$ 精确刻画该偏置在时域中阵发出现的强稀疏物理特性。

**Measurement Cost:** Standard MHE frameworks typically employ the squared L-2 norm to minimize measurement residuals, but the quadratic loss is extremely sensitive to heavy-tailed outliers and can easily skew the entire state estimate due to a single severe NLOS anomaly. Given the inevitable positive bias produced by underwater multipath, we design a robust measurement cost: the absolute residual (L-1 norm) replaces the conventional L-2 norm to enhance tolerance to heavy-tailed noise. Concurrently, nonnegative auxiliary variables $b_{ij,t}\ge0$ are explicitly introduced to absorb the NLOS positive bias, coupled with an L-1 regularization term $\lambda b_{ij,t}$ that accurately captures the temporally bursty sparsity of the bias.

**Legacy English (v3):** Standard MHE frameworks typically utilize the squared L-2 norm (mean square error) to minimize the residuals between the estimated state and the authentic measurements. However, the squared loss functions are drastically sensitive to large residuals caused by outliers, easily skewing the state estimation to compensate for a single, severe Non-Line-of-Sight (NLOS) error. Considering the pronounced positive measurement bias inevitably induced by complex underwater acoustic multi-path effects, we formulate a robust measurement cost function. It deliberately exploits the absolute residual value (L-1 norm), which demonstrates superior robustness against heavy-tailed noises and ranging outliers, directly replacing the fragile L-2 norm. Concurrently, by explicitly introducing a sequence of non-negative auxiliary variables to absorb the deterministic positive bias induced by NLOS, along with an additional L-1 regularization term, the formulation accurately captures the strong physical sparsity of bias occurring sporadically in the temporal domain. This robust remodeling fundamentally bolsters the one-step localization accuracy amidst harsh hydro-acoustic environments:

---

$$
L_{\text{meas},t} = \sum_{(i,j) \in \mathcal{E}_{t}}^{}\left( \frac{1}{\sigma}\left| y_{ij,t} - \ell_{ij,t}\left( \mathbf{x}_{t} \right) - b_{ij,t} \right| + \lambda \cdot b_{ij,t} \right)\quad(13)
$$

其中，$\mathcal{E}_{t}$ 为 $t$ 时刻网络中存在声学测量的边集合；$y_{ij,t}$ 为节点间的 TOA 声程量测值；$\ell_{ij,t}(\mathbf{x}_{t})$ 为基于等梯度 SSP 模型由当前状态推导的理论弧长；$\sigma$ 为测距噪声标准差。该代价函数将观测总残差显式拆分为两部分：第一项为绝对值残差项，反映轨迹拟合误差；第二项通过非负辅助变量 $b_{ij,t}$ 对 NLOS 偏置进行显式建模，并以 L1 正则化刻画偏置的时域稀疏性。

Here, $\mathcal{E}_{t}$ is the set of active acoustic edges at time $t$; $y_{ij,t}$ is the TOA ray-length measurement between nodes; $\ell_{ij,t}(\mathbf{x}_{t})$ is the theoretical arc length derived from the current state based on the iso-gradient SSP model; $\sigma$ is the ranging noise standard deviation. The cost function explicitly decomposes the total observation residual into two parts: the first term is an absolute residual capturing trajectory fitting error, and the second explicitly models NLOS bias through a nonnegative auxiliary variable $b_{ij,t}$ with L1 regularization to enforce its temporal sparsity.

**Legacy English (v3):** Where $\mathcal{E}_{t}$ is the set of active acoustic edges; $y_{ij,t}$ represents the true TOA ray-length measurement; $\ell_{ij,t}\left( \mathbf{x}_{t} \right)$ stands for the theoretical arc length derived from the current node state based on the Isogradient SSP model; $\sigma$ corresponds to the standard deviation of range noise. Notably, this measurement cost explicitly decouples the total observation residual into two components. The first part is an absolute value term denoting the trajectory fitting residual, while the second part innovatively introduces a non-negative explicit auxiliary variable $b_{ij,t}$ to estimate the NLOS bias, utilizing an L-1 norm regularization term to characterize the time-domain sparsity of this bias.

---

综合上述三项代价，时刻 $k$ 的完整联合优化问题旨在利用滑窗 $[k_0, k]$ 内的信息，同时求解最优状态序列 $\mathbf{X} \triangleq \{ \mathbf{x}_{t}\}_{t = k_{0}}^{k}$ 与 NLOS 偏置序列 $\mathcal{B} \triangleq \{ b_{ij,t}\}_{(i,j)\in \mathcal{E}_{t},\ t = k_{0},\ldots,k}$，最小化如下目标函数：

Combining the above three cost terms, the complete joint optimization problem at time $k$ seeks the optimal state sequence $\mathbf{X} \triangleq \{ \mathbf{x}_{t}\}_{t = k_{0}}^{k}$ and the NLOS bias sequence $\mathcal{B} \triangleq \{ b_{ij,t}\}_{(i,j)\in \mathcal{E}_{t},\ t = k_{0},\ldots,k}$ within the sliding window $[k_0, k]$ by minimizing the following objective:

**Legacy English (v3):** By combining the above three cost terms over the sliding window, the complete joint optimization problem at time $k$ seeks the optimal UUV state sequence $\mathbf{X} \triangleq \{ \mathbf{x}_{t}\}_{t = k_{0}}^{k}$ and the corresponding collaborative NLOS bias sequence $\mathcal{B} \triangleq \{ b_{ij,t}\}_{(i,j)\in \mathcal{E}_{t},\ t = k_{0},\ldots,k}$ by minimizing the following objective function:

---

$$
\min_{\mathbf{X},\,\mathcal{B} \geq \mathbf{0}}\quad \parallel \mathbf{x}_{k_{0}} - \hat{\mathbf{x}}_{\text{anc}} \parallel^2_{\mathbf{P}_{0}^{- 1}} + \sum_{t = k_{0} + 1}^{k} \parallel \mathbf{x}_{t} - \mathbf{x}_{t - 1} - \mathbf{u}_{t - 1} \parallel^2_{\mathbf{Q}^{- 1}} + \sum_{t = k_{0}}^{k}{\sum_{(i,j) \in \mathcal{E}_{t}}^{}\left( \frac{1}{\sigma}\left| y_{ij,t} - \ell_{ij,t}\left( \mathbf{x}_{t} \right) - b_{ij,t} \right| + \lambda b_{ij,t} \right)}\quad(14)
$$

为了揭示联合优化问题 (14) 难以直接求解的根本原因，我们在任意局部工作点 $\bar{\mathbf{x}}_t$ 处对含声线弯曲物理效应的非线性映射 $\ell_{ij,t}(\mathbf{x}_t)$ 进行二阶泰勒展开：

To reveal the fundamental difficulty of directly solving the joint optimization problem (14), we perform a second-order Taylor expansion of the nonlinear ray-length mapping $\ell_{ij,t}(\mathbf{x}_t)$ at an arbitrary local working point $\bar{\mathbf{x}}_t$:

$$
\ell_{ij,t}(\mathbf{x}_{t}) = \ell_{ij,t}(\bar{\mathbf{x}}_{t}) + \nabla_{\mathbf{x}_{t}}\ell_{ij,t}(\bar{\mathbf{x}}_{t})^{\mathsf{T}}(\mathbf{x}_{t} - \bar{\mathbf{x}}_{t}) + \frac{1}{2}(\mathbf{x}_{t} - \bar{\mathbf{x}}_{t})^{\mathsf{T}}\nabla^{2}_{\mathbf{x}_{t}}\ell_{ij,t}(\bar{\mathbf{x}}_{t})(\mathbf{x}_{t} - \bar{\mathbf{x}}_{t}) + \mathcal{O}(\| \mathbf{x}_t - \bar{\mathbf{x}}_t\| ^3)\quad(15)
$$

显然，声程模型式 (5)-(8) 中复杂的三角函数嵌套使得目标函数高度非凸，再叠加绝对值惩罚项，整个优化问题充满局部极小值，传统梯度法或牛顿法极易陷入收敛死锁。

The nested trigonometric functions in the ray-length model (5)–(8) render the objective highly non-convex. Combined with the absolute-value penalty, the overall problem is filled with local minima, making conventional gradient or Newton methods susceptible to convergence deadlocks.

**Legacy English (v3):** Obviously, the nested trigonometric functions in the ray-length models (5)-(8) cause the objective to be highly non-convex. Coupled with the absolute value penalty, the overall problem is filled with local minima, making traditional gradient or Newton methods easily fall into convergence deadlocks.

---

## IV. PROPOSED METHOD

如前文分析，非线性声程映射与绝对值操作使得联合优化问题 (14) 高度非凸。为此，本节提出基于 Hessian 特征值界的 SOCP-MHE 三步求解方法：第一步，利用 Epigraph 变换将不可微目标函数转化为等价的光滑线性目标加约束模型；第二步，提取局部 Hessian 的特征值上下界，为非线性量测函数构造二次凸/凹包络；第三步，引入辅助松弛变量将二次包络规范化为标准 SOCP，实现可在滑窗内高效求解的序贯迭代。

As analyzed above, the nonlinear ray-length mapping combined with the absolute-value operator renders the joint optimization problem (14) highly non-convex. To this end, we propose a three-step SOCP-MHE solver based on Hessian eigenvalue bounds. Step 1 employs epigraph reformulation to convert the non-differentiable objective into an equivalent smooth linear objective with constraints. Step 2 extracts the eigenvalue bounds of the local Hessian to construct convex/concave quadratic envelopes for the nonlinear measurement function. Step 3 introduces auxiliary slack variables to normalize the quadratic envelopes into standard SOCP form, enabling efficient sequential iteration within the sliding window.

**Legacy English (v3):** Obviously, the nonlinear ray-length mapping and absolute value operator make the joint optimization problem (14) highly non-convex. To solve this problem, we propose a MHE solver based on Hessian eigenvalue bounds (named SOCP-MHE). This procedure mainly involves three steps. Firstly, the non-differentiable objective function is transformed into an equivalent smooth model using epigraph reformulation. Secondly, considering the indefiniteness of the local Hessian matrix, its eigenvalue bounds are employed to construct quadratic envelopes for the nonlinear measurement function. Finally, auxiliary variables are introduced to normalize those quadratic envelopes into standard Second-Order Cone Programming (SOCP), which is then sequentially solved within a sliding window.

---

**Step 1: Epigraph 变换.** 为处理量测代价中不可微的绝对值项，引入 Epigraph 辅助变量 $t_{\text{anc}}$、$t_{\text{proc},t}$、$t_{\text{meas},ij,t}$ 分别作为对应误差项的上界松弛，集合记为 $\mathcal{T} \triangleq \{t_{\text{anc}},\,t_{\text{proc},t},\,t_{\text{meas},ij,t}\}$。由此，问题 (14) 转化为如下目标线性化的等价光滑模型：

**Step 1: Epigraph Reformulation.** To handle the non-differentiable absolute-value terms in the measurement cost, we introduce epigraph auxiliary variables $t_{\text{anc}}$, $t_{\text{proc},t}$, and $t_{\text{meas},ij,t}$ as upper-bound relaxations for the respective error terms, collectively denoted $\mathcal{T} \triangleq \{t_{\text{anc}},\,t_{\text{proc},t},\,t_{\text{meas},ij,t}\}$. Problem (14) is thereby converted into the following equivalent smooth model with a linearized objective:

**Legacy English (v3):** To handle the non-differentiable absolute terms, epigraph auxiliary variables $t_{\text{anc}}$, $t_{\text{proc},t}$, and $t_{\text{meas},ij,t}$ are introduced to bound their corresponding error items. Let $\mathcal{T} \triangleq \{ t_{\text{anc}},\,t_{\text{proc},t},\,t_{\text{meas},ij,t} \}$ be the set of those variables. The problem (14) is reformulated into a smooth model as follows:

---

$$
\begin{aligned}
\min_{\mathbf{X},\,\mathcal{B},\,\mathcal{T}}\quad & t_{\text{anc}} + \sum_{t = k_{0} + 1}^{k}t_{\text{proc},t} + \sum_{t = k_{0}}^{k}{\sum_{(i,j) \in \mathcal{E}_{t}}^{}t_{\text{meas},ij,t}} + \lambda\sum_{t = k_{0}}^{k}{\sum_{(i,j) \in \mathcal{E}_{t}}^{}b_{ij,t}} \\
\text{s.t.}\quad & \parallel \mathbf{x}_{k_{0}} - \hat{\mathbf{x}}_{\text{anc}}\parallel^2_{\mathbf{P}_{0}^{- 1}} \leq t_{\text{anc}}, \\
 & \parallel \mathbf{x}_{t} - \mathbf{x}_{t - 1} - \mathbf{u}_{t - 1}\parallel^2_{\mathbf{Q}^{- 1}} \leq t_{\text{proc},t},\quad t = k_{0} + 1,\ldots,k, \\
 & |y_{ij,t} - \ell_{ij,t}(\mathbf{x}_{t}) - b_{ij,t}| \leq \sigma \cdot t_{\text{meas},ij,t},\quad \forall (i,j) \in \mathcal{E}_{t},\ t = k_{0},\ldots,k, \\
 & b_{ij,t} \geq 0,\quad \forall (i,j) \in \mathcal{E}_{t},\ t = k_{0},\ldots,k.
\end{aligned}\quad(16)
$$

经 Epigraph 变换后，目标函数已转化为关于辅助变量的线性形式；且式 (16) 中到达代价与过程代价的二次约束天然满足标准 SOC 格式。然而，含绝对值的声学量测约束仍为非线性，可按绝对值性质展开为如下两条不等式：

After the epigraph reformulation, the objective becomes linear in the auxiliary variables, and the arrival-cost and process-cost quadratic constraints in (16) inherently conform to the standard SOC format. However, the acoustic measurement constraint involving the absolute value remains nonlinear and can be expanded, by the algebraic properties of the absolute value, into the following two inequalities:

**Legacy English (v3):** Through the above derivation, the objective function is transformed into a linear form. In addition, the prior and process constraints in Eq. (16) inherently satisfy the standard Second-Order Cone (SOC) formulation. However, the acoustic measurement constraint with the absolute value operator can be expanded into two nonlinear inequalities according to its algebraic properties:

---

$$
\left\{ \begin{matrix}
\ell_{ij,t}\left( \mathbf{x}_{t} \right) + b_{ij,t} - y_{ij,t} + \sigma \cdot t_{\text{meas},ij,t} \geq 0, & \text{(a)} \\
\ell_{ij,t}\left( \mathbf{x}_{t} \right) + b_{ij,t} - y_{ij,t} - \sigma \cdot t_{\text{meas},ij,t} \leq 0. & \text{(b)}
\end{matrix} \right.\ \quad(17)
$$

由式 (17) 可见，非线性声程映射 $\ell_{ij,t}(\cdot)$ 使约束 (a)、(b) 呈现相反的凸性特征：约束 (a) 限定可行域下界，是非凸性的主要根源；约束 (b) 构成上界支撑。为实现整体凸化，需借助声程函数的二阶 Hessian 信息对两条约束分别构造保守代理近似。

It follows from (17) that the nonlinear ray-length mapping $\ell_{ij,t}(\cdot)$ endows constraints (a) and (b) with opposite convexity characteristics: constraint (a) defines the lower bound of the feasible region and constitutes the principal source of non-convexity, whereas constraint (b) provides upper-bound support. To achieve overall convexification, conservative surrogate approximations must be constructed for both constraints by exploiting the second-order Hessian information of the ray-length function.

**Legacy English (v3):** Observing Eq. (17), one can find that the nonlinear mapping function $\ell_{ij,t}(\cdot)$ leads constraints (a) and (b) to exhibit different convexities. Constraint (a) actually sets a lower bound, which forms the primary source of non-convexity in this problem. Conversely, constraint (b) acts as an upper-bound support. To achieve complete convexification, it is necessary to employ second-order information to approximate those constraints.

---

**Step 2: 基于特征值界的二次包络（Quadratic Envelopes via Eigenvalue Bounds）**

由式 (15) 可知，非线性声程函数的局部 Hessian $\nabla^2\ell_{ij,t}$ 可呈现不定性，这是量测约束非凸的根本原因。为此，本方法提取 Hessian 的特征值上下界来构造二次包络，代理原始非线性约束。设当前 SCA 迭代参考点为 $\mathbf{x}_{t}^{(r-1)}$，增量 $\mathbf{d}_{t} \triangleq \mathbf{x}_{t}-\mathbf{x}_{t}^{(r-1)}$，对应的局部梯度与 Hessian 分别为 $\mathbf{g}_{ij,t}^{(r-1)} \triangleq \nabla_{\mathbf{x}_{t}}\ell_{ij,t}(\mathbf{x}_{t}^{(r-1)})$ 和 $\mathbf{H}_{ij,t}^{(r-1)} \triangleq \nabla_{\mathbf{x}_{t}}^{2}\ell_{ij,t}(\mathbf{x}_{t}^{(r-1)})$。

**Step 2: Quadratic Envelopes via Eigenvalue Bounds.**

As shown in (15), the local Hessian $\nabla^2\ell_{ij,t}$ of the nonlinear ray-length function may be indefinite, which is the fundamental cause of non-convexity in the measurement constraints. We therefore extract the eigenvalue bounds of the Hessian to construct quadratic envelopes that serve as surrogates for the original nonlinear constraints. Let $\mathbf{x}_{t}^{(r-1)}$ denote the reference point at the current SCA iteration, $\mathbf{d}_{t} \triangleq \mathbf{x}_{t} - \mathbf{x}_{t}^{(r-1)}$ the increment, with local gradient $\mathbf{g}_{ij,t}^{(r-1)} \triangleq \nabla_{\mathbf{x}_{t}}\ell_{ij,t}(\mathbf{x}_{t}^{(r-1)})$ and Hessian $\mathbf{H}_{ij,t}^{(r-1)} \triangleq \nabla_{\mathbf{x}_{t}}^{2}\ell_{ij,t}(\mathbf{x}_{t}^{(r-1)})$.

**Legacy English (v3):** As indicated in Eq. (15), the indefiniteness of the local Hessian matrix associated with the nonlinear ray-length function leads the observation constraints to be non-convex. To address this issue, we extract the eigenvalue bounds of the local Hessian to construct quadratic envelopes. Assuming that the reference point at the current iteration is $\mathbf{x}_{t}^{(r-1)}$ and the increment vector is $\mathbf{d}_{t} \triangleq \mathbf{x}_{t}-\mathbf{x}_{t}^{(r-1)}$, the local gradient and Hessian matrix at this point are respectively denoted as $\mathbf{g}_{ij,t}^{(r-1)} \triangleq \nabla_{\mathbf{x}_{t}}\ell_{ij,t}(\mathbf{x}_{t}^{(r-1)})$ and $\mathbf{H}_{ij,t}^{(r-1)} \triangleq \nabla_{\mathbf{x}_{t}}^{2}\ell_{ij,t}(\mathbf{x}_{t}^{(r-1)})$.

---

进一步定义与该 Hessian 对应的特征值界参数为

We further define the eigenvalue bound parameters associated with this Hessian as

**Legacy English (v3):** Further, we define the corresponding eigenvalue boundary parameters for this Hessian as:

---

$$
\left\{\begin{aligned}
\lambda_{ij,t}^{+} &\triangleq \max\left\{\lambda_{\max}\left(\mathbf{H}_{ij,t}^{(r-1)}\right),0\right\}, \\
\lambda_{ij,t}^{-} &\triangleq \max\left\{-\lambda_{\min}\left(\mathbf{H}_{ij,t}^{(r-1)}\right),0\right\}.
\end{aligned}\right.\quad(18)
$$

**注记 1（Hessian 的径向–切向解析分解）.** 由 III-B 节可知，弧长 $\ell_{ij,t}$ 仅依赖水平距离 $r_{ij,t}=\lVert\mathbf{p}_{i,t}-\mathbf{p}_{j,t}\rVert_2$（深度由传感器直接获取），因此可记为一元函数 $f(r)\triangleq\ell_{ij,t}$。令 $\mathbf{u}=(\mathbf{p}_{i,t}-\mathbf{p}_{j,t})/r_{ij,t}$，对 $f(r\,(\mathbf{p}_{i,t}))$ 应用链式法则，可得关于单节点坐标 $\mathbf{p}_{i,t}$ 的 $2\times2$ Hessian 子块

$$
\mathbf{A}_{ij,t} = f''(r)\,\mathbf{u}\mathbf{u}^{\mathsf{T}} + \frac{f'(r)}{r}\left(\mathbf{I}_{2}-\mathbf{u}\mathbf{u}^{\mathsf{T}}\right).
$$

由 $\nabla^2_{\mathbf{p}_{j,t}}f=\mathbf{A}_{ij,t}$，$\nabla^2_{\mathbf{p}_{i,t},\mathbf{p}_{j,t}}f=-\mathbf{A}_{ij,t}$，$\ell_{ij,t}$ 关于 $[\mathbf{p}_{i,t};\,\mathbf{p}_{j,t}]$ 的 $4\times4$ 活跃 Hessian 为

$$
\mathbf{H}_{ij,t}^{(4)} = \begin{bmatrix}1&-1\\-1&1\end{bmatrix}\otimes\mathbf{A}_{ij,t}.
$$

容易验证，对任意 $\mathbf{v}\in\mathbb{R}^2$，$\mathbf{H}_{ij,t}^{(4)}[\mathbf{v};\,\mathbf{v}]=\mathbf{0}$（两节点同向平移不改变 $r$），故存在两个零特征值。其余两个非零特征值为 $\mathbf{A}_{ij,t}$ 特征值的 2 倍：

$$
\underbrace{2f''(r)}_{\text{径向模式}},\qquad \underbrace{\frac{2f'(r)}{r}}_{\text{切向模式}},
$$

分别对应特征向量 $[\mathbf{u};-\mathbf{u}]$ 和 $[\mathbf{v};-\mathbf{v}]$（$\mathbf{v}\perp\mathbf{u}$）。注意到等梯度 SSP 下弧长关于 $r$ 单调递增，即 $f'(r)>0$，故切向特征值 $2f'(r)/r$ 恒正，**非凸性仅来自径向模式**（$f''(r)<0$ 时）。将上述结果代入式 (18) 的一般定义，得到解析表达式

$$
\lambda_{ij,t}^{+}=\max\!\Big\{2f''(r),\;\frac{2f'(r)}{r}\Big\},\qquad \lambda_{ij,t}^{-}=\max\!\big\{-2f''(r),\;0\big\}.\quad(18a)
$$

其中 $f'(r)$ 和 $f''(r)$ 通过对式 (5)–(8) 的弧长函数链式求导获得，详见附录 C。此外，当 $\tau\to0$ 时 $f(r)\to\sqrt{r^2+\Delta z^2}$，此时 $f''(r)\ge0$，Hessian 退化为半正定，说明非凸性完全由 SSP 分层引入。

**Remark 1 (Analytical Radial–Tangential Decomposition of the Hessian).** As shown in Section III-B, the arc-length $\ell_{ij,t}$ depends on the horizontal coordinates only through $r_{ij,t}=\lVert\mathbf{p}_{i,t}-\mathbf{p}_{j,t}\rVert_2$ (depths are obtained directly from sensors), so one can write it as a univariate function $f(r)\triangleq\ell_{ij,t}$. Let $\mathbf{u}=(\mathbf{p}_{i,t}-\mathbf{p}_{j,t})/r_{ij,t}$. Applying the chain rule to $f(r\,(\mathbf{p}_{i,t}))$ gives the $2\times2$ Hessian sub-block with respect to a single node coordinate $\mathbf{p}_{i,t}$:

$$
\mathbf{A}_{ij,t} = f''(r)\,\mathbf{u}\mathbf{u}^{\mathsf{T}} + \frac{f'(r)}{r}\left(\mathbf{I}_{2}-\mathbf{u}\mathbf{u}^{\mathsf{T}}\right).
$$

Since $\nabla^2_{\mathbf{p}_{j,t}}f=\mathbf{A}_{ij,t}$ and $\nabla^2_{\mathbf{p}_{i,t},\mathbf{p}_{j,t}}f=-\mathbf{A}_{ij,t}$, the $4\times4$ active Hessian of $\ell_{ij,t}$ with respect to $[\mathbf{p}_{i,t};\,\mathbf{p}_{j,t}]$ takes the form

$$
\mathbf{H}_{ij,t}^{(4)} = \begin{bmatrix}1&-1\\-1&1\end{bmatrix}\otimes\mathbf{A}_{ij,t}.
$$

One can verify that $\mathbf{H}_{ij,t}^{(4)}[\mathbf{v};\,\mathbf{v}]=\mathbf{0}$ for any $\mathbf{v}\in\mathbb{R}^2$ (a rigid translation of both nodes does not change $r$), giving two zero eigenvalues. The remaining two non-zero eigenvalues are twice those of $\mathbf{A}_{ij,t}$:

$$
\underbrace{2f''(r)}_{\text{radial mode}},\qquad \underbrace{\frac{2f'(r)}{r}}_{\text{tangential mode}},
$$

with eigenvectors $[\mathbf{u};-\mathbf{u}]$ and $[\mathbf{v};-\mathbf{v}]$ ($\mathbf{v}\perp\mathbf{u}$), respectively. Note that under the iso-gradient SSP the arc-length is monotonically increasing in $r$, i.e., $f'(r)>0$, so the tangential eigenvalue $2f'(r)/r$ is always positive. **Non-convexity arises only from the radial mode** when $f''(r)<0$. Substituting the above into the general definition (18) yields the closed-form expressions

$$
\lambda_{ij,t}^{+}=\max\!\Big\{2f''(r),\;\frac{2f'(r)}{r}\Big\},\qquad \lambda_{ij,t}^{-}=\max\!\big\{-2f''(r),\;0\big\}.\quad(18a)
$$

Here $f'(r)$ and $f''(r)$ are obtained by differentiating the arc-length function in Eqs. (5)–(8) via the chain rule; see Appendix C for details. This expression completely avoids numerical eigendecomposition. Moreover, in the constant-speed limit $\tau\to0$, one has $f(r)\to\sqrt{r^2+\Delta z^2}$ and $f''(r)\ge0$, so the Hessian degenerates to positive semi-definite, indicating that non-convexity is introduced entirely by SSP stratification.

---

这两个非负参数分别提取了局部流形的主导凸曲率和凹曲率信息。基于矩阵的半正定偏序关系 $-\lambda_{ij,t}^{-}\mathbf{I} \preceq \mathbf{H}_{ij,t}^{(r-1)} \preceq \lambda_{ij,t}^{+}\mathbf{I}$，真实的非线性声程映射被包裹在一个凸的上包络和一个凹的下包络之间，即在当前工作点附近满足如下二次包络边界：

These two non-negative parameters respectively capture the dominant convex and concave curvatures of the local manifold. By the positive semi-definite partial ordering $-\lambda_{ij,t}^{-}\mathbf{I} \preceq \mathbf{H}_{ij,t}^{(r-1)} \preceq \lambda_{ij,t}^{+}\mathbf{I}$, the true nonlinear ray-length mapping is sandwiched between a convex upper envelope and a concave lower envelope, satisfying the following quadratic envelope bounds in the neighborhood of the current operating point:

**Legacy English (v3):** These two non-negative parameters extract the dominant convex and concave curvatures of the local manifold, respectively. Based on the positive semi-definite partial order relation $-\lambda_{ij,t}^{-}\mathbf{I} \preceq \mathbf{H}_{ij,t}^{(r-1)} \preceq \lambda_{ij,t}^{+}\mathbf{I}$, the true nonlinear ray-length mapping is enclosed between a convex upper envelope and a concave lower envelope. That is, it satisfies the following quadratic envelope boundaries in the vicinity of the current working point:

---

$$
\underline{\ell}_{ij,t}(\mathbf{x}_t)
\triangleq \ell_{ij,t}(\mathbf{x}_{t}^{(r-1)}) + \mathbf{g}_{ij,t}^{(r-1)\mathsf{T}}\mathbf{d}_{t} - \frac{1}{2}\lambda_{ij,t}^{-}\lVert \mathbf{d}_{t}\rVert_{2}^{2}
\le \ell_{ij,t}(\mathbf{x}_t)
\le \ell_{ij,t}(\mathbf{x}_{t}^{(r-1)}) + \mathbf{g}_{ij,t}^{(r-1)\mathsf{T}}\mathbf{d}_{t} + \frac{1}{2}\lambda_{ij,t}^{+}\lVert \mathbf{d}_{t}\rVert_{2}^{2}
\triangleq \overline{\ell}_{ij,t}(\mathbf{x}_t).\quad(19)
$$

于是，原始两条非线性测量边界可分别由更易处理的保守代理替代为

Accordingly, the two original nonlinear measurement bounds can be respectively replaced by more tractable conservative surrogates as

$$
\left\{\begin{aligned}
& \underline{\ell}_{ij,t}(\mathbf{x}_t) + b_{ij,t} - y_{ij,t} + \sigma t_{\text{meas},ij,t} \ge 0, \\
& \overline{\ell}_{ij,t}(\mathbf{x}_t) + b_{ij,t} - y_{ij,t} - \sigma t_{\text{meas},ij,t} \le 0.
\end{aligned}\right.\quad(20)
$$

其中，下界代理用于保障约束 (a) 的可行性，上界代理用于保障约束 (b) 的可行性。式 (20) 编码了局部梯度与主导二阶曲率，因此在不引入完整谱分解的前提下保留了更充分的声线非线性信息。

Here, the lower surrogate guarantees the feasibility of constraint (a), while the upper surrogate guarantees that of constraint (b). Equation (20) encodes both the local gradient and the dominant second-order curvature, thereby retaining richer nonlinear ray-length information without resorting to a full spectral decomposition.

**注记 2（各向同性二次包络的最优性）.** 由式 (19) 可见，二次包络的 Hessian 取标量矩阵 $\mu\mathbf{I}$ 的形式。对于凸上包络，上界条件 $\mu\mathbf{I}\succeq\mathbf{H}_{ij,t}^{(r-1)}$ 要求 $\mu\ge\lambda_{\max}(\mathbf{H}_{ij,t}^{(r-1)})$，因此 $\mu=\lambda_{ij,t}^{+}$ 是满足该条件的最小标量，凹下包络取 $\mu=-\lambda_{ij,t}^{-}$ 同理。换言之，在所有标量 Hessian 二次函数中，式 (19) 的包络是最紧的。由注记 1 的解析分解进一步可知，沿方向 $\mathbf{d}^{*}=[\mathbf{u};-\mathbf{u}]$ 或 $[\mathbf{v};-\mathbf{v}]$（取决于 $f''(r)$ 与 $f'(r)/r$ 的大小关系），包络与真实二阶展开吻合至 $O(\epsilon^3)$。

**Remark 2 (Optimality of the Isotropic Quadratic Envelopes).** As can be seen from (19), the Hessian of the quadratic envelope takes the scalar form $\mu\mathbf{I}$. For the convex upper envelope, the condition $\mu\mathbf{I}\succeq\mathbf{H}_{ij,t}^{(r-1)}$ requires $\mu\ge\lambda_{\max}(\mathbf{H}_{ij,t}^{(r-1)})$, so $\mu=\lambda_{ij,t}^{+}$ is the smallest admissible scalar; the same argument applies to the concave lower envelope with $\mu=-\lambda_{ij,t}^{-}$. In other words, among all quadratic functions with a scalar Hessian, the envelopes in (19) are the tightest. From the analytical decomposition in Remark 1, one can further show that along the direction $\mathbf{d}^{*}=[\mathbf{u};-\mathbf{u}]$ or $[\mathbf{v};-\mathbf{v}]$ (depending on whether $f''(r)$ or $f'(r)/r$ is dominant), the envelope agrees with the true second-order expansion up to $O(\epsilon^3)$.

**Legacy English (v3):** The lower surrogate is used to guarantee the feasibility of boundary (a), while the upper surrogate guarantees boundary (b). Eq. (20) preserves the local gradient and the dominant second-order curvature without introducing the complexity of a full-spectrum decomposition.

---

**Step 3: 标准 SOCP 重构（Standard SOCP Reformulation）**

为使上述二次包络约束符合 SOCP 求解器的标准输入格式，我们为每条有效声学测量边引入非负辅助变量 $s_{ij,t}\ge0$，约束如下：

**Step 3: Standard SOCP Reformulation.** To bring the quadratic envelope constraints into the standard input format of SOCP solvers, we introduce a non-negative auxiliary variable $s_{ij,t}\ge0$ for each valid acoustic measurement edge, subject to the constraint:

**Legacy English (v3):** To satisfy the standard input format of Second-Order Cone Programming (SOCP) solvers, we introduce a non-negative auxiliary variable $s_{ij,t}\ge0$ for each valid acoustic measurement edge, enforcing constraint as follows:

---

$$
\lVert \mathbf{d}_{t}\rVert_{2}^{2} \le s_{ij,t}.\quad(21)
$$

因此，前述二次包络上、下界可进一步被重写为线性形式：

Consequently, the quadratic upper and lower envelopes can be further rewritten in linear form:

**Legacy English (v3):** Consequently, the aforementioned quadratic upper and lower bounds can be rewritten in a linear form:

---

$$
\underline{\ell}_{ij,t}(\mathbf{x}_t)=\ell_{ij,t}(\mathbf{x}_{t}^{(r-1)}) + \mathbf{g}_{ij,t}^{(r-1)\mathsf{T}}\mathbf{d}_{t} - \frac{1}{2}\lambda_{ij,t}^{-} s_{ij,t},
$$

$$
\overline{\ell}_{ij,t}(\mathbf{x}_t)=\ell_{ij,t}(\mathbf{x}_{t}^{(r-1)}) + \mathbf{g}_{ij,t}^{(r-1)\mathsf{T}}\mathbf{d}_{t} + \frac{1}{2}\lambda_{ij,t}^{+} s_{ij,t}.\quad(22)
$$

此外，优化模块中广泛存在的形如 $\frac{\alpha}{2}\lVert \delta \rVert_2^2 \le z,\ (\alpha \ge 0, z \ge 0)$ 的凸二次约束（包括式 (21)、到达代价与过程代价约束），均可等价转化为规范的旋转二阶锥（rotated-SOC）格式：

Moreover, all convex quadratic constraints of the form $\frac{\alpha}{2}\lVert \delta \rVert_2^2 \le z\ (\alpha \ge 0, z \ge 0)$ that pervasively appear in the optimization module—including (21) and the arrival-cost and process-cost constraints—can be equivalently cast into the standardized rotated Second-Order Cone (rotated-SOC) format:

**Legacy English (v3):** Furthermore, it is noteworthy that convex quadratic epigraph constraints widely existing in the optimization module (including Eq. (21), the prior cost constraints, and the process cost constraints) which generally take the form $\frac{\alpha}{2}\lVert \delta \rVert_2^2 \le z\ (\alpha \ge 0, z \ge 0)$, can be equivalently transformed into a standardized rotated Second-Order Cone (rotated-SOC) format:

---

$$
\left\|\left[\,\sqrt{2\alpha}\,\delta;\ z-1\,\right]\right\|_2 \le z+1.\quad(23)
$$

通过式 (23) 的显式转化，上述二次项可严格对齐求解器标准，从而提升数值稳定性。设 $\mathbf{L}_{0}$ 和 $\mathbf{L}_{q}$ 分别为先验协方差矩阵 $\mathbf{P}_{0}^{-1}$ 与过程噪声协方差矩阵 $\mathbf{Q}^{-1}$ 的 Cholesky 分解下三角矩阵。此时，原 P2PL 非凸优化问题在每次迭代中被无损转化为如下标准序列 SOCP 子问题：

Through the explicit transformation in (23), the quadratic terms are strictly aligned with the solver standard, improving numerical stability. Let $\mathbf{L}_{0}$ and $\mathbf{L}_{q}$ be the lower-triangular Cholesky factors of the inverse prior covariance $\mathbf{P}_{0}^{-1}$ and the inverse process-noise covariance $\mathbf{Q}^{-1}$, respectively. The original non-convex P2PL optimization problem is then losslessly reformulated, at each iteration, into the following standard sequential SOCP subproblem:

**Legacy English (v3):** Through the explicit transformation via Eq. (23), the optimization process can effectively mitigate the influences of internal approximations generated at the solver level. Denoting $\mathbf{L}_{0}$ and $\mathbf{L}_{q}$ as the Cholesky factor matrices of the inverse prior covariance matrix $\mathbf{P}_{0}^{-1}$ and process covariance matrix $\mathbf{Q}^{-1}$ respectively, the localization reconstruction problem at each iteration is losslessly reformulated into a standard sequential SOCP subproblem as follows:

---

$$
\begin{aligned}
\min_{\mathbf{X},\,\mathcal{B},\,\mathcal{T},\,\mathcal{S}}\quad
& t_{\text{anc}} + \sum_{t=k_0+1}^{k} t_{\text{proc},t} + \sum_{t=k_0}^{k} \sum_{(i,j)\in\mathcal{E}_t} t_{\text{meas},ij,t} + \lambda\sum_{t=k_0}^{k} \sum_{(i,j)\in\mathcal{E}_t} b_{ij,t} \\
\text{s.t.}\quad
& \lVert \mathbf{L}_0(\mathbf{x}_{k_0}-\hat{\mathbf{x}}_{\text{anc}})\rVert_2^2 \le t_{\text{anc}}, \\
& \lVert \mathbf{L}_q(\mathbf{x}_t-\mathbf{x}_{t-1}-\mathbf{u}_{t-1})\rVert_2^2 \le t_{\text{proc},t},\quad t=k_0+1,\dots,k, \\
& \ell_{ij,t}(\mathbf{x}_{t}^{(r-1)}) + \mathbf{g}_{ij,t}^{(r-1)\mathsf{T}}\mathbf{d}_{t} - \frac{1}{2}\lambda_{ij,t}^{-} s_{ij,t} + b_{ij,t} + \sigma t_{\text{meas},ij,t} \ge y_{ij,t}, \\
& \ell_{ij,t}(\mathbf{x}_{t}^{(r-1)}) + \mathbf{g}_{ij,t}^{(r-1)\mathsf{T}}\mathbf{d}_{t} + \frac{1}{2}\lambda_{ij,t}^{+} s_{ij,t} + b_{ij,t} - \sigma t_{\text{meas},ij,t} \le y_{ij,t}, \\
& \lVert \mathbf{d}_{t}\rVert_2^2 \le s_{ij,t},\quad \forall (i,j)\in\mathcal{E}_t,\ t=k_0,\ldots,k, \\
& b_{ij,t} \ge 0,\ s_{ij,t} \ge 0,\quad \forall (i,j)\in\mathcal{E}_t,\ t=k_0,\ldots,k.
\end{aligned}
\quad(24)
$$

综上可知，受海洋声线弯曲以及复杂多径偏置因素导致的严重非凸对等定位问题，已被成功降维成一系列具备部分二阶曲率信息的等价凸 SOCP 子问题进行顺序求解。在完成每一个子问题的重构与求解后，算法更新局部泰勒展开的参考点序列 $\mathbf{X}^{(r)}$。当该参考点的步长更新满足 $\lVert \mathbf{X}^{(r)}-\mathbf{X}^{(r-1)}\rVert_2 < \epsilon$ 时视作整个定位序列估计收敛。基于上述理论推断开发的 SOCP-MHE 定位迭代算法具体流程如 Algorithm 1 所示。

In summary, the severely non-convex peer-to-peer localization problem arising from ocean ray bending and complex multipath biases has been successfully reduced to solving a sequence of equivalent convex SOCP subproblems that carry partial second-order curvature information. After each subproblem is reconstructed and solved, the algorithm updates the reference trajectory $\mathbf{X}^{(r)}$ for the local Taylor expansion. The global iteration is deemed converged when the step-size update satisfies $\lVert \mathbf{X}^{(r)}-\mathbf{X}^{(r-1)}\rVert_2 < \epsilon$. The complete execution flow of the resulting SOCP-MHE iterative localization algorithm is presented in Algorithm 1.

**Legacy English (v3):** In summary, the severe non-convex peer-to-peer localization problem induced by ocean ray bending and complex multi-path biases is successfully reduced into resolving a sequence of convex SOCP subproblems carrying partial second-order curvature compensations. After each subproblem is reconstructed and solved, the reference trajectory $\mathbf{X}^{(r)}$ for the local Taylor expansion is updated. The global iteration sequence is considered to have converged if and only if the updated step difference satisfies $\lVert \mathbf{X}^{(r)}-\mathbf{X}^{(r-1)}\rVert_2 < \epsilon$. The complete execution flow of the proposed SOCP-MHE iterative localization algorithm based on the above derivations is presented in Algorithm 1.

---

+------------------------------------------------------------------------------------------------------------------------------------------------------------+
| **Algorithm 1:** SOCP-MHE with Hessian Eigenvalue Bounds for Peer-to-Peer Localization                                                                    |
+============================================================================================================================================================+
| **Require:** Prior Arrival Cost parameters $\hat{\mathbf{x}}_{\text{anc}}$; DR inputs $\{\mathbf{u}_{t}\}$; Measurements $\{y_{ij,t}\}$; Tuning params $\lambda$, $\sigma$ |
|                                                                                                                                                            |
| **Ensure:** Optimal window state estimate $\mathbf{X}^{*}$ and bias estimates $\{b_{ij,t}^{*}\}$                                                                      |
|                                                                                                                                                            |
| 1: **Initialization:**                                                                                                                                     |
|                                                                                                                                                            |
| 2: Initialize window state $\mathbf{X}^{(0)}$ using prediction from previous step or Least Squares.                                                                   |
|                                                                                                                                                            |
| 3: for iteration r = 1 to $R_{\max}$ do                                                                                                                    |
|                                                                                                                                                            |
| > 4: **Convexification (SCA Step):**                                                                                                                       |
| >                                                                                                                                                          |
| > 5: for each measurement $i,j$ in window ${\lbrack k}_{0},k\rbrack$ do                                                                                    |
| >                                                                                                                                                          |
| > 6: Calculate the local gradient and the eigenvalue bounds $\lambda_{ij,t}^{+},\lambda_{ij,t}^{-}$ from the Hessian at the current point;               |
| >                                                                                                                                                          |
| > 7: Construct the lower and upper quadratic bounds $\underline{\ell}_{ij,t}(\mathbf{x}_t)$ and $\overline{\ell}_{ij,t}(\mathbf{x}_t)$ via Eqs. (19)-(22);         |
| >                                                                                                                                                          |
| > 8: Introduce curvature slack $s_{ij,t}$ and normalize the quadratic constraints into SOCP form via Eq. (23), yielding the subproblem Eq. (24);         |
| >                                                                                                                                                          |
| > 9: end for                                                                                                                                               |
| >                                                                                                                                                          |
| > 10: **Optimization (SOCP Submodel):**                                                                                                                    |
| >                                                                                                                                                          |
| > 11: Solve the convex SOCP subproblem Eq. (24) to obtain current iterate $\mathbf{X}^{(r)}$;                                                         |
| >                                                                                                                                                          |
| > 12: **Convergence Check:**                                                                                                                               |
| >                                                                                                                                                          |
| > 13: if $\lVert \mathbf{X}^{(r)} - \mathbf{X}^{(r-1)}\rVert_2 < \epsilon$ then                                                                                                                  |
| >                                                                                                                                                          |
| > 14: Set $\mathbf{X}^{*} = \mathbf{X}^{(r)}$ and break;                                                                                                                          |
| >                                                                                                                                                          |
| > 15: end if                                                                                                                                               |
|                                                                                                                                                            |
| 16: end for                                                                                                                                                |
|                                                                                                                                                            |
| 17: **Marginalization (Arrival Cost Update):**                                                                                                             |
|                                                                                                                                                            |
| > 18: Compute Schur Complement to update prior $(\hat{\mathbf{x}}_{\text{anc}}, \mathbf{P}_{k_0|k-1})$ for the next sliding window;                                                          |
|                                                                                                                                                            |
| 19: return State estimate $\mathbf{x}^*_k$ (last element of $\mathbf{X}^*$)                                                                                                     |
+------------------------------------------------------------------------------------------------------------------------------------------------------------+

## V. SIMULATION RESULTS AND ANALYSIS

本节通过蒙特卡洛仿真，从四个维度系统验证所提 SOCP-MHE 方法的性能：(B) 突发 NLOS 干扰鲁棒性、(C) 通信稀疏韧性、(D) 弱航位推算漂移抑制、以及 (E) 模块消融实验。对比基线涵盖五种代表性算法：标准扩展卡尔曼滤波（EKF）\[\]、基于最大相关熵准则的迭代滤波（MCC-IEKF）\[\]、鲁棒序列凸规划（Robust-SCP）\[\]、高斯混合变分贝叶斯（GMM-VB）\[\]、以及偏置增广迭代卡尔曼滤波（IEKF-bias）\[\]。

This section validates the proposed SOCP-MHE method through Monte Carlo simulations across four dimensions: (B) robustness against bursty NLOS interference, (C) resilience under communication sparsity, (D) drift suppression with weak dead reckoning, and (E) ablation studies. Five representative baselines are compared: standard Extended Kalman Filter (EKF) \[\], Maximum Correntropy Criterion IEKF (MCC-IEKF) \[\], Robust Sequential Convex Programming (Robust-SCP) \[\], Gaussian-Mixture Variational Bayes (GMM-VB) \[\], and Bias-augmented IEKF (IEKF-bias) \[\].

---

### A. Simulation Setup

仿真环境为 $200\times200\,\mathrm{m}$ 海域中 $M=4$ 个 UUV 组成的对等网络。采用等梯度 SSP，参考声速 $c_0 = 1500\,\mathrm{m/s}$，梯度 $\tau = 0.10\,\mathrm{s}^{-1}$。UUV 深度范围为 $[15,\;25]\,\mathrm{m}$。采样间隔 $\Delta t = 1\,\mathrm{s}$，轨迹长度 $K = 60$ 步，每组实验独立运行 $\mathrm{MC} = 8$ 次蒙特卡洛试验。量测噪声方差 $\sigma^2 = 4\,\mathrm{m}^2$。为模拟真实的模型失配，真实运动过程噪声设为 $q_{\mathrm{pos,truth}} = 0.20\,\mathrm{m}^2$，而滤波器内部假设 $q_{\mathrm{pos,filter}} = 0.05\,\mathrm{m}^2$（Dim 1）。各维度差异化参数列于表 I。

The simulation environment consists of a peer network of $M=4$ UUVs in a $200\times200\,\mathrm{m}$ sea area, with an iso-gradient SSP of reference sound speed $c_0 = 1500\,\mathrm{m/s}$ and gradient $\tau = 0.10\,\mathrm{s}^{-1}$. UUV depths are distributed within $[15,\;25]\,\mathrm{m}$. The sampling interval is $\Delta t = 1\,\mathrm{s}$, trajectory length $K = 60$, and each experiment repeats $\mathrm{MC} = 8$ Monte Carlo trials. Measurement noise variance is $\sigma^2 = 4\,\mathrm{m}^2$. To simulate realistic model mismatch, the true process noise is set to $q_{\mathrm{pos,truth}} = 0.20\,\mathrm{m}^2$, while the filter assumes $q_{\mathrm{pos,filter}} = 0.05\,\mathrm{m}^2$ (Dim 1). Dimension-specific parameters are listed in Table I.

---

```latex
\begin{table}[htbp]
\centering
\caption{Dimension-Specific Simulation Parameters}
\label{tab:sim_params}
\begin{tabular}{lccc}
\hline
\textbf{Parameter} & \textbf{Dim 1} & \textbf{Dim 2} & \textbf{Dim 3} \\
\hline
MHE window $L$        & 20   & 10   & 10   \\
NLOS bias floor (m)    & 16   & 25   & 15   \\
NLOS bias scale (m)    & 4    & 12   & 6    \\
Burst length $L_b$     & 8    & 4    & --   \\
$\lambda_{\text{SOCP}}$ & 0.05 & 0.0025 & 0.0025 \\
$q_{\text{pos}}$ (m$^2$/step) & 0.05 & 0.05 & swept \\
Sweep variable         & $P_{\text{start}}$ & $P_{\text{start}}$ & $q_{\text{pos}}$ \\
\hline
\end{tabular}
\end{table}
```

对比算法的关键超参数如下：MCC-IEKF 核带宽 $\sigma_{\mathrm{kernel}} = 3.0$，Robust-SCP 的 Huber 阈值 $\delta = 0.5\sigma$，GMM-VB 的 NLOS 先验 $\pi_{\mathrm{NLOS}} = 0.9$，IEKF-bias 的偏置随机游走方差 $q_b = 0.25\,\mathrm{m}^2$，初始偏置方差 $P_{0,b} = 2500\,\mathrm{m}^2$。所有 IEKF 类方法执行 5 次内迭代，Robust-SCP 与 SOCP-MHE 执行 2 次外迭代。

Key hyperparameters for the baselines are: MCC-IEKF kernel bandwidth $\sigma_{\mathrm{kernel}} = 3.0$, Robust-SCP Huber threshold $\delta = 0.5\sigma$, GMM-VB NLOS prior $\pi_{\mathrm{NLOS}} = 0.9$, IEKF-bias random-walk variance $q_b = 0.25\,\mathrm{m}^2$ with initial bias variance $P_{0,b} = 2500\,\mathrm{m}^2$. All IEKF-type methods perform 5 inner iterations; Robust-SCP and SOCP-MHE perform 2 outer SCP iterations.

---

### B. Dimension 1: Robustness Against Bursty NLOS Interference

本维度旨在隔离突发性 NLOS 干扰对定位性能的影响，包含两组宏观趋势扫描——概率扫参与幅度扫参——以及一组微观偏置分离机制验证。

This dimension isolates the impact of bursty NLOS interference on localization performance. It comprises two macro-trend sweeps—probability and magnitude—together with a micro-level bias-separation mechanism analysis.

---

#### 1) NLOS 概率扫参 / Probability Sweep

为单纯考察 NLOS 触发频率的影响（无通信断链），每次 NLOS 事件持续 $L_b=8$ 步，触发概率 $P_{\mathrm{start}}$ 从 $0.01$ 递增至 $0.9$。如图 \ref{fig:dim1_prob} 所示，当 $P_{\mathrm{start}} \le 0.01$ 时，NLOS 极为稀疏，MCC-IEKF 等单步滤波器凭借核函数降权即可充分抑制，略优于全局方法。然而，随着高频突发 NLOS 成为常态，所有单步滤波器由于缺乏多帧交叉验证，均不可避免地出现发散。SOCP-MHE 凭借滑窗内多步时序与空间构型联合锚定，在整个 NLOS 概率区间内将 RMSE 稳定维持在 $\approx 1.48\,\mathrm{m}$。

To isolate the effect of NLOS trigger frequency (with no communication dropout), each NLOS event persists for $L_b=8$ steps and the trigger probability $P_{\mathrm{start}}$ is swept from $0.01$ to $0.9$. As shown in Fig. \ref{fig:dim1_prob}, when $P_{\mathrm{start}} \le 0.01$, NLOS events are extremely sparse and single-step filters such as MCC-IEKF can adequately suppress them via kernel down-weighting, achieving slightly lower error. However, as high-frequency bursty NLOS becomes dominant, all single-step filters inevitably diverge due to the lack of multi-frame cross-validation. SOCP-MHE maintains a stable RMSE of $\approx 1.48\,\mathrm{m}$ across the entire probability range, anchored by its multi-step temporal and spatial constraints within the sliding window.

---

```latex
\begin{figure}[htbp]
\centering
\includegraphics[width=\linewidth]{image/Experiment_Results_Final/Peer_Dimension1_BurstyNLOS_ProbabilitySweep_Final.pdf}
\caption{Mean RMSE versus bursty NLOS trigger probability $P_{\text{start}}$ (burst length $L_b=8$, model-mismatch setting).}
\label{fig:dim1_prob}
\end{figure}
```

#### 2) NLOS 幅度扫参 / Magnitude Sweep

第二组实验固定 $P_{\mathrm{start}}=0.1$、$L_b=8$，逐步将 NLOS 偏置下界（bias floor）从 $5\,\mathrm{m}$ 增至 $30\,\mathrm{m}$。如图 \ref{fig:dim1_mag} 所示，随着偏置幅度升至数十米量级，所有基线滤波方法性能急剧恶化直至崩溃，而 SOCP-MHE 利用非负辅助变量对 NLOS 偏置的精确剥离，始终将 RMSE 维持于低水平。

The second experiment fixes $P_{\mathrm{start}}=0.1$ and $L_b=8$, then progressively raises the NLOS bias floor from $5\,\mathrm{m}$ to $30\,\mathrm{m}$. As shown in Fig. \ref{fig:dim1_mag}, as NLOS bias magnitude reaches tens of meters, all baseline filters deteriorate sharply and eventually collapse; SOCP-MHE leverages its nonnegative auxiliary variables to precisely strip out the NLOS bias, consistently maintaining low RMSE.

---

```latex
\begin{figure}[htbp]
\centering
\includegraphics[width=\linewidth]{image/Experiment_Results_Final/Peer_Dimension1_NLOS_BiasMagnitudeSweep_Final.pdf}
\caption{Mean RMSE versus NLOS bias floor magnitude ($P_{\text{start}}=0.1$, $L_b=8$).}
\label{fig:dim1_mag}
\end{figure}
```

#### 3) 偏置分离机制验证 / Bias Separation Mechanism

为揭示 SOCP-MHE 在上述两组实验中始终保持稳定性能的内在机理，我们提取了求解器在每次蒙特卡洛运行中估计的 NLOS 偏置量，进行定量验证。

To reveal the mechanism behind SOCP-MHE's consistent stability in both sweeps, we extract the per-measurement NLOS bias estimates from the solver and perform quantitative validation.

---

```latex
\begin{figure}[htbp]
\centering
\includegraphics[width=\linewidth]{image/Experiment_Results_Final/Peer_Dimension1_BiasSeparation_Freq.pdf}
\caption{Bias-separation diagnostics for the probability sweep: (a) injected versus estimated bias magnitude; (b) mean absolute estimation error on all measurements and on true-NLOS measurements.}
\label{fig:dim1_bias_freq}
\end{figure}
```

```latex
\begin{figure}[htbp]
\centering
\includegraphics[width=\linewidth]{image/Experiment_Results_Final/Peer_Dimension1_BiasSeparation_Mag.pdf}
\caption{Bias-separation diagnostics for the magnitude sweep: (a) injected versus estimated bias; (b) mean absolute estimation error.}
\label{fig:dim1_bias_mag}
\end{figure}
```

如图 \ref{fig:dim1_bias_freq} 所示，随着 NLOS 污染链路占比增大，算法始终能有效跟踪偏置，全局偏置估计误差收敛至约 $3.7\,\mathrm{m}$；即便在极端工况 $P_{\mathrm{start}}=0.9$ 下，误分配给 LOS 链路的伪偏置仍不超过 $0.87\,\mathrm{m}$，表明偏置分离精度良好。如图 \ref{fig:dim1_bias_mag} 所示，当 NLOS 偏置超过 $10\,\mathrm{m}$ 时，算法能敏锐感知并完整吸收异常能量；当偏置较弱（如注入 $5\,\mathrm{m}$、叠加底噪后实际约 $6.94\,\mathrm{m}$）时，系统未刻意强行剥离（估计量降至 $1.97\,\mathrm{m}$）。这种对微弱噪声钝化、对剧烈偏置敏锐的自适应特性，正是 L1 正则化梯度门限（附录 B）的直接体现，有效避免了对随机高斯噪声的过度响应。

As shown in Fig. \ref{fig:dim1_bias_freq}, as the fraction of NLOS-contaminated links increases the solver consistently tracks the bias, with global bias estimation error converging to approximately $3.7\,\mathrm{m}$. Even under the extreme scenario $P_{\mathrm{start}}=0.9$, the spurious bias falsely attributed to LOS links stays below $0.87\,\mathrm{m}$, confirming accurate bias separation. Fig. \ref{fig:dim1_bias_mag} shows that when NLOS bias exceeds $10\,\mathrm{m}$, the solver acutely detects and fully absorbs the anomalous energy. Conversely, for mild bias (e.g., $5\,\mathrm{m}$ injected, $\approx 6.94\,\mathrm{m}$ with noise floor), the system does not force complete separation (estimated bias drops to $1.97\,\mathrm{m}$). This adaptive behavior—insensitive to mild Gaussian noise yet responsive to severe bias—is a direct manifestation of the L1 regularization subgradient threshold (Appendix B), effectively preventing over-response to random measurement noise.

---

### C. Dimension 2: Resilience to Communication Sparsity

本维度考察水声信道大面积成段中断（bursty outage）对定位稳定性的冲击。实验在密集障碍物（NLOS）背景之上叠加逐渐加剧的通信中断压力：每条链路的中断触发概率 $P_{\mathrm{start}}$ 从 $0$ 递增至 $0.3$，每次中断持续 $L_b=4$ 步。为更贴近实战，同时引入轻度弱 DR（$q_{\mathrm{pos}}=0.05$），使场景呈现复合压力。

This dimension examines the impact of large-scale bursty outage on localization stability. The experiment superimposes progressively severe communication outage atop dense obstacle (NLOS) conditions: the per-link outage trigger probability $P_{\mathrm{start}}$ is swept from $0$ to $0.3$, with each outage lasting $L_b=4$ steps. Mild weak DR ($q_{\mathrm{pos}}=0.05$) is introduced simultaneously to create a compound stress scenario.

---

```latex
\begin{figure}[htbp]
\centering
\includegraphics[width=\linewidth]{image/Experiment_Results_Final/Peer_Dimension2_BurstyDropout_Scatter_Final.pdf}
\caption{RMSE scatter plot versus bursty outage trigger probability $P_{\text{start}}$. Each dot represents one Monte Carlo run; filled circles and error bars denote the mean and standard deviation across runs.}
\label{fig:dim2_scatter}
\end{figure}
```

如图 \ref{fig:dim2_scatter} 所示，每个散点代表一次蒙特卡洛运行的全程均值 RMSE，实心圆点与误差棒分别表示多次运行的均值和标准差。随着 $P_{\mathrm{start}}$ 升高，网络更频繁地陷入成段断链状态，仅处理单步信息的滤波算法因连续观测缺失而迅速累积发散，表现为散点上扬且标准差急剧扩大。SOCP-MHE（红色散点及均值线）在高断链概率下并未明显溃退，表明其利用滑窗内残存的稀疏测量碎片在时域上锚定轨迹，即使通信极度匮乏仍维持优良的轨迹一致性。

As shown in Fig. \ref{fig:dim2_scatter}, each dot represents the full-trajectory mean RMSE of one Monte Carlo run; filled circles and error bars denote the across-run mean and standard deviation. As $P_{\mathrm{start}}$ increases, the network enters prolonged link-down states more frequently. Single-step filters rapidly accumulate drift when consecutive measurements are missing, manifested as upward scatter and exploding variance. SOCP-MHE (red dots and mean line) shows no significant collapse under high outage probability, demonstrating that it anchors the trajectory in time using the sparse measurement fragments remaining within the sliding window.

---

```latex
\begin{figure}[htbp]
\centering
\includegraphics[width=\linewidth]{image/Experiment_Results_Final/Peer_Trajectory_BrustyOutage.pdf}
\caption{Sample 2-D trajectories under bursty outage at $P_{\text{start}}=0.2$. Snapshot filters drift irreversibly during measurement gaps, whereas SOCP-MHE re-aligns upon communication recovery.}
\label{fig:dim2_traj}
\end{figure}
```

图 \ref{fig:dim2_traj} 给出了典型工况下的二维轨迹实例：快照式滤波方法在缺乏量测的路段发生了不可恢复的偏航，而 SOCP-MHE 借助滑窗内的时域几何约束，即便在频繁断链期间仍能维持推算轨迹的合理性，并在通信恢复的瞬间将估计路径强力拉回至真实轨迹。

Fig. \ref{fig:dim2_traj} presents representative 2-D trajectory snapshots: snapshot-style filters suffer irrecoverable drift during measurement-starved segments, whereas SOCP-MHE, constrained by the temporal-geometric structure within its sliding window, sustains reasonable trajectory estimation even through frequent outages and forcefully re-aligns the estimated path to the ground truth upon communication restoration.

---

### D. Dimension 3: Drift Suppression Under Weak DR

深远海作业中，UUV 惯导等航位推算（DR）模块受洋流扰动或强机动影响，可靠性常显著降级。此时互定位算法需在量测信息有限的条件下抑制由运动推算不可靠引发的累积偏航。本实验将位置过程噪声方差 $q_{\mathrm{pos}}$ 作为核心自变量，在 $[0.05,\;4.0]$ 范围内扫参，以隔离弱 DR 对各算法的影响。

In deep-sea operations, the reliability of UUV dead reckoning (DR) modules such as INS often degrades significantly due to bottom-current disturbances or aggressive maneuvers. Under such conditions, cooperative localization algorithms must suppress cumulative drift arising from unreliable motion predictions with limited measurement information. This experiment sweeps the position process noise variance $q_{\mathrm{pos}}$ over $[0.05,\;4.0]$ as the core independent variable to isolate the impact of weak DR.

---

```latex
\begin{figure}[htbp]
\centering
\includegraphics[width=\linewidth]{image/Experiment_Results_Final/Peer_Dimension3_WeakDR_QposSweep_Final.pdf}
\caption{Mean RMSE versus position process noise $q_{\text{pos}}$. Larger $q_{\text{pos}}$ corresponds to worse DR quality.}
\label{fig:dim3_qpos}
\end{figure}
```

如图 \ref{fig:dim3_qpos} 所示，横轴 $q_{\mathrm{pos}}$ 越大代表 UUV 每步不可预测的随机位移扰动越大、DR 系统置信度越低。当动力学模型不再可靠时，所有算法性能均出现不同程度的上扬，但对比方法因无法通过回溯历史辨伪，在持续波动噪声下迅速积累误差甚至发散。SOCP-MHE（红线）依靠滑窗内时序—几何联合优化，误差爬升速率明显更缓，始终保持全场最低水平。

As shown in Fig. \ref{fig:dim3_qpos}, larger $q_{\mathrm{pos}}$ corresponds to greater per-step unpredictable drift—i.e., worse DR quality and lower system confidence. When the dynamics model becomes unreliable, all algorithms exhibit rising RMSE, but the baselines rapidly accumulate errors and even diverge since they cannot cross-validate against historical information. SOCP-MHE (red line) leverages the temporal-geometric joint optimization within its sliding window, exhibiting a notably slower error growth rate and consistently remaining the lowest across the board.

---

```latex
\begin{figure}[htbp]
\centering
\includegraphics[width=\linewidth]{image/Experiment_Results_Final/Peer_Trajectory_TypicalScenarios.pdf}
\caption{Sample 2-D trajectories under varying DR quality. Classical filters drift away under weak DR, while SOCP-MHE sustains accuracy via geometric anchoring.}
\label{fig:dim3_traj}
\end{figure}
```

图 \ref{fig:dim3_traj} 给出了不同工况下的典型二维轨迹：在正常工况（$q_{\mathrm{pos}}=0.05$）下所有算法均能紧随真实轨迹，但随着 DR 质量恶化，传统滤波算法缺乏参考锚点、极易受 NLOS 误差牵引而发散。SOCP-MHE 凭借几何锚定与窗口平滑机制维持定位精度，估计轨迹始终收敛于真实路径附近。

Fig. \ref{fig:dim3_traj} presents representative 2-D trajectories: under normal conditions ($q_{\mathrm{pos}}=0.05$) all algorithms closely track the truth, but as DR quality deteriorates, classical filters lacking reference anchors are easily dragged off by NLOS-contaminated errors and diverge. SOCP-MHE sustains localization accuracy through geometric anchoring and window smoothing, keeping the estimated trajectory convergent near the true path.

---

### E. Dimension 4: Ablation Studies

本小节通过消融实验定量评估 SOCP-MHE 各核心模块的贡献。在五种典型极端压力场景（S1–S5：严重 NLOS、成段通信中断、弱航位推算、全局耦合极端工况、高 LOS 噪声稀疏拓扑）下，对以下变体进行对比：

- **SOCP-MHE（完整方法）**：包含所有设计模块的完整架构；
- **No Bias Var.**：取消 NLOS 偏置辅助变量，退化为传统 SOCP 方法；
- **No L1（$\lambda=0$）**：取消偏置向量的 $\ell_1$ 稀疏惩罚；
- **No Window（$L=1$）**：将滑窗退化为单步快照滤波器；
- **No SOCP**：替换为标准无约束 QP-SCP 求解，失去 SOCP 凸松弛边界。

This subsection quantitatively evaluates the contribution of each core module through ablation studies. Under five representative extreme stress scenarios (S1–S5: severe NLOS, bursty communication outage, weak DR, globally coupled extreme conditions, sparse topology with high LOS noise), the following variants are compared:

- **SOCP-MHE (Full)**: complete architecture with all design modules;
- **No Bias Var.**: conventional SOCP without NLOS bias auxiliary variables;
- **No L1 ($\lambda=0$)**: $\ell_1$ sparse penalty on the bias vector removed;
- **No Window ($L=1$)**: sliding window degenerates to a single-step snapshot filter;
- **No SOCP**: standard unconstrained QP-SCP solver, losing the SOCP relaxation boundary.

---

```latex
\begin{figure}[htbp]
\centering
\includegraphics[width=\linewidth]{image/Experiment_Results_Final/Peer_Dimension4_MethodAblation_Final.pdf}
\caption{Ablation study: RMSE (log scale) across five stress scenarios S1–S5. The complete SOCP-MHE is the only variant avoiding divergence in all scenarios.}
\label{fig:dim4_ablation}
\end{figure}
```

```latex
\begin{figure}[htbp]
\centering
\includegraphics[width=\linewidth]{image/Experiment_Results_Final/Peer_Dimension4_FalseBiasRate_Final.pdf}
\caption{False bias activation rate: fraction of LOS measurements erroneously assigned nonzero bias. Removing L1 regularization or window memory leads to catastrophic false activation.}
\label{fig:dim4_false_bias}
\end{figure}
```

实验结果（图 \ref{fig:dim4_ablation}–\ref{fig:dim4_false_bias}）揭示了各模块不可或缺的作用：

1. **L1 稀疏性**：取消 $\ell_1$ 正则化后，算法无法区分高斯量测噪声与 NLOS 异常偏置。如图 \ref{fig:dim4_false_bias} 所示，去除 $\lambda$ 导致伪偏置频繁错误激活（S5 工况下虚警率超 40\%），破坏了 LOS 链路的锚定作用。
2. **窗口记忆**：单步快照变体（$L=1$）在几乎所有具有时延压力的场景下均彻底崩溃（100\% 发散），证明在稀疏动态拓扑中，平滑局部非凸问题本质上须依赖历史时空几何的连续性。
3. **SOCP 松弛**：替换为 QP-SCP 后，对局部最优解的稳定跟踪能力显著下降，在三重耦合极端工况下最终误差增大近 $3\times$。

The experimental results (Figs. \ref{fig:dim4_ablation}–\ref{fig:dim4_false_bias}) reveal the indispensable role of each module:

1. **L1 Sparsity**: Without $\ell_1$ regularization, the algorithm cannot distinguish Gaussian measurement noise from NLOS anomalous bias. As shown in Fig. \ref{fig:dim4_false_bias}, removing $\lambda$ causes frequent erroneous activation of pseudo-bias (exceeding 40\% in S5), undermining the anchoring role of LOS links.
2. **Window Memory**: The single-step snapshot variant ($L=1$) collapses entirely (100\% divergence) in nearly all delay-stressed scenarios, proving that smoothing the locally non-convex problem fundamentally requires the continuity of historical spatio-temporal geometry in sparse, dynamic topologies.
3. **SOCP Relaxation**: Replacing with QP-SCP significantly degrades the ability to stably track local optima, with final error increasing nearly $3\times$ under triple-coupled extreme conditions.

---

## Appendix A: Detailed Derivation of Ray-length

本附录详细推导 III-B 节中式 (5) 的射线弧长闭式解。

1\. 几何微分关系

定义射线路径上任意一点的切线与水平面的夹角为 $\vartheta(z)$（掠射角）。基于 Snell 定律，在分层介质中射线参数（Snell constant）保持不变：

$$
\kappa = \frac{\cos\vartheta(z)}{c(z)} = \text{const}
$$

由几何定义，射线轨迹的斜率满足 $\frac{dz}{dr} = tan\vartheta(z)$。结合 Snell 定律可知：

$$
\tan\vartheta(z) = \frac{\sin\vartheta(z)}{\cos\vartheta(z)} = \frac{\sqrt{1 - \cos^{2}\vartheta(z)}}{\cos\vartheta(z)} = \frac{\sqrt{1 - \kappa^{2}c^{2}(z)}}{\kappa c(z)}
$$

因此，水平距离关于深度的微分方程为：

$$
\frac{dr}{dz} = cot\vartheta(z) = \frac{\kappa c(z)}{\sqrt{1 - \kappa^{2}c^{2}(z)}}
$$

2\. 弧长微元推导

在笛卡尔坐标系中，射线路径的弧长微元定义为 $ds = \sqrt{dr^{2} + dz^{2}}$。将其改写为关于 $z$ 的函数：

$$
ds = \sqrt{1 + \left( \frac{dr}{dz} \right)^{2}}dz
$$

将 $\frac{dr}{dz}$ 代入上式并通分化简：

$$
\begin{aligned}
ds & = \sqrt{1 + \frac{\kappa^{2}c^{2}(z)}{1 - \kappa^{2}c^{2}(z)}}dz \\
 & = \sqrt{\frac{\left( 1 - \kappa^{2}c^{2}(z) \right) + \kappa^{2}c^{2}(z)}{1 - \kappa^{2}c^{2}(z)}}dz \\
 & = \frac{1}{\sqrt{1 - \kappa^{2}c^{2}(z)}}dz
\end{aligned}
$$

3\. 积分求解

射线总长度为路径积分 $\mathcal{l} = \int_{z_{i}}^{z_{j}}ds$。引入换元 $u(z) = \kappa c(z) = \kappa(b + \tau z)$，则微分关系为 $du = \kappa\tau dz$。代入弧长公式得：

$$
\mathcal{l} = \int_{z_{i}}^{z_{j}}\frac{1}{\sqrt{1 - u^{2}}}\frac{du}{\kappa\tau} = \frac{1}{\kappa\tau}\left\lbrack \arcsin\left( u(z) \right) \right\rbrack_{z_{i}}^{z_{j}} = \frac{1}{\kappa\tau}\left( \arcsin\left( \kappa c\left( z_{j} \right) \right) - \arcsin\left( \kappa c\left( z_{i} \right) \right) \right)
$$

利用关系式 $\arcsin\left( \kappa c(z) \right) = \frac{\pi}{2} - \arccos\left( \kappa c(z) \right) = \frac{\pi}{2} - \vartheta(z)$，上式可化简为：

$$
\mathcal{l =}\frac{\vartheta\left( z_{i} \right) - \vartheta\left( z_{j} \right)}{\kappa\tau}
$$

结合正文中的边界条件及三角变换消去 $\kappa$，即可得到闭式解 (5)。

## Appendix B: Theoretical Derivation of Sparse Bias Modeling

为了从数学上揭示L1正则化诱导的 NLOS 偏置量分离及抑制机理，我们考察在给定系统状态 $x$ 下，针对单一偏差变量 $b_{ij,t}$ 的局部最优化子问题。记当前观测残差为 $r_{ij,t} = y_{ij,t} - \mathcal{l}_{ij,t}(x)$，相关的凸子问题为：

$$
\min_{b_{ij,t} \geq 0}\mathcal{J}\left( b_{ij,t} \right) = \frac{1}{\sigma}\left| r_{ij,t} - b_{ij,t} \right| + \lambda b_{ij,t}
$$

该问题的最优解 $b_{ij,t}^{*}$ 必须满足一阶最优性条件（KKT条件）。分析其在 $b_{ij,t} = 0$ 处的次梯度（Subgradient）：

$$
\partial\mathcal{J}(b)|_{b = 0} = \left\{ - \frac{v}{\sigma} + \lambda + \mu \mid v \in \partial\left| r_{ij,t} \right|,\mu \leq 0 \right\}
$$

这一条件表明 $b_{ij,t}$ 的激活受制于正则参数 $\lambda$ 决定的**梯度门限**。在联合优化过程中，该机制充当了选择器：小幅度的随机噪声则保留在拟合项中，而大幅度的异常残差（NLOS）会被 $b_{ij,t}$ 量化以降低总代价。这种自动分离特性使得算法无需先验分类即可实现对 NLOS 的有效抑制。

$$


$$

## Appendix C: Derivatives of the Ray-Length Function

本附录推导注记 1 及式 (18a) 中所用的 $f'(r)$ 与 $f''(r)$。由式 (5)–(8)，弧长 $\ell_{ij,t}$ 在深度与 SSP 参数给定后是 $r = \lVert\mathbf{p}_{i,t}-\mathbf{p}_{j,t}\rVert_2$ 的一元函数 $f(r)$。以下省略下标 $ij,t$。

This appendix derives $f'(r)$ and $f''(r)$ used in Remark 1 and Eq. (18a). From Eqs. (5)–(8), once depths and SSP parameters are fixed, the arc-length $\ell_{ij,t}$ reduces to a univariate function $f(r)$ of the horizontal distance $r = \lVert\mathbf{p}_{i,t}-\mathbf{p}_{j,t}\rVert_2$. Subscripts $ij,t$ are suppressed below.

### C.1 预备定义 (Preliminary Definitions)

由式 (7)–(8) 定义

Following Eqs. (7)–(8), define

$$
\beta(r) = \arctan\!\left(\frac{\Delta z}{r}\right),\quad \alpha(r) = \arctan(Kr),
$$

其中 $\Delta z = z_j - z_i$，$K = \frac{\tau}{2c_0+\tau(z_i+z_j)}$。它们的一、二阶导数分别为

where $\Delta z = z_j - z_i$ and $K = \frac{\tau}{2c_0+\tau(z_i+z_j)}$. Their first and second derivatives are

$$
\beta'(r) = \frac{-\Delta z}{r^2+\Delta z^2},\qquad \beta''(r) = \frac{2r\,\Delta z}{(r^2+\Delta z^2)^2},
$$

$$
\alpha'(r) = \frac{K}{1+K^2r^2},\qquad \alpha''(r) = \frac{-2K^3r}{(1+K^2r^2)^2}.
$$

利用 $\vartheta_j - \vartheta_i = 2\alpha$ 和 $\cos\vartheta_j = \cos(\beta+\alpha)$，弧长函数写为

Using $\vartheta_j - \vartheta_i = 2\alpha$ and $\cos\vartheta_j = \cos(\beta+\alpha)$, the arc-length function becomes

$$
f(r) = C\cdot\frac{\alpha(r)}{\cos(\beta(r)+\alpha(r))},\qquad C \triangleq \frac{2(c_0+\tau z_j)}{\tau}.
$$

### C.2 一阶导数 (First Derivative)

取对数后对 $r$ 求导：

Taking the logarithm and differentiating with respect to $r$:

$$
\ln f = \ln C + \ln\alpha - \ln\cos(\beta+\alpha),
$$

$$
\frac{f'}{f} = \frac{\alpha'}{\alpha} + \tan(\beta+\alpha)\cdot(\beta'+\alpha').
$$

记 $\varphi(r)\triangleq\frac{\alpha'}{\alpha}+\tan(\beta+\alpha)\cdot(\beta'+\alpha')$，则

Let $\varphi(r)\triangleq\frac{\alpha'}{\alpha}+\tan(\beta+\alpha)\cdot(\beta'+\alpha')$, then

$$
f'(r) = f(r)\,\varphi(r).\quad(\text{C.1})
$$

### C.3 二阶导数 (Second Derivative)

对 (C.1) 再求导，由乘积法则 $f'' = f'\varphi + f\varphi'$。将 $\varphi' = A_1 + A_2$ 分为两项：

Differentiating (C.1) again by the product rule gives $f'' = f'\varphi + f\varphi'$. Splitting $\varphi' = A_1 + A_2$:

$$
A_1 = \frac{d}{dr}\!\left[\frac{\alpha'}{\alpha}\right] = \frac{\alpha''\alpha-(\alpha')^2}{\alpha^2},
$$

$$
A_2 = \frac{d}{dr}\!\big[\tan(\beta+\alpha)(\beta'+\alpha')\big] = \sec^2(\beta+\alpha)\,(\beta'+\alpha')^2 + \tan(\beta+\alpha)\,(\beta''+\alpha'').
$$

从而

Hence

$$
f''(r) = f'(r)\,\varphi(r) + f(r)\big[A_1 + A_2\big].\quad(\text{C.2})
$$

式 (C.1)、(C.2) 与 C.1 节中 $\alpha',\alpha'',\beta',\beta''$ 的表达式一起，构成了 $f'(r)$ 和 $f''(r)$ 的完整解析公式，可直接用于数值计算。

Equations (C.1) and (C.2), together with the expressions for $\alpha',\alpha'',\beta',\beta''$ in Section C.1, form the complete analytical formulae for $f'(r)$ and $f''(r)$, which can be directly evaluated numerically.

### C.4 等声速极限验证 (Constant-Speed Limit Verification)

当 $\tau\to0$ 时，$K\to0$，$\alpha(r)\to0$。由 $\lim_{K\to0}C\cdot\arctan(Kr)=r$ 和 $\cos(\beta+\alpha)\to\cos\beta = r/\sqrt{r^2+\Delta z^2}$，可得

When $\tau\to0$, one has $K\to0$ and $\alpha(r)\to0$. From $\lim_{K\to0}C\cdot\arctan(Kr)=r$ and $\cos(\beta+\alpha)\to\cos\beta = r/\sqrt{r^2+\Delta z^2}$, it follows that

$$
\lim_{\tau\to0}f(r) = \sqrt{r^2+\Delta z^2}.
$$

对该极限函数求导得

Differentiating this limit function gives

$$
\lim_{\tau\to0}f'(r) = \frac{r}{\sqrt{r^2+\Delta z^2}},\qquad \lim_{\tau\to0}f''(r) = \frac{\Delta z^2}{(r^2+\Delta z^2)^{3/2}}.
$$

此时 $f''(r)\ge0$，Hessian 半正定，即直线传播下量测约束为凸。将 $\tau=0$ 代入 (C.1)–(C.2) 并用洛必达法则可得到相同结果，验证了推导的自洽性。

Here $f''(r)\ge0$ holds, so the Hessian is positive semi-definite—the measurement constraint is convex under straight-line propagation. Substituting $\tau=0$ into (C.1)–(C.2) and applying L'Hôpital's rule gives the same result, which confirms the self-consistency of the derivation.
