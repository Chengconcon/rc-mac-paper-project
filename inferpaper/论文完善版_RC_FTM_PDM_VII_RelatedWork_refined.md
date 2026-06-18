# Residual-Calibrated Variable-Slot MAC for Peer-Mobile UUV Acoustic Communication

## Abstract

Peer-mobile unmanned underwater vehicle (UUV) teams rely on periodic acoustic exchange of navigation state, sensing packets, and control information. Scheduled access is attractive in this setting because it can coordinate packet timing before transmission, but deterministic schedules become fragile when propagation-delay estimates contain biased, correlated, or bursty residual errors. This paper develops a residual-calibrated variable-slot MAC framework for peer-mobile UUV acoustic communication. The key observation is that receiver-side collision risk depends on the differential residual between conflicting arrivals, rather than on independent link errors alone. Each communication cycle evaluates a finite set of reusable variable-slot periodic TDMA frames, where a slot may contain multiple mutually non-conflicting transmission opportunities. A delay-state interface provides residual-centered propagation delays and recent residual samples. These residual samples are used to construct conflict-pair timing guards, which are embedded into a residual-calibrated frame timing model (RC-FTM). A residual-calibrated packet delay model (RC-PDM) then evaluates packet delivery delay under slot rollover and non-preemptive aggregated transmissions. The protocol closes the cycle by updating delay state, generating candidate frames, selecting a timed frame, disseminating the schedule, executing the frame, and feeding reception residuals back to the next cycle. Routing, packet assignment, and organizer selection are treated as inputs to the MAC layer rather than as the main contributions.

**Index Terms**: Underwater acoustic networks, UUV communication, scheduled MAC, variable-slot TDMA, spatial reuse, propagation-delay residual, packet delay.

## I. Introduction

Autonomous underwater vehicle formations, underwater swarm robotics, and the Internet of Underwater Things are increasingly used for ocean observation, inspection, search, and coordinated mission execution [1]-[3]. These systems often operate without stable infrastructure. A small team of mobile UUVs must exchange navigation state, local measurements, and commands through acoustic links whose availability changes over time.

The communication requirement is control-facing. Distributed formation control, cooperative localization, collision avoidance, and mission coordination all depend on repeated state updates. A packet that arrives after a long collision-recovery interval may be less useful than a lower-rate packet that arrives predictably. The medium access control layer therefore has to manage not only throughput, but also update interval, packet delay, and the reliability of receiver-side arrival separation.

Underwater acoustic communication makes this problem difficult. Acoustic networks are constrained by long propagation delay, limited bandwidth, multipath, Doppler spread, sound-speed variation, and environment-dependent channel behavior [4]-[8]. Carrier sensing is weak, handshakes consume long round-trip times, and half-duplex operation creates conflicts that are hard to hide. MAC surveys and practical studies show that propagation delay, packet timing, and channel reuse have to be modeled together in underwater networks [9], [10].

Random access and handshake protocols remain useful under light or irregular traffic. Aloha-based underwater MAC, MACA-U, and Slotted FAMA reduce collisions through collision avoidance, handshaking, or slotted reservation [11]-[13]. In periodic high-load mobile state exchange, however, control-packet overhead and acoustic waiting intervals can dominate the update period. Scheduled MAC and TDMA protocols are therefore a natural starting point because they can allocate transmission opportunities before packets enter the channel.

Mobile underwater networks also motivate variable frame timing. Delay-aware opportunistic scheduling, super-TDMA, adaptive space-time TDMA, two-phase broadcast, multi-AUV broadcast scheduling, and AB-MAC all show that propagation delay and topology can be used to shorten schedules, update timing frame by frame, or support mobile AUV information exchange [14]-[19]. Yet nominal geometry and predicted topology do not fully describe the timing error actually experienced by a peer-mobile UUV team. Localization drift, timestamp bias, sound-speed mismatch, NLOS propagation, modem timing uncertainty, and bursty multipath can jointly perturb receiver-side arrivals.

