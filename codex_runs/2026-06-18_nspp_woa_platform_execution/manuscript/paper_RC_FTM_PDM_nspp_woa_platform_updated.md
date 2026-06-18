# Residual-Calibrated Variable-Slot MAC for Peer-Mobile UUV Acoustic Communication

## Abstract

Peer-mobile unmanned underwater vehicle (UUV) teams rely on periodic acoustic exchange of navigation state, sensing packets, and control information. Scheduled access is attractive because it can coordinate packet timing before transmission, but deterministic schedules become fragile when propagation-delay estimates contain biased, correlated, or bursty residual errors. This paper develops a residual-calibrated variable-slot MAC framework for peer-mobile UUV acoustic communication. The key observation is that receiver-side collision risk depends on the differential residual between conflicting arrivals rather than on independent link errors alone. Each communication cycle evaluates a finite set of reusable variable-slot periodic TDMA frames, where a slot may contain multiple mutually non-conflicting transmission opportunities. A delay-state interface provides residual-centered propagation delays and recent residual samples. These samples construct conflict-pair timing guards, which are embedded into a residual-calibrated frame timing model (RC-FTM). A residual-calibrated packet delay model (RC-PDM) then evaluates packet delivery delay under slot rollover, non-preemptive aggregated transmissions, and an independent control-plane schedule-dissemination overhead. The evaluation combines controlled residual experiments with NS3Factory WOA/Bellhop/NS-3 timing-residual replay. The controlled experiments isolate residual correlation, tail behavior, variable-slot structure, and runtime, while the replay study evaluates same-frame and full-scheduler timing behavior on imported acoustic timing traces. The results support residual-calibrated timing and delay analysis; packet-outcome robustness requires a dedicated packet-level evaluation.

**Index Terms**: Underwater acoustic networks, UUV communication, scheduled MAC, variable-slot TDMA, spatial reuse, propagation-delay residual, packet delay, Bellhop replay.

## I. Introduction

Autonomous underwater vehicle formations, underwater swarm robotics, and the Internet of Underwater Things are increasingly used for ocean observation, inspection, search, and coordinated mission execution [1]-[3]. These systems often operate without stable infrastructure. A small team of mobile UUVs must exchange navigation state, local measurements, and commands through acoustic links whose availability changes over time.

The communication requirement is control-facing. Distributed formation control, cooperative localization, collision avoidance, and mission coordination all depend on repeated state updates. A packet that arrives after a long collision-recovery interval may be less useful than a lower-rate packet that arrives predictably. The medium access control layer therefore has to manage not only throughput, but also update interval, packet delay, and the reliability of receiver-side arrival separation.

Underwater acoustic communication makes this problem difficult. Acoustic networks are constrained by long propagation delay, limited bandwidth, multipath, Doppler spread, sound-speed variation, and environment-dependent channel behavior [4]-[8]. Carrier sensing is weak, handshakes consume long round-trip times, and half-duplex operation creates conflicts that are hard to hide. MAC surveys and practical studies show that propagation delay, packet timing, and channel reuse have to be modeled together in underwater networks [9], [10].

Random access and handshake protocols remain useful under light or irregular traffic. Aloha-based underwater MAC, MACA-U, and Slotted FAMA reduce collisions through collision avoidance, handshaking, or slotted reservation [11]-[13]. In periodic high-load mobile state exchange, however, control-packet overhead and acoustic waiting intervals can dominate the update period. Scheduled MAC and TDMA protocols are therefore a natural starting point because they can allocate transmission opportunities before packets enter the channel.

Mobile underwater networks also motivate variable frame timing. Delay-aware opportunistic scheduling, super-TDMA, adaptive space-time TDMA, two-phase broadcast, multi-AUV broadcast scheduling, and AB-MAC show that propagation delay and topology can be used to shorten schedules, update timing frame by frame, or support mobile AUV information exchange [14]-[19]. Yet nominal geometry and predicted topology do not fully describe the timing error actually experienced by a peer-mobile UUV team. Localization drift, timestamp bias, sound-speed mismatch, NLOS propagation, modem timing uncertainty, and bursty multipath can jointly perturb receiver-side arrivals.

This paper proposes a residual-calibrated variable-slot MAC framework. In each communication cycle, a temporary organizer evaluates candidate reusable variable-slot periodic TDMA frames. Each slot may contain one or more mutually non-conflicting transmission opportunities. Given residual-centered link delays and recent residual samples, the MAC layer constructs differential residual guards, embeds them into RC-FTM, evaluates packet delay through RC-PDM, and executes the selected schedule after a cycle-level control overhead.

The contributions are summarized as follows.

1. A reusable variable-slot peer-mobile MAC frame formulation is developed. Slot reuse is part of the main model: a slot may contain multiple opportunities when the receiver-side conflict graph screens them as mutually non-conflicting.
2. A residual-informed timing guard is derived from receiver-side arrival separation. The guard protects against one-sided interval compression and captures empirical residual covariance without requiring a single Gaussian perturbation model.
3. RC-FTM and RC-PDM are integrated into a closed protocol operation and evaluation loop that accounts for timing feasibility, packet delay, schedule dissemination overhead, and feedback-based residual updates.
4. A two-level evaluation is reported: controlled residual experiments quantify correlation, tail, structure-ablation, and runtime behavior, while NS3Factory WOA/Bellhop/NS-3 timing-residual replay evaluates same-frame and full-scheduler decisions after residual characteristics are established.

The remainder of the paper is organized as follows. Section II reviews related work. Section III presents the system model and protocol operation. Section IV develops residual-calibrated frame timing. Section V presents packet delay, frame selection, and complexity. Section VI evaluates residual characteristics, timing-collision and delay performance, structure ablations, scalability, runtime, and experimental boundaries. Section VII concludes the paper.

## II. Related Work

Underwater MAC design starts from the physical constraints of acoustic communication: long propagation delay, low bandwidth, half-duplex modems, weak carrier sensing, and time-varying channels [4]-[10]. Contention and handshake methods remain important under sparse or irregular traffic. Aloha-based underwater MAC introduces collision-avoidance mechanisms for random access [11], MACA-U adapts RTS/CTS-style handshaking to acoustic networks [12], and Slotted FAMA aligns control and data exchanges to slotted operation [13]. These protocols reduce several collision patterns, but their control exchanges and waiting intervals become expensive when mobile UUVs repeatedly exchange state and command packets. This limitation motivates scheduled access, where transmission opportunities are arranged before packets enter the channel.

Mobile UACNs and AUV formation communication have pushed scheduled access toward topology-aware and variable-slot designs. DOTS uses local propagation-delay maps for mobile opportunistic transmission [14]. Super-TDMA compresses schedules in linear underwater networks [15], adaptive space-time TDMA addresses AUV swarm communication [16], and two-phase broadcast targets underwater broadcast dissemination [17]. Multi-AUV broadcast scheduling further studies topology-dependent acoustic scheduling [18]. AB-MAC is an important reference for mobile AUV formation variable-slot scheduling because it combines frame-by-frame topology update, a control-node mechanism, variable slot lengths, and sequence optimization [19]. These works mainly determine timing from topology, predicted geometry, or nominal propagation delay, with emphasis on schedule compression, broadcast update, or formation information exchange rather than posterior residual information.

