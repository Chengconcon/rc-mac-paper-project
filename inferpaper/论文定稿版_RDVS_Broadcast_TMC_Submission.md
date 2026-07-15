# Risk-Constrained Residual-Differential Variable-Slot MAC for Periodic State Broadcast in Mobile UUV Formations

**Anonymous Authors**

## Abstract

Periodic state broadcast in a mobile unmanned underwater vehicle (UUV) formation requires every member to deliver one fresh packet directly to all peers in each communication cycle. Long acoustic delays, link-dependent multipath windows, and time-varying delay residuals make nominal-geometry schedules vulnerable to receiver-window overlap. This paper presents residual-differential variable-slot MAC (RDVS-MAC), which forms causal samples of the maximum separation required by all common receivers and by the half-duplex state of the next transmitter. Empirical upper quantiles produce a directed transition-cost matrix, and the fixed-order optimum reduces to a cyclic cost sum, yielding a joint order-and-interval problem on an asymmetric graph. The tail parameter is selected on independent realizations under a common scheduling-risk requirement: every directed transition is assessed with a one-sided seed-block bootstrap upper confidence bound. A WOA--Bellhop and packet-level event cascade then evaluates four complete methods under six propagation-residual conditions, formation scaling, and an E1--E4--E6--E1 dynamic sequence. The results quantify the cycle, delivery, goodput, asymmetric-order, and observable-history effects of residual-differential scheduling.

<div class="IEEEkeywords">

Underwater acoustic networks, unmanned underwater vehicles, medium access control, broadcast scheduling, chance constraints, empirical quantiles.

</div>

## I. Introduction

Mobile unmanned underwater vehicle (UUV) formations use periodic broadcasts to exchange state variables needed by distributed sensing, coordination, and safety functions (Yang et al. 2021; Connor et al. 2021; Qiu et al. 2020). In the transaction studied here, every member generates one state packet per cycle and broadcasts it directly to all other members. The packet is useful only when it reaches a receiver without overlapping another reception window and when the receiver is not transmitting. This all-member broadcast differs from a unicast flow: one transmission creates several receiver-side timing constraints, and a separation that is safe at one receiver can be unsafe at another.

Underwater acoustic propagation makes these constraints difficult to satisfy efficiently. Propagation delay is long relative to terrestrial radio systems and varies across directed links (Akyildiz et al. 2005; Kilfoyle and Baggeroer 2000; Stojanovic and Preisig 2009). Multipath extends a reception window beyond the nominal packet duration. Motion, sound-speed mismatch, late-ray switching, and non-line-of-sight (NLOS) propagation add a residual between nominal and realized arrival times. A deterministic schedule may expose receiver conflicts or reserve a large uniform guard, even when much of the uncertainty is shared by packets arriving at the same receiver.

Existing underwater MAC protocols provide important components of the solution. Contention protocols avoid centralized schedules but incur collisions and long backoff under acoustic delay (Jiang 2018; Chirdchoo et al. 2007; Molins and Stojanovic 2006). Propagation-aware TDMA and broadcast scheduling exploit known delays to compress conflict-free transmission patterns (Lmai et al. 2017; Liu et al. 2023; Diamant and Lampe 2011). Robust scheduled methods add protection for position or delay uncertainty (Diamant et al. 2014; Yu et al. 2026). These methods establish the value of propagation-aware scheduling, but they do not directly transform paired, link-specific residual observations into a joint chance-constrained order-and-slot design.

The central observation of this work is that the relevant random variable is not an isolated link residual. When node $i$ is followed by node $j$, every common receiver $k$ compares two arrivals. The required separation contains the residual difference $r_{ik}-r_{jk}$, so a receiver-common component cancels before a guard is selected. The next transmitter contributes a separate half-duplex term. Taking the maximum of these terms produces one physical random transition requirement $Y_{ij}$. Its empirical upper quantile is a directed edge cost that protects the associated receiver and half-duplex constraints while retaining correlation and non-Gaussian tails in the aligned history.

This construction yields a continuous optimization chain. The original problem minimizes the broadcast frame length over a cyclic order, transmission starts, and chance constraints. Empirical quantiles convert the stochastic constraints into deterministic inequalities. For a fixed order, the minimum interval on each edge equals its directed transition cost, allowing the start variables to be eliminated. The remaining problem is an asymmetric traveling-salesman problem (ATSP) over the residual-calibrated transition matrix. The formulation links propagation evidence, risk control, variable slots, and cyclic ordering within the direct broadcast transaction.

The contributions are as follows.

- We derive residual-differential variable intervals for periodic direct all-member broadcast. One transition variable jointly represents common-receiver window separation and next-transmitter half duplex, preserving receiver-side dependence while cancelling shared arrival error before guard selection.

- We formulate directed asymmetric joint order-and-interval optimization under an external scheduling-risk requirement. Empirical and Gaussian tail models are calibrated independently over every directed transition, and fixed-order optimality reduces the final design to a directed cyclic-cost problem.

- We provide physical packet-level validation through a WOA--Bellhop cascade with continuous-cycle reception, SINR, packet-error, half-duplex, delayed observations, and fallback. The experiments connect common-mode cancellation, asymmetric ordering, complete-method performance, scale, and dynamic adaptation to the preceding model.

The rest of the paper is organized as follows. Section&nbsp;<a href="#sec:related" data-reference-type="ref" data-reference="sec:related">2</a> reviews underwater MAC scheduling and uncertainty-aware design. Section&nbsp;<a href="#sec:system" data-reference-type="ref" data-reference="sec:system">3</a> defines the broadcast transaction and the chance-constrained problem. Section&nbsp;<a href="#sec:method" data-reference-type="ref" data-reference="sec:method">4</a> derives RDVS-MAC. Sections&nbsp;<a href="#sec:methodology" data-reference-type="ref" data-reference="sec:methodology">5</a> and <a href="#sec:results" data-reference-type="ref" data-reference="sec:results">6</a> present the experimental method and results. Section&nbsp;<a href="#sec:conclusion" data-reference-type="ref" data-reference="sec:conclusion">7</a> concludes the paper.

