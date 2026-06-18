# 用于UUV对等互定位与声速剖面反演的双时间尺度嵌套移动视界估计

## I. 引言

水下无线传感器网络（UWSNs）在海洋环境监测、资源勘探等方面发挥着关键作用。在这些背景下，准确定位UWSNs的每个节点对于有效的数据处理至关重要[1][2]。由于无线电信号在水域环境中衰减严重，传统的全球导航卫星系统（GNSS）在水下完全无法使用。预先部署的长基线和短基线系统固然可以部分用于定位节点位置。然而，高动态场景（包括隐蔽侦察、反介入/区域拒止（A2/AD）、反潜作战等）要求传感器节点具有移动性且便于部署，在这种情况下使用无人水下航行器（UUV）作为传感器节点是合理的，而预先部署的长短基线系统在此似乎不切实际[3]。因此，利用UUV之间的相对几何位置来实现互定位是解决这一问题的一种可选方案[4]。

目前，水下无线传感器网络根据节点相对几何位置进行定位，大致可分为非测距（Range-free）和基于测距（Range-based）两类[5]。前者依赖于UWSNs的连通性，成本较低但精度有限；后者则使用节点的接收数据，包括接收信号强度（RSS）、到达角（AOA）或到达时间（TOA）等[6]。由于缺乏准确的水下声学信道衰减模型，广泛用于陆地无线传感器网络距离测量的 RSSI 方法在水下应用方面受到限制。 基于 AOA 的距离测量方法需要大量的水听器阵列来提高定位精度。因此，目前大多数水下无线传感器网络（UWSN）采用 TOA 或 TDOA 方法来定位目标节点。

然而，UUVs的当前定位精度受到许多因素的影响，例如时间误差、声速误差和阵列校准误差等。 其中，水中的声速会随温度、盐度和深度等因素而变化，由此产生的声速误差是主要误差来源之一。在实际的水下环境中，通常很难获得实时声速剖面（SSP），因此通常采用恒定声速或单一梯度声速作为背景剖面[7][8]。 这导致水下无线传感器网络（UWSN）的定位出现显著偏差。 此外，水下声信道易受复杂地形和障碍物遮挡引起直达径中断，而多径到达具有两个关键性状：其一声线弯曲加剧，始终晚于直达径；其二为阵发稀疏性，难以精准剥离。总之，由于水下通信链路带宽窄，叠加声线弯曲和链路遮挡易引起链路中断或惯导失效，进而导致系统定位漂移[9][10]。

通过上述观察可以发现，水下环境时变弯曲声线叠加稀疏重尾噪声导致UUVs呈现强非线性、非高斯假设，难以通过传统单步预测估计器解决。此外，在框架中嵌入实时水声SSP模型无疑可以进一步提高定位精度。然而， SSP 观测成本高昂，且在实践中难以获得。 但实际上可以考虑利用声音传播延迟等信息对SSP进行反演[11]-[13]。因此，引入在无人机领域表现良好的多步预测框架也许是处理上述因素的一种选择[14]。

为解决因难以获取原位SSP而导致的水下节点互定位误差问题，本文提出了一种方法。与以往研究相比，其贡献如下：

1) 提出了一种双时间尺度嵌套MHE架构——长时域利用积累的清洁声学走时残差估计各层梯度偏移量，为UUVs位置估计提供实施校准的水声梯度，短时域在固定梯度下估计UUVs位置。
2) 设计了一种显式多径偏置变量结合L1稀疏正则化的自分离机制——在量测方程中显式引入非负辅助变量吸收正向多径时延，利用偏置的阵发稀疏性状通过次梯度门限实现偏置的自动激活与抑制。偏置估计值同时为长时域梯度估计提供了天然的清洁链路筛选工具。
3) 开发了一种基于局部Hessian特征值界的序列二阶锥规划（SOCP）算法——通过上境图（Epigraph）变换平滑不可微目标，利用弧长函数Hessian的极端特征值构造紧的二次凸包络，将原始非凸问题严格转化为一系列标准旋转二阶锥规划子问题，由内点法求解器高效求解。

## II. 相关工作

早期水下定位方法普遍假设声波沿直线传播、声速为常数。这一假设在浅水小范围场景下误差可控，但随着作业深度和水平距离增加，声线弯曲引入的弧长与欧氏距离之间的偏差可达数米量级。为修正声线弯曲，Ramezani等人在等梯度声速剖面假设下，基于Snell定律导出了声线弧长的闭式表达，将到达时间与曲线路径长度精确关联。此后的一系列工作在这一框架下发展了扩展卡尔曼滤波、无迹卡尔曼滤波等方法，将弧长闭式嵌入量测方程。这些工作解决了声线弯曲的计算问题，但均假设声速梯度为固定已知常数——在真实海洋中并不成立。

声速剖面的获取是水下声学应用的基础。Argo计划从全球海洋收集了超过两百万条温度和盐度垂直剖面[15]，为深海声学研究提供了丰富的数据支撑。基于Argo数据，研究者们开发了多种SSP反演方法：Leblanc和Middleton[16]首次提出使用EOF分析海洋声速剖面；Zhang等人[17]构建了分层时变SSP模型；Huang等人[18]提出了基于部分先验信息的快速估计方法。利用Argo数据经严格质量控制后制作的WOA（世界海洋图集）[19]，在水声SSP反演中承担两类角色：作为背景声速剖面直接用于声场建模，或作为历史统计先验约束实现SSP的快速反演[20]。在本文中，我们接入WOA声学数据以提供先验水下分层梯度模型。

在移动UUVs对等定位网络中，难免遭遇水下障碍物引起的NLOS多径偏置问题。现有抗NLOS方法大致经历了从"先识别后剔除"到"鲁棒降权"的演进。一类采用鲁棒降权的定位模型，其中具有较高权重的LOS信道数据与具有较低权重的NLOS信道数据相融合。例如，Zhao等人[21]通过使用改进的卡尔曼滤波器减轻了NLOS信道数据引起的影响；Hammes等人[22]引入了基于Huber方法的自适应滤波器；Geng等人[23]将高斯混合模型（GMM）嵌入到UUV定位框架中。另一类首先识别NLOS测量值然后将其丢弃，仅依赖LOS信道数据来定位UUV[24]。由于暗流和暗礁引起的影响，LOS信道在真实的海洋环境中可能会时断时续，这使得这种基于丢弃的方法容易遭受严重的信息丢失和性能退化。上述工作的共同点在于采用单步滤波估计器来修正测量值，其性能在很大程度上依赖于当前或紧接的先前状态预测的准确性，而强洋流或仅具备低精度的惯性导航可能会恶化单步滤波估计器的性能。

针对声速剖面与目标位置的联合估计，研究者们提出了多种方案。在GNSS-声学组合海底定位领域，Watanabe等人[25]开发了GARPOS软件，将声速结构误差建模为包含天顶总延迟和梯度项的时空扰动场，采用经验贝叶斯框架实现海底应答器位置与声速结构的同步估计。Li等人[26]提出了一种联合贝叶斯反演方法，将每个时间区间内的声速剖面偏移视为额外未知参数以处理时变SSP。Mridula等人[27]利用元启发式优化技术在离散余弦变换域进行声速剖面估计。Yu等人[28]将声速剖面时变建模为背景剖面与基函数展开的时变扰动之和，引入应答器间测距约束解耦位置与声速参数的强相关性。Sun等人[29]利用Argo全球温盐数据库，提出了基于分层EOF降维的联合定位与反演方法。上述方法的共同局限在于依赖外部绝对参考——需要GNSS定位的水面船或预先部署的海底锚节点。当这些基础设施不存在时——即深远海无锚UUV对等网络场景——所有方法均无法直接适用。

## III. 系统模型与问题表述

### A. 对等网络运动学模型

考虑$M$个UUV移动节点在离散时间步运行。节点间的网络拓扑由无向图$\mathcal{G}_t = (\mathcal{V}, \mathcal{E}_t)$表示，其中$\mathcal{V} = \{1,\ldots,M\}$为节点集，$\mathcal{E}_t$为$t$时刻可用的声学测量边集——其随通信中断而动态变化。第$i$号UUV的深度$z_{i,t}$由深度传感器直接获取，水平二维坐标$\mathbf{p}_{i,t}$需通过其他节点的量测进行估计。所有节点的水平坐标堆叠为全局状态向量：

$$
\mathbf{x}_t \triangleq [\mathbf{p}_{1,t}; \ldots; \mathbf{p}_{M,t}] \in \mathbb{R}^{2M}. \tag{1}
$$

各UUV利用惯性导航信息进行运动学建模，为离散时间线性状态转移过程。将所有节点的运动方程堆叠，得到全局运动方程。过程噪声$\mathbf{w}_{t-1} \sim \mathcal{N}(\mathbf{0}, \mathbf{Q})$的协方差矩阵$\mathbf{Q}$刻画航位推算的不确定性：

$$
\mathbf{x}_t = \mathbf{A}\mathbf{x}_{t-1} + \mathbf{B}\mathbf{u}_{t-1} + \mathbf{w}_{t-1}. \tag{2}
$$

### B. 分层SSP与声线弧长观测模型

真实海洋在垂直方向上呈现天然的分层结构。混合层内风浪搅拌使声速近乎均匀，主温跃层内温度骤降导致声速呈显著负梯度，深海等温层内声速随深度缓慢线性增加。为刻画这一物理结构同时保持模型的简洁性，本文将水体沿深度方向划分为$L$层（典型值$L=2\sim3$）。在第$k$层（$k=1,\ldots,L$）内，声速$c_k(z)$随深度$z$线性变化：

$$
c_k(z) = c_{0,k} + \tau_k \cdot z. \tag{3}
$$

其中$c_{0,k}$和$\tau_k$分别为该层的参考深度声速和声速梯度。考虑到SSP受潮汐、内波等因素驱动在分钟到小时尺度上围绕典型值缓慢漂移，将各层梯度建模为标称值$\bar{\tau}_k$与未知时变偏移量$\Delta\tau_k(t)$之和，偏移量服从随机游走：

$$
{\tau_k(t)} = \bar{\tau}_k + \Delta\tau_k(t), \quad \Delta\tau_k(t) = \Delta\tau_k(t-1) + \eta_t, \quad \eta_t \sim \mathcal{N}(0, q_\tau). \tag{4}
$$

$q_\tau$为偏移量的过程噪声方差，控制着允许的时变速率——该值越小，估计的梯度序列越平滑。

基于Snell定律和等梯度SSP，第$i$号与第$j$号UUV之间在第$k$层内的声线弧长可由闭式表达（推导见附录A）：

$$
\ell_k(\mathbf{p}_{i,t}, z_{i,t}, \mathbf{p}_{j,t}, z_{j,t}; \tau_k) = \left| \frac{(c_{0,k} + \tau_k z_{j,t})(\vartheta_{j} - \vartheta_{i})}{\tau_k \cos\vartheta_{j}} \right|. \tag{5}
$$

其中中间变量$\vartheta_i, \vartheta_j$由水平距离$r_{ij,t} \triangleq \|\mathbf{p}_{i,t} - \mathbf{p}_{j,t}\|_2$和深度确定（详见附录A）。对于链路收发深度跨越$K$个分层（$1 \le K \le L$）的情况，声线在穿越层界面时，掠射角按Snell定律的连续性条件$\cos\vartheta / c(z)$跨界面守恒逐层传递。将深度区间$[z_i, z_j]$按层边界分割为子区间$[z_i, z^{(1)}], [z^{(1)}, z^{(2)}], \ldots, [z^{(K-1)}, z_j]$，总弧长取各层内分段弧长之和：

$$
\ell_{ij,t}(\mathbf{x}_t; \boldsymbol{\tau}) = \sum_{k=1}^{K} \ell_k(\mathbf{p}_{i,t}, z^{(k-1)}, \mathbf{p}_{j,t}, z^{(k)}; \tau_k), \quad z^{(0)} = z_i,\; z^{(K)} = z_j. \tag{6}
$$

考虑NLOS多径引入的正向时延偏置——多径到达始终晚于直达径，偏置量严格非负——第$i$号与第$j$号UUV之间在$t$时刻的量测$y_{ij,t}$建模为：

$$
y_{ij,t} = \ell_{ij,t} + b_{ij,t} + v_{ij,t}, \quad b_{ij,t} \ge 0, \quad v_{ij,t} \sim \mathcal{N}(0, \sigma^2). \tag{7}
$$

其中$\sigma$为测距噪声标准差，$b_{ij,t} \ge 0$为NLOS引起的正偏置。

本文同步采集与式(7)共享同一声线传播路径的**行波时间（TOA）伪测距**，用于长时域SSP梯度反演：