Spatial reuse, conflict modeling, and packet-delay accounting form the next layer of scheduled underwater MAC. Interference-free graph-based TDMA uses predicted conflict relations to permit simultaneous non-interfering transmissions [20]. Space-time-coupled MAC and packet-level slot scheduling make transmission time, propagation delay, receiver-side collision, and packet opportunities explicit [21], [22]. Spatial-reuse TDMA, near-far spatial reuse, and robust spatial reuse show that receiver-side interference conditions can allow overlapping transmissions when conflicts are properly modeled [23]-[25]. Graph-coloring AUV-aided collection applies graph constraints to AUV-assisted data collection [26]. AS-MAC is relevant as a sequence-slot and packet-delay modeling study: it shows how scheduling order, slot length, and packet waiting delay interact in AUV-assisted networks [27]. Together, these results indicate that receiver-side conflict, opportunity-level scheduling, spatial reuse, and packet delay accounting must be considered jointly.

Uncertainty-aware scheduled MAC commonly relies on fixed guards, link-level margins, or distributional perturbation models. Fixed guards are simple but conservative. Link-level margins adapt to individual links, yet still treat each link error as a separate object. Robust spatial reuse protects uncertain conflict behavior at the scheduling level [25], and NSPP-MAC embeds Gaussian position perturbation into scheduled underwater MAC for a star-topology sensor network [28]. Real acoustic timing errors, however, can arise from sound-speed mismatch, clock bias, localization drift, multipath, NLOS propagation, and modem timestamp uncertainty. Synchronization, joint synchronization/localization, AUV navigation, underwater localization, and multi-UUV ranging studies can produce nominal propagation delays, clock-bias estimates, link-quality indicators, measurement residuals, and recent residual samples during operation [29]-[33]. These posterior quantities are often used to evaluate estimation accuracy, but they also observe the combined delay error experienced by the network. Existing scheduled underwater MAC studies have established nominal timing, variable-slot scheduling, spatial reuse, and robust guards. How to use posterior delay residuals to adapt timing protection in reusable variable-slot peer-mobile frames remains insufficiently studied.

## III. System Model and Protocol Operation

### A. Rolling Peer-Mobile Communication Cycle

Consider a team of $N$ mobile UUVs. At communication cycle $k$, the directed peer graph is

$$
\mathcal G_k=(\mathcal V,\mathcal E_k),
$$

where $\mathcal V=\{1,\ldots,N\}$ and $\mathcal E_k$ contains feasible directed acoustic links during the current communication interval. The graph is treated as quasi-static only within $[t_{0,k},t_{0,k}+T_k^{\mathrm{int}}]$. At the next cycle, topology, delay state, residual histories, packet sets, and candidate frames are updated.

One UUV may act as a temporary schedule organizer in cycle $k$. The organizer collects delay-state summaries, evaluates candidate frames, selects a schedule, and initiates schedule dissemination before data transmission. This is a control-plane role for the current cycle, not a fixed sink. Organizer selection may depend on mission role, connectivity, residual energy, previous-cycle state, or a mission controller.

The packet set is

$$
\mathcal P_k=
\mathcal P_k^{\mathrm{state}}
\cup
\mathcal P_k^{\mathrm{meas}}
\cup
\mathcal P_k^{\mathrm{cmd}},
$$

where state packets support navigation or formation control, measurement packets support sensing or ranging, and command packets carry mission-control information. The selected data-frame schedule is disseminated by the control plane before the data frame starts. Its overhead is represented by $T_{\mathrm{ctrl},k}$ and is not modeled as a packet routed through the current data frame.

The resulting update interval is

$$
U_k=T_{\mathrm{ctrl},k}+F_{\pi_k^\star},
$$

where $F_{\pi_k^\star}$ is the length of the selected data frame. $T_{\mathrm{ctrl},k}$ can be estimated from the control message length, control-channel rate, propagation delay, and the reliability mechanism used for schedule broadcast. It is independent of the current data-frame execution.

### B. Candidate Reusable Variable-Slot Periodic Frame

The organizer evaluates a finite candidate set

$$
\Pi_k=\{\pi_k^{(1)},\pi_k^{(2)},\ldots,\pi_k^{(B)}\}.
$$

A candidate reusable variable-slot periodic TDMA frame is

$$
\pi=(\mathcal O_1,\mathcal O_2,\ldots,\mathcal O_M),
$$

where $\mathcal O_m$ is the set of transmission opportunities assigned to the $m$-th variable-length slot. A slot may contain one opportunity or multiple mutually non-conflicting opportunities. This slot reuse is part of the main frame model.

Each opportunity is

$$
o=(e_o,\mathcal B_o,L_o,T_o^{\mathrm{tx}}),
$$

where $e_o=(i,j)$ is a directed acoustic link, $\mathcal B_o\subseteq\mathcal P_k$ is the packet set carried by the opportunity, $L_o$ is the aggregated payload length, and $T_o^{\mathrm{tx}}$ is the transmission duration. Let $m(o)$ denote the slot index of opportunity $o$.

The same-slot reuse condition is

$$
(o,u)\notin\mathcal C_k^\pi,
\quad
\forall o,u\in\mathcal O_m,\ o\ne u.
$$

Thus, two opportunities can share a slot only if the conflict graph screens them as non-conflicting. If the conflict graph misses a same-receiver, interference-domain, or half-duplex conflict, reuse may be unsafe. This assumption is evaluated through conflict-graph ablations.

### C. Payload, Delay State, and Conflict Graph

Payload aggregation is modeled as

$$
L_o=L_{\mathrm{hdr}}+\sum_{p\in\mathcal B_o}L_p,
$$

$$
T_o^{\mathrm{tx}}=T_{\mathrm{pre}}+\frac{L_o}{R},
$$

where $L_{\mathrm{hdr}}$ is header length, $T_{\mathrm{pre}}$ is preamble or acquisition time, and $R$ is acoustic data rate. A non-preemptive aggregation assumption is used: all packets in an opportunity are available for reception or forwarding only after the entire aggregated transmission is complete.

For packet $p$,

$$
p=(s_p,d_p,g_p,L_p,w_p,\mathcal H_p),
$$

where $s_p$ and $d_p$ are the source and destination, $g_p$ is generation time, $L_p$ is payload size, $w_p\ge0$ is a mission weight, and

$$
\mathcal H_p=(o_{p,1},o_{p,2},\ldots,o_{p,h_p})
$$

is the opportunity chain used by packet $p$ in a candidate frame.

For each candidate link $e\in\mathcal E_k$, the MAC layer receives

$$
\mathcal I_{e,k}
=
(\hat d_{e,k}, r_{e,k-L:k-1}, \bar r_{e,k}, \tilde d_{e,k}, p^{link}_{e,k}, \nu_{e,k}).
$$

Here $\hat d_{e,k}$ is the scheduler-side nominal propagation delay, $r_{e,k-L:k-1}$ is a window of past delay-prediction residuals, $\bar r_{e,k}$ is the residual center, $p^{link}_{e,k}$ is an optional link-quality score, and $\nu_{e,k}$ is an optional NLOS or bias indicator.

