# Residual-Differential Variable-Slot MAC for Periodic State Broadcast in Mobile UUV Formations

**Anonymous Authors**

## Abstract

Periodic state broadcast in a mobile unmanned underwater vehicle (UUV) formation requires every member to deliver one fresh packet directly to all peers in each cycle. Deterministic propagation schedules are vulnerable to timing mismatch when multipath, non-line-of-sight propagation, and time-varying delay residuals coexist. This paper presents residual-differential variable-slot MAC (RDVS-MAC). Aligned residual observations define directed transition samples, empirical upper quantiles assign nonuniform intervals, and the resulting costs support joint cyclic-order and interval optimization. WOA-Bellhop evidence and continuous-time packet experiments compare RDVS-MAC with Aloha, Fixed-TDMA, and AST-TDMA and AB-MAC scheduling cores using standard MAC metrics. At 20 nodes and residual severity $\eta=0.6$, RDVS-MAC reduces collision from 5.88% to 0.60% and raises PDR from 93.97% to 99.35% relative to AB-MAC scheduling core, while its update interval increases from 43.42 to 50.18 s. Across the tested severity range, RDVS keeps collision below 0.7% and PDR near 99.3%; residual-aware order shortens empirical-cost frames by 6.82% in Late-Multipath and 14.06% in Persistent-NLOS relative to geometry order. The results establish a reliability-oriented operating point and quantify its conservative cycle-time cost.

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

- We evaluate RDVS-MAC using WOA–Bellhop propagation evidence and continuous-time packet-level reception modeling. Full Aloha, Fixed-TDMA, AST-TDMA scheduling-core, and AB-MAC scheduling-core comparisons use standard throughput, update-interval, collision, and PDR metrics; isolated experiments attribute interval-estimator and residual-aware-order effects.

The rest of the paper is organized as follows. Section <a href="#sec:related" data-reference-type="ref" data-reference="sec:related">2</a> reviews underwater MAC scheduling and uncertainty-aware design. Section <a href="#sec:system" data-reference-type="ref" data-reference="sec:system">3</a> defines the broadcast transaction and transition variable. Section <a href="#sec:method" data-reference-type="ref" data-reference="sec:method">4</a> derives RDVS-MAC. Sections <a href="#sec:methodology" data-reference-type="ref" data-reference="sec:methodology">5</a> and <a href="#sec:results" data-reference-type="ref" data-reference="sec:results">6</a> present the experimental method and results. Section <a href="#sec:conclusion" data-reference-type="ref" data-reference="sec:conclusion">7</a> concludes the paper.

# Related Work

## Underwater Contention and Scheduled MAC

The long and heterogeneous propagation delays of underwater acoustic channels weaken carrier sensing and make contention resolution expensive (Akyildiz et al. 2005; Jiang 2018). ALOHA variants, Slotted FAMA, and delay-aware opportunistic MAC protocols improve access without requiring a global frame, but their collision and handshake costs increase with offered load and formation size (Chirdchoo et al. 2007; Molins and Stojanovic 2006; Noh et al. 2014). Scheduled MAC protocols reserve transmission opportunities and can exploit propagation differences. Super-TDMA, graph-based TDMA, packet-level slot scheduling, and spatial-reuse methods compress schedules by predicting where receptions occur (Lmai et al. 2017; Zhang et al. 2018; Liu et al. 2021; Diamant and Lampe 2011). Their primary variables are slots or conflict-free transmission sets.

Formation broadcast adds a specific constraint: every packet is intended for all peers. Adaptive space-time TDMA and AB-MAC use formation geometry to construct shorter broadcast schedules (Burrowes et al. 2013; Liu et al. 2023). AB-MAC is the closest deterministic reference for the transaction in this paper because it adapts both interval lengths and broadcast order to propagation delay. Our AB-MAC scheduling-core implementation derives deterministic intervals and a cyclic order from the nominal Bellhop propagation matrix; it is named as a scheduling core because the original rotating-controller and control-loss recovery procedures are outside this common packet-event abstraction.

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
<embed src="codex_runs/2026-07-16_rdvs_broadcast_abmac_experiment_redesign/figures/fig1_broadcast_scenario.pdf" style="width:96.0%" />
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

## Physical Cascade and Residual Conditions