## II. Related Work

### Underwater Contention and Scheduled MAC

The long and heterogeneous propagation delays of underwater acoustic channels weaken carrier sensing and make contention resolution expensive (Akyildiz et al. 2005; Jiang 2018). ALOHA variants, Slotted FAMA, and delay-aware opportunistic MAC protocols improve access without requiring a global frame, but their collision and handshake costs increase with offered load and formation size (Chirdchoo et al. 2007; Molins and Stojanovic 2006; Noh et al. 2014). Scheduled MAC protocols reserve transmission opportunities and can exploit propagation differences. Super-TDMA, graph-based TDMA, packet-level slot scheduling, and spatial-reuse methods compress schedules by predicting where receptions occur (Lmai et al. 2017; Zhang et al. 2018; Liu et al. 2021; Diamant and Lampe 2011). Their primary variables are slots or conflict-free transmission sets.

Formation broadcast adds a specific constraint: every packet is intended for all peers. Adaptive space-time TDMA and AB-MAC use formation geometry to construct shorter broadcast schedules (Burrowes et al. 2013; Liu et al. 2023). AB-MAC is the closest deterministic reference for the transaction in this paper because it adapts both interval lengths and broadcast order to propagation delay. We implement an adapted AB-MAC baseline with its own deterministic propagation matrix and order; it does not reuse RDVS residual quantiles or the RDVS order.

### Uncertainty-Aware Acoustic Scheduling

Propagation-aware schedules are sensitive to delay-estimation errors. Robust spatial reuse and node-position-perturbation methods add uncertainty protection to deterministic constraints (Diamant et al. 2014; Yu et al. 2026). A Gaussian model is attractive when residuals are stationary and light-tailed because a mean and variance provide a compact guard. Underwater residuals can also contain late multipath, persistent NLOS states, receiver-common disturbances, and slow drift (Stojanovic and Preisig 2009; Domingo 2008). These mechanisms create skewness, temporal persistence, and dependence that are not fully described by independent marginal variances.

RDVS-MAC first constructs the required separation from paired residuals observed at the same time and receiver, and then estimates the upper tail of that physical transition variable. The Gaussian-Differential comparison uses the same causal history, transition definition, optimization, solver, and fallback rule. Their only modeling difference is the upper-tail estimator. This controlled comparison identifies the contribution of the empirical residual model independently of geometry and scheduling machinery.

## III. System Model and Problem Formulation

### Periodic Direct All-Member Broadcast

Consider a formation $\mathcal V=\{1,\ldots,N\}$. In each cycle, node $i$ generates one $L$-bit state packet and transmits it once. Every node $k\ne i$ is an intended receiver. Nodes are half duplex, and one acoustic transmission occupies $T_p=L/R$ seconds at data rate $R$. The switching allowance is $T_{sw}$. A schedule consists of a cyclic permutation $\boldsymbol\pi=(\pi_1,\ldots,\pi_N)$, transmission starts $\mathbf s=(s_1,\ldots,s_N)$, and frame length $F$. We set $s_{\pi_1}=0$ without loss of generality. A control stage of measured duration $T_{ctrl}$ follows the data frame, so the actual cycle duration is
``` math
\begin{equation}
T_{cyc}=F+T_{ctrl}.
\label{eq:cycle}
\end{equation}
```
The control duration enters adjacent-cycle packet settlement and all time-normalized metrics. Because $T_{ctrl}$ is fixed for a given formation and update period, minimizing $F$ also minimizes $T_{cyc}$.

<figure id="fig:scenario" data-latex-placement="t">
<embed src="../figures/fig1_broadcast_scenario.pdf" style="width:96.0%" />
<figcaption>Periodic direct all-member broadcast. Consecutive transmitters create common-receiver window-separation constraints and a half-duplex constraint at the next transmitter.</figcaption>
</figure>

### Directed Propagation and Reception Windows

Let $d_{ik}$ be the nominal first-arrival delay from $i$ to $k$, obtained from the current geometry and acoustic propagation model. Let $w_{ik}\ge0$ be the link-specific multipath extension. The realized delay in cycle $t$ is
``` math
\begin{equation}
\widetilde d_{ik,t}=d_{ik}+r_{ik,t},
\label{eq:residual}
\end{equation}
```
where $r_{ik,t}$ is the directed residual. The reception interval at $k$ for node $i$ is
``` math
\begin{equation}
\mathcal I_{ik,t}=
[s_i+\widetilde d_{ik,t},\;s_i+\widetilde d_{ik,t}+T_p+w_{ik}].
\label{eq:window}
\end{equation}
```

For adjacent transmitters $i$ and $j$, define $\Delta_{ij}=s_j-s_i$ within the unwrapped cycle. At a common receiver $k\notin\{i,j\}$, placing $j$&rsquo;s reception after $i$&rsquo;s requires
``` math
\begin{align}
\Delta_{ij}&\ge T_p+w_{ik}+d_{ik}-d_{jk}
+r_{ik,t}-r_{jk,t}\nonumber\\
&\triangleq Y^{(k)}_{ij,t}.
\label{eq:common}
\end{align}
```
Node $j$ must also finish receiving node $i$&rsquo;s packet before switching to transmission:
``` math
\begin{equation}
\Delta_{ij}\ge T_p+w_{ij}+d_{ij}+r_{ij,t}+T_{sw}
\triangleq Y^{(hd)}_{ij,t}.
\label{eq:hd}
\end{equation}
```
Hardware additionally imposes $\Delta_{ij}\ge T_p+T_{sw}$. The complete random transition requirement is
``` math
\begin{equation}
Y_{ij,t}=\max\!\left\{T_p+T_{sw},Y^{(hd)}_{ij,t},
\max_{k\in\mathcal V\setminus\{i,j\}}Y^{(k)}_{ij,t}\right\}.
\label{eq:transition}
\end{equation}
```
Equation&nbsp;<a href="#eq:transition" data-reference-type="eqref" data-reference="eq:transition">[eq:transition]</a> preserves the dependence among all constraints associated with one transition. A receiver-common component in $r_{ik,t}$ and $r_{jk,t}$ cancels in <a href="#eq:common" data-reference-type="eqref" data-reference="eq:common">[eq:common]</a>; estimating the two links independently loses this cancellation.

