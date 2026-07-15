# Residual-Differential Variable-Slot MAC for Periodic State Broadcast in Mobile UUV Formations

**Anonymous Authors**

## Abstract

Periodic state broadcast in a mobile unmanned underwater vehicle (UUV) formation requires every member to deliver one fresh packet directly to all peers in each cycle. Deterministic propagation schedules are vulnerable to receiver-window overlap when multipath, non-line-of-sight propagation, and time-varying delay residuals coexist. This paper presents residual-differential variable-slot MAC (RDVS-MAC). Aligned residual observations form the maximum separation required by common receivers and by the half-duplex state of the next transmitter. Empirical upper quantiles assign a nonuniform interval to each ordered transmitter pair, and the resulting directed costs support joint cyclic-order and interval optimization. WOA-Bellhop evidence and continuous-time packet-level experiments show that RDVS-MAC reduces scheduling loss from 10.14% to 0.50% in E4 and from 19.24% to 0.41% in E6 relative to adapted AB-MAC. Its cycles are 1.95% and 3.10% shorter than Gaussian-Differential in the same conditions, while residual-aware ordering recovers 13.62% in E6. The results show that residual-quantile intervals suppress scheduling conflicts under multipath and NLOS conditions, while directed residual costs recover additional cycle efficiency through order optimization.

**Index Terms:** Underwater acoustic networks, unmanned underwater vehicles, medium access control, broadcast scheduling, empirical quantiles, variable-slot scheduling.

# Introduction

Mobile unmanned underwater vehicle (UUV) formations use periodic broadcasts to exchange state variables needed by distributed sensing, coordination, and safety functions (Yang et al. 2021; Connor et al. 2021; Qiu et al. 2020). In the transaction studied here, every member generates one state packet per cycle and broadcasts it directly to all other members. One transmission therefore creates several receiver-side timing constraints: a separation that is safe at one receiver can still overlap a reception window at another, and the next transmitter must first complete its own reception.

Underwater acoustic propagation makes these constraints difficult to satisfy efficiently. Propagation delay is long and differs among directed links (Akyildiz et al. 2005; Kilfoyle and Baggeroer 2000; Stojanovic and Preisig 2009). Multipath extends reception beyond the nominal packet duration, while motion, sound-speed mismatch, late-ray switching, and non-line-of-sight (NLOS) propagation change realized arrival time. A schedule constructed only from geometry can therefore expose receiver conflicts. A large uniform guard avoids some conflicts but wastes cycle time and ignores error shared by packets arriving at the same receiver.

Contention protocols avoid centralized schedules but incur collisions and long backoff under acoustic delay (Jiang 2018; Chirdchoo et al. 2007; Molins and Stojanovic 2006). Propagation-aware TDMA and broadcast protocols exploit nominal delay to compress transmission patterns (Lmai et al. 2017; Liu et al. 2023; Diamant and Lampe 2011). Robust scheduled methods add protection for position or delay uncertainty (Diamant et al. 2014; Yu et al. 2026). These approaches establish the value of propagation-aware scheduling, but do not directly convert paired link-residual observations into nonuniform intervals and a directed cyclic order for all-member broadcast.

The relevant transition variable is not an isolated link residual. When node $`i`$ is followed by node $`j`$, a common receiver $`k`$ compares two arrival windows, so the required separation contains $`r_{ik}-r_{jk}`$. A receiver-common component cancels before interval design. The next transmitter contributes a separate half-duplex term. Their maximum defines a physical transition sample $`Y_{ij,t}`$. Its empirical upper quantile forms a directed cost $`c_{ij}(\alpha)`$ that retains correlation, skewness, and temporal tails in the aligned history.

The costs are generally asymmetric because upper and lower residual tails, nominal delays, multipath windows, and dominant receivers differ by direction. For a fixed cyclic order, assigning every adjacent pair its directed cost attains the minimum frame. Joint order-and-interval design consequently reduces to a cyclic asymmetric optimization problem. The tail parameter $`\alpha`$ is selected separately through reliability–cycle calibration on independent propagation traces and is then fixed for evaluation.

The contributions are as follows.

- We develop a residual-differential variable-interval model for periodic all-member broadcast. Aligned residual observations determine the separation required by common receivers and by the half-duplex state of the next transmitter, while an empirical upper quantile assigns a nonuniform interval to each ordered transmitter pair.

- We exploit the directional asymmetry of residual-quantile transition costs to jointly optimize cyclic transmission order and variable intervals. For a fixed order, the minimum cycle is obtained by assigning each transition its directed cost, which reduces the joint design to a cyclic asymmetric optimization problem.

- We evaluate RDVS-MAC using WOA–Bellhop propagation evidence and continuous-time packet-level reception modeling. Controlled experiments examine deterministic-model mismatch, common-receiver cancellation, non-Gaussian tail estimation, residual-aware ordering, formation scale, and online adaptation to changing propagation conditions.

The rest of the paper is organized as follows. Section <a href="#sec:related" data-reference-type="ref" data-reference="sec:related">2</a> reviews underwater MAC scheduling and uncertainty-aware design. Section <a href="#sec:system" data-reference-type="ref" data-reference="sec:system">3</a> defines the broadcast transaction and transition variable. Section <a href="#sec:method" data-reference-type="ref" data-reference="sec:method">4</a> derives RDVS-MAC. Sections <a href="#sec:methodology" data-reference-type="ref" data-reference="sec:methodology">5</a> and <a href="#sec:results" data-reference-type="ref" data-reference="sec:results">6</a> present the experimental method and results. Section <a href="#sec:conclusion" data-reference-type="ref" data-reference="sec:conclusion">7</a> concludes the paper.

# Related Work

## Underwater Contention and Scheduled MAC