The evaluation couples a World Ocean Atlas 2023 temperature–salinity profile, Bellhop ray arrivals, and a continuous-time packet-event layer. Bellhop supplies a directed first-arrival delay, received power, direct-ray status, arrival count, and multipath spread for every ordered node pair. The packet layer includes adjacent-cycle arrivals, half-duplex switching, SINR capture, multipath-extended receive windows, and stochastic packet errors. It assigns every expected reception exactly one outcome: success, half-duplex conflict, failed collision capture, low SINR, packet-error drop, or no arrival.

The continuous composite residual family $`\mathcal{E}(\eta)`$ uses $`\eta\in[0,1]`$ to increase late-ray activation and excess delay, persistent-NLOS entry and duration, receiver-common timing variation, and slow drift. Geometry, packet size, data rate, target SNR, and the packet-error law remain fixed as $`\eta`$ changes; in particular, residual severity does not reduce received SNR. Four mechanism-isolation conditions are also used: Common-Mode, Gaussian, Late-Multipath, and Persistent-NLOS. The first isolates receiver-common timing error, the second is a light-tail reference, and the latter two use Bellhop-spread-scaled late arrivals and persistent excess delays. Table <a href="#tab:parameters" data-reference-type="ref" data-reference="tab:parameters">1</a> lists the principal settings.

<div id="tab:parameters">

| Parameter                          | Value                      |
|:-----------------------------------|:---------------------------|
| Packet size / rate                 | 256 byte / 2 kbit/s        |
| Packet / switching time            | 1.024 s / 12 ms            |
| Target SNR                         | 20 dB                      |
| Residual history / minimum samples | 192 / 24 cycles            |
| Main node counts                   | 5, 10, 15, 20, 25, 30      |
| Residual severity $`\eta`$         | 0, 0.2, 0.4, 0.6, 0.8, 1.0 |
| Independent realizations           | 10 per condition           |
| Selected empirical $`\alpha`$      | 0.10                       |

Principal experimental parameters

</div>

## External Protocols and Standard Metrics

All external methods execute the same periodic direct-broadcast transaction: each source offers one packet per attempt cycle and every other member is an intended receiver. Aloha uses an unslotted contention timeline. Fixed-TDMA uses a fixed node-ID order and equal deterministic slots. The AST-TDMA and AB-MAC references reproduce their scheduling cores rather than claiming the complete original control protocols. AST-TDMA scheduling core uses a fixed order and predecessor-triggered deterministic variable intervals. AB-MAC scheduling core optimizes a geometry/Bellhop-based deterministic cyclic order and signals the resulting schedule. Neither reference receives RDVS residual reports, residual costs, or residual-aware order. Table <a href="#tab:baselines" data-reference-type="ref" data-reference="tab:baselines">[tab:baselines]</a> records the adaptations.

<div class="table*">

| Method | Implementation in the common broadcast transaction |
|:---|:---|
| Aloha | One unslotted attempt per source and attempt period; no centralized order or RDVS interval is shared. |
| Fixed-TDMA | Fixed node-ID order and one equal slot sized by the largest deterministic transition. |
| AST-TDMA scheduling core | Fixed node-ID order with predecessor-triggered deterministic variable intervals. |
| AB-MAC scheduling core | Geometry/Bellhop-based deterministic intervals with an optimized cyclic order and schedule signaling. |
| RDVS-MAC | Empirical residual-differential intervals, residual-aware order, and residual-report signaling. |

</div>

Let $`N_s`$ be the number of successfully received packet copies during elapsed time $`T`$. Following broadcast-MAC practice, network throughput is
``` math
\begin{equation}
S=\frac{N_s}{TN}\quad \text{packet/s/node}.
\label{eq:throughput}
\end{equation}
```
If $`t_{ij}^{(k)}`$ is the $`k`$th successful reception time at destination $`i`$ from source $`j`$, the pair update interval is the mean of $`t_{ij}^{(k)}-t_{ij}^{(k-1)}`$ and the reported value averages all ordered pairs and realizations. Collision rate counts only half-duplex and failed-capture outcomes divided by all expected receptions; low-SINR, stochastic-PER, and no-arrival outcomes are excluded from its numerator. Packet delivery ratio (PDR) is successful expected receptions divided by all expected receptions.

Every condition uses ten independent realizations and 95% bootstrap confidence intervals. Calibration and evaluation seeds are disjoint. The tail scan fixes $`N=20`$ and $`\eta=0.6`$, evaluates $`\alpha\in\{0.005,0.01,0.02,0.03,0.05,0.08,0.10\}`$, and selects the smallest mean update interval; candidates within 1% are resolved by lower collision. The external scale sweep uses $`N\in\{5,10,15,20,25,30\}`$ at $`\eta=0.6`$, and the severity sweep fixes $`N=20`$. The interval ablation holds the residual-aware order fixed while comparing deterministic, marginal-quantile, Gaussian-differential, and empirical-differential intervals. The order ablation holds empirical differential costs fixed while comparing random, fixed-ID, AB-MAC geometry, and RDVS residual-aware orders.