### Risk-Constrained Joint Optimization

Let $\rho$ denote the external per-transition scheduling-risk requirement. For a cyclic order $\boldsymbol\pi$, every adjacent transition, including the wrap from $\pi_N$ to $\pi_1$ in the next cycle, satisfies a chance constraint. The original optimization is
``` math
\label{prob:p0}
\begin{align}
\mathcal P_0:\quad
\min_{\boldsymbol\pi,\mathbf s,F}\;&F \label{prob:p0a}\\
\mathrm{s.t.}\quad
&\boldsymbol\pi\in\Pi(\mathcal V),\quad s_{\pi_1}=0, \label{prob:p0b}\\
&\mathbb{P}\{s_{\pi_{m+1}}-s_{\pi_m}\ge Y_{\pi_m\pi_{m+1}}\}
\ge1-\rho,\nonumber\\[-1mm]
&\hspace{43mm}m=1,\ldots,N-1, \label{prob:p0c}\\
&\mathbb{P}\{F+s_{\pi_1}-s_{\pi_N}\ge Y_{\pi_N\pi_1}\}
\ge1-\rho, \label{prob:p0d}\\
&0\le s_i<F,\quad i\in\mathcal V. \label{prob:p0e}
\end{align}
```
Here $\Pi(\mathcal V)$ is the set of cyclic permutations. The transition risk is distinct from packet error caused by low signal-to-interference-plus-noise ratio (SINR). Problem&nbsp;<a href="#prob:p0" data-reference-type="eqref" data-reference="prob:p0">[prob:p0]</a> controls scheduling-induced receiver overlap and half-duplex conflict. The packet-level evaluation separately applies SINR, capture, multipath, and packet-error decisions, allowing propagation loss and schedule loss to be reported independently.

## IV. Residual-Differential Joint Scheduling

### Causal Transition Samples

Each successfully decoded packet, or a packet with a detectable preamble, supplies a timestamp residual for its directed link. At schedule update $u$, the history contains only observations available before that update. A one-cycle reporting delay prevents the current realization from entering its own schedule. For each directed link, RDVS-MAC subtracts the sample median $\widehat m_{ik}$ and corrects the nominal delay to $d_{ik}+\widehat m_{ik}$. Aligned observations are substituted into <a href="#eq:transition" data-reference-type="eqref" data-reference="eq:transition">[eq:transition]</a>, yielding samples $y^{(h)}_{ij}$, $h=1,\ldots,H_{ij}$.

The empirical transition cost is
``` math
\begin{equation}
c^{E}_{ij}(\alpha)=\max\!\left\{T_p+T_{sw},
\widehat Q_{1-\alpha}\!\left(\{y^{(h)}_{ij}\}_{h=1}^{H_{ij}}\right)\right\},
\label{eq:empirical}
\end{equation}
```
where $\widehat Q$ is the upper empirical quantile and $\alpha$ is a tail-model parameter, not the risk requirement. A finite history does not make <a href="#eq:empirical" data-reference-type="eqref" data-reference="eq:empirical">[eq:empirical]</a> a distribution-free guarantee. Section V therefore selects $\alpha$ on independent calibration realizations and accepts it only when every directed transition satisfies the common requirement $\rho$ under a one-sided 95% seed-block bootstrap UCB.

For the controlled parametric baseline, Gaussian-Differential forms the same $y^{(h)}_{ij}$ samples but uses
``` math
\begin{equation}
c^{G}_{ij}(\alpha)=
\max\{T_p+T_{sw},\widehat\mu_{ij}+z_{1-\alpha}\widehat\sigma_{ij}\}.
\label{eq:gaussian}
\end{equation}
```
Equations&nbsp;<a href="#eq:empirical" data-reference-type="eqref" data-reference="eq:empirical">[eq:empirical]</a> and <a href="#eq:gaussian" data-reference-type="eqref" data-reference="eq:gaussian">[eq:gaussian]</a> differ only in tail estimation.

When $H_{ij}<H_{min}$, the transition uses
``` math
\begin{equation}
c^{fb}_{ij}=\max\{c^{det}_{ij},
\widehat Q_{1-\alpha}(\mathcal Y_{pool})+\delta_{fb}\},
\label{eq:fallback}
\end{equation}
```
where $c^{det}_{ij}$ is the nominal deterministic cost, $\mathcal Y_{pool}$ contains all finite transition samples available at that update, and $\delta_{fb}$ is a fixed margin. Equation&nbsp;<a href="#eq:fallback" data-reference-type="eqref" data-reference="eq:fallback">[eq:fallback]</a> prevents sparse-history fallback from becoming shorter than its deterministic physical constraint. Held-out evaluation establishes its realized behavior.

### Deterministic Equivalent and Fixed-Order Optimum

Replacing each chance constraint in <a href="#prob:p0" data-reference-type="eqref" data-reference="prob:p0">[prob:p0]</a> by its calibrated transition cost gives
``` math
\label{prob:p1}
\begin{align}
\mathcal P_1:\quad
\min_{\boldsymbol\pi,\mathbf s,F}\;&F \label{prob:p1a}\\
\mathrm{s.t.}\quad
&s_{\pi_{m+1}}-s_{\pi_m}\ge c_{\pi_m\pi_{m+1}},
\quad m<N, \label{prob:p1b}\\
&F+s_{\pi_1}-s_{\pi_N}\ge c_{\pi_N\pi_1}. \label{prob:p1c}
\end{align}
```

