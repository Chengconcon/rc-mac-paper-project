# Residual-Differential Variable-Slot MAC for Periodic All-Member Broadcast in Mobile UUV Formations

## Abstract

Periodic state exchange in a mobile unmanned underwater vehicle formation requires every source packet to reach all peers despite long, unequal, and time-varying acoustic propagation. Geometry-only schedules cannot represent skewed late arrivals or persistent non-line-of-sight delay, whereas uniformly enlarged guards waste broadcast time. This paper presents residual-differential variable-slot MAC (RDVS-MAC). It constructs receiver-window transition samples from aligned directed delay residuals, assigns empirical upper-quantile separations without a fixed residual distribution, and evaluates a bounded set of cyclic broadcast orders under the resulting directed costs. A World Ocean Atlas--Bellhop-informed continuous-time packet platform evaluates six residual conditions, formation sizes from 5 to 30 nodes, four mechanism ablations, exact-solver gaps, and causal condition changes. Under skewed late multipath, RDVS-MAC provides the highest completed all-member throughput from 15 nodes onward and exceeds the strongest external scheduler by 8.24% at 20 nodes. Residual-aware order evaluation reduces the frame by 8.6% and 15.4% relative to geometry order under late multipath and persistent NLOS, respectively, while its effect is negligible in symmetric conditions. The results identify variable-slot protection as the general mechanism and directed order as a condition-dependent mechanism for reliable all-member broadcast.

::: IEEEkeywords
Underwater acoustic networks, unmanned underwater vehicles, medium access control, broadcast scheduling, age of information, empirical quantiles.
:::

# Introduction {#sec:introduction}

Mobile unmanned underwater vehicle (UUV) formations depend on repeated state exchange for coordinated sensing, motion, and safety functions (Yang et al. 2021; Connor et al. 2021; Qiu et al. 2020; Paull et al. 2014). This paper considers periodic one-hop all-member broadcast: every vehicle produces an equal-length state packet and sends it directly to every peer. A source transaction is useful only when all intended members receive the packet. The access protocol must therefore control several reception windows created by one acoustic transmission, rather than only a transmitter-side channel state.

Underwater acoustic links combine long propagation delay with direction-dependent geometry, multipath spread, motion, and environmental mismatch (Kilfoyle and Baggeroer 2000; Sozer et al. 2000; Stojanovic and Preisig 2009; Chitre et al. 2008). A nominally safe spacing can fail when a late arrival extends one receiver window or when a persistent non-line-of-sight (NLOS) state shifts several consecutive packets. Uniformly increasing every slot protects these cases at the cost of a longer broadcast cycle. A useful scheduler must instead spend protection where measured transition behavior requires it and expose the resulting reliability--freshness tradeoff.

Contention protocols avoid maintaining a schedule, but long propagation weakens carrier sensing and makes retransmission expensive (Abramson 1970; Chirdchoo et al. 2007; Molins and Stojanovic 2006; Peleato and Stojanovic 2007). Propagation-aware TDMA and formation-broadcast protocols use nominal delay to compress deterministic schedules (Lmai et al. 2017; Diamant and Lampe 2011; Burrowes et al. 2013; Liu et al. 2023). Robust schedulers further protect uncertain positions or delays (Diamant et al. 2014; Yu et al. 2026). These designs motivate variable spacing, but a fixed light-tail uncertainty model does not directly retain the skewness and persistence observed in late-multipath and NLOS residuals.

RDVS-MAC builds each required transmitter separation from aligned residual observations at the affected receivers. The physical transition includes both common-receiver window separation and the half-duplex state of the next transmitter. Its empirical upper quantile becomes a directed variable-slot cost. This construction does not presume a Gaussian residual law and allows a compact set of cyclic orders to be scored under the same receiver-window model. Calibration, scenario definition, and independent evaluation use disjoint random seeds, so the reported operating point is not selected from the final test traces.

The contributions are threefold. First, a broadcast transition model combines every common-receiver window with the next transmitter's half-duplex constraint, and its empirical tail produces link-specific variable slots without imposing a Gaussian residual law. Second, the same directed transition costs evaluate a bounded candidate-order set; this mechanism is shown to be valuable specifically when directional late arrivals or persistent NLOS create transition asymmetry. Third, a reproducible WOA--Bellhop packet experiment closes parameter calibration, network-scale comparison, six-condition comparison, mechanism ablation, solver validation, and causal adaptation under the all-member transaction.

The rest of the paper reviews related acoustic MAC work, defines the broadcast transaction, presents RDVS-MAC, and evaluates its operating point and limitations.

# Related Work {#sec:related}

## Formation Communication and Acoustic Evidence

UUV formation surveys identify communication delay, intermittent connectivity, and state freshness as constraints on distributed coordination (Yang et al. 2021; Connor et al. 2021; Paull et al. 2014). Underwater-network architectures extend these concerns to sensing and ocean-observation applications (Akyildiz et al. 2005; Heidemann et al. 2012; Qiu et al. 2020). Acoustic telemetry studies describe bandwidth limitation, path loss, multipath, and Doppler effects (Kilfoyle and Baggeroer 2000; Sozer et al. 2000; Chitre et al. 2008). Statistical channel reviews further show that environmental and geometric changes produce time-varying arrivals that are not captured by a single propagation delay (Domingo 2008; Stojanovic and Preisig 2009). We use World Ocean Atlas temperature and salinity fields and Bellhop ray arrivals to ground the nominal link matrix and multipath scale (NOAA National Centers for Environmental Information 2024; [Mishonov et al.]{.nocase} 2024; [Boyer et al.]{.nocase} 2024; Porter and Bucker 1987).

## Contention and Synchronization