Scheduled underwater MAC already relies on nominal link delays. In a mobile underwater network, these nominal values are inevitably imperfect, and previous acoustic timing events reveal their prediction errors. Such timing events may come from timestamped packet receptions, ranging exchanges, synchronization updates, or localization-assisted measurements. This paper does not require a specific localization or synchronization algorithm. It only assumes that, before cycle $k$, the scheduler has access to past residuals

$$
r_{e,t}=\breve d_{e,t}-\hat d_{e,t},\quad t<k,
$$

where $\breve d_{e,t}$ is the delay observation obtained after an acoustic timing event and $\hat d_{e,t}$ is the scheduler-side nominal delay used at that time. The current-cycle scheduler uses only these historical residuals to form the residual-centered delay and the conflict-pair guard. The residual-centered delay is

$$
\tilde d_{e,k}=\hat d_{e,k}+\bar r_{e,k}.
$$

For candidate frame $\pi$, the ordered opportunity conflict graph is

$$
\mathcal C_k^\pi
\subseteq
\{(o,u):o,u\in\cup_{m=1}^M\mathcal O_m,\ o\ne u\}.
$$

It is decomposed as

$$
\mathcal C_k^\pi
=
\mathcal C_{k,\mathrm{rx}}^\pi
\cup
\mathcal C_{k,\mathrm{int}}^\pi
\cup
\mathcal C_{k,\mathrm{hd}}^\pi,
$$

where $\mathcal C_{k,\mathrm{rx}}^\pi$ captures same-receiver collisions, $\mathcal C_{k,\mathrm{int}}^\pi$ captures interference-domain conflicts, and $\mathcal C_{k,\mathrm{hd}}^\pi$ captures half-duplex conflicts.

### D. Protocol Operation

The protocol operates once per communication cycle. In the update phase, UUVs exchange or collect topology state, pending packet information, link-quality summaries, delay-state records, and residual windows. The organizer obtains $\mathcal G_k$, $\mathcal P_k$, and $\{\mathcal I_{e,k}\}$.

The candidate-frame generation phase produces $\Pi_k$. Mission-specific generators can be used, but a reproducible default generator is used for evaluation. It constructs a receiver-side conflict graph over candidate opportunities, applies greedy graph coloring to form reusable slot groups, orders slot groups by traffic priority and packet-deadline slack, perturbs the previous selected frame by splitting, merging, swapping, or shifting slot groups, and uses bounded enumeration as an oracle or reference for small teams such as $N=4$ or $N=6$.

The guard construction phase computes $q_{ou,k}$ for each ordered cross-slot conflict pair. The timing phase solves RC-FTM for each candidate frame and rejects infeasible frames. The packet-delay evaluation phase applies RC-PDM to compute packet delays, infeasible packet sets, update intervals, and objective values.

After frame selection, the control plane disseminates the selected schedule and consumes $T_{\mathrm{ctrl},k}$. The data frame then starts at

$$
t_k^{\mathrm{data}}=t_{0,k}+T_{\mathrm{ctrl},k}.
$$

The communication phase executes the selected periodic variable-slot frame, and the feedback phase updates residual windows and link-state records from successful receptions, missed receptions, and timestamp residuals.

**Algorithm 1: Residual-Calibrated Variable-Slot MAC Operation**

**Input:** $\mathcal G_k$, $\mathcal P_k$, delay-state records $\{\mathcal I_{e,k}\}$, previous frame $\pi_{k-1}^\star$, conflict-graph rule, residual window length $L$, guard parameters $\gamma,\rho,q_{\min}$, processing time $T_{\mathrm{proc}}$, and control overhead $T_{\mathrm{ctrl},k}$.

**Output:** selected frame $\pi_k^\star$, timing $\{s_m^\star\}$, frame length $F_{\pi_k^\star}^\star$, packet-delay estimates, update interval, and feedback records.

1. Update topology, delay-state records, residual windows, and pending packets.
2. Generate $\Pi_k$ by conflict-graph coloring, traffic-priority ordering, previous-frame perturbation, and optional small-scale enumeration.
3. For each $\pi\in\Pi_k$, verify same-slot non-conflict conditions.
4. For each ordered cross-slot conflict pair, compute the differential residual guard $q_{ou,k}$.
5. Solve RC-FTM for $\pi$ to obtain $\{s_m\}$ and $F_\pi$; reject infeasible frames.
6. Evaluate packet delays and $U_k=T_{\mathrm{ctrl},k}+F_\pi$ through RC-PDM.
7. Select the minimum-objective feasible frame.
8. Disseminate the selected schedule through the control plane and execute the data frame after $T_{\mathrm{ctrl},k}$.
9. Update residual windows and link-state records from reception feedback.

Routing, packet assignment, and organizer selection are inputs. They may be produced by a mission planner, a routing layer, or the default candidate generator. The contribution is the residual-calibrated timing and packet-delay evaluation layer that turns a candidate frame into a feasible timed schedule and a packet-delay estimate.

## IV. Residual-Calibrated Frame Timing

### A. Arrival Separation and Residual Compression

Consider two conflicting opportunities $o\in\mathcal O_m$ and $u\in\mathcal O_n$ with $m\ne n$. Let the realized propagation delay on link $e$ during a future transmission be

$$
d_{e,k}^{\mathrm{real}}=\tilde d_{e,k}+\xi_{e,k},
$$

where $\xi_{e,k}$ is the unobserved residual after centering by $\bar r_{e,k}$. This quantity is used for timing-risk analysis; it is not an online input to the scheduler. If $o$ is followed by $u$ in the cyclic frame order, the receiver-side arrival interval after the transmission of $o$ completes is

$$
a_u-a_o-T_o^{\mathrm{tx}}
=
\Delta s_{mn}
+
\tilde d_{e_u,k}
-
\tilde d_{e_o,k}
-
T_o^{\mathrm{tx}}
+
(\xi_{e_u,k}-\xi_{e_o,k}).
$$

The interval is compressed when $\xi_{e_o,k}-\xi_{e_u,k}$ is large and positive. A guard should therefore protect the differential residual of the ordered conflict pair. If two link residuals move together, independent link margins can be overly conservative. If they move in opposite directions, link-level margins can still miss the receiver-side interval compression.

### B. Guard Construction

For ordered conflict pair $(o,u)$, define the shared residual window

$$
\mathcal W_{ou,k}
=
\{\tau:k-L\le \tau\le k-1,\ r_{e_o,\tau}\ \mathrm{and}\ r_{e_u,\tau}\ \mathrm{available}\}.
$$

The centered differential residual is

$$
z_{ou,\tau}
=
(r_{e_o,\tau}-\bar r_{e_o,k})
-
(r_{e_u,\tau}-\bar r_{e_u,k}).
$$

The max-tail estimator is used as the default conservative implementation:

$$
q_{ou,k}^{\mathrm{tail}}
=
\gamma
\max_{\tau\in\mathcal W_{ou,k}}
[z_{ou,\tau}]_+,
$$

where $\gamma\ge1$ is an inflation factor. Percentile-tail and hybrid-tail variants are included only in the ablation study to examine the robustness-overhead tradeoff:

$$
q_{ou,k}^{\mathrm{tail},p}
=
\gamma Q_\alpha(\{[z_{ou,\tau}]_+:\tau\in\mathcal W_{ou,k}\}),
$$