**Proposition 1.** For a fixed cyclic order $\boldsymbol\pi$, the minimum frame length is
``` math
\begin{equation}
F^*(\boldsymbol\pi)=\sum_{m=1}^{N}c_{\pi_m\pi_{m+1}},
\qquad \pi_{N+1}=\pi_1.
\label{eq:fixed-opt}
\end{equation}
```

*Proof sketch:* Summing all inequalities in <a href="#prob:p1" data-reference-type="eqref" data-reference="prob:p1">[prob:p1]</a> cancels the start variables and gives $F\ge\sum_m c_{\pi_m\pi_{m+1}}$. Equality is attained by setting $s_{\pi_1}=0$ and recursively assigning $s_{\pi_{m+1}}=s_{\pi_m}+c_{\pi_m\pi_{m+1}}$. Appendix&nbsp;<a href="#app:proof" data-reference-type="ref" data-reference="app:proof">8</a> gives the complete argument.

Eliminating $\mathbf s$ yields
``` math
\begin{equation}
\mathcal P_2:\quad
\min_{\boldsymbol\pi\in\Pi(\mathcal V)}
\sum_{m=1}^{N}c_{\pi_m\pi_{m+1}}.
\label{prob:p2}
\end{equation}
```
The asymmetric residual-calibrated matrix $C(\alpha)=[c_{ij}(\alpha)]$ transforms the joint design into an ATSP. After an order is selected, <a href="#eq:fixed-opt" data-reference-type="eqref" data-reference="eq:fixed-opt">[eq:fixed-opt]</a> assigns every variable interval directly. We quantify directional structure by
``` math
\begin{equation}
A_C=\frac{\sum_{i<j}|c_{ij}-c_{ji}|}{\sum_{i<j}(c_{ij}+c_{ji})},
\label{eq:asymmetry}
\end{equation}
```
and report its seed-level confidence interval together with the residual-driven order gain.

### Schedule Update and Complexity

<div class="algorithm">

<div class="algorithmic">

Directed $d_{ik}$, $w_{ik}$, causal residual histories Retain the latest $H$ observable samples and median-center each link. Form aligned samples of $Y_{ij}$ with <a href="#eq:transition" data-reference-type="eqref" data-reference="eq:transition">[eq:transition]</a>. Apply <a href="#eq:empirical" data-reference-type="eqref" data-reference="eq:empirical">[eq:empirical]</a> if $H_{ij}\ge H_{min}$; otherwise apply <a href="#eq:fallback" data-reference-type="eqref" data-reference="eq:fallback">[eq:fallback]</a>. Solve <a href="#prob:p2" data-reference-type="eqref" data-reference="prob:p2">[prob:p2]</a> exactly for $N\le N_{exact}$ or by directed local search. Recover starts recursively with <a href="#eq:fixed-opt" data-reference-type="eqref" data-reference="eq:fixed-opt">[eq:fixed-opt]</a>. Disseminate schedule metadata and use $F+T_{ctrl}$ as the cycle. Append decoded or preamble-detectable residuals after settlement.

</div>

</div>

Held&ndash;Karp requires $O(N^2 2^N)$ time and $O(N2^N)$ memory. The bounded local-search implementation evaluates a configured number of initial tours and rounds, giving polynomial work per update for the tested formation sizes. Control duration is computed from a header, one schedule item per node, and one residual report per directed link, divided by the control-channel rate and amortized over the schedule update period.

## V. Experimental Methodology

### Reproducible Cascade and Conditions

The evaluation uses a read-only World Ocean Atlas (WOA) 2023 temperature and salinity profile (NOAA National Centers for Environmental Information 2024; <span class="nocase">Mishonov et al.</span> 2024; <span class="nocase">Boyer et al.</span> 2024), Bellhop ray arrivals (Porter and Bucker 1987), and a local packet-level continuous-time event layer. Bellhop supplies directed first-arrival delay, received power, direct-ray status, arrival count, and multipath spread for every ordered node pair. The event layer settles receptions across the previous, current, and next cycles and applies half duplex, SINR capture, multipath-window overlap, and stochastic packet-error decisions (Brueninghaus et al. 2005). This interface exercises the continuous-time timing and receiver behavior required by the paper.

The default formation contains ten nodes. Packets contain 256 bytes and use a 2-kbit/s acoustic data rate, giving $T_p=1.024$&nbsp;s. The switching allowance is 12&nbsp;ms. Residual histories contain 192 cycles, and a transition requires at least 24 aligned samples before a fitted cost replaces fallback. Each condition is evaluated for 60 cycles and ten independent realizations. Scale experiments use 30 cycles at $N\in\{4,6,8,10,12,16,20\}$. Dynamic experiments contain four 60-cycle phases.

<div id="tab:conditions">

| Case | Mechanism  | Physical construction                             |
|:----:|:-----------|:--------------------------------------------------|
|  E1  | Stable     | Weak stationary mismatch                          |
|  E2  | Common     | Shared receiver-side error                        |
|  E3  | Gaussian   | Independent Gaussian residual                     |
|  E4  | Late path  | Link-specific Bellhop spread and Markov switching |
|  E5  | Slow drift | Delay/window-dependent spatial drift              |
|  E6  | NLOS burst | Link NLOS plus receiver-common bursts             |

Propagation-Residual Conditions

</div>

Table&nbsp;<a href="#tab:conditions" data-reference-type="ref" data-reference="tab:conditions">1</a> lists the six conditions. E4, E5, and E6 are tied to link propagation outputs instead of node identifiers. E6 generates one burst state per receiver and shares it across all incoming links in that cycle.

### Baselines and Controlled Comparisons

Four complete MAC methods are compared. *Fixed-TDMA* uses equal slots large enough for the maximum deterministic propagation constraint and a fixed order. *AB-MAC (adapted)* implements the deterministic propagation-aware variable-slot and order design of AB-MAC for the direct all-member transaction (Liu et al. 2023); it computes its own order and intervals from nominal link delays and Bellhop windows. *Gaussian-Differential* uses the RDVS transition samples, causal history, solver, fallback, and control model, but estimates the upper tail with <a href="#eq:gaussian" data-reference-type="eqref" data-reference="eq:gaussian">[eq:gaussian]</a>. *RDVS-MAC* uses <a href="#eq:empirical" data-reference-type="eqref" data-reference="eq:empirical">[eq:empirical]</a> and jointly optimizes order and intervals.

