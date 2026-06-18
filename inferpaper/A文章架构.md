这份文本已经为你进行了全面的格式调整。所有的公式（包括行内和独立公式）都已替换为标准且无缝包裹的 LaTeX 定界符（行内使用 `$`，独立使用 `$$`）。同时，我将最后原本处于代码块中的伪代码算法，也转换成了包含标准数学符号的纯文本列表。

你现在可以**直接将以下全部内容复制并粘贴到 Word 中**，然后全选文本，使用 MathType 的 **“Toggle TeX” (转换 TeX)** 功能，即可一键将所有公式无损转换为 MathType 公式：

---

## 二、系统模型与二阶曲率鲁棒调度建模

考虑一个部署于分层海洋环境中的星型水下声学传感器网络。网络由一个汇聚节点 Sink 和 $N$ 个静态发送节点组成。第 $i$ 个发送节点记为 $n_i$，其发送时刻记为 $t_i$。标准数据包持续时间为 $t_f$。本文目标是在 Sink 端避免数据包接收碰撞的前提下，最小化全网数据收集完成时间。

在理想常声速环境中，声波沿直线路径传播。若节点 $n_i$ 与 Sink 之间的欧氏距离为 $d_i$，常声速为 $v$，则节点 $n_i$ 的传播时延为 $d_i/v$。因此，经典无碰撞调度模型可写为

$$
\mathrm{P0}:\quad \min_{\{t_i\}} \max_{i=1,\ldots,N} \left( t_i+\frac{d_i}{v} \right)
$$

$$
\mathrm{s.t.}\quad \left| t_i-t_j+\frac{d_i-d_j}{v} \right| \geq t_f+t_{\mathrm{tag}}, \quad \forall i\neq j,
$$

$$
t_i\geq 0,\quad i=1,\ldots,N.
$$

其中，$t_{\mathrm{tag}}$ 为固定保护间隔。该模型的含义是：数据包到达时刻等于发送时刻加上传播时延，任意两个数据包的到达时间差必须大于一个数据包持续时间及固定保护间隔。

然而，如图 1(a) 所示，真实海洋环境中的声速随深度变化，声线不再沿欧氏直线传播。同时，节点位置、Sink 位置及声速剖面参数均会受到环境扰动影响。因此，$d_i/v$ 无法准确描述节点到 Sink 的真实传播时延，固定保护间隔也难以适应不同链路对的不确定性差异。

为刻画分层传播效应，本文采用等梯度声速剖面

$$
c(z)=c_0+g(z-z_0),
$$

其中 $c_0$ 为参考深度 $z_0$ 处的声速，$g$ 为声速梯度。根据 Snell 定律，声线在该剖面下沿弯曲路径传播。对传播时间微元沿射线路径积分，可得节点 $n_i$ 到 Sink 的名义单程传播时延

$$
\bar t_i = \frac{1}{g} \ln \left( \frac{\sec \theta_i+\tan \theta_i} {\sec \theta_s+\tan \theta_s} \right),
$$

其中，$\theta_i$ 与 $\theta_s$ 分别为发送端和 Sink 端处的射线角。由此，$\bar t_i$ 取代 P0 中的 $d_i/v$，作为分层声速环境下的传播时延中心值。

进一步考虑环境扰动。设所有节点位置扰动、Sink 位置扰动和声速参数扰动共同组成随机向量 $\mathbf u$，并假设

$$
\mathbf u\sim \mathcal{N}(\mathbf 0,\mathbf C).
$$

在扰动作用下，节点 $n_i$ 的真实传播时延可写为

$$
\tilde t_i(\mathbf u)=\bar t_i+\delta_i(\mathbf u),
$$

其中 $\delta_i(\mathbf u)$ 表示由环境扰动引起的随机时延误差。于是节点 $n_i$ 的真实接收时刻为

$$
t_i+\bar t_i+\delta_i(\mathbf u).
$$

对于任意两个节点 $i$ 和 $j$，若其真实接收时刻间隔小于 $t_f$，则两个数据包在 Sink 端发生重叠。因此，在给定扰动 $\mathbf u$ 下，无碰撞条件为

$$
\left| t_i-t_j+\bar t_i-\bar t_j + \delta_i(\mathbf u)-\delta_j(\mathbf u) \right| \geq t_f.
$$

由于 $\mathbf u$ 是随机变量，上式本身也是随机事件。若要求其对所有可能扰动均成立，将导致调度极度保守。因此本文采用可靠性门限 $\eta$，要求无碰撞事件以不低于 $\eta$ 的概率成立。于是得到鲁棒调度模型