$$
q_{ou,k}^{\mathrm{tail,hyb}}
=
\gamma\max
\left\{
Q_\alpha(\{[z_{ou,\tau}]_+\}),
\eta\max_{\tau\in\mathcal W_{ou,k}}[z_{ou,\tau}]_+
\right\}.
$$

Here $\alpha\in\{0.90,0.95,0.99\}$ and $0\le\eta\le1$ in the ablation settings.

When two conflicting opportunities are evaluated, the scheduler computes the empirical differential spread from their aligned residual histories. Let $S_{e_o e_o,k}$, $S_{e_u e_u,k}$, and $S_{e_o e_u,k}$ be empirical covariance estimates from the shared residual window. For $|\mathcal W_{ou,k}|\ge2$,

$$
S_{e_o e_u,k}
=
\frac{1}{|\mathcal W_{ou,k}|-1}
\sum_{\tau\in\mathcal W_{ou,k}}
(r_{e_o,\tau}-\bar r_{e_o,k})
(r_{e_u,\tau}-\bar r_{e_u,k}).
$$

The differential residual variance is

$$
s_{ou,k}^2
=
S_{e_o e_o,k}
+
S_{e_u e_u,k}
-
2S_{e_o e_u,k}.
$$

The covariance component is

$$
q_{ou,k}^{\mathrm{cov}}=\rho s_{ou,k},
$$

where $\rho\ge0$ controls dispersion sensitivity. Positive residual correlation reduces the differential scale through the $-2S_{e_o e_u,k}$ term, while weak or negative correlation increases protection.

If the shared window is too short, non-finite, or fails a positive-semidefinite check after numerical clipping, the implementation falls back to a logged conservative rule. A simple fallback is

$$
q_{ou,k}^{\mathrm{fb}}
=
q_{\min}
+
\gamma
\left(
\max_{\tau}[r_{e_o,\tau}-\bar r_{e_o,k}]_+
+
\max_{\tau}[\bar r_{e_u,k}-r_{e_u,\tau}]_+
\right),
$$

using available per-link windows. The final ordered guard is

$$
q_{ou,k}
=
q_{\min}
+
\max\{q_{ou,k}^{\mathrm{tail}},q_{ou,k}^{\mathrm{cov}}\},
$$

or $q_{ou,k}^{\mathrm{fb}}$ when the fallback is triggered. Here $q_{\min}$ covers modem processing jitter, timestamp quantization, and unmodeled low-level timing uncertainty. The guard is empirical. It is not a distribution-free certificate for all future residual realizations; it protects the timing relation most directly tied to receiver-side collision.

### C. Variable Slot Timing and Cyclic Conflicts

For candidate frame $\pi=(\mathcal O_1,\ldots,\mathcal O_M)$, define slot starts

$$
s_1=0,\quad s_2,\ldots,s_M,
$$

and frame length $F_\pi$. The monotonic timing condition is

$$
0=s_1<s_2<\cdots<s_M<F_\pi.
$$

Slot durations are

$$
\tau_m=s_{m+1}-s_m,\quad m=1,\ldots,M-1,
$$

$$
\tau_M=F_\pi-s_M.
$$

The cyclic interval from slot $m$ to slot $n$ is

$$
\Delta s_{mn}
=
\begin{cases}
s_n-s_m, & n>m,\\
F_\pi-s_m+s_n, & n\le m.
\end{cases}
$$

This definition covers both within-frame ordering and boundary ordering from slot $M$ to the next repetition of slot $1$.

Each slot must be long enough for the longest non-preemptive transmission assigned to that slot:

$$
s_{m+1}-s_m
\ge
\max_{o\in\mathcal O_m}T_o^{\mathrm{tx}},
\quad m=1,\ldots,M-1,
$$

$$
F_\pi-s_M
\ge
\max_{o\in\mathcal O_M}T_o^{\mathrm{tx}}.
$$

Multiple same-slot opportunities may transmit concurrently only because they are screened as mutually non-conflicting. They are not separated by RC-FTM timing constraints.

For each unordered cross-slot conflict pair $\{o,u\}$ with $m(o)\ne m(u)$, RC-FTM generates ordered cyclic constraints in both directions unless one direction is removed by a specific physical or construction rule. For direction $o\rightarrow u$,

$$
\Delta s_{m(o)m(u)}
+
\tilde d_{e_u,k}
-
\tilde d_{e_o,k}
\ge
T_o^{\mathrm{tx}}
+
q_{ou,k}.
$$

For direction $u\rightarrow o$,

$$
\Delta s_{m(u)m(o)}
+
\tilde d_{e_o,k}
-
\tilde d_{e_u,k}
\ge
T_u^{\mathrm{tx}}
+
q_{uo,k}.
$$

The two constraints protect the two cyclic arrival orders. They also prevent a schedule from being feasible only inside one frame while producing collisions across the frame boundary.

### D. RC-FTM Optimization

Given a candidate frame, RC-FTM solves

$$
\begin{aligned}
\min_{\{s_m\},F_\pi}\quad & F_\pi\\
\mathrm{s.t.}\quad
&0=s_1<s_2<\cdots<s_M<F_\pi,\\
&\mathrm{slot\ duration\ constraints},\\
&\mathrm{ordered\ cyclic\ conflict\ constraints},\\
&F_\pi\le T_k^{\mathrm{int}}\quad \mathrm{if\ an\ interval\ bound\ is\ imposed}.
\end{aligned}
$$

For a fixed candidate frame, this is a linear timing feasibility or optimization problem over $\{s_m\}$ and $F_\pi$. It can be solved as a compact linear program or as a system of difference constraints with a frame-length variable. Large joint scheduling formulations are not required for this timing layer.

## V. Packet Delay, Frame Selection, and Complexity

### A. RC-PDM

For packet $p$ with opportunity chain

$$
\mathcal H_p=(o_{p,1},o_{p,2},\ldots,o_{p,h_p}),
$$

let $o_{p,\ell}\in\mathcal O_{m(p,\ell)}$. The start time of slot $m(p,\ell)$ in repetition $c$ is

$$
t_k^{\mathrm{data}}+cF_\pi+s_{m(p,\ell)},
$$

where $t_k^{\mathrm{data}}=t_{0,k}+T_{\mathrm{ctrl},k}$.

Initialize

$$
A_{p,0}=g_p.
$$

The transmission start time of hop $\ell$ is

$$
S_{p,\ell}
=
\min_{c\in\mathbb Z_{\ge 0}}
\left\{
t_k^{\mathrm{data}}+cF_\pi+s_{m(p,\ell)}
:
t_k^{\mathrm{data}}+cF_\pi+s_{m(p,\ell)}
\ge
A_{p,\ell-1}+T_{\mathrm{proc}}
\right\}.
$$

The arrival time is

$$
A_{p,\ell}
=
S_{p,\ell}
+
T_{o_{p,\ell}}^{\mathrm{tx}}
+
\tilde d_{e_{p,\ell},k}.
$$

The packet delay is

$$
D_p=A_{p,h_p}-g_p.
$$

The non-preemptive aggregation assumption applies here as well. If $p$ is carried in an aggregated opportunity, it becomes available for the next hop only after the full aggregated opportunity has completed. RC-PDM does not model internal packet ordering within the aggregate.