The first two are external deterministic baselines. The Gaussian comparison isolates empirical tail modeling. A joint ablation further evaluates deterministic/fixed order, empirical slots/fixed order, deterministic slots/optimized order, and complete empirical slots/optimized order. Each baseline uses its own schedule and does not receive the RDVS order or empirical costs.

### Data Partition and Risk Calibration

Calibration, evaluation, and dynamic realizations are pairwise disjoint. For each differential method, calibration searches a fixed $\alpha$ grid over E2, E3, E4, and E6. For every method, $\alpha$, condition, and ordered pair $(i,j)$, the frame-level indicator $\mathbb{1}\{Y_{ij}>c_{ij}(\alpha)\}$ is averaged within each independent realization. A one-sided 95% seed-block bootstrap UCB is then computed from 10,000 resamples. A candidate is feasible only if the largest UCB over all conditions and all $N(N-1)$ directed transitions is at most $\rho=0.1$. Among feasible candidates, the one with the shortest mean complete cycle is selected. The compound-tail scan repeats the same procedure at each severity.

### Metrics and Statistical Reporting

<div id="tab:metrics">

| Metric | Definition | Role |
|:--|:--|:--|
| Complete cycle time | $F+T_{ctrl}$ | Scheduling efficiency |
| Receiver overlap rate | Overlapped intended windows / intended windows | Timing conflict |
| Scheduling loss | Collision or half-duplex losses / intended receptions | MAC-induced loss |
| PDR | Successful intended receptions / generated intended receptions | Delivery reliability |
| Aggregate goodput | Delivered receiver-copy payload bits / total cycle time | Useful network rate |
| Directed transition risk | $\Pr\{Y_{ij}>c_{ij}(\alpha)\}$ | Constraint verification |
| Residual observation ratio | Decoded or preamble-detectable links / directed links | History observability |
| Fallback rate | Fallback transitions / $N(N-1)$ | Sparse-history response |
| Mean information age | Time since the last decoded source update | Dynamic freshness |

Evaluation metrics and their roles

</div>

Receiver overlap accounts for packets from the previous, current, and next cycle. Scheduling loss separates collision and half-duplex effects from low-SINR packet errors. Information age is updated for every ordered source--receiver pair.

Means and 95% bootstrap confidence intervals use 10,000 resamples over the ten independent seeds. Paired comparisons use common evaluation seeds.

## VI. Results and Analysis

### Matched Risk Calibration

Fig.&nbsp;<a href="#fig:calibration" data-reference-type="ref" data-reference="fig:calibration">2</a> reports calibration over all directed transitions. Gaussian-Differential selects $\alpha=0.005$, with a 30.197-s mean cycle and a 9.33% worst-edge UCB. RDVS-MAC selects $\alpha=0.03$, with a 29.557-s mean cycle and an 8.17% worst-edge UCB. Both satisfy the common $\rho=0.1$ requirement, and neither parameter is re-fitted on the evaluation realizations.

<figure id="fig:calibration" data-latex-placement="t">
<embed src="../figures/fig2_risk_constrained_calibration.pdf" style="width:84.0%" />
<figcaption>Calibration under a common scheduling-risk requirement. The marked operating points minimize mean complete cycle time subject to the worst one-sided 95% UCB over all conditions and directed transitions not exceeding $\rho=0.1$.</figcaption>
</figure>

### Complete Algorithm Comparison

Fig.&nbsp;<a href="#fig:complete" data-reference-type="ref" data-reference="fig:complete">3</a> compares the four complete methods over E1--E6. Fixed-TDMA maintains high PDR with long cycles, whereas AB-MAC (adapted) uses short deterministic cycles but incurs 10.14% and 19.24% scheduling loss in E4 and E6. The differential methods suppress this loss while retaining complete physical packet-error effects.

In E4, RDVS-MAC uses a 29.417-s cycle, reaches 85.13% PDR and 5.334 kbit/s aggregate goodput, and limits scheduling loss to 0.50%. Its cycle is 1.95% shorter than the independently calibrated Gaussian schedule with nearly identical PDR. In E6, RDVS-MAC reaches 52.05% PDR with 0.41% scheduling loss; its 48.834-s cycle is 3.10% shorter than Gaussian-Differential. These results identify the gain as shorter scheduling at the calibration-feasible operating point rather than a change to the physical packet-error model.

| Method | Worst evaluation condition | Worst directed-risk UCB | $\le\rho$ |
|:--|:--:|--:|:--:|
| Fixed-TDMA | E6 | 89.00% | no |
| AB-MAC (adapted) | E6 | 97.17% | no |
| Gaussian-Differential | E4 | 10.83% | no |
| RDVS-MAC | E4 | 10.67% | no |

Worst evaluation risk over E1--E6

The two differential methods are calibration-feasible in Fig. 2 and miss the held-out E4 threshold by 0.83 and 0.67 percentage points, respectively. Calibration feasibility is therefore reported separately from held-out risk rather than presented as an evaluation guarantee.

<figure id="fig:complete" data-latex-placement="t">
<embed src="../figures/fig3_full_algorithm_comparison.pdf" style="width:84.0%" />
<figcaption>Complete-method comparison under six propagation-residual conditions. Bars are realization means and error bars are 95% seed-block bootstrap confidence intervals.</figcaption>
</figure>

### Value of Data-Driven Residual Modeling

Fig.&nbsp;<a href="#fig:data-driven" data-reference-type="ref" data-reference="fig:data-driven">4</a>(a) isolates receiver-common uncertainty. At common-mode ratio 0.95, RDVS-MAC requires a 4.66-ms mean common-receiver margin, compared with 6.51 ms for Gaussian-Differential and 33.50 ms for independent marginal protection. The 86.10% reduction relative to the marginal guard verifies the cancellation in <a href="#eq:common" data-reference-type="eqref" data-reference="eq:common">[eq:common]</a> before the maximum with half duplex is taken.