This paper proposes a residual-calibrated variable-slot MAC framework. In each communication cycle, a temporary organizer evaluates candidate reusable variable-slot periodic TDMA frames. Each slot may contain one or more mutually non-conflicting transmission opportunities. Given residual-centered link delays and recent residual samples, the MAC layer constructs differential residual guards, embeds them into RC-FTM, evaluates packet delay through RC-PDM, and disseminates the selected schedule for the current communication interval.

The contributions are summarized as follows.

1. A reusable variable-slot peer-mobile MAC frame formulation is developed. Slot reuse is part of the main model: a slot may contain multiple opportunities when the receiver-side conflict graph screens them as mutually non-conflicting.
2. A residual-informed timing guard is derived from receiver-side arrival separation. The guard protects against one-sided interval compression and captures residual correlation without requiring a single Gaussian perturbation model.
3. RC-FTM and RC-PDM are integrated into a closed protocol operation and evaluation loop that accounts for timing feasibility, packet delay, schedule dissemination overhead, and feedback-based residual updates.

The remainder of the paper is organized as follows. Section II reviews related work. Section III presents the system model and protocol operation. Section IV develops residual-calibrated frame timing. Section V presents packet delay, frame selection, and complexity. Section VI describes the performance evaluation plan. Section VII concludes the paper.

## II. Related Work

Underwater MAC design starts from the physical constraints of acoustic communication: long propagation delay, low bandwidth, half-duplex modems, weak carrier sensing, and time-varying channels [4]-[10]. Contention and handshake methods remain important under sparse or irregular traffic. Aloha-based underwater MAC introduces collision-avoidance mechanisms for random access [11], MACA-U adapts RTS/CTS-style handshaking to acoustic networks [12], and Slotted FAMA aligns control and data exchanges to slotted operation [13]. These protocols reduce several collision patterns, but their control exchanges and waiting intervals become expensive when mobile UUVs repeatedly exchange state and command packets. This limitation motivates scheduled access, where transmission opportunities are arranged before packets enter the channel.

Mobile UACNs and AUV formation communication have pushed scheduled access toward topology-aware and variable-slot designs. DOTS uses local propagation-delay maps for mobile opportunistic transmission [14]. Super-TDMA compresses schedules in linear underwater networks [15], adaptive space-time TDMA addresses AUV swarm communication [16], and two-phase broadcast targets underwater broadcast dissemination [17]. Multi-AUV broadcast scheduling further studies topology-dependent acoustic scheduling [18]. AB-MAC is an important reference for mobile AUV formation variable-slot scheduling because it combines frame-by-frame topology update, a control-node mechanism, variable slot lengths, and sequence optimization [19]. These works mainly determine timing from topology, predicted geometry, or nominal propagation delay, with emphasis on schedule compression, broadcast update, or formation information exchange rather than posterior residual information.

Spatial reuse, conflict modeling, and packet-delay accounting form the next layer of scheduled underwater MAC. Interference-free graph-based TDMA uses predicted conflict relations to permit simultaneous non-interfering transmissions [20]. Space-time-coupled MAC and packet-level slot scheduling make transmission time, propagation delay, receiver-side collision, and packet opportunities explicit [21], [22]. Spatial-reuse TDMA, near-far spatial reuse, and robust spatial reuse show that receiver-side interference conditions can allow overlapping transmissions when conflicts are properly modeled [23]-[25]. Graph-coloring AUV-aided collection applies graph constraints to AUV-assisted data collection [26]. AS-MAC is also relevant here as a sequence-slot and packet-delay modeling study: it shows how scheduling order, slot length, and packet waiting delay interact in AUV-assisted networks [27]. Together, these results indicate that receiver-side conflict, opportunity-level scheduling, spatial reuse, and packet delay accounting must be considered jointly.