### B. Frame Selection

The default packet-delay objective is

$$
J(\pi)
=
\sum_{p\in\mathcal P_k}w_pD_p
+
\lambda_{\max}\max_{p\in\mathcal P_k}D_p.
$$

The update-interval-aware objective is

$$
J_U(\pi)
=
J(\pi)
+
\lambda_U\left(T_{\mathrm{ctrl},k}+F_\pi\right).
$$

The selected frame is

$$
\pi_k^\star
=
\arg\min_{\pi\in\Pi_k^{\mathrm{feas}}}J_U(\pi),
$$

where $\Pi_k^{\mathrm{feas}}$ contains candidate frames that satisfy same-slot screening, RC-FTM timing constraints, packet precedence, and the control-overhead requirement. If update interval is reported only as a metric, $\lambda_U$ may be set to zero while $U_k=T_{\mathrm{ctrl},k}+F_{\pi_k^\star}$ is still reported.

### C. Complexity

Residual-center computation costs $O(|\mathcal E_k|L)$. Guard construction costs $O(|\mathcal C_k^\pi|L)$ per candidate frame. For a frame with $M$ slots, RC-FTM has $M-1$ free slot-start variables plus $F_\pi$ and linear duration/conflict constraints. RC-PDM costs $O(H_k)$, where

$$
H_k=\sum_{p\in\mathcal P_k}h_p.
$$

For $B=|\Pi_k|$, the evaluation cost is

$$
O\left(
|\mathcal E_k|L
+
B(|\mathcal C_k^\pi|L+\mathrm{LP}_\pi+H_k)
\right),
$$

where $\mathrm{LP}_\pi$ is the cost of solving the compact RC-FTM timing problem for candidate $\pi$. Candidate generation is reported separately because it may be replaced by mission-specific heuristics or adaptive policies. For small peer-mobile UUV teams, the default generator remains practical because graph coloring, previous-frame perturbation, and bounded enumeration operate on a small opportunity set.

## VI. Performance Evaluation

### A. Experimental Setup

The evaluation now uses four evidence groups. First, controlled residual experiments isolate timing behavior under zero, independent Gaussian, positive-correlation, negative-correlation, bursty, single-outlier, and heavy-tailed residual regimes. Second, NS3Factory WOA/Bellhop/NS-3 timing replay imports acoustic residual traces and compares same-frame and full-scheduler decisions. Third, matched timing baselines instantiate AS-MAC-like sequence-slot timing, AB-MAC-like deterministic variable-slot timing, and an NSPP-like Gaussian sigma guard under the same residual traces, topology classes, candidate count, traffic load, and residual window as RC-MAC. Fourth, a WOA robustness runner audits external WOA/Bellhop/NS-3 assets and executes the maximum available timing replay matrix.

The final original six figures are reproduced in both the existing SVG generator and the new matplotlib generator. The recommended manuscript source for style control is the matplotlib output in `experiments/rc_mac_closed_loop/results/paper_figures_final_tmc_mpl/`, while the legacy SVG output remains a reproducibility reference. The matched-baseline and WOA figures are generated in `experiments/rc_mac_closed_loop/results/paper_figures_baseline_woa/`. Every figure has an accompanying source CSV.

### B. Residual Characteristics

Fig. 2 reports residual characteristics before MAC performance evaluation. The imported NS3Factory timing replay contains WOA/Bellhop/NS-3 residual traces and acoustic metadata. Across aligned, seasonal, spatial, and compound labels, the replay residual 95th-percentile magnitude is around 2.61 ms, with NLOS fractions and ray-delay-spread statistics recorded separately. These labels are useful for timing-replay grouping, but they are not by themselves a complete WOA robustness matrix.

![Fig. 2](../../../experiments/rc_mac_closed_loop/results/paper_figures_final_tmc_mpl/fig2_residual_characteristics.svg)

**Fig. 2.** Residual characteristics before MAC performance evaluation. Panel (a) reports NS3Factory timing-replay residual tails by mismatch label; panel (b) reports controlled differential-residual tails for representative residual models.

The controlled residual counterpart shows why marginal residual spread is not enough. Positive correlation can produce high pairwise residual correlation but smaller differential tails, while heavy-tailed residuals produce the largest differential-residual 95th percentile. The timing guard therefore uses differential residual compression at receiver-side conflict pairs rather than a single independent link-error margin.

### C. Timing-Collision and Delay Performance

Fig. 3 reports the controlled residual collision-delay tradeoff after averaging over independent Gaussian, positive-correlation, bursty-positive, and heavy-tailed regimes. Nominal variable-slot scheduling remains collision-prone because it does not protect differential residual compression. Fixed and link-level guards reduce collisions more aggressively, but pay delay and frame-length cost. Full RC-MAC occupies the intended middle of this tradeoff by lowering timing collisions without taking the systematic delay penalty of an oversized fixed guard.

![Fig. 3](../../../experiments/rc_mac_closed_loop/results/paper_figures_final_tmc_mpl/fig3_collision_delay_tradeoff.svg)

**Fig. 3.** Collision-delay tradeoff under controlled residuals. Values are averaged over independent Gaussian, positive-correlation, bursty-positive, and heavy-tailed residual regimes.

In the controlled full-scheduler experiment with medium traffic, candidate count 8, and residual window 5, Nominal scheduling has mean timing-collision rate 20.15%, while Full RC-MAC reduces it to 2.21%. Fixed guard has a lower mean timing-collision rate, 0.43%, but increases delay and frame length relative to Full RC-MAC. Covariance-only protection is not universally sufficient because it raises mean timing-collision rate relative to Full RC-MAC under the controlled residual mix.

Fig. 4 moves from controlled residuals to NS3Factory timing replay. In the current replay implementation, same-frame and full-scheduler modes are evaluated as separate rows, but timing-collision checking uses the same residual compression and guard adequacy calculation before the full-scheduler frame-length factor is applied. Thus the two modes can have identical timing-collision values while packet delay and frame length differ. This is not CSV reuse, but it is a modeling boundary: Fig. 4 supports guard adequacy and delay comparison under imported timing residuals, not packet-outcome robustness.

![Fig. 4](../../../experiments/rc_mac_closed_loop/results/paper_figures_final_tmc_mpl/fig4_ns3_scheduler_comparison.svg)

**Fig. 4.** NS3Factory timing-replay scheduler comparison. Same-frame and full-scheduler modes are separated for timing-collision and packet-delay metrics.

### D. Matched Timing Baselines

Fig. 7 adds an AS-MAC-like sequence-slot baseline under matched chain and bidirectional timing inputs. This baseline models deterministic sequence-slot waiting delay and optional fixed, link-level, or RC-style guard extensions. It is not a reproduction of the full AS-MAC protocol. Averaged over four residual regimes in full-scheduler mode, ASSeq-Nominal has 22.697% timing-collision rate and 3.8777 s mean delay. ASSeq-Fixed reduces collision to 0.328% with 3.5307 s delay. ASSeq-RCGuard and Full RC-MAC restricted use the same RC-style guard and therefore have the same timing-collision rate, 2.057%, but Full RC-MAC restricted avoids the extra sequence-slot waiting delay and reduces mean delay from 3.3569 s to 2.8069 s.