Panels (b)--(c) increase compound-tail severity and repeat all-edge calibration at each point. At severity 0.8, the RDVS cycle is 32.259 s, 2.02% shorter than the Gaussian cycle, while both worst-edge UCBs remain below 10%. At severity 1.0, RDVS uses a longer 38.813-s cycle and lowers its worst-edge UCB to 8.00%, compared with 9.67% for Gaussian-Differential. The empirical model therefore changes interval length in response to the observed tail while preserving the same external risk criterion.

<figure id="fig:data-driven" data-latex-placement="t">
<embed src="../figures/fig4_data_driven_residual_validation.pdf" style="width:84.0%" />
<figcaption>Residual-model validation: common-receiver protection margin, complete cycle time under compound tails, and the corresponding worst directed-transition risk UCB.</figcaption>
</figure>

### Joint Slot and Order Contributions

Fig.&nbsp;<a href="#fig:ablation" data-reference-type="ref" data-reference="fig:ablation">5</a> compares deterministic/fixed, empirical/fixed, deterministic/optimized, and empirical/optimized schedules on paired realizations. Empirical intervals reduce scheduling loss to 0.50% in E4 and 0.41% in E6, yielding 85.13% and 52.05% PDR in the complete design.

The order panel separates geometry-driven and residual-driven gains. The residual contribution is negligible in E2--E3, rises to 3.92% in E4, and reaches 13.62% in E6. Correspondingly, the mean asymmetric-cost index $A_C$ increases from 0.00027--0.00031 in E2--E3 to 0.00938 in E4 and 0.05217 in E6. The seed-level intervals in panel (d) and the accompanying table establish that order adaptation becomes material when the learned transition matrix is directionally asymmetric.

<figure id="fig:ablation" data-latex-placement="t">
<embed src="../figures/fig5_joint_slot_order_ablation.pdf" style="width:84.0%" />
<figcaption>Joint interval/order ablation. Panel (d) reports geometry-driven and residual-driven order gains with seed-level 95% bootstrap intervals.</figcaption>
</figure>

### Scale, Runtime, and Control Duration

Fig.&nbsp;<a href="#fig:scale" data-reference-type="ref" data-reference="fig:scale">6</a> evaluates $N=4$ to 20 in E4. Exact Held--Karp solutions are used through ten nodes and directed local search thereafter. Cycle time grows approximately linearly over the tested range, whereas scheduler runtime shows the expected exact-solver increase before the heuristic regime. The control ratio remains below 2% at 20 members and is included in every complete-cycle and goodput calculation.

<figure id="fig:scale" data-latex-placement="t">
<embed src="../figures/fig6_scale_runtime_control.pdf" style="width:84.0%" />
<figcaption>Formation-size scaling of complete cycle time, scheduler runtime, and control-overhead ratio. Exact solutions are used through ten members.</figcaption>
</figure>

### Dynamic Observable-History Adaptation

Fig.&nbsp;<a href="#fig:dynamic" data-reference-type="ref" data-reference="fig:dynamic">7</a> follows a moving eight-node formation through E1--E4--E6--E1, with each phase lasting 60 cycles and geometry updated every four cycles. Curves first apply a five-cycle trailing mean within each realization; bands are then formed across independent realizations, so no future sample enters a plotted point.

For RDVS-MAC, mean PDR changes from 99.29% in the first E1 phase to 78.60% in E4 and 48.11% in E6, while mean state-information age changes from 9.50 s to 17.54 s and 45.31 s. The residual observation ratio falls from 99.45% to 92.25% and 66.93%, directly exposing the loss of usable timing evidence. The 192-cycle history keeps every transition above the minimum aligned-sample count during these 60-cycle disturbances, so fallback activation remains zero; after return to E1, PDR and observation ratio recover to 99.48% and 99.60%.

<figure id="fig:dynamic" data-latex-placement="t">
<embed src="../figures/fig7_dynamic_observable_adaptation.pdf" style="width:84.0%" />
<figcaption>Dynamic E1--E4--E6--E1 response. Curves use trailing causal smoothing; bands are 95% bootstrap confidence intervals across independent realizations. Panel (c) combines residual observation ratio (solid, left axis) and fallback activation (dashed, right axis).</figcaption>
</figure>

## VII. Conclusion

This paper developed RDVS-MAC for periodic direct state broadcast in mobile UUV formations. A transition random variable combines all common-receiver window constraints with next-transmitter half duplex. Empirical quantiles convert causal residual histories into an asymmetric cost matrix, and fixed-order optimality converts joint variable-interval and cyclic-order design into an ATSP. Independent all-edge calibration selects the tail parameter under a common scheduling-risk requirement. WOA--Bellhop packet-level results show that residual differencing removes shared receiver uncertainty, empirical tails change the attainable risk--cycle point under compound propagation tails, and residual-aware ordering becomes valuable as directed cost asymmetry grows. Scale and dynamic experiments further quantify computation, control cost, observation loss, information age, and recovery.

## Appendix A: Fixed-Order Optimality

For a fixed order, define $x_m=s_{\pi_{m+1}}-s_{\pi_m}$ for $m<N$ and $x_N=F+s_{\pi_1}-s_{\pi_N}$. Every deterministic constraint in <a href="#prob:p1" data-reference-type="eqref" data-reference="prob:p1">[prob:p1]</a> is $x_m\ge c_{\pi_m\pi_{m+1}}$. Telescoping gives $\sum_{m=1}^{N}x_m=F$, hence
``` math
\begin{equation}
F\ge\sum_{m=1}^{N}c_{\pi_m\pi_{m+1}}.
\end{equation}
```
Set every $x_m$ equal to its lower bound. Starts constructed recursively from $s_{\pi_1}=0$ are nondecreasing, remain below their sum $F$, and satisfy each adjacent constraint with equality. The wrap constraint also holds with equality. The lower bound is attainable and is therefore the fixed-order optimum.