The long and heterogeneous propagation delays of underwater acoustic channels weaken carrier sensing and make contention resolution expensive (Akyildiz et al. 2005; Jiang 2018). ALOHA variants, Slotted FAMA, and delay-aware opportunistic MAC protocols improve access without requiring a global frame, but their collision and handshake costs increase with offered load and formation size (Chirdchoo et al. 2007; Molins and Stojanovic 2006; Noh et al. 2014). Scheduled MAC protocols reserve transmission opportunities and can exploit propagation differences. Super-TDMA, graph-based TDMA, packet-level slot scheduling, and spatial-reuse methods compress schedules by predicting where receptions occur (Lmai et al. 2017; Zhang et al. 2018; Liu et al. 2021; Diamant and Lampe 2011). Their primary variables are slots or conflict-free transmission sets.

Formation broadcast adds a specific constraint: every packet is intended for all peers. Adaptive space-time TDMA and AB-MAC use formation geometry to construct shorter broadcast schedules (Burrowes et al. 2013; Liu et al. 2023). AB-MAC is the closest deterministic reference for the transaction in this paper because it adapts both interval lengths and broadcast order to propagation delay. The adapted AB-MAC baseline derives its intervals and cyclic order from the nominal propagation matrix.

## Uncertainty-Aware Acoustic Scheduling

Propagation-aware schedules are sensitive to errors in estimated delays. Robust spatial reuse and node-position-perturbation methods add uncertainty protection to deterministic constraints (Diamant et al. 2014; Yu et al. 2026). A Gaussian model is attractive when residuals are stationary and light-tailed because a mean and variance provide a compact guard. Underwater residuals can also contain late multipath, persistent NLOS states, receiver-common disturbances, and slow drift (Stojanovic and Preisig 2009; Domingo 2008). These mechanisms create skewness, temporal persistence, and dependence that are not fully described by independent marginal variances.

RDVS-MAC first constructs the required separation from paired residuals observed at the same time and receiver, and then estimates the upper tail of that physical transition variable. Gaussian-Differential uses the same causal history, transition definition, optimization, solver, and sparse-history reserve, but applies a Gaussian upper-tail estimate. This controlled comparison isolates empirical tail estimation from geometry and scheduling structure.

# System Model and Problem Formulation

## Periodic Direct All-Member Broadcast

Consider a formation $`\mathcal V=\{1,\ldots,N\}`$. In each cycle, node $`i`$ generates one $`L`$-bit state packet and transmits it once. Every node $`k\ne i`$ is an intended receiver. Nodes are half duplex, and one acoustic transmission occupies $`T_p=L/R`$ seconds at data rate $`R`$. The switching allowance is $`T_{sw}`$. A schedule consists of a cyclic permutation $`\boldsymbol\pi=(\pi_1,\ldots,\pi_N)`$, transmission starts $`\mathbf s=(s_1,\ldots,s_N)`$, and frame length $`F`$. We set $`s_{\pi_1}=0`$ without loss of generality. A control stage of measured duration $`T_{ctrl}`$ follows the data frame, so the actual cycle duration is
``` math
\begin{equation}
T_{cyc}=F+T_{ctrl}.
\label{eq:cycle}
\end{equation}
```
The control duration enters adjacent-cycle packet settlement and all time-normalized metrics. Because $`T_{ctrl}`$ is fixed for a given formation and update period, minimizing $`F`$ also minimizes $`T_{cyc}`$.

<figure id="fig:scenario" data-latex-placement="t">
<embed src="fig1_broadcast_scenario.pdf" style="width:96.0%" />
<figcaption>Periodic direct all-member broadcast. Consecutive transmitters create common-receiver window-separation constraints and a half-duplex constraint at the next transmitter.</figcaption>
</figure>

## Directed Propagation and Reception Windows

Let $`d_{ik}`$ be the nominal first-arrival delay from $`i`$ to $`k`$, obtained from the current geometry and acoustic propagation model. Let $`w_{ik}\ge0`$ be the link-specific multipath extension. The realized delay in cycle $`t`$ is
``` math
\begin{equation}
\widetilde d_{ik,t}=d_{ik}+r_{ik,t},
\label{eq:residual}
\end{equation}
```
where $`r_{ik,t}`$ is the directed residual. The reception interval at $`k`$ for node $`i`$ is
``` math
\begin{equation}
\mathcal I_{ik,t}=
[s_i+\widetilde d_{ik,t},\;s_i+\widetilde d_{ik,t}+T_p+w_{ik}].
\label{eq:window}
\end{equation}
```

For adjacent transmitters $`i`$ and $`j`$, define $`\Delta_{ij}=s_j-s_i`$ within the unwrapped cycle. At a common receiver $`k\notin\{i,j\}`$, placing $`j`$’s reception after $`i`$’s requires
``` math
\begin{align}
\Delta_{ij}&\ge T_p+w_{ik}+d_{ik}-d_{jk}
+r_{ik,t}-r_{jk,t}\nonumber\\
&\triangleq Y^{(k)}_{ij,t}.
\label{eq:common}
\end{align}
```
Node $`j`$ must also finish receiving node $`i`$’s packet before switching to transmission:
``` math
\begin{equation}
\Delta_{ij}\ge T_p+w_{ij}+d_{ij}+r_{ij,t}+T_{sw}
\triangleq Y^{(hd)}_{ij,t}.
\label{eq:hd}
\end{equation}
```
Hardware additionally imposes $`\Delta_{ij}\ge T_p+T_{sw}`$. The complete random transition requirement is
``` math
\begin{equation}
Y_{ij,t}=\max\!\left\{T_p+T_{sw},Y^{(hd)}_{ij,t},
\max_{k\in\mathcal V\setminus\{i,j\}}Y^{(k)}_{ij,t}\right\}.
\label{eq:transition}
\end{equation}
```
Equation <a href="#eq:transition" data-reference-type="eqref" data-reference="eq:transition">[eq:transition]</a> preserves the dependence among all constraints associated with one transition. A receiver-common component in $`r_{ik,t}`$ and $`r_{jk,t}`$ cancels in <a href="#eq:common" data-reference-type="eqref" data-reference="eq:common">[eq:common]</a>; estimating the two links independently loses this cancellation.