$$
\mathrm{P1}:\quad \min_{\{t_i\}} \max_{i=1,\ldots,N} (t_i+\bar t_i)
$$

$$
\mathrm{s.t.}\quad \Pr \left\{ \left| t_i-t_j+\bar t_i-\bar t_j + \delta_i(\mathbf u)-\delta_j(\mathbf u) \right| \geq t_f \right\} \geq \eta, \quad \forall i\neq j,
$$

$$
t_i\geq 0,\quad i=1,\ldots,N.
$$

P1 是本文的核心随机调度模型。其目标仍然是最小化最后一个数据包的名义接收时刻，但约束已经从 P0 中的固定保护间隔，变为由分层传播扰动决定的概率无碰撞约束。

接下来需要将 P1 转化为可直接求解的形式。P1 中的绝对值来自“节点 $i$ 先到达”或“节点 $j$ 先到达”这两种可能。若调度算法已经确定节点 $i$ 的数据包先于节点 $j$ 到达，则只需保证

$$
t_j+\bar t_j+\delta_j(\mathbf u) - t_i-\bar t_i-\delta_i(\mathbf u) \geq t_f.
$$

定义链路对误差压缩量

$$
\Delta_{ij}(\mathbf u) = \delta_i(\mathbf u)-\delta_j(\mathbf u).
$$

若名义接收间隔被设计为

$$
t_j+\bar t_j-(t_i+\bar t_i) = t_f+q_{ij},
$$

其中 $q_{ij}$ 为节点 $i$ 先于节点 $j$ 到达时的保护间隔，则真实接收间隔为

$$
t_f+q_{ij}-\Delta_{ij}(\mathbf u).
$$

为了保证无碰撞，只需满足

$$
t_f+q_{ij}-\Delta_{ij}(\mathbf u)\geq t_f,
$$

即

$$
q_{ij}\geq \Delta_{ij}(\mathbf u).
$$

由于 $\Delta_{ij}(\mathbf u)$ 是随机变量，本文要求

$$
\Pr \left\{ \Delta_{ij}(\mathbf u)\leq q_{ij} \right\} \geq \eta.
$$

这说明，保护间隔 $q_{ij}$ 本质上是随机误差压缩量 $\Delta_{ij}(\mathbf u)$ 的可靠性分位边界。

为求得 $q_{ij}$，需要刻画 $\Delta_{ij}(\mathbf u)$ 的统计特征。由于分层声速传播时延是关于节点位置和声速参数的非线性函数，本文在名义状态 $\mathbf u=\mathbf 0$ 附近对 $\delta_i(\mathbf u)$ 做二阶展开：

$$
\delta_i(\mathbf u) \approx \mathbf g_i^T\mathbf u + \frac{1}{2} \mathbf u^T\mathbf K_i\mathbf u,
$$

其中 $\mathbf g_i$ 表示节点 $i$ 的传播时延对扰动的一阶敏感度，$\mathbf K_i$ 表示对应的二阶曲率矩阵。于是链路对误差压缩量可写为

$$
\Delta_{ij}(\mathbf u) \approx \mathbf g_{ij}^{T}\mathbf u + \frac{1}{2} \mathbf u^T \mathbf K_{ij} \mathbf u,
$$

其中

$$
\mathbf g_{ij}=\mathbf g_i-\mathbf g_j, \quad \mathbf K_{ij}=\mathbf K_i-\mathbf K_j.
$$

该式表明，链路对误差由两部分组成：第一项描述扰动的一阶线性影响，第二项描述分层声速弯曲所引入的二阶曲率影响。

由于 $\mathbf u\sim\mathcal{N}(\mathbf 0,\mathbf C)$，可利用高斯二次型的矩性质得到

$$
\mu_{ij} = \mathbb E[\Delta_{ij}(\mathbf u)] = \frac{1}{2} \mathrm{tr}(\mathbf K_{ij}\mathbf C),
$$

$$
\sigma_{ij}^{2} = \mathrm{Var}[\Delta_{ij}(\mathbf u)] = \mathbf g_{ij}^{T}\mathbf C\mathbf g_{ij} + \frac{1}{2} \mathrm{tr} ( \mathbf K_{ij} \mathbf C \mathbf K_{ij} \mathbf C ).
$$

其中，$\mu_{ij}$ 是二阶曲率导致的均值偏移，$\sigma_{ij}^{2}$ 是链路对误差压缩量的方差。前者说明扰动经非线性传播函数映射后不再严格以零为中心，后者则刻画曲率对不确定性的放大效应。

基于上述均值和方差，本文将 $\Delta_{ij}(\mathbf u)$ 近似为高斯随机变量，并得到满足可靠性门限 $\eta$ 的二阶保护间隔