Pure and slotted Aloha establish a contention reference without schedule maintenance (Abramson 1970). Underwater-network and MAC surveys organize the resulting delay, topology, and handshake tradeoffs (Partan et al. 2007; Casari and Zorzi 2011; Jiang 2018). Underwater adaptations reduce avoidable overlap or add propagation-aware handshakes, including Aloha collision avoidance, Slotted FAMA, DACAP, MACA-U, and DOTS (Chirdchoo et al. 2007; Molins and Stojanovic 2006; Peleato and Stojanovic 2007; Ng et al. 2008; Noh et al. 2014). Their flexibility is useful at low load, but long feedback delay and repeated attempts become costly as the formation grows. Acoustic-clock synchronization and joint synchronization/localization methods reduce timestamp error (Syed and Heidemann 2006; Liu et al. 2016); residual delay nevertheless remains after nominal alignment and is the observable input considered here.

## Scheduled and Propagation-Aware Access

Scheduled protocols avoid contention by reserving transmissions. Super-TDMA, graph scheduling, packet-level slot scheduling, and spatial reuse exploit propagation differences or conflict graphs (Lmai et al. 2017; Zhang et al. 2018; Liu et al. 2021; Diamant and Lampe 2011). AST-TDMA and AB-MAC address formation broadcast with geometry-dependent intervals and, for AB-MAC, broadcast-order adaptation (Burrowes et al. 2013; Liu et al. 2023). AS-MAC studies end-to-end delay in AUV-assisted networks rather than the direct all-member transaction used here (Guo et al. 2025). We therefore compare only the transferable AST-TDMA and AB-MAC scheduling cores and state their omitted control and recovery mechanisms explicitly.

## Uncertainty, Freshness, and Evaluation

Robust spatial-reuse scheduling and node-position-perturbation scheduling add deterministic or Gaussian protection to propagation constraints (Diamant et al. 2014; Yu et al. 2026). RDVS-MAC differs in estimating the tail of the receiver-window transition directly from aligned residual history. The Gaussian scheduler in our experiments uses the same broadcast transaction and history interface, isolating distributional modeling rather than protocol plumbing. Age of information (AoI) measures freshness over time and retains failed source--destination pairs that successful-update intervals can omit (Kaul et al. 2012; Yates et al. 2021). The continuous-time event layer also uses explicit SINR/PER outcomes instead of treating every geometric overlap as a successful capture; the link-to-system abstraction follows established effective-SINR practice (Brueninghaus et al. 2005). This layered review positions RDVS-MAC as measurement-calibrated uncertainty protection for direct formation broadcast.

# System Model and Problem Formulation {#sec:system}

## Periodic All-Member Broadcast

Let $\mathcal V=\{1,\ldots,N\}$ denote a mobile UUV formation. Node $i$ generates one $L$-bit state packet every $T_g$ seconds, and every $k\ne i$ is an intended receiver. Each node keeps only its newest unsent state, so a newly generated sample replaces an older queued sample. A transmission lasts $T_p=L/R$ at acoustic data rate $R$. Nodes are half duplex and require switching allowance $T_{sw}$.

A schedule contains a cyclic order $\boldsymbol\pi=(\pi_1,\ldots,\pi_N)$, data-frame starts $\mathbf s$, and data-frame length $F$. A control stage of duration $T_{ctrl}$ follows the data frame. The complete cycle is $$\begin{equation}
T_{cyc}=F+T_{ctrl}.
\label{eq:cycle}
\end{equation}$$ The control stage disseminates the next schedule and also provides propagation time before the first transmission of the following cycle.

<figure id="fig:transaction" data-latex-placement="t">
<embed src="../figures/fig1_broadcast_transaction_model.pdf" style="width:96.0%" />
<figcaption>All-member broadcast transaction and one variable-slot cycle. Each source transmission is intended for all peers; adjacent transmitters must separate common-receiver windows and respect the next transmitter's half-duplex state. The control stage contributes to settlement of the wrap transition.</figcaption>
</figure>

## Receiver-Window Transition