## Design Objective

The scheduler constructs one deterministic interval cost for each ordered pair from past samples of <a href="#eq:transition" data-reference-type="eqref" data-reference="eq:transition">[eq:transition]</a>. For a selected tail parameter $`\alpha`$, the design minimizes $`F`$ jointly over the cyclic order and starts while assigning every adjacent transition, including the wrap to the next cycle, at least its directed cost. Transition violations describe interval mismatch, whereas packet loss can additionally result from SINR, capture, multipath, and half-duplex reception. The packet-level evaluation reports these effects separately.

# Residual-Differential Joint Scheduling

## Causal Transition Samples

Each successfully decoded packet, or a packet with a detectable preamble, supplies a timestamp residual for its directed link. At schedule update $`u`$, the history contains only observations available before that update. A one-cycle reporting delay prevents the current realization from entering its own schedule. RDVS-MAC subtracts the sample median $`\widehat m_{ik}`$ from each directed-link history and corrects the nominal delay to $`d_{ik}+\widehat m_{ik}`$. Residuals sharing the same receiver and history index are substituted into <a href="#eq:transition" data-reference-type="eqref" data-reference="eq:transition">[eq:transition]</a>, yielding aligned transition samples $`y^{(h)}_{ij}`$, $`h=1,\ldots,H_{ij}`$.

## Residual-Quantile Transition Costs

For tail parameter $`\alpha`$, the empirical transition cost is
``` math
\begin{equation}
c^{E}_{ij}(\alpha)=\max\!\left\{T_p+T_{sw},
\widehat Q_{1-\alpha}\!\left(\{y^{(h)}_{ij}\}_{h=1}^{H_{ij}}\right)\right\},
\label{eq:empirical}
\end{equation}
```
where $`\widehat Q`$ is the empirical upper quantile. The parameter $`\alpha`$ controls the reliability–cycle operating point: a smaller value selects a more extreme sample quantile and generally increases the interval. It is selected through independent reliability–cycle calibration in Section <a href="#sec:methodology" data-reference-type="ref" data-reference="sec:methodology">5</a>.

Gaussian-Differential forms the same samples but assigns
``` math
\begin{equation}
c^{G}_{ij}(\alpha)=
\max\{T_p+T_{sw},\widehat\mu_{ij}+z_{1-\alpha}\widehat\sigma_{ij}\}.
\label{eq:gaussian}
\end{equation}
```
Thus, <a href="#eq:empirical" data-reference-type="eqref" data-reference="eq:empirical">[eq:empirical]</a> and <a href="#eq:gaussian" data-reference-type="eqref" data-reference="eq:gaussian">[eq:gaussian]</a> differ only in upper-tail estimation.

When $`H_{ij}<H_{min}`$, a sparse-history reserve is used:
``` math
\begin{equation}
c^{R}_{ij}=\max\{c^{det}_{ij},
\widehat Q_{1-\alpha}(\mathcal Y_{pool})+\delta_R\},
\label{eq:reserve}
\end{equation}
```
where $`c^{det}_{ij}`$ is the deterministic propagation cost and $`\mathcal Y_{pool}`$ contains the finite transition samples available at that update. This rule preserves the deterministic physical lower bound until the aligned edge history reaches $`H_{min}`$.

## Minimum-Cycle Joint Scheduling

For either empirical or Gaussian costs, let $`c_{ij}(\alpha)`$ denote the selected deterministic transition cost. The joint design is
``` math
\label{prob:p1}
\begin{align}
\mathcal P_1(\alpha):\quad
\min_{\boldsymbol\pi,\mathbf s,F}\;&F \label{prob:p1a}\\
\mathrm{s.t.}\quad
&\boldsymbol\pi\in\Pi(\mathcal V),\quad s_{\pi_1}=0, \label{prob:p1b}\\
&s_{\pi_{m+1}}-s_{\pi_m}\ge
c_{\pi_m\pi_{m+1}}(\alpha),\quad m<N, \label{prob:p1c}\\
&F+s_{\pi_1}-s_{\pi_N}\ge
c_{\pi_N\pi_1}(\alpha), \label{prob:p1d}\\
&0\le s_i<F,\quad i\in\mathcal V. \label{prob:p1e}
\end{align}
```
Here $`\Pi(\mathcal V)`$ is the set of cyclic permutations. The wrap constraint covers the transition from the last transmitter to the first transmitter of the next cycle.

## Fixed-Order Optimum and Directed Order Search

**Proposition 1.** For a fixed cyclic order $`\boldsymbol\pi`$, the minimum frame length is
``` math
\begin{equation}
F^*(\boldsymbol\pi,\alpha)=
\sum_{m=1}^{N}c_{\pi_m\pi_{m+1}}(\alpha),
\qquad \pi_{N+1}=\pi_1.
\label{eq:fixed-opt}
\end{equation}
```

*Proof sketch:* Summing the interval inequalities in <a href="#prob:p1" data-reference-type="eqref" data-reference="prob:p1">[prob:p1]</a> cancels the start variables. Equality is attained by setting $`s_{\pi_1}=0`$ and recursively assigning each following start at the preceding directed cost. Appendix <a href="#app:proof" data-reference-type="ref" data-reference="app:proof">8</a> gives the complete argument.

Eliminating $`\mathbf s`$ gives
``` math
\begin{equation}
\mathcal P_2(\alpha):\quad
\min_{\boldsymbol\pi\in\Pi(\mathcal V)}
\sum_{m=1}^{N}c_{\pi_m\pi_{m+1}}(\alpha).
\label{prob:p2}
\end{equation}
```
The matrix $`C(\alpha)=[c_{ij}(\alpha)]`$ is directed because residual upper and lower tails, nominal propagation, multipath windows, half-duplex terms, and the dominant common receiver can differ between $`i\!\to\!j`$ and $`j\!\to\!i`$. Its asymmetry is summarized by
``` math
\begin{equation}
A_C=\frac{\sum_{i<j}|c_{ij}-c_{ji}|}
{\sum_{i<j}(c_{ij}+c_{ji})}.
\label{eq:asymmetry}
\end{equation}
```
Problem <a href="#prob:p2" data-reference-type="eqref" data-reference="prob:p2">[prob:p2]</a> is an ATSP. After selecting the cyclic order, <a href="#eq:fixed-opt" data-reference-type="eqref" data-reference="eq:fixed-opt">[eq:fixed-opt]</a> assigns every interval directly.