Uncertainty-aware scheduled MAC commonly relies on fixed guards, link-level margins, or distributional perturbation models. Fixed guards are simple but conservative. Link-level margins adapt to individual links, yet still treat each link error as a separate object. Robust spatial reuse protects uncertain conflict behavior at the scheduling level [25], and NSPP-MAC embeds Gaussian position perturbation into scheduled underwater MAC for a star-topology sensor network [28]. Real acoustic timing errors, however, can arise from sound-speed mismatch, clock bias, localization drift, multipath, NLOS propagation, and modem timestamp uncertainty. Synchronization, joint synchronization/localization, AUV navigation, underwater localization, and multi-UUV ranging studies can produce nominal propagation delays, clock-bias estimates, link-quality indicators, measurement residuals, and recent residual samples during operation [29]-[33]. These posterior quantities are often used to evaluate estimation accuracy, but they also observe the combined delay error experienced by the network. Existing scheduled underwater MAC studies have established nominal timing, variable-slot scheduling, spatial reuse, and robust guards. However, how to use posterior delay residuals produced by synchronization, localization, and ranging processes to adapt timing protection in reusable variable-slot peer-mobile frames remains insufficiently studied.

## III. System Model and Protocol Operation

### A. Rolling Peer-Mobile Communication Cycle

Consider a team of $N$ mobile UUVs. At communication cycle $k$, the directed peer graph is

$$
\mathcal G_k=(\mathcal V,\mathcal E_k),
$$

where $\mathcal V=\{1,\ldots,N\}$ and $\mathcal E_k$ contains feasible directed acoustic links during the current communication interval. The graph is treated as quasi-static only within $[t_{0,k},t_{0,k}+T_k^{\mathrm{int}}]$. At the next cycle, topology, delay state, residual histories, packet sets, and candidate frames are updated.

One UUV may act as a temporary schedule organizer in cycle $k$. The organizer collects delay-state summaries, evaluates candidate frames, selects a schedule, and disseminates it before data transmission. This is a control-plane role for the current cycle, not a fixed sink. Organizer selection may depend on mission role, connectivity, residual energy, previous-cycle state, or a mission controller.

The packet set is

$$
\mathcal P_k=
\mathcal P_k^{\mathrm{state}}
\cup
\mathcal P_k^{\mathrm{meas}}
\cup
\mathcal P_k^{\mathrm{cmd}},
$$

where state packets support navigation or formation control, measurement packets support sensing or ranging, and command packets carry schedule or mission-control information. Each UUV may be a source, relay, destination, or organizer within the same cycle.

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

Here $\hat d_{e,k}$ is the nominal propagation delay, $r_{e,k-L:k-1}$ is a residual window, $\bar r_{e,k}$ is the residual center, $p^{link}_{e,k}$ is an optional link-quality score, and $\nu_{e,k}$ is an optional NLOS or bias indicator. The residual-centered delay is

$$
\tilde d_{e,k}=\hat d_{e,k}+\bar r_{e,k}.
$$

The delay-state provider may use TOA/TDOA, modem timestamps, synchronization filters, localization filters, acoustic replay, or other estimators. The MAC layer consumes the delay-state output and does not require the estimator's internal optimization model.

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

The guard construction phase computes $q_{ou,k}$ for each ordered cross-slot conflict pair. The timing phase solves RC-FTM for each candidate frame and rejects infeasible frames. The packet-delay evaluation phase applies RC-PDM to compute packet delays, command packet delays, infeasible packet sets, and objective values.

The schedule dissemination phase delivers the selected schedule before data transmission. This cost is not free. It is modeled either as a command packet in $\mathcal P_k^{\mathrm{cmd}}$ or as a separate control overhead $T_{\mathrm{ctrl},k}$. If the latter representation is used, $T_{\mathrm{ctrl},k}$ is reported in evaluation and can be added to the update interval. The communication phase executes the selected periodic variable-slot frame, and the feedback phase updates residual windows and link-state records from successful receptions, missed receptions, and timestamp residuals.

**Algorithm 1: Residual-Calibrated Variable-Slot MAC Operation**

**Input:** $\mathcal G_k$, $\mathcal P_k$, delay-state records $\{\mathcal I_{e,k}\}$, previous frame $\pi_{k-1}^\star$, conflict-graph rule, residual window length $L$, guard parameters $\gamma,\rho,q_{\min}$, processing time $T_{\mathrm{proc}}$, and control-overhead model.

**Output:** selected frame $\pi_k^\star$, timing $\{s_m^\star\}$, frame length $F_{\pi_k^\star}^\star$, packet-delay estimates, selected-schedule message, and feedback records.