Let $d_{ik}$ be the nominal first-arrival delay, $w_{ik}$ the multipath-window extension, and $r_{ik,t}$ the directed residual in observation epoch $t$. The realized reception window of source $i$ at receiver $k$ is $$\begin{equation}
\mathcal I_{ik,t}=[s_i+d_{ik}+r_{ik,t},\ s_i+d_{ik}+r_{ik,t}+T_p+w_{ik}].
\label{eq:window}
\end{equation}$$ If $i$ precedes $j$, placing $j$ after $i$ at a common receiver $k\notin\{i,j\}$ requires $$\begin{equation}
C^{(k)}_{ij,t}=T_p+w_{ik}+d_{ik}-d_{jk}+r_{ik,t}-r_{jk,t}.
\label{eq:common}
\end{equation}$$ The next transmitter $j$ must also finish receiving $i$ and switch before it transmits: $$\begin{equation}
H_{ij,t}=T_p+w_{ij}+d_{ij}+r_{ij,t}+T_{sw}.
\label{eq:halfduplex}
\end{equation}$$ The transition observation is therefore $$\begin{equation}
Y_{ij,t}=\max\!\left\{T_p+T_{sw},\ H_{ij,t},\ \max_{k\notin\{i,j\}}C^{(k)}_{ij,t}\right\}.
\label{eq:transition}
\end{equation}$$ Equation [\[eq:common\]](#eq:common){reference-type="eqref" reference="eq:common"} retains the aligned difference at a common receiver, whereas [\[eq:halfduplex\]](#eq:halfduplex){reference-type="eqref" reference="eq:halfduplex"} remains a marginal link term. This maximum is evaluated before any statistical interval model is chosen.

## Design Objective

For a candidate cyclic order, RDVS-MAC seeks the shortest data frame whose adjacent separations protect an empirically selected upper tail of [\[eq:transition\]](#eq:transition){reference-type="eqref" reference="eq:transition"}. The performance objective is not frame length alone: calibration chooses a point that satisfies packet-delivery and scheduling-conflict criteria and then maximizes completed all-member transactions. This separates physical interval construction from the operating-point decision.

# RDVS-MAC Scheduling {#sec:method}

## Causal Residual Histories

A decoded packet, or a packet with a detectable preamble, provides a timestamp residual for its directed link. At update epoch $u$, only observations settled before that update are eligible. The implementation masks unavailable link observations and delays residual reporting by one cycle, preventing the current truth realization from constructing its own schedule. Each link history is median-centered, while the median updates its nominal delay. Residuals with a common observation index are then substituted into [\[eq:transition\]](#eq:transition){reference-type="eqref" reference="eq:transition"}. The main stationary experiments use an independently acquired history before evaluation; causal online updates are examined separately in the supplementary experiment.

## Empirical Transition Cost

Let $\mathcal Y_{ij}^{(u)}$ be the latest $H$ observable transition samples for ordered pair $(i,j)$. RDVS-MAC assigns $$\begin{equation}
c^E_{ij}(\alpha)=\max\!\left\{c^{det}_{ij},\widehat Q_{1-\alpha}\!\left(\mathcal Y_{ij}^{(u)}\right)\right\},
\label{eq:empirical}
\end{equation}$$ where $c^{det}_{ij}$ is the nominal physical lower bound and $\widehat Q$ is the plain empirical quantile. The tail parameter $\alpha$ controls the efficiency--conflict operating point; it is calibrated rather than interpreted as a finite-sample guarantee. If fewer than $H_{min}$ aligned samples exist, a pooled empirical reserve and the deterministic lower bound are used until the edge history matures.

The controlled Gaussian reference forms the same transition samples but uses $$\begin{equation}
c^G_{ij}(\alpha)=\max\{c^{det}_{ij},\widehat\mu_{ij}+z_{1-\alpha}\widehat\sigma_{ij}\}.
\label{eq:gaussian}
\end{equation}$$ Thus, the empirical and Gaussian schedulers differ in tail estimation and their independently calibrated operating points, not in traffic, packet reception, or available history.

## Candidate-Order Evaluation and Slots

Let $\Omega$ be a configured set of deterministic cyclic orders generated from node ID, nominal geometry, and bounded directed local-search proposals. For $\boldsymbol\pi\in\Omega$, starts satisfy $$\begin{align}
s_{\pi_{m+1}}-s_{\pi_m}&\ge c_{\pi_m\pi_{m+1}},\quad m<N, \label{eq:nonwrap}\\
F+T_{ctrl}+s_{\pi_1}-s_{\pi_N}&\ge c_{\pi_N\pi_1}. \label{eq:wrap}
\end{align}$$ The second inequality is the control-aware wrap condition. Omitting $T_{ctrl}$ would double-count protection already supplied between cycles.

**Proposition 1.** For a fixed order, the minimum data-frame length is $$\begin{equation}
F^*(\boldsymbol\pi)=\sum_{m=1}^{N-1}c_{\pi_m\pi_{m+1}}+
\max\{0,c_{\pi_N\pi_1}-T_{ctrl}\}.
\label{eq:fixedopt}
\end{equation}$$ *Proof:* Summing the $N-1$ inequalities in [\[eq:nonwrap\]](#eq:nonwrap){reference-type="eqref" reference="eq:nonwrap"} gives $s_{\pi_N}-s_{\pi_1}\ge\sum_{m=1}^{N-1}c_{\pi_m\pi_{m+1}}$. Substitution into [\[eq:wrap\]](#eq:wrap){reference-type="eqref" reference="eq:wrap"} yields the lower bound in [\[eq:fixedopt\]](#eq:fixedopt){reference-type="eqref" reference="eq:fixedopt"}. Set $s_{\pi_1}=0$ and make each non-wrap inequality tight. Choosing the final term in [\[eq:fixedopt\]](#eq:fixedopt){reference-type="eqref" reference="eq:fixedopt"} then satisfies the wrap inequality with equality when extra wrap time is needed, and otherwise the control stage alone satisfies it. Hence the lower bound is attainable. $\square$

RDVS-MAC evaluates $F^*(\boldsymbol\pi)$ for the candidate set and uses its minimizer. The order step is deliberately bounded: the ablation in Section [6](#sec:results){reference-type="ref" reference="sec:results"} determines whether it contributes materially beyond interval calibration.

## Schedule Update

:::: algorithm
::: algorithmic
Nominal directed links and settled residual reports Retain the latest $H$ observable samples and mask missing links. Median-correct each nominal delay. Form aligned samples using [\[eq:transition\]](#eq:transition){reference-type="eqref" reference="eq:transition"}. Assign [\[eq:empirical\]](#eq:empirical){reference-type="eqref" reference="eq:empirical"}, or the sparse-history reserve. Evaluate candidate orders using [\[eq:fixedopt\]](#eq:fixedopt){reference-type="eqref" reference="eq:fixedopt"}. Disseminate the selected order and starts for the next update period.
:::
::::

For small candidate sets, cost construction is dominated by transition formation over receivers and history. The implementation records exact and bounded-search runtime and tests the order value separately across symmetric and directionally asymmetric residual conditions.

# Experimental Methodology {#sec:methodology}

## Physical Cascade and Packet Events

The experiment couples a World Ocean Atlas 2023 temperature--salinity profile, Bellhop ray arrivals, and a continuous-time packet-event evaluator. For every directed link, Bellhop supplies first-arrival delay, received power, direct-ray status, ray count, and multipath spread. The event layer settles adjacent-cycle arrivals, half-duplex conflicts, overlapping receiver windows, SINR capture, multipath-extended reception, low-SINR loss, stochastic packet error, and no-arrival loss. Each intended reception receives exactly one outcome, preventing collision and half-duplex failures from being counted twice. Table [1](#tab:parameters){reference-type="ref" reference="tab:parameters"} gives the principal settings.

<figure id="fig:platform" data-latex-placement="t">
<embed src="../figures/fig2_woa_bellhop_broadcast_platform.pdf" style="width:96.0%" />
<figcaption>Reproducible physical-to-packet experiment chain. Bellhop directed arrivals parameterize the receiver-window event evaluator; only settled reception reports enter subsequent schedule updates.</figcaption>
</figure>

::: {#tab:parameters}
  Setting                          Value
  -------------------------------- -----------------------
  Packet size / acoustic rate      256 byte / 2 kbit/s
  Packet / switching duration      1.024 s / 12 ms
  State-generation period / run    45 s / 1800 s
  Target SNR                       20 dB
  Formation sizes                  5, 10, 15, 20, 25, 30
  Calibration / evaluation seeds   10 / 10, disjoint
  Bootstrap resamples              10,000
  RDVS tail / history              0.06 / 192 samples
  RDVS minimum samples / update    12 / 8 cycles
  NSPP-style tail / history        0.13 / 192 samples
  Control header / rate            24 byte / 6 kbit/s

  : Principal experiment settings
:::

Six frozen conditions isolate physically interpretable residual signatures on the same WOA--Bellhop link matrix: E1 is a stable residual condition; E2 introduces receiver-common hydrological mismatch; E3 adds independent Gaussian link residuals; E4 produces skewed late-multipath arrivals; E5 combines slow stratification and geometry drift; and E6 introduces compound persistent NLOS. E3 is Gaussian at the directed-link residual level, but the maximum across common-receiver and half-duplex terms in [\[eq:transition\]](#eq:transition){reference-type="eqref" reference="eq:transition"} need not be Gaussian. Scenario gates for skewness, persistence, common-mode share, and tail runs were checked on calibration seeds before evaluation. Geometry, received powers, traffic, target SNR, and the PER law remain unchanged across methods within each condition.

## Traffic, Baselines, and Fairness

Every node generates a packet every 45 s for a 1800-s run. All methods see the same generation times and truth trace for a given seed. Latest-state replacement is identical across scheduled methods; Aloha uses the same generation period and a native random backoff. Its 42-s backoff window was selected on calibration seeds by all-member throughput. The external adaptations are summarized in Table [\[tab:baselines\]](#tab:baselines){reference-type="ref" reference="tab:baselines"}. AST-TDMA and AB-MAC labels explicitly denote scheduling cores because their original trigger-chain, controller rotation, recovery, and signaling protocols are not reproduced. The NSPP-style scheduler transfers its Gaussian guard concept to the present all-member transaction; it is not a reproduction of the original protocol.

::: table*
  Method          Access      Interval model                                       Order model                  Residual data      Fidelity note
  --------------- ----------- ---------------------------------------------------- ---------------------------- ------------------ -----------------------------------------------------------------------------------------------
  Aloha           Unslotted   Native random backoff                                None                         None               Complete contention abstraction; backoff calibrated under the common generation process.
  Fixed-TDMA      Scheduled   Largest equal deterministic slot                     Node ID                      None               Complete fixed-order reference in the present broadcast transaction.
  AST-TDMA core   Scheduled   Predecessor-triggered deterministic variable slots   Node ID                      None               Scheduling core only; original packet-error trigger chain and recovery are not reproduced.
  AB-MAC core     Scheduled   Geometry/Bellhop deterministic slots                 Geometry candidates          None               Scheduling core only; rotating controller, improved GA, and loss recovery are not reproduced.
  NSPP-style      Scheduled   Gaussian transition guard                            Same candidate interface     Directed history   Gaussian robust concept adapted from its original transaction; not full NSPP-MAC.
  RDVS-MAC        Scheduled   Empirical transition quantile                        Directed candidate scoring   Directed history   Proposed all-member broadcast scheduler with periodic schedule signaling.
:::

Let $B_{all}$ be the number of source packets received successfully by all $N-1$ peers during duration $T$. The main throughput is $$\begin{equation}
S_{all}=\frac{B_{all}}{TN}\quad\text{broadcast packet/s/node}.
\label{eq:throughput}
\end{equation}$$ Per-reception PDR divides successful intended copies by all intended copies. Scheduling-conflict rate divides receiver-window and half-duplex failures by all intended copies; capture does not erase the fact that a scheduling overlap occurred.

For ordered source--destination pair $(i,k)$, let $u_{ik}(t)$ be the generation time of its freshest successfully received packet. Pair AoI is $A_{ik}(t)=t-u_{ik}(t)$ and resets to actual generation-to-reception delay. The reported freshness metric is $$\begin{equation}
\overline A=\frac{1}{TN(N-1)}\sum_{i\ne k}\int_0^T A_{ik}(t)\,dt.
\label{eq:aoi}
\end{equation}$$ Every pair remains in the integral for the full run, including pairs with no successful update. This removes the survivor bias of averaging only observed inter-update intervals (Kaul et al. 2012; Yates et al. 2021). Receiver-copy throughput, control overhead, and frame length are supplementary or diagnostic metrics.

## Calibration, Freeze, and Statistics

Ten calibration seeds select scenarios and tunable operating points; ten disjoint evaluation seeds produce every formal result. Dynamic tests use a third disjoint set. The tail scan spans 13 values from 0.005 to 0.30. A candidate must achieve at least 99% PDR and at most 1% scheduling conflict on calibration data; feasible candidates maximize all-member throughput, then use AoI and control overhead as ties. The frozen RDVS point uses tail parameter 0.06, a 192-sample history, 12 minimum samples, an eight-cycle update period, and zero fallback margin. The independently calibrated NSPP-style point uses 0.13 with the same history interface. The causal-change experiment shortens the history to 48 frames and updates every four cycles so that it measures tracking behavior rather than the stationary estimator alone.

Confidence intervals use 10,000 bootstrap resamples with seed as the independent unit. Paired comparisons first difference methods within each common truth seed. Calibration values never enter the reported independent-test means.

# Results and Analysis {#sec:results}

## Reliability--Freshness Operating Point

Fig. [3](#fig:pareto){reference-type="ref" reference="fig:pareto"} shows every independently evaluated tail parameter in the AoI--conflict plane. Stars identify the frozen operating points selected by the common feasibility rule. Increasing the allowed tail probability generally shortens the schedule but eventually increases receiver-window conflicts; the curve therefore records the design tradeoff rather than treating conflict or AoI alone as the objective. The selected parameters, 0.06 for RDVS and 0.13 for the Gaussian scheduler, are fixed in all stationary comparisons.

<figure id="fig:pareto" data-latex-placement="t">
<embed src="../figures/fig3_risk_operating_point.pdf" />
<figcaption>Risk-operating-point calibration. Curves contain all independently evaluated tail parameters; stars mark the frozen points used in subsequent experiments.</figcaption>
</figure>

## Formation-Size Scaling

Figs. [4](#fig:scale-throughput){reference-type="ref" reference="fig:scale-throughput"}--[7](#fig:scale-interruption){reference-type="ref" reference="fig:scale-interruption"} vary the formation from 5 to 30 nodes under E4. Because each source has $N-1$ intended receivers, this range increases the directed reception set from 20 to 870 copies per broadcast round. Fixed-TDMA has the highest throughput at 5 and 10 nodes, where its conservative equal slot remains affordable. RDVS becomes best at $N\ge15$. At 20 nodes, its throughput is 0.01590 broadcast packet/s/node, 8.24% above NSPP-style scheduling and 9.42% above Fixed-TDMA. Its conflict rate is 0.567%, compared with 1.471% for NSPP, while its average AoI is 53.34 s versus 52.38 s. Thus, the throughput gain comes from completing more all-member transactions under E4, while the longer empirical protection retains a small freshness cost.

<figure id="fig:scale-throughput" data-latex-placement="t">
<embed src="../figures/fig4_network_scale_all_member_throughput_packets_per_s_per_node.pdf" />
<figcaption>All-member broadcast throughput versus formation size under skewed late multipath (E4). Error bars are 95% seed-level intervals.</figcaption>
</figure>

<figure id="fig:scale-conflict" data-latex-placement="t">
<embed src="../figures/fig5_network_scale_scheduling_conflict_rate.pdf" />
<figcaption>Scheduling-conflict rate versus formation size under E4.</figcaption>
</figure>

<figure id="fig:scale-aoi" data-latex-placement="t">
<embed src="../figures/fig6_network_scale_average_aoi_s.pdf" />
<figcaption>Average full-pair AoI versus formation size under E4.</figcaption>
</figure>

<figure id="fig:scale-interruption" data-latex-placement="t">
<embed src="../figures/fig7_network_scale_interruption_rate.pdf" />
<figcaption>Packet interruption rate versus formation size under E4.</figcaption>
</figure>

## Mechanism-Specific Residual Conditions

Figs. [8](#fig:env-throughput){reference-type="ref" reference="fig:env-throughput"}--[11](#fig:env-interruption){reference-type="ref" reference="fig:env-interruption"} hold $N=20$ and change only the residual process. In E1--E5, RDVS throughput exceeds NSPP by 6.83--8.24%, while maintaining lower conflict and interruption. E3 should be read as a Gaussian directed-link residual condition, not an exact Gaussian model match for the maximum transition variable. In E6, RDVS lowers conflict and interruption but its longer protection reduces throughput by 5.21% relative to NSPP. The E6 result is the efficiency boundary of the chosen reliability point: persistent NLOS can make additional protection too expensive even when it improves individual-copy reliability. AST-TDMA and AB-MAC deteriorate most strongly under E4 and E6 because their deterministic intervals do not track the changing tail.

<figure id="fig:env-throughput" data-latex-placement="t">
<embed src="../figures/fig8_environment_all_member_throughput_packets_per_s_per_node.pdf" />
<figcaption>All-member broadcast throughput in six residual conditions at 20 nodes.</figcaption>
</figure>

<figure id="fig:env-conflict" data-latex-placement="t">
<embed src="../figures/fig9_environment_scheduling_conflict_rate.pdf" />
<figcaption>Scheduling-conflict rate in six residual conditions.</figcaption>
</figure>

<figure id="fig:env-aoi" data-latex-placement="t">
<embed src="../figures/fig10_environment_average_aoi_s.pdf" />
<figcaption>Average full-pair AoI in six residual conditions.</figcaption>
</figure>

<figure id="fig:env-interruption" data-latex-placement="t">
<embed src="../figures/fig11_environment_interruption_rate.pdf" />
<figcaption>Packet interruption rate in six residual conditions. Bars show 95% seed-level intervals.</figcaption>
</figure>

## Module Ablation and Directed-Order Boundary

Fig. [12](#fig:ablation){reference-type="ref" reference="fig:ablation"} removes four implemented modules under E4 and E6. Removing variable slots lengthens the frame by 9.30% and 17.88%, respectively; its lower interruption rate reflects the longer conservative frame rather than a better efficiency point. Removing the explicit multipath receive window shortens the nominal frame, but increases interruption from 0.44% to 2.43% in E4 and from 0.45% to 0.62% in E6. Removing the empirical tail has a smaller effect, showing that physical window construction and variable spacing carry most of the general benefit.

<figure id="fig:ablation" data-latex-placement="t">
<embed src="../figures/fig12_module_ablation.pdf" style="width:96.0%" />
<figcaption>Module ablation in E4 and E6. ET, VS, RO, and RW denote empirical tail, variable slot, residual-aware order, and multipath receive window, respectively.</figcaption>
</figure>

Fig. [13](#fig:order){reference-type="ref" reference="fig:order"} isolates the candidate-order contribution. Replacing residual-aware order with geometry order increases frame length by 9.43% in E4 and 18.21% in E6, equivalent to reductions of 8.6% and 15.4% when residual order is the denominator. The penalty is nearly zero in E1, E2, and E5, so order evaluation is a condition-dependent contribution tied to directed transition asymmetry. For $N=5$--8, the bounded search matches the exact solution in every evaluated case. Its mean runtime grows from 1.61 ms at five nodes to 2.85 s at 30 nodes, remaining far below the multi-cycle schedule-update interval.

<figure id="fig:order" data-latex-placement="t">
<embed src="../figures/fig13_order_value_and_runtime.pdf" style="width:96.0%" />
<figcaption>Directed-order value and computational boundary: (a) frame penalty of geometry and fixed-ID orders relative to residual-aware order; (b) bounded-search runtime and exact optimality check.</figcaption>
</figure>

## Causal Condition Changes

Fig. [14](#fig:dynamic){reference-type="ref" reference="fig:dynamic"} applies E1--E6 sequentially for 20 cycles each. The vertical boundaries are the actual condition changes, not post hoc annotations. RDVS updates from settled prior receptions with a 48-frame window and a four-cycle update period. Its frame expands sharply in E4 and E6, reducing interruption after the estimator accumulates new evidence, while AoI records the corresponding freshness cost. The delayed response and incomplete contraction after a change are finite-history effects. This experiment therefore verifies causal adaptation and exposes tracking cost; it is not used to claim instantaneous dominance.

<figure id="fig:dynamic" data-latex-placement="t">
<embed src="../figures/fig14_dynamic_e1_e6_adaptation.pdf" style="width:96.0%" />
<figcaption>Causal response to sequential E1--E6 residual conditions: packet interruption, full-pair AoI, and selected data-frame length. Curves are five-cycle centered means for visualization.</figcaption>
</figure>

## Discussion

The evidence closes the broadcast design at four levels. The receiver-window equation defines what must not overlap; empirical transition costs convert observations into variable slots; bounded order evaluation exploits directed asymmetry when it exists; and completed-transaction, AoI, conflict, and interruption metrics reveal both reliability gain and freshness cost. The scale and six-condition matrices establish external behavior, while ablation and exact-solver checks assign the observed gains to specific modules.

The limits are equally explicit. Small formations do not justify the additional adaptation cost, E6 can favor a less conservative Gaussian scheduler in completed throughput, and online quantiles react only after sufficient settled observations. These boundaries motivate change detection and adaptive forgetting, but they do not alter the present contribution: receiver-window-calibrated variable-slot broadcast with condition-dependent cyclic-order evaluation.

# Conclusion {#sec:conclusion}

This paper studied periodic one-hop all-member broadcast in mobile UUV formations and presented RDVS-MAC. Its empirical receiver-window transition costs allocate variable slots without a fixed residual law, and the same directed costs evaluate a bounded set of cyclic orders with a control-aware wrap condition.

WOA--Bellhop-informed packet experiments show that RDVS provides the strongest completed-broadcast throughput from 15 to 30 nodes under skewed late multipath while maintaining low conflict and interruption. Variable slots and receive-window modeling provide the general protection; residual-aware order produces material frame reduction only in directionally asymmetric E4 and E6 conditions. The E6 throughput boundary and the dynamic tracking lag delimit the useful operating region and motivate adaptive memory control in subsequent work.

::::::::::::::::::::::::::::::::::::::::: {#refs .references .csl-bib-body .hanging-indent}
::: {#ref-abramson1970aloha .csl-entry}
Abramson, Norman. 1970. "The ALOHA System---Another Alternative for Computer Communications." *Proc. Fall Joint Computer Conference*, 281--85. <https://doi.org/10.1145/1478462.1478502>.
:::

::: {#ref-akyildiz2005challenges .csl-entry}
Akyildiz, Ian F., Dario Pompili, and Tommaso Melodia. 2005. "Underwater Acoustic Sensor Networks: Research Challenges." *Ad Hoc Networks* 3 (3): 257--79. <https://doi.org/10.1016/j.adhoc.2005.01.004>.
:::

::: {#ref-boyer2024salinity .csl-entry}
[Boyer, Timothy P. et al.]{.nocase} 2024. *World Ocean Atlas 2023, Volume 2: Salinity*. NOAA Atlas NESDIS 90. <https://doi.org/10.25921/z356-n111>.
:::

::: {#ref-brueninghaus2005link .csl-entry}
Brueninghaus, K., D. Astely, T. Salzer, et al. 2005. "Link Performance Models for System Level Simulations of Broadband Radio Access Systems." *Proc. IEEE PIMRC* 4: 2306--11. <https://doi.org/10.1109/PIMRC.2005.1651855>.
:::

::: {#ref-burrowes2013adaptive .csl-entry}
Burrowes, Graham E., Jeremy Brown, and Jamil Y. Khan. 2013. "Adaptive Space Time-Time Division Multiple Access Protocol for an Underwater Swarm of AUVs." *Proc. MTS/IEEE OCEANS Bergen*, 1--10. <https://doi.org/10.1109/OCEANS-Bergen.2013.6608031>.
:::

::: {#ref-casari2011protocol .csl-entry}
Casari, Paolo, and Michele Zorzi. 2011. "Protocol Design Issues in Underwater Acoustic Networks." *Computer Communications* 34 (17): 2013--25. <https://doi.org/10.1016/j.comcom.2011.06.008>.
:::

::: {#ref-chirdchoo2007aloha .csl-entry}
Chirdchoo, N., W.-S. Soh, and K. C. Chua. 2007. "Aloha-Based MAC Protocols with Collision Avoidance for Underwater Acoustic Networks." *Proc. IEEE INFOCOM*, 2271--75. <https://doi.org/10.1109/INFCOM.2007.263>.
:::

::: {#ref-chitre2008advances .csl-entry}
Chitre, Mandar, Shiraz Shahabudeen, and Milica Stojanovic. 2008. "Underwater Acoustic Communications and Networking: Recent Advances and Future Challenges." *Marine Technology Society Journal* 42 (1): 103--16. <https://doi.org/10.4031/002533208786861263>.
:::

::: {#ref-connor2021swarm .csl-entry}
Connor, James, Benjamin Champion, and Matthew A. Joordens. 2021. "Current Algorithms, Communication Methods and Designs for Underwater Swarm Robotics: A Review." *IEEE Sensors Journal* 21 (1): 153--69. <https://doi.org/10.1109/JSEN.2020.3013265>.
:::

::: {#ref-diamant2011spatial .csl-entry}
Diamant, Roee, and Lutz Lampe. 2011. "Spatial Reuse Time-Division Multiple Access for Broadcast Ad Hoc Underwater Acoustic Communication Networks." *IEEE Journal of Oceanic Engineering* 36 (2): 172--85. <https://doi.org/10.1109/JOE.2011.2107950>.
:::

::: {#ref-diamant2014robust .csl-entry}
Diamant, Roee, Gholam N. Shirazi, and Lutz Lampe. 2014. "Robust Spatial Reuse Scheduling in Underwater Acoustic Communication Networks." *IEEE Journal of Oceanic Engineering* 39 (1): 32--46. <https://doi.org/10.1109/JOE.2013.2239812>.
:::

::: {#ref-domingo2008models .csl-entry}
Domingo, Mari Carmen. 2008. "Overview of Channel Models for Underwater Wireless Communication Networks." *Physical Communication* 1 (3): 163--82. <https://doi.org/10.1016/j.phycom.2008.09.001>.
:::

::: {#ref-guo2025asmac .csl-entry}
Guo, Jian, Song Song, J. Liu, M. Pan, Jun-Hong Cui, and Guangjie Han. 2025. "AS-MAC: An Adaptive Scheduling MAC Protocol for Reducing the End-to-End Delay in AUV-Assisted Underwater Acoustic Networks." *IEEE Transactions on Mobile Computing* 24 (2): 1197--211. <https://doi.org/10.1109/TMC.2024.3475428>.
:::

::: {#ref-heidemann2012advances .csl-entry}
Heidemann, John, Milica Stojanovic, and Michele Zorzi. 2012. "Underwater Sensor Networks: Applications, Advances and Challenges." *Philosophical Transactions of the Royal Society A* 370 (1958): 158--75. <https://doi.org/10.1098/rsta.2011.0214>.
:::

::: {#ref-jiang2018survey .csl-entry}
Jiang, Shouyi. 2018. "State-of-the-Art Medium Access Control (MAC) Protocols for Underwater Acoustic Networks: A Survey Based on a MAC Reference Model." *IEEE Communications Surveys & Tutorials* 20 (1): 96--131. <https://doi.org/10.1109/COMST.2017.2768802>.
:::

::: {#ref-kaul2012aoi .csl-entry}
Kaul, Sanjit, Roy Yates, and Marco Gruteser. 2012. "Real-Time Status: How Often Should One Update?" *Proc. IEEE INFOCOM*, 2731--35. <https://doi.org/10.1109/INFCOM.2012.6195689>.
:::

::: {#ref-kilfoyle2000telemetry .csl-entry}
Kilfoyle, Daniel B., and Arthur B. Baggeroer. 2000. "The State of the Art in Underwater Acoustic Telemetry." *IEEE Journal of Oceanic Engineering* 25 (1): 4--27. <https://doi.org/10.1109/48.820733>.
:::

::: {#ref-liu2016localization .csl-entry}
Liu, J., Z. Wang, Jun-Hong Cui, S. Zhou, and B. Yang. 2016. "A Joint Time Synchronization and Localization Design for Mobile Underwater Sensor Networks." *IEEE Transactions on Mobile Computing* 15 (3): 530--43. <https://doi.org/10.1109/TMC.2015.2410777>.
:::

::: {#ref-liu2021packet .csl-entry}
Liu, Meng, Xiang Zhuo, Yiyin Wei, Y. Wu, and Fengzhong Qu. 2021. "Packet-Level Slot Scheduling MAC Protocol in Underwater Acoustic Sensor Networks." *IEEE Internet of Things Journal* 8 (11): 8990--9004. <https://doi.org/10.1109/JIOT.2021.3056052>.
:::

::: {#ref-liu2023abmac .csl-entry}
Liu, Meng, Xiang Zhuo, Yifan Yuan, et al. 2023. "Adaptive Scheduling MAC Protocol in Underwater Acoustic Broadcast Communications for AUV Formation." *IEEE Internet of Things Journal* 10 (8): 6887--901. <https://doi.org/10.1109/JIOT.2022.3227265>.
:::

::: {#ref-lmai2017supertdma .csl-entry}
Lmai, Salma, Mandar Chitre, Christophe Laot, and Sebastien Houcke. 2017. "Throughput-Efficient Super-TDMA MAC Transmission Schedules in Ad Hoc Linear Underwater Acoustic Networks." *IEEE Journal of Oceanic Engineering* 42 (1): 156--74. <https://doi.org/10.1109/JOE.2016.2537659>.
:::

::: {#ref-mishonov2024temperature .csl-entry}
[Mishonov, Alexey V. et al.]{.nocase} 2024. *World Ocean Atlas 2023, Volume 1: Temperature*. NOAA Atlas NESDIS 89. <https://doi.org/10.25921/54bh-1613>.
:::

::: {#ref-molins2006fama .csl-entry}
Molins, Marcal, and Milica Stojanovic. 2006. "Slotted FAMA: A MAC Protocol for Underwater Acoustic Networks." *Proc. OCEANS Asia Pacific*, 1--7. <https://doi.org/10.1109/OCEANSAP.2006.4393832>.
:::

::: {#ref-ng2008macau .csl-entry}
Ng, Hai-Heng, Wee-Seng Soh, and Mehul Motani. 2008. "MACA-U: A Media Access Protocol for Underwater Acoustic Networks." *Proc. IEEE GLOBECOM*, 1--5. <https://doi.org/10.1109/GLOCOM.2008.ECP.165>.
:::

::: {#ref-noaa2024woa .csl-entry}
NOAA National Centers for Environmental Information. 2024. *World Ocean Atlas 2023*. [Https://www.ncei.noaa.gov/products/world-ocean-atlas](https://www.ncei.noaa.gov/products/world-ocean-atlas){.uri}.
:::

::: {#ref-noh2014dots .csl-entry}
Noh, Youngtae, Uichin Lee, Paul Wang, Brian S. C. Choi, and Mario Gerla. 2014. "DOTS: A Propagation Delay-Aware Opportunistic MAC Protocol for Mobile Underwater Networks." *IEEE Transactions on Mobile Computing* 13 (4): 766--82. <https://doi.org/10.1109/TMC.2013.2297703>.
:::

::: {#ref-partan2007survey .csl-entry}
Partan, Jim, Jim Kurose, and Brian Neil Levine. 2007. "A Survey of Practical Issues in Underwater Networks." *ACM SIGMOBILE Mobile Computing and Communications Review* 11 (4): 23--33. <https://doi.org/10.1145/1347364.1347370>.
:::

::: {#ref-paull2014navigation .csl-entry}
Paull, Liam, Sajad Saeedi, Mae Seto, and Howard Li. 2014. "AUV Navigation and Localization: A Review." *IEEE Journal of Oceanic Engineering* 39 (1): 131--49. <https://doi.org/10.1109/JOE.2013.2278891>.
:::

::: {#ref-peleato2007dacap .csl-entry}
Peleato, Borja, and Milica Stojanovic. 2007. "Distance Aware Collision Avoidance Protocol for Ad-Hoc Underwater Acoustic Sensor Networks." *IEEE Communications Letters* 11 (12): 1025--27. <https://doi.org/10.1109/LCOMM.2007.071160>.
:::

::: {#ref-porter1987bellhop .csl-entry}
Porter, Michael B., and Homer P. Bucker. 1987. "Gaussian Beam Tracing for Computing Ocean Acoustic Fields." *The Journal of the Acoustical Society of America* 82 (4): 1349--59. <https://doi.org/10.1121/1.395269>.
:::

::: {#ref-qiu2020uiot .csl-entry}
Qiu, Tie, Zhaolong Zhao, Tao Zhang, Chen Chen, and C. L. Philip Chen. 2020. "Underwater Internet of Things in Smart Ocean: System Architecture and Open Issues." *IEEE Transactions on Industrial Informatics* 16 (7): 4297--307. <https://doi.org/10.1109/TII.2019.2946618>.
:::

::: {#ref-sozer2000underwater .csl-entry}
Sozer, Ethem M., Milica Stojanovic, and John G. Proakis. 2000. "Underwater Acoustic Networks." *IEEE Journal of Oceanic Engineering* 25 (1): 72--83. <https://doi.org/10.1109/48.820738>.
:::

::: {#ref-stojanovic2009channels .csl-entry}
Stojanovic, Milica, and James Preisig. 2009. "Underwater Acoustic Communication Channels: Propagation Models and Statistical Characterization." *IEEE Communications Magazine* 47 (1): 84--89. <https://doi.org/10.1109/MCOM.2009.4752682>.
:::

::: {#ref-syed2006sync .csl-entry}
Syed, Affan A., and John Heidemann. 2006. "Time Synchronization for High Latency Acoustic Networks." *Proc. IEEE INFOCOM*, 1--12. <https://doi.org/10.1109/INFOCOM.2006.161>.
:::

::: {#ref-yang2021formation .csl-entry}
Yang, Yan, Yiming Xiao, and Tiangao Li. 2021. "A Survey of Autonomous Underwater Vehicle Formation: Performance, Formation Control, and Communication Capability." *IEEE Communications Surveys & Tutorials* 23 (2): 815--41. <https://doi.org/10.1109/COMST.2021.3059998>.
:::

::: {#ref-yates2021aoi .csl-entry}
Yates, Roy D., Yin Sun, D. Richard Brown, Sanjit K. Kaul, Eytan Modiano, and Sennur Ulukus. 2021. "Age of Information: An Introduction and Survey." *IEEE Journal on Selected Areas in Communications* 39 (5): 1183--210. <https://doi.org/10.1109/JSAC.2021.3065072>.
:::

::: {#ref-yu2026nspp .csl-entry}
Yu, Mengqi, Yong Jin, Qian Wei, Chengbing He, and Jing Han. 2026. "A Robust Underwater Scheduled MAC Protocol Against Node Position Perturbation." *IEEE Wireless Communications Letters* 15: 3333--37. <https://doi.org/10.1109/LWC.2026.3697758>.
:::

::: {#ref-zhang2018graph .csl-entry}
Zhang, Rui, Xiuzhen Cheng, X. Cheng, and L. Yang. 2018. "Interference-Free Graph Based TDMA Protocol for Underwater Acoustic Sensor Networks." *IEEE Transactions on Vehicular Technology* 67 (5): 4008--19. <https://doi.org/10.1109/TVT.2017.2778752>.
:::
:::::::::::::::::::::::::::::::::::::::::

[^1]: Manuscript submitted for review.