## Schedule Update and Complexity

<div class="algorithm">

<div class="algorithmic">

Directed $`d_{ik}`$, $`w_{ik}`$, causal residual histories Retain the latest $`H`$ observable samples and median-center each link. Form aligned samples of $`Y_{ij}`$ with <a href="#eq:transition" data-reference-type="eqref" data-reference="eq:transition">[eq:transition]</a>. Apply <a href="#eq:empirical" data-reference-type="eqref" data-reference="eq:empirical">[eq:empirical]</a> if $`H_{ij}\ge H_{min}`$; otherwise apply <a href="#eq:reserve" data-reference-type="eqref" data-reference="eq:reserve">[eq:reserve]</a>. Solve <a href="#prob:p2" data-reference-type="eqref" data-reference="prob:p2">[prob:p2]</a> exactly for $`N\le N_{exact}`$ or by directed local search. Recover starts recursively with <a href="#eq:fixed-opt" data-reference-type="eqref" data-reference="eq:fixed-opt">[eq:fixed-opt]</a>. Disseminate schedule metadata and use $`F+T_{ctrl}`$ as the cycle. Append decoded or preamble-detectable residuals after packet settlement.

</div>

</div>

Held–Karp requires $`O(N^2 2^N)`$ time and $`O(N2^N)`$ memory. For larger formations, bounded directed local search evaluates a configured set of initial tours and move rounds. Control duration includes a header, one schedule item per node, and one residual report per directed link; it is divided by the control-channel rate and amortized over the schedule update period.

# Experimental Methodology

## Physical Cascade and Conditions

The evaluation uses a World Ocean Atlas 2023 temperature–salinity profile, Bellhop ray arrivals, and a continuous-time packet-event layer. Bellhop supplies directed first-arrival delay, received power, direct-ray status, arrival count, and multipath spread for every ordered pair. The event layer settles receptions across adjacent cycles and applies half duplex, SINR capture, multipath-window overlap, and stochastic packet-error decisions.

The default formation contains ten members. A 256-byte packet at 2 kbit/s gives $`T_p=1.024`$ s, and $`T_{sw}=12`$ ms. Residual histories contain 192 cycles; a transition requires at least 24 aligned samples. Each stationary condition uses 60 evaluated cycles and ten independent realizations. Scale tests use 30 cycles at $`N\in\{4,6,8,10,12,16,20\}`$, and the dynamic test contains four 60-cycle phases.

<div id="tab:conditions">

| Case | Mechanism  | Physical construction                |
|:----:|:-----------|:-------------------------------------|
|  E1  | Stable     | Weak stationary mismatch             |
|  E2  | Common     | Shared receiver-side error           |
|  E3  | Gaussian   | Independent Gaussian residual        |
|  E4  | Late path  | Bellhop spread and Markov switching  |
|  E5  | Slow drift | Delay/window-dependent drift         |
|  E6  | NLOS burst | Link NLOS and receiver-common bursts |

Propagation-residual conditions

</div>

## Baselines and Tail-Parameter Calibration

Fixed-TDMA uses equal deterministic slots and a fixed order. AB-MAC (adapted) derives deterministic propagation-aware intervals and a cyclic order from nominal delays and Bellhop windows. Gaussian-Differential shares the RDVS transition definition, causal history, solver, sparse-history reserve, and control model but uses <a href="#eq:gaussian" data-reference-type="eqref" data-reference="eq:gaussian">[eq:gaussian]</a>. RDVS-MAC uses <a href="#eq:empirical" data-reference-type="eqref" data-reference="eq:empirical">[eq:empirical]</a>. The original NSPP formulation addresses sensor-to-sink scheduling under position uncertainty; changing its transaction and optimizer to direct all-member broadcast would not provide a faithful protocol comparison.

The tail parameter is selected on independent calibration traces. For each candidate, the transition indicator $`\mathbb{1}\{Y_{ij}>c_{ij}(\alpha)\}`$ is averaged within every propagation realization. The calibration statistic uses a block-bootstrap upper bound over the largest condition–edge mean among all $`N(N-1)`$ directed transitions. Gaussian-Differential and RDVS-MAC use the same target $`\tau_{cal}=0.10`$ and 10,000 resamples. The selected value is
``` math
\begin{equation}
\alpha^*=\arg\min_{\alpha}\ \overline T_{cyc}(\alpha)
\quad\mathrm{s.t.}\quad U_{\max,0.95}(\alpha)\le\tau_{cal}.
\label{eq:calibration}
\end{equation}
```
Calibration traces select $`\alpha`$; separate evaluation traces quantify the resulting schedule. We report both the all-edge statistic for the complete directed matrix and the scheduled-edge statistic for the $`N`$ transitions executed by the final cyclic order.

<div id="tab:metrics">

| Metric | Definition |
|:---|:---|
| Complete cycle | $`F+T_{ctrl}`$ |
| Scheduling loss | Collision or half-duplex losses / intended receptions |
| PDR | Successful / intended receptions |
| Aggregate goodput | Delivered receiver-copy bits / total cycle time |
| Transition violation | $`Y_{ij}>c_{ij}(\alpha)`$ |
| Observation ratio | Observable residuals / directed links |
| Information age | Time since the last decoded source update |

Principal evaluation metrics

</div>

# Results and Analysis

## Reliability–Cycle Calibration