1. Update topology, delay-state records, residual windows, and pending packets.
2. Generate $\Pi_k$ by conflict-graph coloring, traffic-priority ordering, previous-frame perturbation, and optional small-scale enumeration.
3. For each $\pi\in\Pi_k$, verify same-slot non-conflict conditions.
4. For each ordered cross-slot conflict pair, compute the differential residual guard $q_{ou,k}$.
5. Solve RC-FTM for $\pi$ to obtain $\{s_m\}$ and $F_\pi$; reject infeasible frames.
6. Evaluate packet delays and command overhead through RC-PDM.
7. Select the minimum-objective feasible frame.
8. Disseminate the selected schedule as a command packet or account for $T_{\mathrm{ctrl},k}$.
9. Execute the selected frame during the communication interval.
10. Update residual windows and link-state records from reception feedback.

Routing, packet assignment, and organizer selection are inputs. They may be produced by a mission planner, a routing layer, or the default candidate generator. The contribution is the residual-calibrated timing and packet-delay evaluation layer that turns a candidate frame into a feasible timed schedule and a packet-delay estimate.

## IV. Residual-Calibrated Frame Timing

### A. Arrival Separation and Residual Compression

Consider two conflicting opportunities $o\in\mathcal O_m$ and $u\in\mathcal O_n$ with $m\ne n$. Let the actual delay on link $e$ be

$$
d_{e,k}^{\mathrm{act}}=\tilde d_{e,k}+\xi_{e,k},
$$

where $\xi_{e,k}$ is the residual after centering by $\bar r_{e,k}$. If $o$ is followed by $u$ in the cyclic frame order, the receiver-side arrival interval after the transmission of $o$ completes is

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

For ordered conflict pair $(o,u)$, define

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

The tail component is

$$
q_{ou,k}^{\mathrm{tail}}
=
\gamma
\max_{\tau\in\mathcal W_{ou,k}}
[z_{ou,\tau}]_+,
$$

where $\gamma\ge1$ is an inflation factor. Let $S_{e_o e_o,k}$, $S_{e_u e_u,k}$, and $S_{e_o e_u,k}$ be empirical covariance estimates from the residual windows. The differential residual variance is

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

where $\rho\ge0$ controls dispersion sensitivity. The final ordered guard is

$$
q_{ou,k}
=
q_{\min}
+
\max\{q_{ou,k}^{\mathrm{tail}},q_{ou,k}^{\mathrm{cov}}\}.
$$

Here $q_{\min}$ covers modem processing jitter, timestamp quantization, and unmodeled low-level timing uncertainty. The guard is empirical. It is not a distribution-free certificate for all future residual realizations; it protects the timing relation most directly tied to receiver-side collision.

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
t_{0,k}+cF_\pi+s_{m(p,\ell)}.
$$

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
t_{0,k}+cF_\pi+s_{m(p,\ell)}
:
t_{0,k}+cF_\pi+s_{m(p,\ell)}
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

The default objective is

$$
J(\pi)
=
\sum_{p\in\mathcal P_k}w_pD_p
+
\lambda_{\max}\max_{p\in\mathcal P_k}D_p.
$$

This objective balances weighted mission delay and worst-packet delay. If frame occupation or update interval must be penalized separately, an optional term can be added:

$$
J_F(\pi)=J(\pi)+\lambda_FF_\pi.
$$

The $\lambda_FF_\pi$ term is used only as a channel-occupation or update-interval penalty. If update interval is already measured through packet delays and control overhead, $\lambda_F$ should be chosen carefully to avoid double counting.

The selected frame is

$$
\pi_k^\star
=
\arg\min_{\pi\in\Pi_k^{\mathrm{feas}}}J(\pi),
$$

where $\Pi_k^{\mathrm{feas}}$ contains candidate frames that satisfy same-slot screening, RC-FTM timing constraints, packet precedence, and the schedule dissemination requirement.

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

### A. Setup and Residual Models