# Results and Analysis

## Tail-Parameter Sweep

Fig. <a href="#fig:alpha" data-reference-type="ref" data-reference="fig:alpha">2</a> shows that the mean update interval decreases monotonically over the prespecified $`\alpha`$ range, while collision increases. The selection rule therefore places both Gaussian and empirical differential estimators at $`\alpha=0.10`$, the update-interval boundary of the tested range. On held-out traces, empirical differential scheduling gives a 50.21-s update interval, 0.66% collision, and 99.29% PDR; the Gaussian reference gives 50.05 s, 0.67%, and 99.28%, respectively. The scan is an operating-point calibration rather than a reliability guarantee.

<figure id="fig:alpha" data-latex-placement="t">
<embed src="codex_runs/2026-07-16_rdvs_broadcast_abmac_experiment_redesign/figures/fig2_tail_parameter_sweep.pdf" style="width:90.0%" />
<figcaption>Tail-parameter sweep at <span class="math inline"><em>N</em> = 20</span> and <span class="math inline"><em>η</em> = 0.6</span>: (a) average update interval and (b) collision rate. Error bars are 95% confidence intervals across independent calibration realizations.</figcaption>
</figure>

## External Protocol Scaling

Fig. <a href="#fig:scale" data-reference-type="ref" data-reference="fig:scale">3</a> separates channel use from reliability as formation size grows. At $`N=20`$, AB-MAC and AST-TDMA scheduling cores reach 0.474–0.476 packet/s/node with 43.3–43.4-s updates, while their collision rates are 5.88% and 6.17% and their PDRs are 93.97% and 93.71%. RDVS-MAC occupies a reliability-oriented operating point: 0.379 packet/s/node, a 50.18-s update interval, 0.60% collision, and 99.35% PDR. Fixed-TDMA is still more conservative in time, with a 59.79-s update interval, whereas Aloha becomes collision limited as $`N`$ grows.

Across $`N=10`$–30, the deterministic variable-slot cores retain higher throughput and shorter updates than RDVS-MAC, while RDVS keeps collision below 1% and PDR above 98.9%. Thus the scale evidence supports robust residual protection and exposes its cycle-time cost; it does not motivate a throughput-dominance claim.

<figure id="fig:scale" data-latex-placement="t">
<embed src="codex_runs/2026-07-16_rdvs_broadcast_abmac_experiment_redesign/figures/fig3_protocol_scale_sweep.pdf" style="width:94.0%" />
<figcaption>External full-protocol comparison versus node number: (a) network throughput, (b) average update interval, (c) collision rate, and (d) PDR. Error bars are 95% confidence intervals.</figcaption>
</figure>

## Continuous Residual Severity

Fig. <a href="#fig:severity" data-reference-type="ref" data-reference="fig:severity">4</a> shows how the operating points move when timing residuals become heavier without changing SNR. At $`\eta=0`$, RDVS-MAC combines 0.493 packet/s/node, a 38.57-s update interval, 0.53% collision, and 99.43% PDR. At $`\eta=1`$, it maintains 0.61% collision and 99.31% PDR. AB-MAC scheduling core at the same endpoint has 21.63% collision and 77.91% PDR. The empirical tail response protects reception by expanding the RDVS update interval to 75.31 s and reducing throughput to 0.252 packet/s/node; AB-MAC remains faster at 57.39 s and 0.393 packet/s/node. Fixed-TDMA becomes a competing reliability-oriented reference at high severity, with 3.81% collision, 96.03% PDR, and a 62.73-s update interval.

These results identify the useful boundary of residual-tail scheduling: it converts increasing residual severity primarily into interval expansion rather than packet loss. The conversion is effective for PDR and collision, but becomes overly conservative for throughput and update interval at large $`\eta`$.

<figure id="fig:severity" data-latex-placement="t">
<embed src="codex_runs/2026-07-16_rdvs_broadcast_abmac_experiment_redesign/figures/fig4_residual_severity_sweep.pdf" style="width:94.0%" />
<figcaption>External full-protocol comparison versus residual severity <span class="math inline"><em>η</em></span>: (a) network throughput, (b) average update interval, (c) collision rate, and (d) PDR. SNR and the packet-error law are fixed.</figcaption>
</figure>