Fig. <a href="#fig:calibration" data-reference-type="ref" data-reference="fig:calibration">2</a> shows the simultaneous all-edge calibration statistic and mean cycle. Gaussian-Differential selects $`\alpha=0.005`$, with a 30.197-s cycle and a 9.83% calibration statistic. RDVS-MAC selects $`\alpha=0.03`$, with a 29.557-s cycle and a 9.17% statistic. The corresponding scheduled-edge values are 10.83% and 8.67%, respectively. The parameters are fixed before all subsequent evaluation.

<figure id="fig:calibration" data-latex-placement="t">
<embed src="fig2_tail_parameter_calibration.pdf" style="width:86.0%" />
<figcaption>Reliability–cycle calibration of the tail parameter. Open markers identify the shortest-cycle candidates meeting the common calibration target.</figcaption>
</figure>

<div id="tab:calibration">

| Model | $`\alpha^*`$ | All-edge statistic (%) | Scheduled-edge statistic (%) | Cycle (s) |
|:---|---:|---:|---:|---:|
| Gaussian-Differential | 0.005 | 9.83 | 10.83 | 30.20 |
| RDVS-MAC | 0.03 | 9.17 | 8.67 | 29.56 |

Selected tail parameters

</div>

## Complete-Method Comparison

Fig. <a href="#fig:complete" data-reference-type="ref" data-reference="fig:complete">3</a> compares four complete methods. AB-MAC (adapted) retains a 19.919-s deterministic cycle but incurs 10.14% and 19.24% scheduling loss in E4 and E6. In E4, RDVS-MAC uses a 29.417-s cycle, reaches 85.13% PDR and 5.334 kbit/s goodput, and limits scheduling loss to 0.50%. Its cycle is 1.95% shorter than Gaussian-Differential. In E6, its 48.834-s cycle is 3.10% shorter, with 52.05% PDR and 0.41% scheduling loss.

<figure id="fig:complete" data-latex-placement="t">
<embed src="fig3_full_algorithm_comparison.pdf" style="width:88.0%" />
<figcaption>Complete-method comparison. Bars are realization means and error bars are 95% bootstrap confidence intervals.</figcaption>
</figure>

<div class="table*">

| Case | Method | Cycle (s) | Sched. loss (%) | PDR (%) | Scheduled edge (%) |
|:---|---:|---:|---:|---:|---:|
| E4 | Fixed-TDMA | 29.89 | 1.19 | 84.72 | 60.83 |
| E6 | Fixed-TDMA | 29.89 | 5.67 | 51.90 | 85.00 |
| E4 | AB-MAC (adapted) | 19.92 | 10.14 | 76.84 | 84.17 |
| E6 | AB-MAC (adapted) | 19.92 | 19.24 | 46.36 | 96.50 |
| E4 | Gaussian-Differential | 30.00 | 0.38 | 85.16 | 7.67 |
| E6 | Gaussian-Differential | 50.40 | 0.31 | 52.05 | 6.17 |
| E4 | RDVS-MAC | 29.42 | 0.50 | 85.13 | 10.17 |
| E6 | RDVS-MAC | 48.83 | 0.41 | 52.05 | 9.00 |

</div>

Table <a href="#tab:transition-statistics" data-reference-type="ref" data-reference="tab:transition-statistics">[tab:transition-statistics]</a> reports the statistic of the actually executed cycle. In E4, scheduled-edge upper values are 7.67% for Gaussian-Differential and 10.17% for RDVS-MAC; in E6 they are 6.17% and 9.00%. These held-out values describe the selected schedules and are not used to revise $`\alpha`$.

## Residual Modeling and Directed Order

At a common-mode ratio of 0.95, Fig. <a href="#fig:data-driven" data-reference-type="ref" data-reference="fig:data-driven">4</a>(a) gives a 4.66-ms empirical differential margin, compared with 33.50 ms for separate marginal protection, a reduction of 86.10%. Panels (b)–(c) use the same held-out traces at each compound-tail severity and the $`\alpha`$ selected on corresponding calibration traces. At severity 0.8, RDVS-MAC uses a 32.259-s cycle, 2.02% shorter than Gaussian-Differential, while their mean per-realization scheduled-edge maxima are 10.50% and 9.33%. At severity 1.0, RDVS-MAC uses a 38.813-s cycle and reduces the scheduled-edge maximum from 11.50% to 10.67%. Empirical and Gaussian tails therefore select different reliability–cycle points as the propagation tail changes.

<figure id="fig:data-driven" data-latex-placement="t">
<embed src="fig4_data_driven_residual_validation.pdf" style="width:88.0%" />
<figcaption>Residual-model evidence: common-receiver cancellation, held-out cycle time, and held-out scheduled-edge transition violation under compound-tail severity. Bands are 95% confidence intervals across propagation realizations.</figcaption>
</figure>

Fig. <a href="#fig:ablation" data-reference-type="ref" data-reference="fig:ablation">5</a> separates interval and order effects. V0 uses deterministic intervals and a fixed order; V1 uses empirical intervals with that fixed order; V2 optimizes the deterministic order; and V3 jointly uses empirical intervals and the residual-aware order. Residual-driven order gain is nearly zero in E2–E3, rises to 3.92% in E4, and reaches 13.62% in E6. Table <a href="#tab:asymmetry" data-reference-type="ref" data-reference="tab:asymmetry">4</a> shows the corresponding increase in directed cost asymmetry.

<figure id="fig:ablation" data-latex-placement="t">
<embed src="fig5_joint_slot_order_ablation.pdf" style="width:88.0%" />
<figcaption>Joint interval–order ablation. Panel (d) reports geometry-driven and residual-driven order gains with seed-level 95% confidence intervals.</figcaption>
</figure>

<div id="tab:asymmetry">

| Condition |          $`A_C`$ (95% CI) | Residual order gain (%, 95% CI) |
|:----------|--------------------------:|--------------------------------:|
| E2        | 0.0003 \[0.0002, 0.0003\] |          0.004 \[0.001, 0.008\] |
| E3        | 0.0003 \[0.0003, 0.0003\] |          0.008 \[0.000, 0.021\] |
| E4        | 0.0094 \[0.0087, 0.0100\] |          3.917 \[3.579, 4.297\] |
| E6        | 0.0522 \[0.0488, 0.0558\] |       13.621 \[12.913, 14.294\] |