The evaluation should use rolling communication cycles in small peer UUV teams. A typical setup varies the number of UUVs, operating area, UUV speed, sound speed, data rate, packet size, communication interval, residual window length, candidate-frame count, and Monte Carlo runs. The setup should report packet categories, command packet rate, aggregation policy, conflict-graph construction rule, and whether schedule dissemination is modeled as $\mathcal P_k^{\mathrm{cmd}}$ or $T_{\mathrm{ctrl},k}$.

Controlled residual models isolate which part of the guard matters. The minimum set includes zero residual, independent Gaussian residual, correlated residual, bursty positive delay, heavy-tailed residual, slow drift, and sudden environment change. Zero residual tests deterministic timing. Independent Gaussian residual tests variance sensitivity. Correlated residual tests the covariance term. Bursty and heavy-tailed residuals test the tail term. Slow drift and sudden change test how quickly the residual window adapts.

### B. Scenarios, Baselines, and Metrics

The main scenarios are corridor or chain peer UUV, diamond or mesh peer UUV, local cluster with spatial reuse, mobile topology update across cycles, and a formation-like extension. The formation-like extension is the only scenario where an AB-MAC-like deterministic variable-slot baseline is used, because its assumptions are closest to mobile formation or broadcast-like operation.

The main baselines are:

1. **Nominal variable-slot scheduling:** uses the RC-FTM structure but sets residual guards to zero.
2. **AB-MAC-like deterministic variable-slot scheduling:** uses predicted geometry, nominal delays, and variable slots in formation-like or broadcast-like extension scenarios.
3. **Fixed-guard variable-slot scheduling:** uses the same variable-slot timing model but replaces $q_{ou,k}$ with one global fixed guard.
4. **Link-level residual guard:** constructs independent link residual margins and adds them for each conflict pair.
5. **Gaussian guard / NSPP-like robust guard:** uses Gaussian perturbation or variance-based safety margins when distributional information is available. It is an adapted robust baseline, not a direct implementation unless topology assumptions match.
6. **Equal-slot constrained variant:** adds equal-slot constraints to quantify the cost of low-overhead slotting.
7. **Proposed conflict-pair residual-calibrated variable-slot timing:** uses $q_{\min}+\max\{q^{\mathrm{tail}},q^{\mathrm{cov}}\}$.

AS-MAC is not a main baseline. If a chain-like supplementary comparison is useful, it can be reported separately as a sequence-slot packet-delay reference because its original assumptions differ from peer-mobile reusable-slot scheduling.

Metrics include empirical collision rate, cross-frame collision rate, frame length, update interval, weighted packet delay, maximum packet delay, command packet delay, channel utilization, average guard overhead, selected frame stability, residual-window sensitivity, computation time, infeasible-frame ratio, and schedule dissemination overhead when modeled separately.

### C. Claim-Evidence Alignment

| Claim | Experiment | Baselines | Metrics | Expected Evidence |
|---|---|---|---|---|
| Differential residual guard improves the delay-collision tradeoff compared with link-level guard. | Correlated, bursty, and mixed residual models in mesh and chain scenarios. | Link-level residual guard, fixed guard, nominal variable-slot. | Collision rate, weighted delay, guard overhead. | Lower collision rate than nominal and lower delay/overhead than link-level or fixed guard. |
| Covariance term reduces conservatism under correlated residuals. | Sweep positive and negative residual correlations. | Tail-only guard, link-level residual guard. | Frame length, guard overhead, collision rate. | Shorter frames under positive correlation without materially increasing collisions. |
| Tail term improves robustness under bursty or heavy-tailed residuals. | Bursty positive delay and heavy-tailed residual models. | Covariance-only guard, Gaussian guard, nominal variable-slot. | Collision rate, cross-frame collision rate, high-percentile delay. | Lower tail collision risk and stable high-percentile delay. |
| Variable-slot timing reduces frame length and update interval compared with equal-slot variant. | All topology scenarios under matched conflict graphs. | Equal-slot constrained variant. | Frame length, update interval, weighted delay. | Shorter frame length and lower update interval when traffic and conflicts are heterogeneous. |
| Reusable slot groups improve utilization in sparse or local-cluster topology. | Local cluster with spatial reuse and diamond/mesh scenarios. | One-opportunity-per-slot variant, graph-based TDMA. | Channel utilization, frame length, collision rate. | Higher utilization with controlled collision rate. |
| Cyclic timing constraints reduce cross-frame collisions. | Compare cyclic and non-cyclic timing under boundary-stressed schedules. | Non-cyclic timing variant. | Cross-frame collision rate, infeasible-frame ratio. | Fewer boundary collisions, especially between slot $M$ and next-frame slot $1$. |
| Default candidate generator is computationally feasible for small peer UUV teams. | Vary $N$, candidate count, and residual window length. | Bounded enumeration for $N=4$ or $N=6$, previous-frame-only perturbation. | Computation time, selected objective, infeasible-frame ratio. | Runtime remains below the update budget with objective close to enumeration in small cases. |