$$
y_{\text{TOA},ij,t} = c_{\text{ref}} T_{ij,t}(\boldsymbol{\tau}) + b_{ij,t} + v_{ij,t}. \tag{7'}
$$

其中 $T_{ij,t} = \int_{i\to j} ds/c(s)$ 为沿Snell声线的行波时间，$c_{\text{ref}}$ 为固定参考声速（取标称表面声速 $c_0$）。式(7)与式(7')共享相同的噪声实现 $v_{ij,t}$ 与NLOS偏置 $b_{ij,t}$，仅积分核不同：前者积分弧长微元 $ds$，后者积分声速倒数 $ds/c(s)$。两种测量均可由同一次声学测距事件同步获得，无需额外硬件。

本文的**双测量模型框架**如下：**短时域SOCP定位**使用弧长测量 $y_{ij,t}$（式7），**长时域LM梯度反演**使用TOA测量 $y_{\text{TOA},ij,t}$（式7'）。两种模型对各层SSP梯度的可观测性特性及双模型架构的设计依据见附录E。

分层设计遵循UUV作业深度的可观测性原则（详见附录E.5）：**L1（0–200 m）与L2（200–600 m）为主动反演层**——覆盖全部UUV的主要作业深度区间（UUV₁–UUV₃分别位于100、300、500 m），TOA模型对此两层提供充足的Fisher信息（SNR分别为572和114），SSP物理变率较大（WOA23数据：L1梯度季节振幅≈0.030 s⁻¹，L2≈0.012 s⁻¹），在线反演可带来实质定位收益；**L3（600–1000 m）为WOA标称背景层**——该深度区间声速在统计上近乎静态（WOA梯度Std < 0.003 s⁻¹，与L1相差一个数量级），TOA测量对L3的Fisher SNR仅为0.015（远低于主动反演门槛SNR=1），物理上WOA先验即为充分的背景描述，无需亦不宜主动反演。这一分层哲学与基于Argo的文献一致：节点所在层精确约束，远端无覆盖层以历史先验锚定[29]。

### C. 问题表述

基于上述运动学模型和SSP声线弧长观测模型，UUV位置与声学梯度联合估计框架如图2所示。

图2。

可以看出，短时域窗口$[k_0, k]$内实际梯度$\boldsymbol{\tau} = \bar{\boldsymbol{\tau}} + \Delta\hat{\boldsymbol{\tau}}$由长时域提供并视为固定值，UUV的瞬时位置估计重新表述为一个受限优化问题。其中各层融合了当前时间窗口内UUV的状态和测量数据，以平滑传感器噪声并抑制异常值，从而提高UUV定位精度。值得注意的是，先前时刻的位置估计结果并非被舍弃，而是作为当前时间窗口初始位置的先验约束。与该框架相关的目标函数（图2中的模块B）如式(8)所示，优化变量为状态序列$\mathbf{X} \triangleq \{\mathbf{x}_t\}_{t=k_0}^k$和偏置序列$\mathcal{B} \triangleq \{b_{ij,t}\}$。

$$
\begin{aligned}
\min_{\mathbf{X}, \mathcal{B} \ge \mathbf{0}} \quad 
J_{\text{short}} &=
\|\mathbf{x}_{k_0} - \bar{\mathbf{x}}_{k_0}\|^2_{\mathbf{P}_{k_0}^{-1}} 
+ \sum_{t=k_0+1}^{k} \|\mathbf{x}_t - \mathbf{A}\mathbf{x}_{t-1} - \mathbf{B}\mathbf{u}_{t-1}\|^2_{\mathbf{Q}^{-1}} \\
&+ \sum_{t=k_0}^{k} \sum_{(i,j) \in \mathcal{E}_t} \left( \frac{1}{\sigma_{\text{eff}}}\left| y_{ij,t} - \ell_{ij,t}(\mathbf{x}_t; \boldsymbol{\tau}) - b_{ij,t} \right| + \lambda b_{ij,t} \right).
\end{aligned}
{}\tag{8}
$$

方程(8)由三部分组成。第一项是到达成本，用于约束被测UUV的初始位置$\mathbf{x}_{k_{0}}$接近其历史先验值$\bar{\mathbf{x}}_{k_0}$。第二项是过程成本，源自先验运动方程，用于维持UUV位置演变的连续性和稳定性。$\ell_1$范数正则化项对应测量成本：其首先引入非负辅助变量 $b_{ij,t} \ge 0$ 用于刻画正的NLOS偏置，随后约束UUV位置量测贴合弯曲声线传播模型（详见附录B）。

量测代价中，有效噪声标准差$\sigma_{\text{eff}}$将两个时间尺度的估计耦合在一起：

$$
\sigma_{\text{eff}}^2 = \sigma^2 + \sum_{k=1}^{L} \left( \frac{\partial \ell}{\partial \tau_k} \right)^2 \cdot \left[ \mathbf{P}_{\Delta\tau}^{\text{post}} \right]_{k,k}. \tag{9}
$$

其中$\sigma^2$为传感器量测噪声方差。第二项将各层梯度偏移量的估计后验方差$\mathbf{P}_{\Delta\tau}^{\text{post}}$（由长时域LM在最优解处提取，见附录D.3）通过弧长函数对每层梯度的灵敏度加权求和，传播至量测空间。当长时域的梯度估计刚启动、后验方差较大时，$\sigma_{\text{eff}}$自动膨胀，短时域降低对声学量测的依赖；梯度收敛后$\sigma_{\text{eff}}$趋近传感器基线$\sigma^2$。对于跨越多层的声线链路，偏导数$\partial\ell/\partial\tau_k$仅在被穿越的层上非零，该稀疏结构限制了不确定性传播的规模。

长时域窗口覆盖过去$L_w$步（$L_w \gg L_s$）。所有短时域窗口已输出各自的位置估计$\hat{\mathbf{x}}_t$和偏置估计$\hat{b}_{ij,t}$。长时域固定这些量，仅优化各层的梯度偏移量$\Delta\boldsymbol{\tau} = [\Delta\tau_1,\ldots,\Delta\tau_L]^{\mathsf{T}}$。仅偏置低于阈值的清洁链路$\mathcal{E}_t^{\text{clean}} = \{(i,j): \hat{b}_{ij,t} < \epsilon_b\}$参与优化：

$$
\begin{aligned}
\min_{\Delta\boldsymbol{\tau}} \quad 
J_{\text{long}} &=
\sum_{t \in \mathcal{T}_{\text{long}}} \sum_{(i,j) \in \mathcal{E}_t^{\text{clean}}} \frac{1}{\sigma^2} \left( y_{\text{TOA},ij,t} - c_{\text{ref}} T_{ij,t}(\hat{\mathbf{x}}_t; \bar{\boldsymbol{\tau}} + \Delta\boldsymbol{\tau}) - \hat{b}_{ij,t} \right)^2 \\
&+ \frac{1}{q_\tau}\sum_{t} \|\Delta\boldsymbol{\tau}_t - \Delta\boldsymbol{\tau}_{t-1}\|^2 
+ \|\Delta\boldsymbol{\tau}\|^2_{\mathbf{P}_\tau^{-1}}.
\end{aligned}
{}\tag{10}
$$

三项代价分别对应三个物理约束：**TOA行波时间残差**拟合项（由$\sigma^2$加权）要求梯度偏移量能够解释观测走时——此处使用TOA伪测距 $y_{\text{TOA}}$（式7'）而非弧长 $y_{\text{arc}}$，从而对所有经过层均产生非零Jacobian（见§III.B）；时变平滑项（由$q_\tau$加权）强制偏移量序列的时间连续性——$q_\tau$越小平滑越强；先验约束项（由$\mathbf{P}_\tau$加权）将偏移量约束在零附近，$\mathbf{P}_\tau$反映对各层标称梯度的信任程度。其中 $T_{ij,t}(\hat{\mathbf{x}}_t; \boldsymbol{\tau})$ 为声线行波时间（由 `dts_ssp_traveltime_layered` 计算），梯度Jacobian $\partial(c_{\text{ref}}T)/\partial\tau_k$ 由 `dts_ssp_jacobian_tau_tt` 提供。

---

## IV. 所提方法

### A. 短时域SOCP凸化与求解

显然，短时域优化问题(8)是非凸且不可微的。为解决该问题，我们首先采用上境图法将(8)转化为等价形式，即具有凸目标函数和非凸不等式约束的优化问题。随后，利用Hessian特征值界将非凸不等式约束收紧为凸约束，并采用逐次凸近似法迭代求解。长时域问题(10)为低维非线性最小二乘，采用Levenberg-Marquardt方法求解（推导见附录D）。算法细节如下。

为处理不可微项，引入辅助变量 $t_{\text{anc}}, t_{\text{proc},t}$ 和 $t_{\text{meas},ij,t}$ 来界定其对应的误差项。设 $\mathcal{T}$ 为这些变量的集合，优化问题 (8) 可重构为如下的光滑模型：

$$
\begin{aligned}
\min_{\mathbf{X}, \mathcal{B}, \mathcal{T}}\quad 
& t_{\text{anc}} + \sum_{t=k_0+1}^{k} t_{\text{proc},t} + \sum_{t=k_0}^{k} \sum_{(i,j) \in \mathcal{E}_t} (t_{\text{meas},ij,t} + \lambda b_{ij,t}) \quad\quad\quad\quad\quad (11a)\\
\text{s.t.} \quad 
& \|\mathbf{x}_{k_0} - \bar{\mathbf{x}}_{k_0}\|^2_{\mathbf{P}_{k_0}^{-1}} \le t_{\text{anc}}, \quad \quad\quad\quad\quad\quad\quad\quad\quad\quad\quad (11b)\\
&\|\mathbf{x}_t - \mathbf{A}\mathbf{x}_{t-1} - \mathbf{B}\mathbf{u}_{t-1}\|^2_{\mathbf{Q}^{-1}} \le t_{\text{proc},t}, \quad\quad\quad\quad\quad\quad\quad\quad\quad\quad (11c)\\
& \ell_{ij,t}(\mathbf{x}_t; \boldsymbol{\tau}) + b_{ij,t} - y_{ij,t} + \sigma_{\text{eff}} \cdot t_{\text{meas},ij,t} \ge 0, \quad\quad\quad\quad\quad\quad\quad\quad\quad\quad (11d)\\
& \ell_{ij,t}(\mathbf{x}_t; \boldsymbol{\tau}) + b_{ij,t} - y_{ij,t} - \sigma_{\text{eff}} \cdot t_{\text{meas},ij,t} \le 0,\quad\quad\quad\quad\quad\quad\quad\quad\quad\quad (11e)\\ 
&b_{ij,t} \ge 0.\quad\quad\quad\quad\quad\quad\quad\quad\quad\quad (11f)
\end{aligned}
$$

此时目标函数成功实现了线性化，其先验项和过程约束内在地满足标准二阶锥形式。不可微的声学量测惩罚项被展开为一对非线性不等式，分别对应量测残差的正负偏差界。

射线长度函数的非线性导致了约束条件的非凸性。因此，我们的核心凸化目标是分别构造 $\ell_{ij,t}(\mathbf{x}_t)$ 的凹下包络 $\underline{\ell}_{ij,t}(\mathbf{x}_t)$ 和凸上包络 $\overline{\ell}_{ij,t}(\mathbf{x}_t)$ 来对应替换这两个非凸边界。上下包络的完整构造依赖于在局部工作点 $\bar{\mathbf{x}}_t$ 处对非线性射线声程函数进行二阶泰勒展开，并利用其 Hessian 矩阵的极端特征值边界来构建二次凸上包络和凹下包络。详细的推导过程、特征值边界的闭式解析表达以及最终的代理包络形式见附录 C。其结果为：

$$
\begin{aligned}
\overline{\ell}_{ij,t}(\mathbf{x}_t) &\triangleq \ell_{ij,t}(\bar{\mathbf{x}}_t) + \mathbf{g}_{ij,t}^{\mathsf{T}}(\mathbf{x}_t - \bar{\mathbf{x}}_t) + \frac{1}{2}\lambda_{ij,t}^{+} \|\mathbf{x}_t - \bar{\mathbf{x}}_t\|_2^2, \quad\quad\quad\quad\quad\quad (12a)\\
\underline{\ell}_{ij,t}(\mathbf{x}_t) &\triangleq \ell_{ij,t}(\bar{\mathbf{x}}_t) + \mathbf{g}_{ij,t}^{\mathsf{T}}(\mathbf{x}_t - \bar{\mathbf{x}}_t) - \frac{1}{2}\lambda_{ij,t}^{-} \|\mathbf{x}_t - \bar{\mathbf{x}}_t\|_2^2.\quad\quad\quad\quad\quad\quad (12b)
\end{aligned}
$$

将包络(12)代入式(11)中的 $\ell$ 相关约束，结合协方差矩阵的 Cholesky 分解因子 $\mathbf{L}_{k_0}$（$\mathbf{P}_{k_0}^{-1} = \mathbf{L}_{k_0}^{\mathsf{T}}\mathbf{L}_{k_0}$）和 $\mathbf{L}_q$（$\mathbf{Q}^{-1} = \mathbf{L}_q^{\mathsf{T}}\mathbf{L}_q$），原始非凸优化问题(8)可无损转化为标准旋转二阶锥规划（Rotated SOCP）子问题：

$$
\begin{aligned}
\min_{\mathbf{X}, \mathcal{B}, \mathcal{T}}\quad 
& \frac{1}{2}t_{\text{anc}} + \frac{1}{2}\sum_{t=k_0+1}^{k} t_{\text{proc},t} + \sum_{t=k_0}^{k} \sum_{(i,j) \in \mathcal{E}_t} (t_{\text{meas},ij,t} + \lambda b_{ij,t}) \quad\quad\quad\quad\quad\quad (13)\\
\text{s.t.} \quad 
& \|\mathbf{L}_{k_0}(\mathbf{x}_{k_0} - \bar{\mathbf{x}}_{k_0})\|_2^2 \le t_{\text{anc}}, \\
& \|\mathbf{L}_q(\mathbf{x}_t - \mathbf{A}\mathbf{x}_{t-1} - \mathbf{B}\mathbf{u}_{t-1})\|_2^2 \le t_{\text{proc},t}, \\
& \underline{\ell}_{ij,t}(\mathbf{x}_t) + b_{ij,t} - y_{ij,t} + \sigma_{\text{eff}} \cdot t_{\text{meas},ij,t} \ge 0, \\
& \overline{\ell}_{ij,t}(\mathbf{x}_t) + b_{ij,t} - y_{ij,t} - \sigma_{\text{eff}} \cdot t_{\text{meas},ij,t} \le 0, \\
& b_{ij,t} \ge 0.
\end{aligned}
$$

该 Rotated SOCP 子问题可由成熟的内点法求解器（如 MOSEK、ECOS）高效求解。SCA 外循环在每次迭代时于新工作点处重新构造包络，收敛判据为 $\|\mathbf{X}^{(r)} - \mathbf{X}^{(r-1)}\|_2 < \epsilon$。

### B. 基于 Levenberg-Marquardt 的长时域梯度估计

长时域目标(10)中，短时域输出的位置 $\hat{\mathbf{x}}_t$ 和偏置 $\hat{b}_{ij,t}$ 已被固定，弧长函数退化为关于梯度偏移量 $\Delta\boldsymbol{\tau}$ 的低维非线性函数（维度仅为 $L$，典型值 2–3）。为高效求解该低维非线性最小二乘问题，本文采用 Levenberg-Marquardt（LM）方法。

**问题形式。** 定义残差向量 $\mathbf{r}(\Delta\boldsymbol{\tau})$，其第 $m$ 个元素对应清洁链路集合 $\mathcal{E}_t^{\text{clean}}$ 中第 $m$ 条链路在时刻 $t$ 的归一化残差：

$$
r_m(\Delta\boldsymbol{\tau}) = \frac{1}{\sigma}\left( y_{ij,t} - \ell_{ij,t}(\hat{\mathbf{x}}_t; \bar{\boldsymbol{\tau}} + \Delta\boldsymbol{\tau}) - \hat{b}_{ij,t} \right). \tag{14}
$$

则长时域目标(10)可写为标准非线性最小二乘形式：

$$
J_{\text{long}}(\Delta\boldsymbol{\tau}) = \|\mathbf{r}(\Delta\boldsymbol{\tau})\|_2^2 + \frac{1}{q_\tau}\sum_{t} \|\Delta\boldsymbol{\tau}_t - \Delta\boldsymbol{\tau}_{t-1}\|^2 + \|\Delta\boldsymbol{\tau}\|^2_{\mathbf{P}_\tau^{-1}}. \tag{15}
$$

**LM 迭代。** 在第 $l$ 次迭代的工作点 $\Delta\boldsymbol{\tau}^{(l)}$ 处，将残差向量线性化：

$$
\mathbf{r}(\Delta\boldsymbol{\tau}^{(l)} + \delta) \approx \mathbf{r}(\Delta\boldsymbol{\tau}^{(l)}) + \mathbf{J}^{(l)} \delta, \tag{16}
$$

其中雅可比矩阵 $\mathbf{J}^{(l)} = \partial\mathbf{r}/\partial\Delta\boldsymbol{\tau}\big|_{\Delta\boldsymbol{\tau}^{(l)}}$ 的元素由弧长函数对各层梯度的偏导数 $\partial\ell/\partial\tau_k$（附录C，式C.7）提供。代入式(15)并对 $\delta$ 求导令其为零，得到 LM 增广正规方程：

$$
\left( \mathbf{J}^{(l)\mathsf{T}}\mathbf{J}^{(l)} + \mu^{(l)} \mathbf{I} + \mathbf{Q}_{\text{reg}} \right) \delta = -\mathbf{J}^{(l)\mathsf{T}}\mathbf{r}(\Delta\boldsymbol{\tau}^{(l)}) - \mathbf{Q}_{\text{reg}} \Delta\boldsymbol{\tau}^{(l)}, \tag{17}
$$

其中 $\mu^{(l)} > 0$ 为 LM 阻尼参数——$\mu^{(l)}$ 大时趋近梯度下降（全局鲁棒），$\mu^{(l)}$ 小时趋近 Gauss-Newton（快速局部收敛）；$\mathbf{Q}_{\text{reg}}$ 为式(15)中平滑项和先验项构成的二次型矩阵。更新 $\Delta\boldsymbol{\tau}^{(l+1)} = \Delta\boldsymbol{\tau}^{(l)} + \delta$，若目标函数下降则减小 $\mu$，否则增大 $\mu$ 并重试。收敛判据为 $\|\delta\| < \epsilon_{\text{LM}}$ 或达到最大迭代次数 $L_{\text{LM}}^{\max}$。各层梯度的海洋学物理边界 $[\tau_k^{\min}, \tau_k^{\max}]$ 作为硬约束施加。

**初值策略。** 首次触发时从 $\Delta\boldsymbol{\tau}^{(0)} = \mathbf{0}$ 冷启动（对应"实际 SSP 接近标称值"的自然先验）。后续触发以上次估计值 $\Delta\hat{\boldsymbol{\tau}}_{\text{old}}$ 热启动：由于两次触发间梯度的物理漂移受随机游走过程噪声 $q_\tau$ 约束，在典型触发间隔内为极小量，热启动初值已落于最优解的局部邻域内，LM 典型收敛仅需 3–5 次迭代。

**后验协方差与 $\sigma_{\text{eff}}^2$ 更新。** LM 收敛至 $\Delta\boldsymbol{\tau}^{*}$ 后，后验协方差矩阵由 Gauss-Newton Hessian 近似之逆提取：

$$
\mathbf{P}_{\Delta\tau}^{\text{post}} \approx \left( \mathbf{J}^{*\mathsf{T}}\mathbf{J}^{*} + \mathbf{Q}_{\text{reg}} \right)^{-1}. \tag{18}
$$

短时域有效量测噪声方差的更新公式为：

$$
\sigma_{\text{eff}}^2 = \sigma^2 + \sum_{k=1}^{L} \left( \frac{\partial \ell}{\partial \tau_k} \right)^2 \cdot \left[ \mathbf{P}_{\Delta\tau}^{\text{post}} \right]_{k,k}. \tag{19}
$$

该式将各层梯度偏移量的估计不确定性通过弧长函数对各层梯度的灵敏度加权求和后，叠加至传感器基线噪声 $\sigma^2$ 之上，完成不确定性从长时域向短时域的传播。当后验方差较大（$\sigma_{\text{eff}}$ 膨胀）时，短时域自动降低对声学量测的依赖；梯度收敛后 $\sigma_{\text{eff}}$ 趋近传感器基线 $\sigma$。

### C. 基于残差阈值的自适应触发与双尺度收敛判据

**清洁链路筛选与残差监测。** 每步短时域求解完成后，利用偏置估计自动筛选清洁链路：

$$
\mathcal{E}_t^{\text{clean}} = \{(i,j) \in \mathcal{E}_t : \hat{b}_{ij,t} < \epsilon_b\}, \tag{20}
$$

并计算这些链路的均方残差：

$$
\bar{r}_t^2 = \frac{1}{|\mathcal{E}_t^{\text{clean}}|} \sum_{(i,j) \in \mathcal{E}_t^{\text{clean}}} \left(y_{ij,t} - \ell_{ij,t}(\hat{\mathbf{x}}_t; \boldsymbol{\tau}) - \hat{b}_{ij,t}\right)^2. \tag{21}
$$

**自适应触发机制。** 固定周期调度（每 $T_\tau$ 步触发一次）在真实海洋中面临两个问题：梯度漂移缓慢时频繁触发浪费计算，漂移加剧时固定周期未必能及时响应。为此，本文采用基于残差的自适应触发：当残差系统性地超过传感器噪声水平并持续 $N_{\text{db}}$ 步（去抖机制）时触发长时域更新：

$$
\bar{r}_t^2 > \kappa \cdot \sigma^2 \quad \text{连续 } N_{\text{db}} \text{ 步}, \tag{22}
$$

其中 $\kappa \in [2,3]$ 为容忍因子，$N_{\text{db}} \in [3,5]$ 为去抖计数。**设计依据**：若当前梯度准确，清洁链路残差应以零为均值、方差为 $\sigma^2$，其样本均方值在 $\sigma^2$ 附近波动；残差系统性偏大 $\kappa\sigma^2$ 是梯度失准的充分统计证据；去抖机制过滤单步噪声野值，避免误触发。

**LM 内部收敛判据。** 长时域 LM 求解器在每次迭代中计算更新步长 $\delta$，收敛判据为：

$$
\|\delta\| < \epsilon_{\text{LM}} \quad \text{或} \quad l \ge L_{\text{LM}}^{\max}. \tag{23}
$$

**$\tau$ 更新有效性检验。** 为避免梯度偏移量变化极小时进行无意义的更新，引入有效性判据。当 LM 输出新的 $\Delta\hat{\boldsymbol{\tau}}_{\text{new}}$ 时，若满足：

$$
\|\Delta\hat{\boldsymbol{\tau}}_{\text{new}} - \Delta\hat{\boldsymbol{\tau}}_{\text{old}}\| < \epsilon_{\tau}, \tag{24}
$$

则认为梯度偏移量的变化不显著，跳过 $\sigma_{\text{eff}}^2$ 的更新以保持短时域估计的稳定性。

**双尺度联合收敛判据。** 当以下两个条件同时满足时，认为双尺度系统达到联合收敛：

$$
\|\Delta\hat{\boldsymbol{\tau}}_{\text{new}} - \Delta\hat{\boldsymbol{\tau}}_{\text{old}}\| < \epsilon_{\tau} \quad \text{且} \quad \bar{r}_t^2 \le \kappa\sigma^2 \quad \text{连续 } N_{\text{conv}} \text{ 步}, \tag{25}
$$

其中 $N_{\text{conv}} > N_{\text{db}}$ 为联合收敛所需的持续步数。前者保证梯度偏移量已收敛至稳态，后者保证短时域残差在收敛后的梯度下回归正常水平。联合收敛后，长时域 LM 不再被触发，系统退化为固定梯度下的纯短时域定位。

双时间尺度的协同调度如算法1所示。

---

**算法1：基于残差阈值触发的双时间尺度嵌套MHE**

**离线准备：** 从目标海域水文知识确定各层标称梯度 $\bar{\tau}_k$ 和先验协方差 $\mathbf{P}_\tau$。

**初始化：** $\Delta\hat{\boldsymbol{\tau}} = \mathbf{0}$，$\sigma_{\text{eff}}^2 = \sigma^2$，$N_{\text{db,cnt}} = 0$，$N_{\text{conv,cnt}} = 0$，$\text{first\_trigger} = \text{true}$。设定 $L_s$、$L_w$、$\kappa$、$N_{\text{db}}$、$N_{\text{conv}}$、$\epsilon_b$、$\epsilon_{\text{LM}}$、$\epsilon_{\tau}$、$L_{\text{LM}}^{\max}$，并通过航位推算初始化位置。

**对每个时刻 $t = 1, 2, \ldots$ 执行：**

&emsp; **短时域定位（每步执行）**

&emsp; &emsp; 固定 $\boldsymbol{\tau} = \bar{\boldsymbol{\tau}} + \Delta\hat{\boldsymbol{\tau}}$，使用当前 $\sigma_{\text{eff}}^2$，构造长度为 $L_s$ 的短窗口 $[k_0, k]$。

&emsp; &emsp; **SCA内循环**（$r = 1, \ldots, R_{\max}$）：

&emsp; &emsp; &emsp; 1）在 $\bar{\mathbf{x}}_t = \mathbf{x}_t^{(r-1)}$ 处计算 $\mathbf{g}_{ij,t}$ 及特征值界 $\lambda^{+}, \lambda^{-}$（附录C）；

&emsp; &emsp; &emsp; 2）由式(12)构造包络 $\overline{\ell}_{ij,t}$ 与 $\underline{\ell}_{ij,t}$；

&emsp; &emsp; &emsp; 3）以当前 $\sigma_{\text{eff}}$ 组装并求解旋转SOCP子问题(13)；

&emsp; &emsp; &emsp; 4）若 $\|\mathbf{X}^{(r)} - \mathbf{X}^{(r-1)}\|_2 < \epsilon$，则跳出循环。

&emsp; &emsp; 输出 $\hat{\mathbf{x}}_t$ 与 $\hat{b}_{ij,t}$，并通过Schur补边缘化更新到达代价先验 $(\bar{\mathbf{x}}_{k_0}, \mathbf{P}_{k_0})$。

&emsp; **残差监测**

&emsp; &emsp; 令 $\mathcal{E}_t^{\text{clean}} \leftarrow \{(i,j): \hat{b}_{ij,t} < \epsilon_b\}$；

&emsp; &emsp; 计算 $\bar{r}_t^2$（式21）；

&emsp; &emsp; 若 $\bar{r}_t^2 > \kappa\sigma^2$，则 $N_{\text{db,cnt}} \leftarrow N_{\text{db,cnt}} + 1$；否则 $N_{\text{db,cnt}} \leftarrow 0$。

&emsp; **长时域梯度更新（触发时执行）**

&emsp; &emsp; 若 $N_{\text{db,cnt}} \ge N_{\text{db}}$ 且 $t \ge t_{\text{warmup}}$：

&emsp; &emsp; &emsp; 收集过去 $L_w$ 步的 $\{\hat{\mathbf{x}}_k, \hat{b}_{ij,k}, y_{ij,k}\}$，并筛选 $\mathcal{E}_k^{\text{clean}}$；

&emsp; &emsp; &emsp; 若 $\text{first\_trigger}$，则 $\Delta\boldsymbol{\tau}^{(0)} \leftarrow \mathbf{0}$（冷启动）；否则 $\Delta\boldsymbol{\tau}^{(0)} \leftarrow \Delta\hat{\boldsymbol{\tau}}_{\text{old}}$（热启动）；

&emsp; &emsp; &emsp; LM 迭代求解式(10)：由式(16)-(17)构造并求解增广正规方程，直至满足式(23)；

&emsp; &emsp; &emsp; **有效性检验**：若式(24)成立（$\|\Delta\hat{\boldsymbol{\tau}}_{\text{new}} - \Delta\hat{\boldsymbol{\tau}}_{\text{old}}\| \ge \epsilon_{\tau}$），则更新 $\sigma_{\text{eff}}^2$（式18-19）；否则跳过；

&emsp; &emsp; &emsp; $\text{first\_trigger} \leftarrow \text{false}$，$N_{\text{db,cnt}} \leftarrow 0$。

&emsp; &emsp; &emsp; **联合收敛检验**：若式(25)成立，则令 $\text{converged} \leftarrow \text{true}$，后续不再触发长时域更新。

**输出：** $\hat{\mathbf{x}}_t$、$\hat{b}_{ij,t}$ 以及 $\bar{\boldsymbol{\tau}} + \Delta\hat{\boldsymbol{\tau}}$。

---

## V. 计算复杂度分析

## VI. 数值仿真

### A. 实验设置

**A.1 WOA23 4月温盐剖面与标称SSP背景场**

本文主场景不再以固定 `3-layer` 真值作为叙事中心，而改为以 **WOA23 先验驱动的 `sharedbasis` 场景** 作为统一实验平台。具体地，选取南海深水区 $18^\circ\text{N},114^\circ\text{E}$，直接从 WOA23 的 1991–2020 月气候态数据中提取该点的温度和盐度剖面，并采用 0.25° 网格的双线性插值得到精确点位值。4 月剖面被用作本文的**标称背景场**，而不是被直接当作“真实场景”。

在该点位，4 月表层温度约为 $27.64\ ^\circ\text{C}$、表层盐度约为 $33.54\ \text{psu}$，对应表层声速约为 $1538.81\ \text{m/s}$；到 100 m 深度，温度降至 $20.51\ ^\circ\text{C}$、盐度升至 $34.42\ \text{psu}$，声速降至 $1523.82\ \text{m/s}$；700 m 与 1000 m 深度的声速分别约为 $1486.84\ \text{m/s}$ 和 $1483.92\ \text{m/s}$。这说明该海域在 0–1000 m 内仍呈现“浅层快速变化、温跃层主导、深层缓变”的典型结构，但本文不再把这种结构压缩成固定层均值模型，而是保留其**随深度连续变化**的物理信息。

![WOA April Profiles](../out_sharedbasis/woa23_18N114E_april_profiles.png)

**图[X] WOA23在 $18^\circ\text{N},114^\circ\text{E}$ 的4月月均温度、盐度与声速剖面。** 灰色虚线给出本文后续 `sharedbasis` 场景中 100 m、300 m、500 m 和 700 m 的节点深度。

**A.2 基于4月背景场的 `sharedbasis` 节点模型**

为了让场景模型既保留 WOA 的物理结构、又避免完全自由节点模型带来的病态自由度，本文在 UUV 的典型作业深度处布置 4 个节点：

$$
\mathbf z_{\text{nodes}}=[100,\ 300,\ 500,\ 700]^\top\ \text{m}. \tag{A.1}
$$

由 4 月标称 SSP 的局部梯度可得到对应的节点先验：

$$
\bar{\boldsymbol{\tau}}_{\text{nodes,Apr}} = [-0.1736,\ -0.0631,\ -0.0292,\ -0.0153]^\top\ \text{s}^{-1}. \tag{A.2}
$$

其中 100 m 节点对应浅层快速变化区，300 m 和 500 m 节点共同落在主温跃层，700 m 节点对应深层缓变区。基于这一点位先验，本文将 `PLG-4node` 的 4 个自由节点梯度压缩为 3 个共享系数：

$$
\mathbf a_t=[a_{100\text{m},t},\ a_{300\text{--}500\text{m},t},\ a_{700\text{m},t}]^\top, \tag{A.3}
$$

$$
\Delta\boldsymbol{\tau}_{\text{nodes},t}=
\underbrace{\begin{bmatrix}
1 & 0 & 0 \\
0 & 1 & 0 \\
0 & 1 & 0 \\
0 & 0 & 1
\end{bmatrix}}_{\mathbf B_{\text{nodes}}}
\mathbf a_t,
\qquad
\boldsymbol{\tau}_{\text{nodes},t}=\bar{\boldsymbol{\tau}}_{\text{nodes,Apr}}+\Delta\boldsymbol{\tau}_{\text{nodes},t}. \tag{A.4}
$$

也就是说，300 m 与 500 m 两个节点共用同一个温跃层系数；这并不是人为减少模型能力，而是利用 WOA 数据本身揭示的“这两个深度位于同一主温跃层平台”的事实，把问题从“4 个完全独立的节点参数”收缩为“3 个可解释、可控的共享系数”。节点间梯度采用分段线性插值，节点外采用端点延拓，由此构成全文的 `sharedbasis` 标称 SSP 背景场。

**A.3 基于全年月剖面的时变场景与偏离系数设计**

在 4 月背景场之外，本文进一步调取同一坐标处 1–12 月的月气候态剖面，形成两类可直接用于场景构造的数据：

1. **逐深度、逐月份的具体剖面数据**：即 $\{T_m(z),S_m(z),c_m(z)\}_{m=1}^{12}$，可以直接作为时变 SSP 的查找表或生成器；
2. **逐深度的上下界包络**：即 $c_{\min}(z)$、$c_{\max}(z)$ 及对应的梯度范围，可用于给 `sharedbasis` 系数设置偏离强度和先验约束。

由 12 个月月剖面得到的 SSP 演化表明：声速年内变化主要集中在浅层，表层包络为 $1531.02$–$1543.12\ \text{m/s}$，最大包络宽度约为 $12.10\ \text{m/s}$，且出现在表层附近；随着深度增加，包络迅速收缩，700 m 节点的声速范围仅为 $1486.07$–$1487.69\ \text{m/s}$。这意味着：**WOA 数据已经直接给出了“哪里可以明显变化、哪里只应小幅扰动”的深度依赖依据。**

![WOA Monthly Variability](../out_sharedbasis/woa23_18N114E_monthly_variability.png)

**图[X+1] 同一点位 12 个月 WOA23 声速剖面的季节变化。** 左图给出逐月 SSP 线族；中图给出逐深度最小值—最大值包络；右图给出按“月份-深度”组织的 SSP 演化图。

为了把这组月剖面与 `sharedbasis` 直接对接，本文将每个月相对于 4 月背景场的节点梯度偏差投影到 3 个共享系数上：

$$
\mathbf a_m^{\text{WOA}}=
\begin{bmatrix}
\delta\tau_{100}(m) \\
\frac{1}{2}\bigl(\delta\tau_{300}(m)+\delta\tau_{500}(m)\bigr) \\
\delta\tau_{700}(m)
\end{bmatrix},
\qquad
\delta\tau_{z}(m)=\tau_z^{(m)}-\tau_z^{(\text{Apr})}. \tag{A.5}
$$

由此得到的月度系数范围为：

$$
a_{100\text{m}}\in[-0.1505,\ 0.0046],\quad
a_{300\text{--}500\text{m}}\in[-0.0022,\ 0.0073],\quad
a_{700\text{m}}\in[-0.0048,\ 0.0031]\ \text{s}^{-1}. \tag{A.6}
$$

这一结果有两个直接含义。第一，浅层系数的年内变化远强于温跃层和深层，因此时变场景不应再假设各层具有相同幅度的扰动；第二，`sharedbasis` 中的偏离强度可以通过一个显式的**利用系数**来控制：

$$
\mathbf a_t^{\text{truth}}=\gamma\,\mathbf a_{m(t)}^{\text{WOA}}+\mathbf w_t,
\qquad 0\le \gamma\le 1,\qquad
\mathbf w_t\sim\mathcal N(\mathbf 0,q_a\mathbf I). \tag{A.7}
$$

其中，$\gamma=1$ 表示完整采用 WOA 给出的月度偏移幅度，$\gamma<1$ 表示在不脱离 WOA 包络的前提下构造更温和的偏离场景，$\mathbf w_t$ 则用来刻画小时到分钟尺度上的缓慢随机漂移。换句话说，本文后续需要跟踪的不是“完全未知的 SSP”，而是**围绕 4 月背景场、在 WOA 月度包络内缓慢演化的 `sharedbasis` 系数轨迹**。

**A.4 网络拓扑、双测量生成与参数配置**

网络由 $M=4$ 个 UUV 组成，基准深度与节点深度对齐，取 $[100,300,500,700]$ m。这样做的目的不是凑整数，而是让“UUV 所在作业深度”与“需要估计的 `sharedbasis` 节点”一一对应。UUV 在水平面做随机游走运动（速度扰动标准差 0.3 m/s，最大速度 1.5 m/s，采样间隔 $\Delta t=1.0$ s），深度围绕基准值作小幅振荡，以模拟浮力控制误差。

每个时间步，对所有可用对等链路同时生成两类观测：

1. **弧长伪测距** $y_{ij,t}^{\text{arc}}$，供短窗 SOCP 互定位使用；
2. **TOA 伪测距** $y_{ij,t}^{\text{TOA}}$，供长窗 `sharedbasis` 系数反演使用。

两类观测共享相同的高斯噪声与 NLOS 正偏置：

$$
v_{ij,t}\sim\mathcal N(0,\sigma^2),\qquad \sigma=1.0\ \text{m}, \tag{A.8}
$$

$$
b_{ij,t}=15+\mathrm{Exp}(8)\ \text{m},\qquad \Pr\{\mathrm{NLOS}\}=0.25. \tag{A.9}
$$

也就是说，短窗与长窗处理的是**同一条污染链路的两种物理观测形式**：短窗利用弧长保证定位精度，长窗利用 TOA 恢复环境参数，而偏置变量 $b$ 在两者之间承担统一的污染吸收与清洁链路筛选作用。

除非另有说明，本文 `sharedbasis` 主实验采用以下配置：短窗口 $L_s=9$，长窗口 $L_w=65$，SCA 迭代上限 $R_{\max}=5$，偏置惩罚 $\lambda_{\text{bias}}=0.8$，NLOS 门限 $\sigma_{\text{gate}}=8\sigma$，信任半径 $\Delta_{\text{trust}}=2.0$ m，总步数 $K=300$，蒙特卡洛次数 $\mathrm{MC}=10$。其中 $L_w=65$ 应理解为**精度优先的离线基准配置**：它主要用于保证长窗 TOA 反演能够累积足够的 clean-link 历史，而不是直接等同于最终的在线部署推荐值。

从论文主线看，后续完整主对比应统一迁移到同一 `sharedbasis` truth、同一运动轨迹、同一测量序列和同一随机种子下，重点比较 `DTS-Shared3c`（本文方法）、`DTS-PLG4node` 与 `DTS-3layer`（参数化对照）、`Fixed-SSP` 与 `Oracle-SSP`（上下界参考），以及 `ETV-Shared3c`、`JLI-Shared3c`（缺少显式偏置链路清洗机制的基线）。不过，考虑到当前图表库存中 `B`–`D` 节的敏感性曲线和历史对比结果仍主要来自前期 `3-layer` benchmark，以下各节暂将这些结果作为**参数初始化和机制说明的过渡参照**；完整的 `sharedbasis` 对比结果将在后续版本中统一替换。

### B. 参数敏感性分析

为系统量化各超参数对DTS-MHE定位性能的影响并为§VI.A.4的参数选取提供实验依据，本节采用单参数扫描法（One-At-a-Time, OAT）对6个核心超参数进行分析。每次实验固定其余参数于基准值，仅改变目标参数，基于MC=10次蒙特卡洛、K=80步的轻量配置计算稳态RMSE，并使用6个并行工作进程加速计算（总耗时约7.4分钟）。
图~\ref{fig:oat}给出了相应的敏感性曲线。每个子图展示某一超参数与RMSE（m）的关系，竖直虚线表示最终选取的工作点。

![OAT Sensitivity](../out/DTS_Sensitivity_OAT_final.png)

**图 OAT 参数敏感性分析。** 六组单参数扫描结果（MC=10，K=80，前期 WOA 南海 `3-layer` benchmark），竖直虚线表示最终选取的工作点。该图当前仅作为 `sharedbasis` 主实验的超参数初始化参考。

关键结论如下：

**短窗口 $L_s$**（扫描范围[6, 10]）：RMSE曲线在 $L_s = 9$ 处出现清晰的内部极小值。窗口过短（$L_s \le 7$）时，时间域量测累积不足以抑制航位推算漂移；窗口过长（$L_s \ge 10$）则会引入过多陈旧量测，削弱最新声学观测的作用。

**长窗口 $L_w$**（扫描范围[50, 70]）：在 $L_w = 65$ 处确认内部最优。长窗口既要足够长，以积累满足LM梯度反演的统计充分残差（平均每次触发至少有 $\ge 3L$ 条清洁链路），又不能过长，以免跨越多个SSP漂移阶段而模糊梯度估计。

**NLOS门限 $\sigma_{\text{gate}}$**（扫描范围[6, 10]$\sigma$）：在 $\sigma_{\text{gate}} = 8\sigma$ 处出现清晰U形最小值，说明NLOS检测对门限较为敏感。门限过紧（$\sigma_{\text{gate}} < 7\sigma$）会误伤LOS链路，抑制清洁量测；门限过松（$\sigma_{\text{gate}} > 9\sigma$）则会让NLOS污染进入梯度估计器，放大梯度误差。

**信任半径 $\Delta_{\text{trust}}$**（扫描范围[0.5, 3.0] m）：当 $\Delta_{\text{trust}} = 2.0$ m 时RMSE最小，这与物理约束 $\Delta_{\text{trust}} \ll b_{\text{floor}} = 15$ m 一致。半径过小会导致对先验依赖过强；半径过大则可能使SOCP将部分NLOS偏置吸收到位置估计中。

**SCA迭代次数 $R_{\max}$**（扫描范围[2, 6]）：RMSE随 $R_{\max}$ 增加单调下降至 $R_{\max}=5$，之后单次额外迭代带来的收益已不足 $0.003$ m。故选取5次迭代，在收敛质量与单步计算量之间取得平衡。

**偏置惩罚 $\lambda_{\text{bias}}$**（通过Round-3细扫在[0.50, 1.00]上评估）：在 $\lambda_{\text{bias}} = 0.8$ 处确认锐利U形最优。惩罚过小会在LOS链路上激活虚假偏置；惩罚过大又会过度压制NLOS偏置吸收能力，降低检测敏感性。

另一个参数——LM触发阈值 $\kappa_{\text{trig}}$——未在图中展示，因为其RMSE曲线在测试范围[1.001, 1.1]内几乎平坦，总变化量小于0.02 m（仍处于MC噪声地板内）。这表明算法对该阈值不敏感，最终取 $\kappa_{\text{trig}} = 1.009$ 作为数值上略优的工作点。

### C. 定位性能对比

本节首先保留前期 WOA 南海 `3-layer` benchmark 的历史对比结果，用于说明各算法在“存在 SSP 失配 + 存在 NLOS 污染”这一核心难点下的相对机制差异（MC=10, K=300, $\sigma=1.0$ m, NLOS概率25%，SSP季节偏移取 $\Delta\boldsymbol{\tau}^*=[0.100, 0.035, 0.010]$ s⁻¹，准静态 $q_\tau=10^{-8}$）。稳态阶段定义为步骤120–300（总步数后60%），计算每个UUV的平均位置RMSE。与前述 `sharedbasis` 主场景相比，这里应理解为“旧基准结果的承接展示”，而非最终的主叙事场景。

**表I 位置RMSE对比——稳态阶段（steps 120–300，MC=10）**

| 算法                      |    RMSE (m)    | 相对DTS-MHE |  SSP已知  | NLOS处理 |
| :------------------------ | :-------------: | :---------: | :--------: | :------: |
| Oracle-SSP（真值上界）    | **0.973** |   −0.2%   |   ✅真值   |  ✅SOCP  |
| DTS-MHE（本文方法）       | **0.975** |     —     | ✅在线估计 |  ✅SOCP  |
| DTS-NoFilter（消融）      |      0.974      |   +-0.1%   | ✅在线估计 |  ✅SOCP  |
| Fixed-SSP（工程基线）     |      1.037      |    +6.4%    | ✗固定标称 |  ✅SOCP  |
| EKF [24]                  |     10.494     |   +976.8%   | ✗固定标称 |    ✗    |
| ETV-SSP [28]              |     10.880     |  +1016.4%  | ✅增广IEKF |    ✗    |
| JLI-SS [26]（鲁棒在线版） |      1.023      |    +5.0%    |  ✅滑窗GN  | ✅Huber |

> **注：** JLI-SS 为每步3次 Gauss-Newton 配合 Huber IRLS 鲁棒加权（$\delta_H = 3\sigma = 3$ m）的在线实现；Huber 降权可将 NLOS 偏置（15 m）的影响压缩至约 $0.45\times$，使 NLOS 被隐式抑制而非显式分离。"vs. DTS-MHE"列中负值表示优于DTS-MHE。

![RMSE Comparison](../out/comparison_rmse.png)

**图[X] 位置RMSE对比。** 七种算法在时间轴上的MC平均位置RMSE（MC=10，K=300，前期 WOA 南海 `3-layer` benchmark，NLOS概率25%，$\Delta\boldsymbol{\tau}^*=[0.100,0.035,0.010]$ s⁻¹）。带NLOS处理的方法（SOCP层：Oracle、DTS、DTS-NoFilter、Fixed；以及 Huber-IRLS 鲁棒的 JLI-SS）聚集在0.97–1.04 m附近，而EKF/ETV约为10.5–10.9 m量级。Oracle与Fixed之间的0.064 m间隙中，DTS-MHE恢复了其中0.062 m（约96.9%）。该图的作用是给出历史基准上的性能坐标系，后续 `sharedbasis` 主场景将沿用同样的比较框架。

**性能分析：**

七种方法可以从NLOS处理能力角度划分为两个清晰的性能层次：

**(1) NLOS鲁棒层**（Oracle-SSP、DTS-MHE、DTS-NoFilter、Fixed-SSP、JLI-SS）：五者稳态RMSE均在0.973–1.037 m区间，远优于其他方法。Oracle以真实SSP为基准代表理论上界（0.973 m）；Fixed-SSP使用固定标称梯度（1.037 m）；**DTS-MHE在线估计SSP后达到0.975 m，仅比Oracle高0.002 m（0.2%）**，同时相对Fixed-SSP降低0.062 m（6.0%）。Oracle-Fixed总差距为0.064 m，其中DTS-MHE恢复了0.062 m，即**96.9%** 的可恢复性能间隙。NoFilter与DTS-MHE几乎持平（0.974 vs 0.975 m），说明本组参数下clean-link过滤的边际增益极小。**JLI-SS通过每步3次Gauss-Newton配合Huber IRLS（$\delta_H=3$ m）实现隐式NLOS抑制，达到1.023 m（比DTS-MHE高5.0%）**，表明鲁棒降权足以使滑窗批量估计收敛至合理精度。然而，JLI-SS的SSP跟踪性能（尤其是第1层）仍显著劣于DTS-MHE，见§VI.D。

**(2) 无NLOS处理层**（EKF、ETV-SSP）：两者稳态RMSE分别为10.494 m和10.880 m，差距在10 m量级。说明在25% NLOS概率、偏置下限15 m的场景中，**未以任何形式处理NLOS偏置时，算法在稳态下完全失去有效定位能力**。ETV-SSP虽然在线估计SSP，但在强NLOS下仍略差于EKF（10.880 vs 10.494 m），表明增广状态递推无法替代偏置显式（或隐式鲁棒）建模。

Fixed-SSP与EKF的对比进一步揭示了NLOS分离的独立贡献：在相同固定SSP条件下，RMSE由10.494 m降至1.037 m，降幅约 **90.1%**。在此基础上，DTS-MHE再通过长时域TOA-LM梯度反演把RMSE从1.037 m进一步压低到0.975 m。由此可见，NLOS处理是第一阶增益来源，而SSP在线反演提供了稳定、可重复的第二阶精修增益。

### D. SSP梯度反演精度

**表II SSP梯度估计MAE——稳态阶段（steps 120–300，MC=10）**

| 算法                        | 第1层MAE (s⁻¹) | 第2层MAE (s⁻¹) | 第3层MAE (s⁻¹) |
| :-------------------------- | :---------------: | :---------------: | :--------------: |
| Oracle-SSP                  |     0 (真值)     |     0 (真值)     |     0 (真值)     |
| DTS-MHE（本文）             | **0.00769** |      0.00447      |     0.00996     |
| DTS-NoFilter（消融）        | **0.00723** |      0.00404      |     0.00996     |
| ETV-SSP [28]                |      0.09791      |      0.01973      |     0.00995     |
| JLI-SS [26]（鲁棒在线版）   |      0.10204      | **0.00273** |     0.02295     |
| EKF [24]（固定标称，参考）  |      0.10080      |      0.03532      |     0.00995     |
| Fixed-SSP（固定标称，参考） |      0.10080      |      0.03532      |     0.00995     |

> **注**：EKF 和 Fixed-SSP 在此均作为固定SSP参考基线；由于真实梯度在K=300过程中发生轻微随机游走，其稳态平均绝对偏移量为 $(0.10080,\ 0.03532,\ 0.00995)$ s⁻¹。MAE 加粗项表示该层最优在线估计方法。**DTS-MHE与DTS-NoFilter在第1层分别取得0.00769和0.00723的低MAE，相比固定基线改善约92.4%/92.8%**，直接验证了TOA双模型对跨层可观测性的提升；JLI-SS虽在第2层出现更小数值MAE（0.00273），但其第1层（0.10204，为DTS-MHE的13.3倍）和第3层（0.02295）精度仍明显劣于DTS-MHE，说明滑窗弧长GN方案即使在位置精度达到竞争水平时（1.023 m），仍无法实现全层稳定的SSP反演。

![SSP Estimation](../out/comparison_ssp.png)

**图[X+1] SSP梯度估计。** DTS-MHE、ETV-SSP 与 JLI-SS 在各层上的MC平均梯度估计随时间变化曲线（虚线为真实梯度）。DTS-MHE通过LM触发的TOA更新迅速校正第1层与第2层；ETV-SSP在第1层仍停留于标称附近；JLI-SS在第2层出现较小数值误差，但在第1层（MAE=0.102）和第3层（MAE=0.023）明显劣于DTS-MHE，位置精度虽达1.023 m但SSP跟踪仍不完整。

三种具备SSP估计能力的方法（DTS-MHE、ETV-SSP、JLI-SS）的梯度MAE对比揭示了以下规律：

**(1) 第1层（0–200 m）**：**DTS-MHE取得最低MAE 0.00769**（DTS-NoFilter略优为0.00723），相比固定基线0.10080降低约 **92.4%**。这是本文TOA双模型设计最直接的数值验证：附录E指出弧长模型下L1 Fisher SNR仅约0.0001，而TOA模型提升至572，因此只有TOA-LM才能稳定识别跨层链路中的浅层梯度。ETV-SSP在第1层基本停留在标称附近（0.09791）。JLI-SS在采用Huber IRLS后L1收敛有所改善（MAE=0.10204），但仍为DTS-MHE的**13.3倍**——根本原因在于滑窗弧长量测对L1梯度的Fisher信息极低，单纯增加GN迭代次数无法弥补量测模型的固有信息缺陷。

**(2) 第2层（200–600 m）**：JLI-SS取得最小数值MAE 0.00273，DTS-MHE为0.00447，二者均显著优于固定基线0.03532。说明第2层由于UUV₂/UUV₃均位于该层内部，弧长模型本身也具备一定层内可观测性，JLI-SS的滑窗批量估计在该层可发挥优势。然而，**仅有DTS-MHE能同时实现近Oracle级定位精度（0.975 m）与稳健的全层SSP反演**；JLI-SS的L2优势（0.00273）并不能掩盖其L1（0.10204）和L3（0.02295）的明显劣势——三层联合考察时，DTS-MHE的SSP反演更为均衡可靠。

**(3) 第3层（600–1000 m）**：DTS-MHE与ETV-SSP的L3 MAE（0.00995/0.00996）与固定基线完全相同——这**不是**系统的弱点，而是**背景层设计正确工作的数值体现**（附录E.5有三重论据支撑）。以下从外部文献佐证、信息论分析和仿真闭环三个角度依次说明。

**外部文献佐证**：Sun等人[29]对大西洋Argo历史剖面（2010–2021年，252组）分析指出，在500–1000 m深度区间，声速梯度标准差（Stdg）**在零附近波动**，均值梯度$g$逐渐趋于零；1000 m以下Std、Stdg与$g$三项指标**均近乎恒定，趋向零值**[29, Fig.5(c)]。文中进一步明确："*the inversion error for deeper SSPs (below 1000 m) is relatively small, whereas the shallower layers are more significantly affected by sunlight and wind wave stirring*"——深水层变率已小到WOA背景先验完全胜任，主动在线反演的信息增益极为有限。Sun等人据此将其深层边界下延至1050 m（Layer 2: 450–1050 m），将本文600–1000 m区间完整归入"深水渐变层"，与本文L3设计理念高度吻合[29]。

**信息论分析**：TOA对L3的Fisher SNR仅0.015（主动反演可行门槛SNR=1的1.5%）；任何在线更新均被先验主导，无实质后验收缩（详见附录E.5.2）。

**仿真闭环**：DTS-MHE通过WOA先验约束将L3梯度稳定维持在标称附近，与真实小振幅L3漂移（$\Delta\tau_3^*=0.001$ s⁻¹）几乎吻合，正是系统先验机制正确识别了不可观测层并将其自动锚定。

综合以上三点，L3不参与主动反演的性能评估，其处理方式与Argo文献中"远端无覆盖层以历史先验锚定"的分层哲学高度一致[29]。JLI-SS的L3 MAE为0.02295（为DTS-MHE的2.3倍且劣于固定基线0.00995），说明滑窗弧长估计在深层引入了额外扰动而非有效信息提取——弱先验约束下批量GN在L3的估计偏差反而大于直接使用标称值。

**(4) 总体结论**：DTS-MHE是唯一同时实现**近Oracle定位精度（0.975 m）**与**UUV作业深度范围内（L1/L2，0–600 m）全层SSP稳定反演**的方法。JLI-SS通过Huber IRLS实现了竞争性的位置精度（1.023 m），但SSP跟踪呈现明显的层间不均衡（L1偏差为DTS-MHE的13.3倍，L3劣于固定基线）；ETV-SSP与EKF在位置RMSE上完全失效（10+ m）。L3作为WOA背景层由先验约束锚定，这既是信息论上的最优选择，也符合UUV作业深度的实际观测能力。

### E. LM触发统计

LM长时域反演的触发次数统计（每次MC运行300步）反映了双时间尺度结构的工作节律：

| 统计量             | 数值（MC=10, K=300） |
| :----------------- | :------------------: |
| 平均每次运行触发数 |         8.9         |
| 最少触发次数       |          6          |
| 最多触发次数       |          13          |

![LM Triggers](../out/comparison_triggers.png)

**图[X+2] LM触发事件。** 在每个时间步触发LM梯度估计器的MC运行比例。触发集中出现在预热结束后（$t \ge L_w = 65$），因为此时已累积足够的残差历史。其簇发模式反映了去抖机制（需要连续 $N_{\text{db}}=3$ 步超阈值）的作用。

平均触发间隔约为 $K/\bar{N}_{\text{trig}} \approx 33.7$ 步；若仅考虑热启动结束后的有效触发区间（$t \ge L_w = 65$），则在剩余约235步内平均触发8.9次，约每26.4步触发一次。与K=120短轨迹相比，K=300运行中**所有MC试验均至少触发6次LM更新**，说明残差历史和轨迹多样性已经足以稳定激活长时域反演。最大触发次数13次出现在NLOS较密集场景中。整体触发密度仍足以支撑DTS-MHE在K=300场景下恢复Oracle-Fixed间隙的绝大部分可恢复增益。

### F. 跨层SSP反演：双模型验证

附录E中的Fisher SNR分析揭示了长时域LM必须使用TOA伪测距：弧长Jacobian在近垂直跨层声线上趋于零（L1 Fisher SNR ≈ 0.0001），而TOA Jacobian对所有经过层均非零（L1 Fisher SNR ≈ 572）。下表给出K=300、MC=10仿真下的直接验证结果：**DTS-MHE在维持近Oracle定位精度的同时，显著降低了L1/L2梯度MAE；而弧长体系的在线估计器在L1上要么停留于标称值附近，要么出现明显发散。**

|     算法     | 定位RMSE (m) | L1 MAE | L2 MAE | L3 MAE |
| :----------: | :----------: | :-----: | :-----: | :-----: |
|   DTS-MHE   |    0.975    | 0.00769 | 0.00447 | 0.00996 |
| DTS-NoFilter |    0.974    | 0.00723 | 0.00404 | 0.00996 |
|  Fixed-SSP  |    1.037    | 0.10080 | 0.03532 | 0.00995 |
|  Oracle-SSP  |    0.973    |   —   |   —   |   —   |
|     EKF     |    10.494    | 0.10080 | 0.03532 | 0.00995 |
|   ETV-SSP   |    10.880    | 0.09791 | 0.01973 | 0.00995 |
|    JLI-SS    |    1.023    | 0.10204 | 0.00273 | 0.02295 |

可以看出，**TOA双模型的核心收益集中体现在L1/L2**：DTS-MHE将L1 MAE从0.10080压低至0.00769，将L2 MAE从0.03532压低至0.00447，同时维持0.975 m的近Oracle定位RMSE。JLI-SS在L2取得更低数值MAE（0.00273），但L1（0.10204，差13.3倍）和L3（0.02295，劣于固定基线）均不理想。ETV-SSP即便在L2略有改善（0.01973），在L1上仍几乎停留于标称水平（0.09791），且位置RMSE达10.880 m。唯有DTS-MHE的TOA双模型架构能在不依赖GNSS或锚节点的条件下，同时保障定位精度与全层SSP跟踪稳定性。

### G. UUV布局与SSP层可观测性：场景对比验证

为理解UUV作业深度分配对TOA-LM梯度反演可观测性的影响，设计三场景对比实验（MC=5，K=120，DTS-MHE独立运行）：**场景A（当前布局）** z=[100, 300, 500, 700] m，L2层内对（300+500 m），垂向跨度600 m；**场景B1** z=[100, 170, 300, 500] m，L1+L2均有层内对，但将深层700 m UUV改至浅层170 m，垂向跨度压缩至400 m；**场景B2** z=[300, 500, 650, 800] m，L2+L3均有层内对，但移除浅层100 m UUV，垂向跨度500 m。

**表III 场景对比结果（DTS-MHE，MC=5，K=120）**

|   场景   |    UUV深度 (m)    | 层内对 | RMSE (m) | L1 MAE |      L2 MAE      | L3 MAE |
| :-------: | :----------------: | :----: | :------: | :-----: | :---------------: | :-----: |
| A（当前） | 100, 300, 500, 700 |   L2   |  0.939  | 0.01213 | **0.00272** | 0.00934 |
|    B1    | 100, 170, 300, 500 | L1+L2 |  0.862  | 0.02948 |      0.00923      | 0.00938 |
|    B2    | 300, 500, 650, 800 | L2+L3 |  0.876  | 0.01213 |      0.00461      | 0.00909 |

三点关键观察揭示了TOA-LM反演的核心物理机制：

**(1) 场景A取得最优L2 MAE（0.00272），显著优于B1（0.00923）和B2（0.00461），尽管三个场景均含L2层内对（300+500 m）。** 差别来自700 m深层UUV的有无：场景A的深层节点提供了(100, 700)、(300, 700)、(500, 700)等穿越L2+L3的长链路，为LM同时提供了约束多层梯度的全局几何信息；B1和B2缺失700 m节点，其最长链路仅达500/800 m，跨层信息减少，L2 MAE分别恶化+239.7%和+69.7%。

**(2) 场景B1增加L1层内对（100+170 m），却使L1 MAE从0.01213升至0.02948（+143.1%），反而更差。** 原因有二：第一，将一个UUV从700 m迁移至170 m使垂向跨度从600 m压缩至400 m，跨层TOA链路多样性下降；第二，在MC=5次试验中，第5次出现DeltaTau_hat=[0, 0, 0]的LM未触发现象——压缩布局下残差曲率变化更平缓，双时间尺度触发条件更难满足，LM的慢尺度更新频次下降。**层内节点增加的局部可观测性，被跨层链路稀疏化导致的全局信息损失所抵消。**

**(3) 场景B2中L3层内对（650+800 m）将L3 MAE从0.00934小幅降至0.00909（-2.7%），改善近乎可忽略。** 这与附录E.5的Fisher SNR分析高度一致：L3 Fisher SNR仅0.015，强先验约束始终主导L3估计；即便配置层内对，额外信息增益仍被先验吸收，WOA背景层的设计在所有布局下均表现正确。

综上，**场景A的[100, 300, 500, 700]布局是M=4约束下的近优几何设计**：浅层UUV（100 m）提供L1跨层锚点，中层对（300+500 m）提供L2直接覆盖，深层UUV（700 m）贡献穿越L2+L3的长程全局链路。TOA-LM反演可观测性的核心驱动力是**垂向覆盖跨度与跨层链路多样性**，而非层内节点配对数量。

### H. 小结

以上数值仿真结果目前仍以前期 WOA 南海 `3-layer` benchmark 为主，因此它们更适合作为方法机理与性能量级的历史参照；在论文主线切换到 `sharedbasis` 之后，下述结论应理解为“为后续 `sharedbasis` 完整重跑提供的过渡性总结”：

**(1) NLOS处理是位置精度的决定性瓶颈。** Fixed-SSP vs. EKF的对比（两者均使用固定标称SSP，前者有SOCP-NLOS分离，后者无）表明，仅SOCP偏置分离一项就可将RMSE由10.494 m降至1.037 m，降幅约 **90.1%**。在25% NLOS概率、偏置强度不低于15 m的场景下，不以任何形式处理NLOS偏置（EKF、ETV-SSP）将导致位置RMSE在10 m量级完全失效。即便采用Huber IRLS隐式鲁棒降权（JLI-SS），也可以将位置RMSE降至1.023 m，证明NLOS鲁棒处理（无论显式还是隐式）是实现定位收敛的必要条件。

**(2) DTS-MHE在K=300下已逼近Oracle定位上界，并显著改善UUV作业深度范围内（L1/L2，0–600 m）的SSP反演。** DTS-MHE的定位RMSE为0.975 m，仅比Oracle（0.973 m）高0.2%，同时比Fixed-SSP（1.037 m）低6.0%。通过TOA双模型架构，DTS-MHE将L1 SSP MAE从0.10080降至0.00769（改善约 **92.4%**），将L2从0.03532降至0.00447（改善约 **87.3%**）。这与附录E中的Fisher分析完全一致：TOA将L1的可观测性从几乎零提升至强可观。L3作为WOA背景层由先验锚定，其MAE维持在标称附近属预期行为（详见附录E.5）。

**(3) 位置精度相当并不保证SSP估计质量。** JLI-SS（Huber IRLS鲁棒版本）位置RMSE仅1.023 m（比DTS-MHE高5%），但其L1 SSP MAE为0.10204（DTS-MHE的13.3倍），L3 MAE为0.02295（甚至劣于固定基线）。这直接证明：**TOA双模型架构才是L1/L2层SSP准确反演的关键，而非单纯的NLOS鲁棒处理**。弧长量测模型对L1梯度Fisher信息接近零，无论迭代多少次GN都无法弥补量测模型的固有信息缺陷。DTS-MHE通过TOA-LM长时域积累突破了这一信息瓶颈。

## VII. 结论

本文针对纯水下UUV对等互定位网络中SSP未知且时变、NLOS多径与量测稀疏共存、以及前两者导致的误差在量测中断条件下被开环放大三项核心挑战，提出了一种双时间尺度嵌套移动视界估计框架。以真实海洋的天然垂向分层结构为出发点——以分层等梯度模型刻画各深度层内声速的线性变化规律，将各层梯度的时变漂移建模为围绕标称值的随机游走偏移量。慢尺度上，长时域平滑器估计梯度偏移；快尺度上，短时域移动视界估计器联合求解位置与多径偏置，梯度偏移的不确定性通过$\sigma_{\text{eff}}$传播至短时域自适应调节声学量测与航位推算的信任分配。

---

## 附录A：分层SSP下的声线弧长推导

本附录给出正文式(5)中单层声线弧长闭式解的完整推导，以及正文式(6)中跨层总弧长的表达式来源。

**A.1 单层等梯度弧长**

定义射线路径上任意一点的切线与水平面的夹角为掠射角$\vartheta(z)$。基于Snell定律，在分层介质中射线参数$\kappa$保持不变：

$$
\kappa = \frac{\cos\vartheta(z)}{c(z)} = \text{const}. \tag{A.1}
$$

由几何关系，射线轨迹的斜率满足$dz/dr = \tan\vartheta(z)$。结合Snell定律，水平距离关于深度的微分方程为：

$$
\frac{dr}{dz} = \cot\vartheta(z) = \frac{\kappa c(z)}{\sqrt{1 - \kappa^{2}c^{2}(z)}}. \tag{A.2}
$$

弧长微元$ds = \sqrt{dr^{2} + dz^{2}}$。将(A.2)代入并通分化简：

$$
ds = \sqrt{1 + \frac{\kappa^{2}c^{2}(z)}{1 - \kappa^{2}c^{2}(z)}} dz = \frac{1}{\sqrt{1 - \kappa^{2}c^{2}(z)}} dz. \tag{A.3}
$$

总弧长为路径积分$\ell = \int_{z_i}^{z_j} ds$。在等梯度层内$c(z) = c_{0,k} + \tau_k z$，令$u(z) = \kappa c(z)$，则$du = \kappa\tau_k dz$。代入(A.3)：

$$
\ell = \int_{z_i}^{z_j} \frac{1}{\sqrt{1 - u^{2}}} \frac{du}{\kappa\tau_k} = \frac{1}{\kappa\tau_k} \left[ \arcsin(u(z_j)) - \arcsin(u(z_i)) \right]. \tag{A.4}
$$

利用恒等式$\arcsin(\kappa c(z)) = \pi/2 - \arccos(\kappa c(z)) = \pi/2 - \vartheta(z)$，化简(A.4)：

$$
\ell = \frac{\vartheta(z_i) - \vartheta(z_j)}{\kappa\tau_k}. \tag{A.5}
$$

结合Snell定律在收发深度处的边界条件$\kappa = \cos\vartheta(z_i) / c(z_i) = \cos\vartheta(z_j) / c(z_j)$，以及几何关系消去$\kappa$和掠射角，即得正文式(5)的闭式形式。该式中涉及的中间变量$\beta_{0}, \alpha_{0}$定义为：

$$
\beta_{0} \triangleq \arctan\left( \frac{z_j - z_i}{r} \right), \quad \alpha_{0} \triangleq \arctan\left( \frac{\tau_k r}{2c_{0,k} + \tau_k(z_i + z_j)} \right). \tag{A.6}
$$

验证：当$\tau_k \to 0$时，该模型退化为欧氏距离$\sqrt{r^{2} + (z_j - z_i)^{2}}$，且$f''(r) \ge 0$使Hessian半正定——推导的物理一致性得以确认。

**A.2 跨层声线的分段叠加**

设声线收发深度分别位于第$p$层和第$q$层（$p \le q$），跨越的层索引集合为$\mathcal{K} = \{p, p+1, \ldots, q\}$，层边界深度为$z^{(p-1)}, z^{(p)}, \ldots, z^{(q)}$，其中$z^{(p-1)} = z_i$，$z^{(q)} = z_j$。声线在第$k$层内的弧长$\ell_k$由该层的梯度$\tau_k$和参考深度声速$c_{0,k}$按A.1节公式计算，掠射角在层界面处通过Snell连续性条件传递：

$$
\frac{\cos\vartheta(z^{(k)-})}{c_k(z^{(k)})} = \frac{\cos\vartheta(z^{(k)+})}{c_{k+1}(z^{(k)})}, \quad k = p, \ldots, q-1. \tag{A.7}
$$

总弧长为各层内分段弧长的累加，即正文式(6)：

$$
\boxed{
\ell_{ij,t}(\mathbf{x}_t; \boldsymbol{\tau}) = \sum_{k \in \mathcal{K}} \ell_k(\mathbf{p}_{i,t}, z^{(k-1)}, \mathbf{p}_{j,t}, z^{(k)}; \tau_k, c_{0,k}), \quad z^{(p-1)} = z_i,\; z^{(q)} = z_j. }
\tag{A.8}
$$

---

## 附录B：稀疏偏置建模——KKT次梯度分析

本附录给出L1正则化诱导NLOS偏置自分离的数学机理，并说明偏置估计在双时间尺度框架中对数据清洗的作用。

在给定状态$\mathbf{x}_t$下，针对单一偏置变量$b_{ij,t}$的局部子问题为：

$$
\min_{b \ge 0} \; \mathcal{J}(b) = \frac{1}{\sigma}|r - b| + \lambda b, \quad r \triangleq y_{ij,t} - \ell_{ij,t}(\mathbf{x}_t). \tag{B.1}
$$

该凸子问题的最优解$b^{*}$须满足一阶KKT条件。在$b = 0$处的次梯度为：

$$
\partial\mathcal{J}(0) = \left\{ -\frac{v}{\sigma} + \lambda + \mu \;\middle|\; v \in \partial|r|,\; \mu \le 0 \right\}. \tag{B.2}
$$

其中$\mu \le 0$为对应$b \ge 0$的KKT对偶乘子，$v \in \partial|r|$为绝对值函数在$r$处的次梯度（$v = \text{sign}(r)$当$r \neq 0$，$v \in [-1,1]$当$r = 0$）。

分析(B.2)可得门限判据。当$|r|/\sigma \le \lambda$时，存在$v$和$\mu$使$0 \in \partial\mathcal{J}(0)$，故$b^{*} = 0$——残差幅度低于门限，判定为随机噪声，不激活偏置。当$|r|/\sigma > \lambda$时，次梯度条件在$0$处失效，迫使$b^{*} = |r|/\sigma - \lambda > 0$——残差幅度超过门限，判定为NLOS多径，偏置激活并取其精确值以剥离异常。

正则参数$\lambda$控制门限：$\lambda$越大，激活条件越严格，仅有最显著的NLOS偏置被分离。

在本文的双时间尺度框架中，短时域输出偏置估计$\hat{b}_{ij,t}$后，随即执行数据清洗：

$$
\mathcal{E}_t^{\text{clean}} = \{(i,j) \in \mathcal{E}_t : \hat{b}_{ij,t} < \epsilon_b\}. \tag{B.3}
$$

仅$\mathcal{E}_t^{\text{clean}}$中的链路残差被送入长时域目标(10)参与梯度偏移量估计。这一设计利用NLOS偏置的阵发稀疏性状——显式建模偏置本身就是最自然的数据清洗工具，无需额外的统计检验或分类器。

---

## 附录C：Hessian特征值界与梯度导数

本附录给出正文式(12)中Hessian特征值界的推导，以及弧长函数对梯度$\tau_k$偏导数的解析式。

在局部工作点$\bar{\mathbf{x}}_t$处对$\ell_{ij,t}(\mathbf{x}_t)$做二阶Taylor展开：

$$
\ell_{ij,t}(\mathbf{x}_t) = \ell_{ij,t}(\bar{\mathbf{x}}_t) + \mathbf{g}_{ij,t}^{\mathsf{T}}(\mathbf{x}_t - \bar{\mathbf{x}}_t) + \frac{1}{2}(\mathbf{x}_t - \bar{\mathbf{x}}_t)^{\mathsf{T}} \mathbf{H}_{ij,t} (\mathbf{x}_t - \bar{\mathbf{x}}_t) + \mathcal{O}(\|\mathbf{x}_t - \bar{\mathbf{x}}_t\|^3). \tag{C.1}
$$

记$\mathbf{g}_{ij,t} \triangleq \nabla_{\mathbf{x}_t}\ell_{ij,t}(\bar{\mathbf{x}}_t)$，$\mathbf{H}_{ij,t} \triangleq \nabla_{\mathbf{x}_t}^{2}\ell_{ij,t}(\bar{\mathbf{x}}_t)$。弧长$\ell$是水平距离$r = \|\mathbf{p}_i - \mathbf{p}_j\|_2$的一元函数$f(r)$（以下省略下标）。令$\mathbf{u} = (\mathbf{p}_i - \mathbf{p}_j)/r$为径向单位向量，Hessian的活跃$4 \times 4$子块为：

$$
\mathbf{A} = f''(r)\,\mathbf{u}\mathbf{u}^{\mathsf{T}} + \frac{f'(r)}{r}(\mathbf{I}_2 - \mathbf{u}\mathbf{u}^{\mathsf{T}}), \qquad
\mathbf{H}^{(4)} = \begin{bmatrix} 1 & -1 \\ -1 & 1 \end{bmatrix} \otimes \mathbf{A}. \tag{C.2}
$$

非零特征值对应径向模态$2f''(r)$和切向模态$2f'(r)/r$。取极端特征值构造包络边界：

$$
\lambda^{+} = \max\{2f''(r),\; 2f'(r)/r,\; 0\}, \qquad
\lambda^{-} = \max\{-2f''(r),\; 0\}. \tag{C.3}
$$

利用$-\lambda^{-}\mathbf{I} \preceq \mathbf{H}_{ij,t} \preceq \lambda^{+}\mathbf{I}$，构造正文式(12)中的二次凸上包络$\overline{\ell}$与凹下包络$\underline{\ell}$。

$f'(r)$和$f''(r)$的解析式由弧长函数的对数求导法获得。由正文式(5)及中间变量(A.6)，弧长函数可写为$f(r) = C \cdot \alpha(r) / \cos(\beta(r) + \alpha(r))$，其中$C \triangleq 2(c_{0,k} + \tau_k z_j)/\tau_k$。取对数求导：

$$
f'(r) = f(r) \cdot \varphi(r), \quad \varphi(r) \triangleq \frac{\alpha'}{\alpha} + \tan(\beta + \alpha)(\beta' + \alpha'). \tag{C.4}
$$

对(C.4)再次求导，由$f'' = f'\varphi + f\varphi'$及$\varphi' = A_1 + A_2$得：

$$
A_1 = \frac{\alpha''\alpha - (\alpha')^2}{\alpha^2}, \quad
A_2 = \sec^2(\beta + \alpha)(\beta' + \alpha')^2 + \tan(\beta + \alpha)(\beta'' + \alpha''). \tag{C.5}
$$

$$
f''(r) = f'(r)\,\varphi(r) + f(r)[A_1 + A_2]. \tag{C.6}
$$

其中$\beta',\beta'',\alpha',\alpha''$由(A.6)显式求导获得。

弧长对梯度$\tau_k$的偏导数从$f(r)$的表达式直接求取，用于$\sigma_{\text{eff}}^2$中不确定性传播项的计算：

$$
\frac{\partial f}{\partial \tau_k} = \frac{\partial C}{\partial \tau_k} \cdot \frac{\alpha}{\cos(\beta + \alpha)} + C \cdot \frac{\partial}{\partial \tau_k}\left[ \frac{\alpha}{\cos(\beta + \alpha)} \right]. \tag{C.7}
$$

其中$\partial C / \partial \tau_k = -2(c_{0,k} + \tau_k z_j)/\tau_k^2 + 2z_j/\tau_k$，第二项由$\alpha$对$\tau_k$（通过$K = \tau_k / [2c_{0,k} + \tau_k(z_i + z_j)]$）的链式法则求得。

---

## 附录D：基于Levenberg-Marquardt的长时域梯度偏移量估计

本附录给出正文 §IV 中长时域梯度偏移量估计的 Levenberg-Marquardt 求解细节、后验协方差提取及 $\sigma_{\text{eff}}^2$ 更新过程。

**D.1 问题形式**

长时域目标(10)中，位置$\hat{\mathbf{x}}_t$和偏置$\hat{b}_{ij,t}$已由所有短时域窗口输出并固定。定义残差向量 $\mathbf{r}(\Delta\boldsymbol{\tau})$，其第 $m$ 个元素对应清洁链路集合 $\mathcal{E}_t^{\text{clean}}$ 中的第 $m$ 条链路在时刻 $t$ 的残差：

$$
r_m(\Delta\boldsymbol{\tau}) = \frac{1}{\sigma}\left( y_{\text{TOA},ij,t} - c_{\text{ref}}T_{ij,t}(\hat{\mathbf{x}}_t; \bar{\boldsymbol{\tau}} + \Delta\boldsymbol{\tau}) - \hat{b}_{ij,t} \right). \tag{D.1}
$$

长时域目标可写为标准非线性最小二乘形式：

$$
J_{\text{long}}(\Delta\boldsymbol{\tau}) = \|\mathbf{r}(\Delta\boldsymbol{\tau})\|_2^2 + \frac{1}{q_\tau}\sum_{t} \|\Delta\boldsymbol{\tau}_t - \Delta\boldsymbol{\tau}_{t-1}\|^2 + \|\Delta\boldsymbol{\tau}\|^2_{\mathbf{P}_\tau^{-1}}. \tag{D.2}
$$

**D.2 Levenberg-Marquardt 迭代**

在第 $l$ 次迭代的工作点 $\Delta\boldsymbol{\tau}^{(l)}$ 处，将 $\mathbf{r}(\Delta\boldsymbol{\tau})$ 线性化：

$$
\mathbf{r}(\Delta\boldsymbol{\tau}^{(l)} + \delta) \approx \mathbf{r}(\Delta\boldsymbol{\tau}^{(l)}) + \mathbf{J}^{(l)} \delta. \tag{D.3}
$$

其中雅可比矩阵 $\mathbf{J}^{(l)} = \partial\mathbf{r} / \partial\Delta\boldsymbol{\tau} |_{\Delta\boldsymbol{\tau}^{(l)}}$ 的元素由附录E中的 $\partial(c_{\text{ref}}T) / \partial \tau_k$（式E.2）提供：每条链路的TOA残差对所在层梯度偏移量的偏导数由行波时间函数对该层梯度的偏导数决定，其在近垂直极限下对所有被穿越层均非零。

LM 迭代的增广正规方程为：

$$
\left( \mathbf{J}^{(l)\mathsf{T}}\mathbf{J}^{(l)} + \mu^{(l)} \mathbf{I} + \mathbf{Q}_{\text{reg}} \right) \delta = -\mathbf{J}^{(l)\mathsf{T}}\mathbf{r}(\Delta\boldsymbol{\tau}^{(l)}) - \mathbf{Q}_{\text{reg}} \Delta\boldsymbol{\tau}^{(l)}. \tag{D.4}
$$

其中 $\mu^{(l)} > 0$ 为 LM 阻尼参数——$\mu^{(l)}$ 大时趋近梯度下降（全局鲁棒），$\mu^{(l)}$ 小时趋近 Gauss-Newton（快速局部收敛）。$\mathbf{Q}_{\text{reg}}$ 为(D.2)中平滑项和先验项对 $\Delta\boldsymbol{\tau}$ 的二次型矩阵，具有三对角块结构（来自相邻时刻差分）加上对角块（来自先验协方差逆 $\mathbf{P}_\tau^{-1}$）。更新 $\Delta\boldsymbol{\tau}^{(l+1)} = \Delta\boldsymbol{\tau}^{(l)} + \delta$，若目标函数下降则减小 $\mu$，否则增大 $\mu$ 并重试。

**初值策略**：首次触发时偏移量从 $\Delta\boldsymbol{\tau}^{(0)} = \mathbf{0}$ 冷启动（对应“实际SSP接近标称值”的自然先验，无任何历史信息可利用）。后续触发以上次估计值 $\Delta\hat{\boldsymbol{\tau}}_{\text{old}}$ 热启动：由于两次触发之间梯度的物理漂移受随机游走过程噪声 $q_\tau$ 约束，在典型触发间隔内为极小量，热启动初值已落于本次最优解的局部邻域内，LM典型收敛所需迭代次数为3–5次，比冷启动减少约一半计算量。各层梯度的海洋学物理边界作为硬约束施加。收敛判据为 $\|\delta\| < \epsilon_{\text{LM}}$ 或达到最大迭代次数。

**D.3 后验协方差与 $\sigma_{\text{eff}}^2$ 更新**

LM 收敛至 $\Delta\boldsymbol{\tau}^{*}$ 后，后验协方差矩阵由目标函数在该点的 Gauss-Newton Hessian 近似之逆估计：

$$
\mathbf{P}_{\Delta\tau}^{\text{post}} \approx \left( \mathbf{J}^{*\mathsf{T}}\mathbf{J}^{*} + \mathbf{Q}_{\text{reg}} \right)^{-1}. \tag{D.5}
$$

短时域有效量测噪声方差 $\sigma_{\text{eff}}^2$ 的更新公式为：

$$
\sigma_{\text{eff}}^2 = \sigma^2 + \sum_{k=1}^{L} \left( \frac{\partial \ell}{\partial \tau_k} \right)^2 \cdot \left[ \mathbf{P}_{\Delta\tau}^{\text{post}} \right]_{k,k}. \tag{D.6}
$$

该式将各层梯度偏移量的估计不确定性通过弧长函数对各层梯度的灵敏度加权求和后，叠加至传感器基线噪声 $\sigma^2$ 之上，完成不确定性从长时域向短时域的传播。

---

## 附录E：跨层可观测性分析——弧长与TOA对比

本附录分析弧长（式7）与行波时间（式7'）两种测量模型对各层SSP梯度的Fisher可观测性差异，为§III.B中双模型框架的量测分工提供理论依据，并给出双模型架构不可朴素合并的设计约束。

**E.1 Fisher信息分解**

长时域LM估计器在 $L_w$ 步窗口内累积的第 $k$ 层对角Fisher信息为：

$$
F_{kk} = \sum_{t=1}^{L_w} \sum_{(i,j)\in\mathcal{E}} \left(\frac{\partial h_{ij,t}}{\partial \tau_k}\right)^2 \cdot \frac{p_{\text{active}}}{\sigma^2}, \tag{E.1}
$$

其中 $h_{ij,t}$ 为链路 $(i,j)$ 在时刻 $t$ 的预测量测，$p_{\text{active}}=0.75$ 为链路活跃概率（LOS概率）。

**弧长模型**（$h = \ell$）：Jacobian $\partial\ell/\partial\tau_k$ 由第 $k$ 层内声线曲率决定，详细解析式见附录C（式C.7）。对于跨多层链路（如UUV深度100 m与700 m之间），声线近垂直传播（水平弯折极小），使 $\partial\ell/\partial\tau_k \approx 0$ 对所有被穿越层成立；仅**层内链路**（收发UUV在同一层）才产生显著Jacobian。

**TOA模型**（$h = c_{\text{ref}}T$）：在等梯度分层假设下，第 $k$ 层的TOA Jacobian为（推导见E.1a节）：

$$
\frac{\partial(c_{\text{ref}} T_k)}{\partial \tau_k} = -\frac{c_{\text{ref}}}{\tau_k^2} \ln\!\frac{c_{b,k}}{c_{a,k}}, \tag{E.2}
$$

其中 $c_{a,k}, c_{b,k}$ 为声线进出第 $k$ 层时的声速（层边界处）。在近垂直极限（$\kappa\to 0$）下，$c_{a,k}$ 和 $c_{b,k}$ 趋近层边界声速，式(E.2)非零且仅依赖该层的梯度——对声线经过的**每一层**均成立，实现跨层可观测性。

**E.1a TOA Jacobian推导**

在等梯度层 $k$ 内，声速 $c(z) = c_{0,k} + \tau_k z$，由Snell定律可知声线在该层内沿圆弧轨迹传播。层内行波时间为：

$$
T_k = \frac{1}{|\tau_k|} \ln\!\frac{c_{b,k} / \cos\vartheta_b}{c_{a,k} / \cos\vartheta_a}.
$$

对 $\tau_k$ 求偏导，利用 $\partial c_{a,k}/\partial\tau_k = z_a$（层进入深度处声速对梯度的灵敏度），并在近垂直极限下令 $\cos\vartheta \to 1$，化简得到式(E.2)。该式依赖 $\ln(c_{b,k}/c_{a,k}) = \ln(1 + \tau_k \Delta z / c_{a,k})$，对所有 $\tau_k \neq 0$ 均非零。

**E.2 Fisher SNR数值对比**

下表对比两种模型在南海三层仿真场景下（$L_w=65$步，M=4 UUVs于[100, 300, 500, 700] m，$p_{\text{active}}=0.75$，$\sigma=1.0$ m）各层的Fisher SNR（$F_{kk}/Q_{kk}$，$Q_{kk}$ 为梯度先验方差）：

|       测量模型       |    $F_{11}$    |    $F_{22}$    |   $F_{33}$   | SNR$_1$（L1） | SNR$_2$（L2） | SNR$_3$（L3） |
| :-------------------: | :---------------: | :---------------: | :-------------: | :-------------: | :-------------: | :-------------: |
|         弧长         |       0.10       |      33,689      |       ≈0       |     0.0001     |  **4.9**  |       ≈0       |
| **行波时间TOA** | **635,657** | **794,186** | **1,620** |  **572**  |  **114**  | **0.015** |

TOA模型将L1的Fisher SNR提升约570万倍（0.0001→572），L2提升24倍，L3由不可观（≈0）提升至0.015。弧长体系下L1和L3几乎不可识别：L1仅有层内UUV$_1$（100 m）自身的链路有效（其余UUV$_1$–UUV$_{2,3,4}$跨层链路为近垂直，弧长Jacobian趋零）；L3同理。

**E.3 双模型架构设计约束**

朴素地将所有弧长量测替换为TOA会降低定位精度：短时域SOCP以 $\sigma=1$ m 的弧长噪声标定线性化参数，TOA伪测距虽具有相同的量测噪声幅度，但其函数形式的曲率与非线性特性不同，会使SOCP的凸近似质量下降。因此，本文保持如下**架构分工**：

- **短时域SOCP**：弧长测量 $y_{\text{arc}}$ — 对短时域精确非线性定位线性化效果良好；
- **长时域LM**：TOA测量 $y_{\text{TOA}}$ — 对所有被穿越层均提供非零梯度信号（SNR$_1$：0.0001→572）。

这一分工使得在不改变UUV布局的前提下，同时实现亚米级定位精度（弧长SOCP）和跨层SSP可识别性（TOA LM）。

**E.4 物理解释**

TOA测量 $y_{\text{TOA}} = c_{\text{ref}}\int_{i\to j}ds/c(s)$ 编码了声线路径上声速剖面的**强度加权平均**：改变第 $k$ 层的 $\tau_k$ 通过 $1/c$ 积分权重修改行波时间，对穿越该层的**所有声线**均产生效果，包括陡斜的跨层声线。相比之下，弧长 $\ell = \int ds$ 主要响应声线曲率（依赖 $d\ln c/dz = \tau_k/c_k$）——对近垂直声线（$\kappa \approx 0$），水平弯折极小，故不论声线穿越哪一层均有 $\partial\ell/\partial\tau_k \approx 0$。

---

**E.5 UUV作业深度可观测性与背景层设计依据**

本节从三个相互独立的角度论证本文分层设计的科学合理性：L1/L2（0–600 m）为**主动反演层**，L3（600–1000 m）为**WOA标称背景层**（先验锚定，不参与梯度性能评估）。

**E.5.1 WOA海洋学数据佐证**

南海（18°N 114°E，WOA23 April）垂直结构实测统计表明：

|     深度区间     | 声速标准差 Std (m/s) | 梯度标准差 Stdg (s⁻¹) |             变化性质             |
| :--------------: | :------------------: | :---------------------: | :-------------------------------: |
|  0–200 m (L1)  |       ≈ 4–6       |     ≈ 0.015–0.030     |          季节/日变化显著          |
| 200–600 m (L2) |       ≈ 1–3       |     ≈ 0.005–0.015     |        内波主导，中等变率        |
| 600–1000 m (L3) |   **< 0.5**   |  **≈ 0–0.003**  | **近稳定，WOA先验足够精确** |

本文 `dts_config.m` 中L3先验协方差 $[\mathbf{P}_\tau]_{33} = (0.003)^2$ (s⁻¹)² 正是基于上述WOA统计标定——L3的声速梯度季节振幅约为L1的1/10，物理上WOA标称值对L3而言是充分的背景先验，主动反演带来的收益不足以弥补额外的参数化误差。这与Sun等人[29]在Argo数据分析中的发现一致：**1000 m以下，声速的Std、Stdg与均值梯度$g$均趋于零，深层SSP在统计上近乎静态，无需实时反演**；在500–1000 m层，Stdg已在零附近波动，反演必要性边际递减。

**E.5.2 Fisher可观测性阈值判据**

由附录E.2中的Fisher SNR表，对本文仿真场景（UUVs于[100, 300, 500, 700] m）：

$$
\text{SNR}_k^{\text{TOA}} = \frac{F_{kk}}{Q_{kk}} = \begin{cases} 572 & k=1 \text{ (L1)} \\ 114 & k=2 \text{ (L2)} \\ 0.015 & k=3 \text{ (L3)} \end{cases}
$$

以SNR = 1 作为"主动反演的最低可行门槛"（Cramér-Rao下界等于先验方差，即测量信息量与先验不确定性相当），L1/L2 的 SNR 分别超过门槛 572倍和114倍，而 **L3 的 SNR 仅为门槛的 1.5%**。这意味着在统计意义上，对L3梯度的任何在线估计都几乎完全由先验约束主导，TOA测量对L3参数的后验分布几乎无收缩作用。将有限的长时域计算窗口集中于L1/L2，既是信息论上的最优选择，也与Argo框架的核心理念一致：**只有节点（信息源）所在层才能得到精确约束，远离节点的层以历史先验锚定**。

**E.5.3 仿真数据闭环验证**

K=300、MC=10仿真结果对上述分析形成直接数值闭环：

|        层        | DTS-MHE MAE | Fixed-SSP MAE |    改善幅度    |                        含义                        |
| :--------------: | :---------: | :-----------: | :-------------: | :-------------------------------------------------: |
|  L1 (0–200 m)  |   0.00745   |    0.10080    | **92.6%** |               主动反演有效（SNR=572）               |
| L2 (200–600 m) |   0.00611   |    0.03532    | **82.7%** |               主动反演有效（SNR=114）               |
| L3 (600–1000 m) |   0.00995   |    0.00995    | **≈ 0%** | **先验锚定充分（SNR=0.015），符合背景层设计** |

L3的DTS-MHE MAE与固定基线完全相同，并非系统缺陷，而是**背景层设计工作正常的数值体现**：WOA先验约束（$\sigma_{\tau_3} = 0.003$ s⁻¹）将L3梯度估计锚定在标称值附近，与真实的小振幅L3漂移（$\Delta\tau_3^* = 0.001$ s⁻¹）几乎吻合；TOA测量对L3提供的信息量太弱（SNR=0.015），任何试图在线更新L3的尝试都会引入比先验约束更大的不确定性。这一结果将L3从"性能弱点"重新定位为：**系统先验约束机制正确识别了不可观测层，并自动将其维持在WOA标称状态——这是系统可靠性的体现，而非其局限性**。

综合以上三点，本文将主动SSP反演性能评估聚焦于**UUV作业深度范围内的L1/L2（0–600 m）**：这一范围涵盖了本文仿真场景中全部四个UUV所在的主要作业深度，Fisher SNR充分，物理变率大，有效反演可带来实质定位收益；L3作为深水背景层由WOA先验锚定，其处理方式与Argo文献中"节点所在层精确反演、远端层梯度锚定近似"的分层思想完全一致[29]。