Directed cost asymmetry and residual-order gain

</div>

## Scale and Online Adaptation

Fig. <a href="#fig:scale" data-reference-type="ref" data-reference="fig:scale">6</a> evaluates $`N=4`$ to 20. Exact Held–Karp solutions are used through ten members and directed local search thereafter. Cycle time grows approximately linearly with formation size. Runtime exposes the exponential exact-solver region and the bounded heuristic region, while the measured control-overhead ratio remains below 2% at 20 members.

<figure id="fig:scale" data-latex-placement="t">
<embed src="fig6_scale_runtime_control.pdf" style="width:88.0%" />
<figcaption>Formation-size scaling of cycle time, scheduler runtime, and control-overhead ratio.</figcaption>
</figure>

Fig. <a href="#fig:dynamic" data-reference-type="ref" data-reference="fig:dynamic">7</a> follows E1–E4–E6–E1. The initial E1 phase establishes stable residual history. E4 introduces link-specific late-arrival tails while residual observations remain largely available. E6 combines persistent NLOS and receiver-common disturbances, causing substantial observation loss. The final E1 phase measures history reconstruction and schedule recovery. E2, E3, and E5 are evaluated under stationary conditions; the dynamic trace focuses on distribution change, observation loss, and recovery.

RDVS-MAC (frozen history) uses the same initial history as RDVS-MAC but appends no subsequent residual observations. In E6, online updating raises mean PDR from 46.87% to 48.11%, reduces mean state-information age from 46.67 s to 45.31 s, and raises the observation ratio from 65.69% to 66.93%. On return to E1, online RDVS-MAC reaches 99.48% PDR and a 99.60% observation ratio. Curves use a five-cycle trailing causal mean within each realization and 95% confidence bands across realizations.

<figure id="fig:dynamic" data-latex-placement="t">
<embed src="fig7_dynamic_observable_adaptation.pdf" style="width:88.0%" />
<figcaption>Online adaptation under E1–E4–E6–E1. RDVS-MAC is compared with adapted AB-MAC and RDVS-MAC using frozen residual history.</figcaption>
</figure>

# Conclusion

RDVS-MAC converts aligned link-residual differences into nonuniform directed intervals for periodic state broadcast in mobile UUV formations. Common-receiver differencing reduces the mean protection margin from 33.50 ms to 4.66 ms at a 0.95 common-mode ratio. Empirical upper quantiles retain non-Gaussian transition tails, while fixed-order optimality reduces joint interval and cyclic-order design to a directed cyclic-cost search. WOA–Bellhop packet-level experiments limit scheduling loss to 0.50% in E4 and 0.41% in E6, with cycles 1.95% and 3.10% shorter than Gaussian-Differential. Residual-aware ordering recovers 13.62% in E6. Scale tests keep measured control overhead below 2% at 20 members, and online updates improve E6 PDR by 1.24 percentage points relative to frozen history. The present study focuses on direct periodic all-member broadcast without routing or spatial reuse.

# Fixed-Order Optimality

For a fixed order, define $`x_m=s_{\pi_{m+1}}-s_{\pi_m}`$ for $`m<N`$ and $`x_N=F+s_{\pi_1}-s_{\pi_N}`$. Every deterministic constraint in <a href="#prob:p1" data-reference-type="eqref" data-reference="prob:p1">[prob:p1]</a> is $`x_m\ge c_{\pi_m\pi_{m+1}}`$. Telescoping gives $`\sum_{m=1}^{N}x_m=F`$, hence
``` math
\begin{equation}
F\ge\sum_{m=1}^{N}c_{\pi_m\pi_{m+1}}.
\end{equation}
```
Set every $`x_m`$ equal to its lower bound. Starts constructed recursively from $`s_{\pi_1}=0`$ are nondecreasing, remain below their sum $`F`$, and satisfy each adjacent constraint with equality. The wrap constraint also holds with equality. The lower bound is attainable and is therefore the fixed-order optimum.

# Calibration, Missing Samples, and Solvers

## Simultaneous Transition Statistic

For each candidate $`\alpha`$, complete propagation realizations form bootstrap blocks. Within a bootstrap replicate, the frame-averaged violation rate is computed for every calibration condition and directed edge, followed by the maximum across those columns. The one-sided 95th percentile of 10,000 replicate maxima gives $`U_{\max,0.95}(\alpha)`$. Resampling complete realizations retains dependence among conditions and directed edges. Calibration and evaluation use separate propagation traces.

The all-edge statistic contains the complete $`N(N-1)`$ transition matrix. The scheduled-edge statistic contains the $`N`$ transitions executed by the optimized cyclic order. Because the selected order may change among propagation realizations, the scheduled statistic is formed from schedule positions and is reported separately from the fixed-edge matrix statistic.

<div class="table*">

| Condition |                Method | Sample max (%) | Upper statistic (%) |
|:----------|----------------------:|---------------:|--------------------:|
| E1        |            Fixed-TDMA |          50.83 |               54.33 |
| E2        |            Fixed-TDMA |          51.33 |               55.00 |
| E3        |            Fixed-TDMA |          54.50 |               56.83 |
| E4        |            Fixed-TDMA |          66.17 |               70.33 |
| E5        |            Fixed-TDMA |          58.67 |               62.33 |
| E6        |            Fixed-TDMA |          87.00 |               89.00 |
| E1        |      AB-MAC (adapted) |          57.00 |               60.33 |
| E2        |      AB-MAC (adapted) |          54.83 |               58.33 |
| E3        |      AB-MAC (adapted) |          55.33 |               58.50 |
| E4        |      AB-MAC (adapted) |          82.00 |               85.17 |
| E5        |      AB-MAC (adapted) |          59.33 |               63.33 |
| E6        |      AB-MAC (adapted) |          95.17 |               97.33 |
| E1        | Gaussian-Differential |           1.33 |                2.50 |
| E2        | Gaussian-Differential |           1.00 |                2.00 |
| E3        | Gaussian-Differential |           1.33 |                2.67 |
| E4        | Gaussian-Differential |           6.17 |               11.50 |
| E5        | Gaussian-Differential |           1.17 |                2.33 |
| E6        | Gaussian-Differential |           4.50 |                6.33 |
| E1        |              RDVS-MAC |           4.83 |                7.33 |
| E2        |              RDVS-MAC |           4.83 |                6.67 |
| E3        |              RDVS-MAC |           6.00 |                8.17 |
| E4        |              RDVS-MAC |           7.17 |               11.00 |
| E5        |              RDVS-MAC |           6.17 |                9.00 |
| E6        |              RDVS-MAC |           5.00 |                8.50 |