## Appendix B: Quantiles, Missing Samples, and Solvers

The implementation uses a linear empirical quantile on finite aligned samples. Median centering separates persistent link bias from the transition tail while preserving differences through corrected nominal delays. Calibration computes a frame-averaged violation rate for every independent realization, condition, and directed transition. A one-sided 95% seed-block bootstrap UCB is computed with 10,000 resamples, and the largest UCB over conditions and directed transitions determines feasibility. Other confidence intervals also resample independent realization-level statistics.

An observation enters history after a successful decode or when the nominal received signal exceeds the preamble-detection threshold without a half-duplex conflict. A transition sample requires every term in <a href="#eq:transition" data-reference-type="eqref" data-reference="eq:transition">[eq:transition]</a> to be finite at the same history index. Below $H_{min}$, <a href="#eq:fallback" data-reference-type="eqref" data-reference="eq:fallback">[eq:fallback]</a> combines the deterministic edge cost and pooled empirical upper tail. Fallback count is reported as a fraction of all $N(N-1)$ directed transitions.

Held&ndash;Karp fixes one node as the cyclic origin and stores the minimum directed path cost for each visited subset and terminal node. Closing each full path to the origin yields the exact ATSP cycle. The heuristic starts from directed nearest-neighbor tours, the nominal geometry order and its reversal, and row-statistic orders. Each candidate undergoes directed segment reversal, single-node relocation, and two- or three-node Or-opt moves until the round limit or no improvement. Every returned tour is reconstructed into starts and verified against its cyclic edge sum.

## Appendix C: Causal Evaluation Pipeline

<figure id="fig:pipeline" data-latex-placement="t">
<embed src="../figures/appendix_broadcast_evaluation_pipeline.pdf" style="width:97.0%" />
<figcaption>Causal WOA--Bellhop and packet-level evaluation pipeline. Calibration, evaluation, and dynamic realizations are disjoint, and only observable past residuals update a subsequent schedule.</figcaption>
</figure>

## References

<div id="refs" class="references csl-bib-body hanging-indent">

<div id="ref-akyildiz2005challenges" class="csl-entry">

Akyildiz, Ian F., Dario Pompili, and Tommaso Melodia. 2005. &ldquo;Underwater Acoustic Sensor Networks: Research Challenges.&rdquo; *Ad Hoc Networks* 3 (3): 257&ndash;79. <https://doi.org/10.1016/j.adhoc.2005.01.004>.

</div>

<div id="ref-boyer2024salinity" class="csl-entry">

<span class="nocase">Boyer, Timothy P. et al.</span> 2024. *World Ocean Atlas 2023, Volume 2: Salinity*. NOAA Atlas NESDIS 90. <https://doi.org/10.25921/z356-n111>.

</div>

<div id="ref-brueninghaus2005link" class="csl-entry">

Brueninghaus, K., D. Astely, T. Salzer, et al. 2005. &ldquo;Link Performance Models for System Level Simulations of Broadband Radio Access Systems.&rdquo; *Proc. IEEE PIMRC* 4: 2306&ndash;11. <https://doi.org/10.1109/PIMRC.2005.1651855>.

</div>

<div id="ref-burrowes2013adaptive" class="csl-entry">

Burrowes, Graham E., Jeremy Brown, and Jamil Y. Khan. 2013. &ldquo;Adaptive Space Time-Time Division Multiple Access Protocol for an Underwater Swarm of AUVs.&rdquo; *Proc. MTS/IEEE OCEANS Bergen*, 1&ndash;10. <https://doi.org/10.1109/OCEANS-Bergen.2013.6608031>.

</div>

<div id="ref-chirdchoo2007aloha" class="csl-entry">

Chirdchoo, N., W.-S. Soh, and K. C. Chua. 2007. &ldquo;Aloha-Based MAC Protocols with Collision Avoidance for Underwater Acoustic Networks.&rdquo; *Proc. IEEE INFOCOM*, 2271&ndash;75. <https://doi.org/10.1109/INFCOM.2007.263>.

</div>

<div id="ref-connor2021swarm" class="csl-entry">

Connor, James, Benjamin Champion, and Matthew A. Joordens. 2021. &ldquo;Current Algorithms, Communication Methods and Designs for Underwater Swarm Robotics: A Review.&rdquo; *IEEE Sensors Journal* 21 (1): 153&ndash;69. <https://doi.org/10.1109/JSEN.2020.3013265>.

</div>

<div id="ref-diamant2011spatial" class="csl-entry">

Diamant, Roee, and Lutz Lampe. 2011. &ldquo;Spatial Reuse Time-Division Multiple Access for Broadcast Ad Hoc Underwater Acoustic Communication Networks.&rdquo; *IEEE Journal of Oceanic Engineering* 36 (2): 172&ndash;85. <https://doi.org/10.1109/JOE.2011.2107950>.

</div>

<div id="ref-diamant2014robust" class="csl-entry">

Diamant, Roee, Gholam N. Shirazi, and Lutz Lampe. 2014. &ldquo;Robust Spatial Reuse Scheduling in Underwater Acoustic Communication Networks.&rdquo; *IEEE Journal of Oceanic Engineering* 39 (1): 32&ndash;46. <https://doi.org/10.1109/JOE.2013.2239812>.

</div>

<div id="ref-domingo2008models" class="csl-entry">

Domingo, Mari Carmen. 2008. &ldquo;Overview of Channel Models for Underwater Wireless Communication Networks.&rdquo; *Physical Communication* 1 (3): 163&ndash;82. <https://doi.org/10.1016/j.phycom.2008.09.001>.

</div>

<div id="ref-jiang2018survey" class="csl-entry">

Jiang, Shouyi. 2018. &ldquo;State-of-the-Art Medium Access Control (MAC) Protocols for Underwater Acoustic Networks: A Survey Based on a MAC Reference Model.&rdquo; *IEEE Communications Surveys & Tutorials* 20 (1): 96&ndash;131. <https://doi.org/10.1109/COMST.2017.2768802>.