![Fig. 7](../../../experiments/rc_mac_closed_loop/results/paper_figures_baseline_woa/fig_baseline_native_as_chain.svg)

**Fig. 7.** AS-MAC-like sequence-slot timing baseline under matched chain inputs. The comparison is against an ASSeq-like timing model, not full AS-MAC.

Fig. 8 adds an AB-MAC-like deterministic adaptive variable-slot baseline under local-cluster/mobile-formation timing inputs. It updates variable slot timing from topology and cycle state, but does not use empirical differential residual history except in the RC-guard extension. ABVar-Nominal has 23.828% timing-collision rate and 4.4548 s mean delay. ABVar-Fixed lowers collision to 0.378% with 4.1355 s delay. ABVar-RCGuard and Full RC-MAC restricted again have matched timing-collision rate, 2.670%, while the deterministic variable-slot model and the RC-MAC restricted model differ in delay and frame accounting.

![Fig. 8](../../../experiments/rc_mac_closed_loop/results/paper_figures_baseline_woa/fig_baseline_native_ab_formation.svg)

**Fig. 8.** AB-MAC-like deterministic adaptive variable-slot timing baseline under matched formation inputs. The comparison is against an ABVar-like timing model, not full AB-MAC.

Fig. 9 compares common schemes across chain, mesh, and local-cluster settings. Under matched full-scheduler inputs, Nominal has 24.034% mean timing-collision rate. Fixed, Link-level, Gaussian-2sigma, and Full RC-MAC have 0.413%, 0.976%, 1.345%, and 2.547% mean timing-collision rates, respectively. Their mean delays are 3.0829 s, 3.0598 s, 2.9559 s, and 2.9110 s, showing the collision-delay tradeoff: conservative guards can minimize timing-collision rate but do not necessarily minimize delay.

![Fig. 9](../../../experiments/rc_mac_closed_loop/results/paper_figures_baseline_woa/fig_baseline_unified_peer_mobile.svg)

**Fig. 9.** Unified peer-mobile matched timing comparison across topology classes.

### E. WOA Timing-Replay Matrix and Limits

The WOA robustness runner found WOA NetCDF files, grid metadata, Bellhop arrivals, transmission-loss artifacts, packet event files, and existing timing replay samples. It did not find a formal NS-3 packet outcome table in the imported schema. Therefore the runner marks `timing_replay_only=true`, `full_matrix_completed=false`, and `packet_outcome_available=false`.

Fig. 10 reports the timing-collision matrix over aligned, seasonal, spatial, and compound replay labels. In full-scheduler timing replay, Nominal has 2.757% mean timing-collision rate, while Fixed, Link-level, Gaussian-2sigma, and Full RC-MAC have 0.000%, 0.001%, 0.006%, and 0.013%, respectively. These values are timing-collision metrics computed from imported residual traces; they are not packet delivery or throughput results.

![Fig. 10](../../../experiments/rc_mac_closed_loop/results/paper_figures_baseline_woa/fig_woa_matrix_timing_collision.svg)

**Fig. 10.** WOA/Bellhop/NS-3 timing replay collision matrix. The matrix is timing-replay only.

Fig. 11 reports the corresponding mean packet-delay timing metric. Nominal, Fixed, Link-level, Gaussian-2sigma, and Full RC-MAC have mean delays 8.0059 s, 8.1757 s, 8.0492 s, 7.7784 s, and 7.6086 s. Full RC-MAC gives the lowest delay among these timing-replay schemes because the full scheduler selects a shorter feasible frame under the current model. This statement is limited to timing replay and does not claim packet-level delivery improvement.

![Fig. 11](../../../experiments/rc_mac_closed_loop/results/paper_figures_baseline_woa/fig_woa_matrix_delay.svg)

**Fig. 11.** WOA/Bellhop/NS-3 timing replay delay matrix. The matrix is timing-replay only.

### F. Structure Ablation, Scalability, and Boundary

Fig. 5 separates guard behavior from slot-structure behavior. Equal-slot and One-opportunity constraints can maintain low timing-collision rate, but they do so with substantial frame and delay penalties. Relative to Full RC-MAC, Equal-slot constrained timing increases mean packet delay by 4.090 s and frame length by 7.437 s. One-opportunity constrained timing increases mean packet delay by 2.277 s and frame length by 4.140 s. These results show why reusable variable slots are not an implementation detail: they preserve receiver-side feasibility without reverting to long conservative frames.

![Fig. 5](../../../experiments/rc_mac_closed_loop/results/paper_figures_final_tmc_mpl/fig5_guard_slot_ablation.svg)

**Fig. 5.** Guard and slot-structure ablation. Reusable variable-slot RC-MAC is compared with nominal, fixed guard, equal-slot, and one-opportunity constraints.

Fig. 6 reports scheduler computation time versus node number for medium traffic, candidate count 8, and residual window 5. Mean per-cycle computation time increases from 1.439 ms at four nodes to 2.966 ms at six nodes, 3.400 ms at eight nodes, and 3.823 ms at twelve nodes. This runtime is the RC-MAC scheduler computation time; it does not include Bellhop propagation simulation or NS-3 packet simulation.

![Fig. 6](../../../experiments/rc_mac_closed_loop/results/paper_figures_final_tmc_mpl/fig6_runtime_scalability.svg)

**Fig. 6.** Scheduler runtime versus node number for medium traffic, candidate count 8, and residual window 5.

The remaining boundary is specific. The present evidence supports timing-collision, frame-length, update-interval, delay, and runtime claims. It does not yet support packet delivery ratio, packet failure rate, throughput, or modem-level loss robustness under a complete WOA matrix. Traffic-smoke event summaries remain implementation checks and are not used as manuscript evidence. Matched ASSeq-like and ABVar-like baselines can enter the main manuscript only with the stated matched-timing qualification.


### G. NSPP-MAC-like Chance Baseline and Platform Adapter Update

This round adds an NSPP-MAC-like chance-constrained non-fixed-slot baseline. The native NSPP-style setting is a star-topology UWSN with one Sink, static sensor nodes, periodic sensing traffic, Gaussian positional perturbation, known packet duration, and a one-sided chance constraint on receiver-side arrival separation. The implementation uses `scipy.optimize.milp` when available and reports solver status, objective value, and computation time; a deterministic greedy fallback is retained for solver-unavailable or explicitly greedy runs. This baseline should not be described as a reproduction of the original NSPP-MAC protocol.

In the native N=64 star experiment, NSPPChance-eta093 has collision probability and latency controlled by the confidence parameter eta, while Modified-TDMA and Polling represent fixed-slot and sequential-query references. The new figures `fig_nspp_native_collision_vs_nodes`, `fig_nspp_native_delay_vs_nodes`, `fig_nspp_native_throughput_vs_nodes`, `fig_nspp_eta_collision_delay_tradeoff`, and `fig_nspp_packet_duration_throughput` provide NSPP-style single-variable sweeps. These results can be used to discuss a matched NSPP-inspired chance scheduler, not to claim superiority over the original NSPP-MAC paper.