</div>

## Residual History and Tail-Severity Mapping

The implementation uses a linear empirical quantile on finite aligned samples. Median centering separates persistent link bias from the transition tail while retaining the corrected nominal propagation delay. An observation enters history after successful decoding or when the nominal received signal exceeds the preamble-detection threshold without a half-duplex conflict. A transition sample requires every term in <a href="#eq:transition" data-reference-type="eqref" data-reference="eq:transition">[eq:transition]</a> to be finite at the same history index. Below $`H_{min}`$, <a href="#eq:reserve" data-reference-type="eqref" data-reference="eq:reserve">[eq:reserve]</a> combines the deterministic edge cost with the pooled empirical upper tail.

Compound-tail severity controls linked late-ray, NLOS, receiver-common burst, and slow-drift components. Table <a href="#tab:tail-mapping" data-reference-type="ref" data-reference="tab:tail-mapping">[tab:tail-mapping]</a> records the Markov entry and exit probabilities and common-burst scale used in Fig. <a href="#fig:data-driven" data-reference-type="ref" data-reference="fig:data-driven">4</a>; late-ray lognormal scale, NLOS excess scale, and slow drift also grow continuously with severity as defined by the released experiment script.

<div class="table*">

| Severity | $`p_{L,+}`$ | $`p_{L,-}`$ | $`p_{N,+}`$ | $`p_{N,-}`$ | Common burst scale (s) | Injected compound component |
|:---|---:|---:|---:|---:|---:|---:|
| 0.0 | 0.020 | 0.360 | 0.010 | 0.400 | 0.003 | 0.0compound term |
| 0.2 | 0.036 | 0.328 | 0.024 | 0.360 | 0.005 | 0.2compound term |
| 0.4 | 0.052 | 0.296 | 0.038 | 0.320 | 0.007 | 0.4compound term |
| 0.6 | 0.068 | 0.264 | 0.052 | 0.280 | 0.009 | 0.6compound term |
| 0.8 | 0.084 | 0.232 | 0.066 | 0.240 | 0.011 | 0.8compound term |
| 1.0 | 0.100 | 0.200 | 0.080 | 0.200 | 0.013 | 1.0compound term |

</div>

## Solver and Control Sensitivity

Held–Karp fixes one node as the cyclic origin and stores the minimum directed path cost for each visited subset and terminal node. Closing each full path to the origin gives the exact ATSP cycle. The heuristic starts from directed nearest-neighbor tours, the nominal geometry order and its reversal, and row-statistic orders. Each candidate undergoes directed segment reversal, single-node relocation, and Or-opt moves until the round limit or no improvement.

| $`N`$ | Mean gap (%) | Maximum gap (%) |
|:-----:|:------------:|:---------------:|
|   4   |      0       |        0        |
|   6   |      0       |        0        |
|   8   |      0       |        0        |
|  10   |    0.0167    |     0.1669      |

Heuristic gap against the exact solver

| Period | Control (ms) | Control ratio (%) |
|:------:|:------------:|:-----------------:|
|   1    |    618.7     |       2.07        |
|   2    |    309.3     |       1.05        |
|   4    |    154.7     |       0.53        |
|   8    |     77.3     |       0.26        |
|   16   |     38.7     |       0.13        |

Control-update-period sensitivity at $`N=10`$ in E4

<figure id="fig:pipeline" data-latex-placement="t">
<embed src="appendix_broadcast_evaluation_pipeline.pdf" style="width:94.0%" />
<figcaption>Causal WOA–Bellhop and packet-level evaluation pipeline. Only observable past residuals update a subsequent schedule.</figcaption>
</figure>

<div id="refs" class="references csl-bib-body hanging-indent">

<div id="ref-akyildiz2005challenges" class="csl-entry">

Akyildiz, Ian F., Dario Pompili, and Tommaso Melodia. 2005. “Underwater Acoustic Sensor Networks: Research Challenges.” *Ad Hoc Networks* 3 (3): 257–79. <https://doi.org/10.1016/j.adhoc.2005.01.004>.

</div>

<div id="ref-burrowes2013adaptive" class="csl-entry">

Burrowes, Graham E., Jeremy Brown, and Jamil Y. Khan. 2013. “Adaptive Space Time-Time Division Multiple Access Protocol for an Underwater Swarm of AUVs.” *Proc. MTS/IEEE OCEANS Bergen*, 1–10. <https://doi.org/10.1109/OCEANS-Bergen.2013.6608031>.

</div>

<div id="ref-chirdchoo2007aloha" class="csl-entry">

Chirdchoo, N., W.-S. Soh, and K. C. Chua. 2007. “Aloha-Based MAC Protocols with Collision Avoidance for Underwater Acoustic Networks.” *Proc. IEEE INFOCOM*, 2271–75. <https://doi.org/10.1109/INFCOM.2007.263>.

</div>

<div id="ref-connor2021swarm" class="csl-entry">

Connor, James, Benjamin Champion, and Matthew A. Joordens. 2021. “Current Algorithms, Communication Methods and Designs for Underwater Swarm Robotics: A Review.” *IEEE Sensors Journal* 21 (1): 153–69. <https://doi.org/10.1109/JSEN.2020.3013265>.