$$
q_{ij} = \max \left\{ 0,\, \mu_{ij} + \Phi^{-1}(\eta)\sigma_{ij} \right\},
$$

其中 $\Phi^{-1}(\cdot)$ 为标准正态分布逆累积分布函数。该式是本文模型的关键结果：它将复杂的分层传播非线性扰动压缩为一个可直接用于 MAC 调度的确定性保护间隔。

由此，P1 可转化为接收顺序优化问题。设接收顺序为

$$
\boldsymbol{\pi} = (\pi_1,\pi_2,\ldots,\pi_N),
$$

其中 $\pi_k$ 表示第 $k$ 个到达 Sink 的节点。给定接收顺序后，令第一个数据包的名义接收时刻为

$$
R_{\pi_1}=0.
$$

对于后续数据包，递推构造名义接收时刻：

$$
R_{\pi_k} = R_{\pi_{k-1}} + t_f + q_{\pi_{k-1},\pi_k}, \quad k=2,\ldots,N.
$$

这里，$q_{\pi_{k-1},\pi_k}$ 是相邻两个数据包之间根据二阶曲率统计量得到的保护间隔。该递推式的含义是：每个新到达的数据包都紧接在前一个数据包之后，并额外预留其对应链路对的二阶保护间隔。

由名义接收时刻可反推出临时发送时刻

$$
\tilde t_{\pi_k} = R_{\pi_k} - \bar t_{\pi_k}.
$$

若某些临时发送时刻为负，则统一平移所有发送时刻。定义

$$
\lambda = -\min_{k} \tilde t_{\pi_k}.
$$

最终发送时刻为

$$
t_{\pi_k} = \tilde t_{\pi_k} + \lambda.
$$

于是，接收顺序 $\boldsymbol{\pi}$ 对应的全网收集完成时间为

$$
T(\boldsymbol{\pi}) = \lambda + R_{\pi_N} + t_f.
$$

因此，鲁棒调度问题最终转化为

$$
\boldsymbol{\pi}^{\star} = \arg\min_{\boldsymbol{\pi}} T(\boldsymbol{\pi}).
$$

该式表明，本文不再直接在所有节点对之间构造大规模整数约束，而是先利用二阶曲率模型得到有向保护间隔，再在接收顺序空间内搜索最优或近优调度序列。

为求解上述排序问题，本文提出二阶曲率感知插入调度算法。首先，计算任意有序节点对的保护代价

$$
w_{ij}=t_f+q_{ij}.
$$

若当前序列中存在相邻节点 $a\rightarrow b$，将未调度节点 $u$ 插入其间后，局部接收代价由 $w_{ab}$ 变为 $w_{au}+w_{ub}$，因此插入增量为

$$
\Delta C(a,u,b) = w_{au} + w_{ub} - w_{ab}.
$$

算法每轮枚举所有未调度节点及其可插入位置，选择使全网完成时间 $T(\boldsymbol{\pi})$ 增长最小的插入方案。重复该过程，直到所有节点均完成排序。最后，按照上述递推关系计算发送时刻。

**算法 1 二阶曲率感知插入调度算法**

* **输入：** 名义传播时延 $\{\bar t_i\}$，扰动协方差 $\mathbf C$，数据包持续时间 $t_f$，可靠性门限 $\eta$。
* **输出：** 所有节点发送时刻 $\{t_i\}$。

1. 对所有有序节点对 $(i,j)$，计算 $\mathbf g_{ij}$ 和 $\mathbf K_{ij}$。
2. 由 $\mathbf g_{ij}$、$\mathbf K_{ij}$ 和 $\mathbf C$ 计算 $\mu_{ij}$ 与 $\sigma_{ij}$。
3. 计算二阶保护间隔 $q_{ij}=\max\{0, \mu_{ij}+\Phi^{-1}(\eta)\sigma_{ij}\}$。
4. 构造保护代价 $w_{ij}=t_f+q_{ij}$。
5. 初始化接收序列 $\boldsymbol{\pi}$。
6. 对每个未调度节点 $u$，枚举其插入当前序列的所有位置。
7. 对每个候选插入方案，计算对应的完成时间 $T(\boldsymbol{\pi})$。
8. 选择使 $T(\boldsymbol{\pi})$ 最小的插入方案，并更新 $\boldsymbol{\pi}$。
9. 重复步骤 6-8，直到所有节点均被调度。
10. 根据接收时刻递推式计算 $R_{\pi_k}$。
11. 根据 $t_{\pi_k}=R_{\pi_k}-\bar t_{\pi_k}+\lambda$ 计算最终发送时刻。