The unified peer-mobile comparison now includes NSPPChance-eta092, NSPPChance-eta093, and NSPPChance-eta099 under two explicitly labeled adaptations: `star_restricted` and `pairwise_conflict_adapted`. This separates NSPP-native star scheduling from RC-MAC's peer-mobile residual scheduling. The empirical residual guard in RC-MAC uses observed conflict-pair residual histories; the Gaussian sigma guard uses a fixed residual standard-deviation multiplier; the NSPPChance guard uses a confidence-controlled Gaussian positional-perturbation prior or its residual-proxy adaptation.

The WOA/Bellhop/NS-3 platform adapter is also added, but it is a read-only scaffold. It prepares WOA case metadata and Bellhop summaries inside this repository, logs command templates, and verifies that `NS3_Factory` was not modified. A safe NS-3 packet replay runner was not selected automatically, and no packet event JSON/CSV was available in the adapter raw output. Therefore the manuscript must not claim packet delivery, packet failure, throughput, or full high-fidelity robustness improvements from this platform adapter yet.

## VII. Conclusion

This paper presented a residual-calibrated variable-slot MAC framework for peer-mobile UUV acoustic communication. The frame model allows reusable variable-length slots, while same-slot reuse is screened by a receiver-side conflict graph. The central timing insight is that a receiver-side collision interval is compressed by the differential residual of two conflicting arrivals. The proposed guard converts residual histories into ordered conflict-pair protection, and RC-FTM embeds this protection into cyclic variable-slot timing. RC-PDM then evaluates packet delay under frame repetition, non-preemptive aggregation, and independent control-plane schedule dissemination.

The evaluation supports the timing-level claims of the framework. Controlled residual experiments show that Full RC-MAC reduces timing-collision rate relative to Nominal variable-slot timing by 17.94 percentage points on average across all controlled residual models, or 20.92 percentage points when the zero-residual case is excluded. NS3Factory WOA/Bellhop/NS-3 timing replay provides imported residual traces, residual-tail and multipath context, and same-frame/full-scheduler comparison. In full-scheduler replay, Full RC-MAC reduces mean timing-collision rate from 2.76% to 0.01% while keeping mean packet delay below the Nominal scheduler through residual-aware candidate selection. Structure ablation shows that reusable variable slots avoid the multi-second frame and delay penalties of equal-slot and one-opportunity constraints, and runtime evaluation shows millisecond-level scheduler computation for the evaluated small UUV teams.

Packet-outcome robustness, complete WOA mismatch sweeps, and matched AS-MAC/AB-MAC protocol baselines remain outside the present evidence. The supported claim is therefore specific: residual-calibrated variable-slot scheduling improves timing-collision and delay behavior under controlled residuals and imported timing replay.

## References

[1] Y. Yang, Y. Xiao, and T. Li, "A Survey of Autonomous Underwater Vehicle Formation: Performance, Formation Control, and Communication Capability," *IEEE Communications Surveys & Tutorials*, vol. 23, no. 2, pp. 815-841, 2021, doi: 10.1109/COMST.2021.3059998.

[2] J. Connor, B. Champion, and M. A. Joordens, "Current Algorithms, Communication Methods and Designs for Underwater Swarm Robotics: A Review," *IEEE Sensors Journal*, vol. 21, no. 1, pp. 153-169, Jan. 2021, doi: 10.1109/JSEN.2020.3013265.

[3] T. Qiu, Z. Zhao, T. Zhang, C. Chen, and C. L. P. Chen, "Underwater Internet of Things in Smart Ocean: System Architecture and Open Issues," *IEEE Transactions on Industrial Informatics*, vol. 16, no. 7, pp. 4297-4307, Jul. 2020, doi: 10.1109/TII.2019.2946618.

[4] I. F. Akyildiz, D. Pompili, and T. Melodia, "Underwater Acoustic Sensor Networks: Research Challenges," *Ad Hoc Networks*, vol. 3, no. 3, pp. 257-279, May 2005, doi: 10.1016/j.adhoc.2005.01.004.

[5] J. Heidemann, M. Stojanovic, and M. Zorzi, "Underwater Sensor Networks: Applications, Advances and Challenges," *Philosophical Transactions of the Royal Society A: Mathematical, Physical and Engineering Sciences*, vol. 370, no. 1958, pp. 158-175, Jan. 2012, doi: 10.1098/rsta.2011.0214.

[6] D. B. Kilfoyle and A. B. Baggeroer, "The State of the Art in Underwater Acoustic Telemetry," *IEEE Journal of Oceanic Engineering*, vol. 25, no. 1, pp. 4-27, Jan. 2000, doi: 10.1109/48.820733.

[7] M. Stojanovic and J. Preisig, "Underwater Acoustic Communication Channels: Propagation Models and Statistical Characterization," *IEEE Communications Magazine*, vol. 47, no. 1, pp. 84-89, Jan. 2009, doi: 10.1109/MCOM.2009.4752682.

[8] M. C. Domingo, "Overview of Channel Models for Underwater Wireless Communication Networks," *Physical Communication*, vol. 1, no. 3, pp. 163-182, Sep. 2008, doi: 10.1016/j.phycom.2008.09.001.

[9] S. Jiang, "State-of-the-Art Medium Access Control (MAC) Protocols for Underwater Acoustic Networks: A Survey Based on a MAC Reference Model," *IEEE Communications Surveys & Tutorials*, vol. 20, no. 1, pp. 96-131, First Quarter 2018, doi: 10.1109/COMST.2017.2768802.

[10] Y. Zhu, Z. Peng, J.-H. Cui, and H. Chen, "Toward Practical MAC Design for Underwater Acoustic Networks," *IEEE Transactions on Mobile Computing*, vol. 14, no. 4, pp. 872-886, Apr. 2015, doi: 10.1109/TMC.2014.2330299.

[11] N. Chirdchoo, W.-S. Soh, and K. C. Chua, "Aloha-Based MAC Protocols With Collision Avoidance for Underwater Acoustic Networks," in *Proc. IEEE INFOCOM*, 2007, pp. 2271-2275, doi: 10.1109/INFCOM.2007.263.

[12] H.-H. Ng, W.-S. Soh, and M. Motani, "MACA-U: A Media Access Protocol for Underwater Acoustic Networks," in *Proc. IEEE GLOBECOM*, 2008, pp. 1-5, doi: 10.1109/GLOCOM.2008.ECP.165.

[13] M. Molins and M. Stojanovic, "Slotted FAMA: A MAC Protocol for Underwater Acoustic Networks," in *Proc. OCEANS 2006 - Asia Pacific*, 2006, pp. 1-7, doi: 10.1109/OCEANSAP.2006.4393832.

[14] Y. Noh et al., "DOTS: A Propagation Delay-Aware Opportunistic MAC Protocol for Mobile Underwater Networks," *IEEE Transactions on Mobile Computing*, vol. 13, no. 4, pp. 766-782, Apr. 2014, doi: 10.1109/TMC.2013.2297703.

[15] S. Lmai, M. Chitre, C. Laot, and S. Houcke, "Throughput-Efficient Super-TDMA MAC Transmission Schedules in Ad Hoc Linear Underwater Acoustic Networks," *IEEE Journal of Oceanic Engineering*, vol. 42, no. 1, pp. 156-174, Jan. 2017, doi: 10.1109/JOE.2016.2537659.