</div>

<div id="ref-diamant2011spatial" class="csl-entry">

Diamant, Roee, and Lutz Lampe. 2011. “Spatial Reuse Time-Division Multiple Access for Broadcast Ad Hoc Underwater Acoustic Communication Networks.” *IEEE Journal of Oceanic Engineering* 36 (2): 172–85. <https://doi.org/10.1109/JOE.2011.2107950>.

</div>

<div id="ref-diamant2014robust" class="csl-entry">

Diamant, Roee, Gholam N. Shirazi, and Lutz Lampe. 2014. “Robust Spatial Reuse Scheduling in Underwater Acoustic Communication Networks.” *IEEE Journal of Oceanic Engineering* 39 (1): 32–46. <https://doi.org/10.1109/JOE.2013.2239812>.

</div>

<div id="ref-domingo2008models" class="csl-entry">

Domingo, Mari Carmen. 2008. “Overview of Channel Models for Underwater Wireless Communication Networks.” *Physical Communication* 1 (3): 163–82. <https://doi.org/10.1016/j.phycom.2008.09.001>.

</div>

<div id="ref-jiang2018survey" class="csl-entry">

Jiang, Shouyi. 2018. “State-of-the-Art Medium Access Control (MAC) Protocols for Underwater Acoustic Networks: A Survey Based on a MAC Reference Model.” *IEEE Communications Surveys & Tutorials* 20 (1): 96–131. <https://doi.org/10.1109/COMST.2017.2768802>.

</div>

<div id="ref-kilfoyle2000telemetry" class="csl-entry">

Kilfoyle, Daniel B., and Arthur B. Baggeroer. 2000. “The State of the Art in Underwater Acoustic Telemetry.” *IEEE Journal of Oceanic Engineering* 25 (1): 4–27. <https://doi.org/10.1109/48.820733>.

</div>

<div id="ref-liu2021packet" class="csl-entry">

Liu, Meng, Xiang Zhuo, Yiyin Wei, Y. Wu, and Fengzhong Qu. 2021. “Packet-Level Slot Scheduling MAC Protocol in Underwater Acoustic Sensor Networks.” *IEEE Internet of Things Journal* 8 (11): 8990–9004. <https://doi.org/10.1109/JIOT.2021.3056052>.

</div>

<div id="ref-liu2023abmac" class="csl-entry">

Liu, Meng, Xiang Zhuo, Yifan Yuan, et al. 2023. “Adaptive Scheduling MAC Protocol in Underwater Acoustic Broadcast Communications for AUV Formation.” *IEEE Internet of Things Journal* 10 (8): 6887–901. <https://doi.org/10.1109/JIOT.2022.3227265>.

</div>

<div id="ref-lmai2017supertdma" class="csl-entry">

Lmai, Salma, Mandar Chitre, Christophe Laot, and Sebastien Houcke. 2017. “Throughput-Efficient Super-TDMA MAC Transmission Schedules in Ad Hoc Linear Underwater Acoustic Networks.” *IEEE Journal of Oceanic Engineering* 42 (1): 156–74. <https://doi.org/10.1109/JOE.2016.2537659>.

</div>

<div id="ref-molins2006fama" class="csl-entry">

Molins, Marcal, and Milica Stojanovic. 2006. “Slotted FAMA: A MAC Protocol for Underwater Acoustic Networks.” *Proc. OCEANS Asia Pacific*, 1–7. <https://doi.org/10.1109/OCEANSAP.2006.4393832>.

</div>

<div id="ref-noh2014dots" class="csl-entry">

Noh, Youngtae, Uichin Lee, Paul Wang, Brian S. C. Choi, and Mario Gerla. 2014. “DOTS: A Propagation Delay-Aware Opportunistic MAC Protocol for Mobile Underwater Networks.” *IEEE Transactions on Mobile Computing* 13 (4): 766–82. <https://doi.org/10.1109/TMC.2013.2297703>.

</div>

<div id="ref-qiu2020uiot" class="csl-entry">

Qiu, Tie, Zhaolong Zhao, Tao Zhang, Chen Chen, and C. L. Philip Chen. 2020. “Underwater Internet of Things in Smart Ocean: System Architecture and Open Issues.” *IEEE Transactions on Industrial Informatics* 16 (7): 4297–307. <https://doi.org/10.1109/TII.2019.2946618>.

</div>

<div id="ref-stojanovic2009channels" class="csl-entry">

Stojanovic, Milica, and James Preisig. 2009. “Underwater Acoustic Communication Channels: Propagation Models and Statistical Characterization.” *IEEE Communications Magazine* 47 (1): 84–89. <https://doi.org/10.1109/MCOM.2009.4752682>.

</div>

<div id="ref-yang2021formation" class="csl-entry">

Yang, Yan, Yiming Xiao, and Tiangao Li. 2021. “A Survey of Autonomous Underwater Vehicle Formation: Performance, Formation Control, and Communication Capability.” *IEEE Communications Surveys & Tutorials* 23 (2): 815–41. <https://doi.org/10.1109/COMST.2021.3059998>.

</div>

<div id="ref-yu2026nspp" class="csl-entry">

Yu, Mengqi, Yong Jin, Qian Wei, Chengbing He, and Jing Han. 2026. “A Robust Underwater Scheduled MAC Protocol Against Node Position Perturbation.” *IEEE Wireless Communications Letters* 15: 3333–37. <https://doi.org/10.1109/LWC.2026.3697758>.

</div>

<div id="ref-zhang2018graph" class="csl-entry">

Zhang, Rui, Xiuzhen Cheng, X. Cheng, and L. Yang. 2018. “Interference-Free Graph Based TDMA Protocol for Underwater Acoustic Sensor Networks.” *IEEE Transactions on Vehicular Technology* 67 (5): 4008–19. <https://doi.org/10.1109/TVT.2017.2778752>.

</div>

</div>

[^1]: Manuscript submitted for review.