### D. High-Fidelity Validation and Sensitivity

Simulation and replay tools are used only in the evaluation layer. SUNSET, Aqua-Sim, Aqua-Psim, and real-sea MAC comparison studies provide references for simulation, emulation, semi-physical testing, and field behavior [34]-[37]. If sea-trial data are not available, high-fidelity validation should be reported as planned validation or an evaluation extension. A practical path is to generate acoustic delay and residual traces through acoustic ray tracing, network simulation, or sea-trial-inspired residual replay. The goal is to test whether the residual-window model and conflict-pair guard remain stable under sound-speed mismatch, multipath bias, packet loss, and bursty link interruption.

The main sensitivities are conflict-graph conservatism, residual-window length, schedule dissemination overhead, and candidate-generator coverage. Conservative conflict graphs reduce unsafe reuse but lengthen the frame. Aggressive graphs may admit same-slot conflicts that RC-FTM cannot repair because same-slot opportunities are not separated in time. Short residual windows adapt quickly but may overreact to noise; long windows are stable but may lag after environmental change. Schedule dissemination must be included because a shorter data frame may not improve the update interval if the control message is expensive.

## VII. Conclusion

This paper presents a residual-calibrated variable-slot MAC framework for peer-mobile UUV acoustic communication. The frame model allows reusable variable-length slots, while same-slot reuse is screened by a receiver-side conflict graph. The central timing insight is that a receiver-side collision interval is compressed by the differential residual of two conflicting arrivals. The proposed guard converts residual histories into ordered conflict-pair protection, and RC-FTM embeds this protection into cyclic variable-slot timing. RC-PDM then evaluates packet delay under frame repetition and non-preemptive aggregation. The resulting protocol closes the loop from delay-state update to candidate generation, timing, packet-delay evaluation, schedule dissemination, execution, and feedback. Future work should implement the evaluation plan with controlled residual models and high-fidelity replay, then test how conflict-graph conservatism and residual-window design affect deployment tradeoffs.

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

[34] C. Petrioli, R. Petroccia, J. R. Potter, and D. Spaccini, "The SUNSET Framework for Simulation, Emulation and At-Sea Testing of Underwater Wireless Sensor Networks," *Ad Hoc Networks*, vol. 34, pp. 224-238, Nov. 2015, doi: 10.1016/j.adhoc.2014.08.012.

[35] P. Xie, Z. Zhou, Z. Peng, H. Yan, T. Hu, J.-H. Cui, Z. Shi, Y. Fei, and S. Zhou, "Aqua-Sim: An NS-2 Based Simulator for Underwater Sensor Networks," in *Proc. OCEANS 2009*, 2009, pp. 1-7, doi: 10.23919/OCEANS.2009.5422081.

[36] J. Guo, J. Liu, S. Song, C. Zhang, H. Chen, and J.-H. Cui, "Aqua-Psim: A Semi-Physical Simulation Platform Based on NS3 for Underwater Acoustic Network," in *Proc. 15th International Conference on Underwater Networks & Systems*, 2021, pp. 1-5, doi: 10.1145/3491315.3491337.

[37] L. Pu, Y. Luo, H. Mo, S. Le, Z. Peng, J.-H. Cui, and Z. Jiang, "Comparing Underwater MAC Protocols in Real Sea Experiments," *Computer Communications*, vol. 56, pp. 47-59, Feb. 2015, doi: 10.1016/j.comcom.2014.09.006.