[16] G. E. Burrowes, J. Brown, and J. Y. Khan, "Adaptive Space Time - Time Division Multiple Access (AST-TDMA) Protocol for an Underwater Swarm of AUV's," in *Proc. MTS/IEEE OCEANS - Bergen*, 2013, pp. 1-10, doi: 10.1109/OCEANS-Bergen.2013.6608031.

[17] H. Mo, Z. Peng, Z. Zhou, and J.-H. Cui, "A Two-Phase Broadcast Scheme for Underwater Acoustic Networks," in *Proc. IEEE GLOBECOM*, 2014, pp. 289-294, doi: 10.1109/GLOCOM.2014.7036822.

[18] T. Qiu, Y. Li, and X. Feng, "Optimal Broadcast Scheduling Algorithm for a Multi-AUV Acoustic Communication Network," *IEEE/ACM Transactions on Networking*, vol. 31, no. 5, pp. 2058-2069, Oct. 2023, doi: 10.1109/TNET.2022.3232956.

[19] M. Liu, X. Zhuo, Y. Yuan, Y. Lu, Y. Wei, X. Tu, and F. Qu, "Adaptive Scheduling MAC Protocol in Underwater Acoustic Broadcast Communications for AUV Formation," *IEEE Internet of Things Journal*, vol. 10, no. 8, pp. 6887-6901, Apr. 2023, doi: 10.1109/JIOT.2022.3227265.

[20] R. Zhang, X. Cheng, X. Cheng, and L. Yang, "Interference-Free Graph Based TDMA Protocol for Underwater Acoustic Sensor Networks," *IEEE Transactions on Vehicular Technology*, vol. 67, no. 5, pp. 4008-4019, May 2018, doi: 10.1109/TVT.2017.2778752.

[21] W. Chen, Q. Guan, H. Yu, F. Ji, and F. Chen, "Medium Access Control Under Space-Time Coupling in Underwater Acoustic Networks," *IEEE Internet of Things Journal*, vol. 8, no. 15, pp. 12398-12409, Aug. 2021, doi: 10.1109/JIOT.2021.3063462.

[22] M. Liu, X. Zhuo, Y. Wei, Y. Wu, and F. Qu, "Packet-Level Slot Scheduling MAC Protocol in Underwater Acoustic Sensor Networks," *IEEE Internet of Things Journal*, vol. 8, no. 11, pp. 8990-9004, Jun. 2021, doi: 10.1109/JIOT.2021.3056052.

[23] R. Diamant and L. Lampe, "Spatial Reuse Time-Division Multiple Access for Broadcast Ad Hoc Underwater Acoustic Communication Networks," *IEEE Journal of Oceanic Engineering*, vol. 36, no. 2, pp. 172-185, Apr. 2011, doi: 10.1109/JOE.2011.2107950.

[24] R. Diamant, P. Casari, F. Campagnaro, and M. Zorzi, "Leveraging the Near-Far Effect for Improved Spatial-Reuse Scheduling in Underwater Acoustic Networks," *IEEE Transactions on Wireless Communications*, vol. 16, no. 3, pp. 1480-1493, Mar. 2017, doi: 10.1109/TWC.2016.2646682.

[25] R. Diamant, G. N. Shirazi, and L. Lampe, "Robust Spatial Reuse Scheduling in Underwater Acoustic Communication Networks," *IEEE Journal of Oceanic Engineering*, vol. 39, no. 1, pp. 32-46, Jan. 2014, doi: 10.1109/JOE.2013.2239812.

[26] J. Jiang, W. Tian, G. Han, and F. Zhang, "A Medium Access Control Protocol Based on Parity Group-Graph Coloring for Underwater AUV-Aided Data Collection," *IEEE Internet of Things Journal*, vol. 11, no. 4, pp. 5967-5979, Feb. 2024, doi: 10.1109/JIOT.2023.3309251.

[27] J. Guo, S. Song, J. Liu, M. Pan, J.-H. Cui, and G. Han, "AS-MAC: An Adaptive Scheduling MAC Protocol for Reducing the End-to-End Delay in AUV-Assisted Underwater Acoustic Networks," *IEEE Transactions on Mobile Computing*, vol. 24, no. 2, pp. 1197-1211, Feb. 2025, doi: 10.1109/TMC.2024.3475428.

[28] M. Yu, Y. Jin, Q. Wei, C. He, and J. Han, "A Robust Underwater Scheduled MAC Protocol Against Node Position Perturbation," *IEEE Wireless Communications Letters*, vol. 15, pp. 3333-3337, 2026, doi: 10.1109/LWC.2026.3697758.

[29] A. A. Syed and J. Heidemann, "Time Synchronization for High Latency Acoustic Networks," in *Proc. IEEE INFOCOM*, 2006, pp. 1-12, doi: 10.1109/INFOCOM.2006.161.

[30] J. Liu, Z. Wang, J.-H. Cui, S. Zhou, and B. Yang, "A Joint Time Synchronization and Localization Design for Mobile Underwater Sensor Networks," *IEEE Transactions on Mobile Computing*, vol. 15, no. 3, pp. 530-543, Mar. 2016, doi: 10.1109/TMC.2015.2410777.

[31] L. Paull, S. Saeedi, M. Seto, and H. Li, "AUV Navigation and Localization: A Review," *IEEE Journal of Oceanic Engineering*, vol. 39, no. 1, pp. 131-149, Jan. 2014, doi: 10.1109/JOE.2013.2278891.

[32] H.-P. Tan, R. Diamant, W. K. G. Seah, and M. Waldmeyer, "A Survey of Techniques and Challenges in Underwater Localization," *Ocean Engineering*, vol. 38, no. 14-15, pp. 1663-1676, Oct. 2011, doi: 10.1016/j.oceaneng.2011.07.017.

[33] G. Cario, A. Casavola, V. Djapic, P. Gjanci, M. Lupia, C. Petrioli, and D. Spaccini, "Clock Synchronization and Ranging Estimation for Control and Cooperation of Multiple UUVs," in *Proc. OCEANS 2016 - Shanghai*, 2016, pp. 1-9, doi: 10.1109/OCEANSAP.2016.7485481.

[34] NOAA National Centers for Environmental Information, "World Ocean Atlas 2023," 2024. [Online]. Available: https://www.ncei.noaa.gov/products/world-ocean-atlas. Accessed: Jun. 17, 2026.

[35] A. V. Mishonov, T. P. Boyer, O. K. Baranova, C. Coleman, H. E. Garcia, A. Grodsky, R. A. Locarnini, C. R. Paver, J. R. Reagan, D. Seidov, K. Weathers, and M. M. Zweng, *World Ocean Atlas 2023, Volume 1: Temperature*. NOAA Atlas NESDIS 89, 2024, doi: 10.25921/54bh-1613.

[36] T. P. Boyer, A. V. Mishonov, O. K. Baranova, C. Coleman, H. E. Garcia, A. Grodsky, R. A. Locarnini, C. R. Paver, J. R. Reagan, D. Seidov, K. Weathers, and M. M. Zweng, *World Ocean Atlas 2023, Volume 2: Salinity*. NOAA Atlas NESDIS 90, 2024, doi: 10.25921/z356-n111.