## Interval and Order Mechanisms

Fig. <a href="#fig:ablation" data-reference-type="ref" data-reference="fig:ablation">5</a>(a)–(b) holds the cyclic order fixed. In Persistent-NLOS, the deterministic interval uses a 53.16-s frame but incurs 11.61% collision. Empirical differential intervals extend the frame to 93.99 s and reduce collision to 0.61%. Gaussian Differential is still more conservative at 98.59 s and 0.48% collision, so the empirical estimator recovers 4.60 s at a small reliability tradeoff. Late-Multipath produces a smaller separation among the three statistical estimators. Under Common-Mode, marginal and empirical differential results are nearly identical because the next-transmitter half-duplex term, which does not cancel, controls the maximum transition. Receiver-common differencing therefore remains part of the physical transition model, but it does not provide an independent protocol-level gain in this experiment.

Panels (c)–(d) hold empirical differential costs fixed. In Late-Multipath, the residual-aware order reduces mean frame length from 60.52 s for AB-MAC Geometry Order to 56.39 s, a 6.82% reduction. In Persistent-NLOS, it reduces 109.37 s to 93.99 s, a 14.06% reduction. Gains are negligible under Common-Mode and Gaussian residuals. The order mechanism is consequently useful when residual tails create heterogeneous directed costs, while geometry order is already adequate in nearly symmetric conditions.

<figure id="fig:ablation" data-latex-placement="t">
<embed src="codex_runs/2026-07-16_rdvs_broadcast_abmac_experiment_redesign/figures/fig5_interval_order_ablation.pdf" style="width:94.0%" />
<figcaption>Mechanism isolation across Common-Mode, Gaussian, Late-Multipath, and Persistent-NLOS conditions: (a) interval-estimator collision rate, (b) interval-estimator update interval, (c) order-dependent frame length, and (d) order-dependent update interval. Categorical conditions are not connected by lines.</figcaption>
</figure>

## Experimental Scope

The packet-level evidence supports two distinct effects: empirical residual-tail intervals preserve PDR by suppressing timing conflicts, and residual-aware ordering recovers cycle time when the resulting directed costs are heterogeneous. It also identifies a design limitation: the selected quantile policy spends too much cycle time on severe tails to maximize traditional throughput or update rate. Online history updates improve PDR and collision during Persistent-NLOS but not during Late-Multipath under paired confidence intervals, so that result and the solver, control-period, PHY, and all-destination-success checks are reported only in the supplementary material.

# Conclusion

RDVS-MAC converts aligned link-residual differences into nonuniform directed intervals and a residual-aware cyclic order for periodic direct broadcast in mobile UUV formations. WOA–Bellhop packet-level experiments show that the design keeps collision below 0.7% and PDR near 99.3% across the tested continuous residual-severity range. At $`N=20`$ and $`\eta=0.6`$, it reduces collision from 5.88% for AB-MAC scheduling core to 0.60% and raises PDR from 93.97% to 99.35%. This protection increases the update interval from 43.42 to 50.18 s and reduces throughput from 0.474 to 0.379 packet/s/node, exposing a conservative reliability–efficiency tradeoff. With empirical costs held fixed, residual-aware ordering shortens the frame by 6.82% in Late-Multipath and 14.06% in Persistent-NLOS relative to geometry order. Future interval policies should reduce severe-tail conservatism while retaining the directed-order gain demonstrated here.

# Fixed-Order Optimality

For a fixed order, define $`x_m=s_{\pi_{m+1}}-s_{\pi_m}`$ for $`m<N`$ and $`x_N=F+s_{\pi_1}-s_{\pi_N}`$. Every deterministic constraint in <a href="#prob:p1" data-reference-type="eqref" data-reference="prob:p1">[prob:p1]</a> is $`x_m\ge c_{\pi_m\pi_{m+1}}`$. Telescoping gives $`\sum_{m=1}^{N}x_m=F`$, hence
``` math
\begin{equation}
F\ge\sum_{m=1}^{N}c_{\pi_m\pi_{m+1}}.
\end{equation}
```
Set every $`x_m`$ equal to its lower bound. Starts constructed recursively from $`s_{\pi_1}=0`$ are nondecreasing, remain below their sum $`F`$, and satisfy each adjacent constraint with equality. The wrap constraint also holds with equality. The lower bound is attainable and is therefore the fixed-order optimum.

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