</div>

<div id="ref-kilfoyle2000telemetry" class="csl-entry">

Kilfoyle, Daniel B., and Arthur B. Baggeroer. 2000. &ldquo;The State of the Art in Underwater Acoustic Telemetry.&rdquo; *IEEE Journal of Oceanic Engineering* 25 (1): 4&ndash;27. <https://doi.org/10.1109/48.820733>.

</div>

<div id="ref-liu2021packet" class="csl-entry">

Liu, Meng, Xiang Zhuo, Yiyin Wei, Y. Wu, and Fengzhong Qu. 2021. &ldquo;Packet-Level Slot Scheduling MAC Protocol in Underwater Acoustic Sensor Networks.&rdquo; *IEEE Internet of Things Journal* 8 (11): 8990&ndash;9004. <https://doi.org/10.1109/JIOT.2021.3056052>.

</div>

<div id="ref-liu2023abmac" class="csl-entry">

Liu, Meng, Xiang Zhuo, Yifan Yuan, et al. 2023. &ldquo;Adaptive Scheduling MAC Protocol in Underwater Acoustic Broadcast Communications for AUV Formation.&rdquo; *IEEE Internet of Things Journal* 10 (8): 6887&ndash;901. <https://doi.org/10.1109/JIOT.2022.3227265>.

</div>

<div id="ref-lmai2017supertdma" class="csl-entry">

Lmai, Salma, Mandar Chitre, Christophe Laot, and Sebastien Houcke. 2017. &ldquo;Throughput-Efficient Super-TDMA MAC Transmission Schedules in Ad Hoc Linear Underwater Acoustic Networks.&rdquo; *IEEE Journal of Oceanic Engineering* 42 (1): 156&ndash;74. <https://doi.org/10.1109/JOE.2016.2537659>.

</div>

<div id="ref-mishonov2024temperature" class="csl-entry">

<span class="nocase">Mishonov, Alexey V. et al.</span> 2024. *World Ocean Atlas 2023, Volume 1: Temperature*. NOAA Atlas NESDIS 89. <https://doi.org/10.25921/54bh-1613>.

</div>

<div id="ref-molins2006fama" class="csl-entry">

Molins, Marcal, and Milica Stojanovic. 2006. &ldquo;Slotted FAMA: A MAC Protocol for Underwater Acoustic Networks.&rdquo; *Proc. OCEANS Asia Pacific*, 1&ndash;7. <https://doi.org/10.1109/OCEANSAP.2006.4393832>.

</div>

<div id="ref-noaa2024woa" class="csl-entry">

NOAA National Centers for Environmental Information. 2024. *World Ocean Atlas 2023*. <a href="https://www.ncei.noaa.gov/products/world-ocean-atlas" class="uri">Https://www.ncei.noaa.gov/products/world-ocean-atlas</a>.

</div>

<div id="ref-noh2014dots" class="csl-entry">

Noh, Youngtae, Uichin Lee, Paul Wang, Brian S. C. Choi, and Mario Gerla. 2014. &ldquo;DOTS: A Propagation Delay-Aware Opportunistic MAC Protocol for Mobile Underwater Networks.&rdquo; *IEEE Transactions on Mobile Computing* 13 (4): 766&ndash;82. <https://doi.org/10.1109/TMC.2013.2297703>.

</div>

<div id="ref-porter1987bellhop" class="csl-entry">

Porter, Michael B., and Homer P. Bucker. 1987. &ldquo;Gaussian Beam Tracing for Computing Ocean Acoustic Fields.&rdquo; *The Journal of the Acoustical Society of America* 82 (4): 1349&ndash;59. <https://doi.org/10.1121/1.395269>.

</div>

<div id="ref-qiu2020uiot" class="csl-entry">

Qiu, Tie, Zhaolong Zhao, Tao Zhang, Chen Chen, and C. L. Philip Chen. 2020. &ldquo;Underwater Internet of Things in Smart Ocean: System Architecture and Open Issues.&rdquo; *IEEE Transactions on Industrial Informatics* 16 (7): 4297&ndash;307. <https://doi.org/10.1109/TII.2019.2946618>.

</div>

<div id="ref-stojanovic2009channels" class="csl-entry">

Stojanovic, Milica, and James Preisig. 2009. &ldquo;Underwater Acoustic Communication Channels: Propagation Models and Statistical Characterization.&rdquo; *IEEE Communications Magazine* 47 (1): 84&ndash;89. <https://doi.org/10.1109/MCOM.2009.4752682>.

</div>

<div id="ref-yang2021formation" class="csl-entry">

Yang, Yan, Yiming Xiao, and Tiangao Li. 2021. &ldquo;A Survey of Autonomous Underwater Vehicle Formation: Performance, Formation Control, and Communication Capability.&rdquo; *IEEE Communications Surveys & Tutorials* 23 (2): 815&ndash;41. <https://doi.org/10.1109/COMST.2021.3059998>.

</div>

<div id="ref-yu2026nspp" class="csl-entry">

Yu, Mengqi, Yong Jin, Qian Wei, Chengbing He, and Jing Han. 2026. &ldquo;A Robust Underwater Scheduled MAC Protocol Against Node Position Perturbation.&rdquo; *IEEE Wireless Communications Letters* 15: 3333&ndash;37. <https://doi.org/10.1109/LWC.2026.3697758>.

</div>

<div id="ref-zhang2018graph" class="csl-entry">

Zhang, Rui, Xiuzhen Cheng, X. Cheng, and L. Yang. 2018. &ldquo;Interference-Free Graph Based TDMA Protocol for Underwater Acoustic Sensor Networks.&rdquo; *IEEE Transactions on Vehicular Technology* 67 (5): 4008&ndash;19. <https://doi.org/10.1109/TVT.2017.2778752>.

</div>

</div>

[^1]: Manuscript submitted for review.
