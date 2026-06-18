# Residual-Calibrated Reusable Variable-Slot Periodic TDMA Frame Modeling for Peer-Mobile UUV Communication

## Abstract

Peer-mobile unmanned underwater vehicle (UUV) teams require periodic exchange of state, sensing, and control packets under long acoustic propagation delay, low bandwidth, half-duplex operation, and time-varying topology. Existing scheduled underwater MAC designs show the value of TDMA, packet-level scheduling, spatial reuse, and variable slot lengths, but deterministic timing remains vulnerable when propagation-delay residuals are biased, correlated, or bursty. This paper develops a residual-calibrated frame evaluation framework for peer-mobile UUV acoustic communication. The MAC layer evaluates a finite set of candidate reusable variable-slot periodic TDMA frames, where each slot may contain one or more mutually non-conflicting transmission opportunities under a receiver-side conflict graph. For each ordered conflict pair, a differential residual guard is calibrated from historical delay residuals and embedded into a residual-calibrated frame timing model (RC-FTM). A variable-slot periodic residual-calibrated packet delay model (RC-PDM) then evaluates packet delivery delay with slot rollover and non-preemptive aggregated transmissions. The framework supports rolling peer graphs and temporary schedule organizers while treating routing, packet assignment, and organizer selection as inputs rather than main contributions.

**Index Terms**: Underwater acoustic networks, UUV communication, scheduled MAC, TDMA, variable-slot frame, spatial reuse, propagation-delay residual, packet delay.

## I. Introduction

Autonomous underwater vehicle (AUV) formation, underwater swarm robotics, and the Internet of Underwater Things (IoUT) are becoming central to cooperative ocean observation, search, inspection, and mission control [1]-[3]. In these missions, a small team of mobile UUVs often needs to exchange navigation state, local measurements, and control information without stable infrastructure. Unlike fixed underwater sensor networks, a peer-mobile UUV team has a rolling communication graph: each node may act as a source, relay, destination, or temporary schedule organizer within one communication cycle.

Periodic communication is not merely a networking convenience in such systems. Distributed formation control, cooperative localization, collision avoidance, and task coordination depend on repeated state updates with bounded delay. If update intervals grow because packets collide, wait for retransmission, or miss forwarding opportunities, the control and estimation layers may receive stale information. This makes MAC scheduling a control-facing design problem rather than a pure throughput maximization problem.

The acoustic channel makes the problem difficult. Underwater acoustic telemetry is constrained by slow propagation, limited bandwidth, multipath, Doppler effects, and environmental variability [4], [5]. These properties weaken carrier sensing, increase the cost of handshaking, and make half-duplex conflicts harder to hide. Surveys and practical MAC studies consistently show that underwater MAC protocols must treat propagation delay, packet timing, and channel reuse as coupled design variables [6], [7].

Random access and handshake-based protocols remain useful under light or irregular traffic, but they are not naturally matched to high-load periodic state exchange. Aloha-based underwater MAC, MACA-U, and Slotted FAMA reduce some collision patterns through collision avoidance, handshaking, or slotting [8]-[10]. Still, control-packet overhead and long acoustic round trips can dominate the update interval when many mobile nodes need to exchange packets repeatedly. Scheduled and TDMA-based MAC protocols therefore remain attractive because they can pre-arrange receiver-side arrival separation and reuse the channel when conflicts are absent.

In mobile underwater acoustic communication networks (UACNs), frame-by-frame variable-slot scheduling is especially natural. DOTS exploits propagation-delay maps for mobile opportunistic scheduling, graph-based TDMA uses predicted conflict relations, and broadcast-oriented underwater MACs use topology-dependent transmission timing [11]-[16]. AB-MAC is an important reference in this line: for AUV formation broadcast in fully connected mobile UACNs, it uses an incompletely centralized control node, updated topology information, variable slot lengths, and frame-by-frame transmission sequence optimization [17]. This shows why variable frame timing is relevant for mobile AUV teams, but its deterministic geometry-based broadcast setting does not address residual delay uncertainty in peer-mobile multi-hop exchange.

Other scheduled MAC work provides complementary modeling pieces. Space-time-coupled MAC and packet-level slot scheduling show that receiver-side arrivals, packet opportunities, and queue states must be modeled together [18], [19]. Spatial reuse and robust spatial reuse scheduling show that conflict relations should be represented at the transmission-pair level rather than by a single network-wide guard [20], [21]. AS-MAC further demonstrates that sequence, slot length, payload accumulation, and packet delay are tightly coupled in AUV-assisted networks [22]. Multi-AUV broadcast scheduling, graph-coloring AUV-aided collection, and NSPP-MAC respectively provide topology-dependent AUV scheduling references and a Gaussian robust scheduled baseline [23]-[25]. However, deterministic variable-slot scheduling, AS-MAC-style sequence-slot modeling, and NSPP-MAC-style Gaussian guards do not directly handle peer-mobile residual delay uncertainty, where propagation-delay residuals can be non-Gaussian, correlated across links, and bursty because of localization errors, timestamp bias, NLOS propagation, sound-speed mismatch, or multipath.

This paper proposes residual-calibrated reusable variable-slot periodic frame evaluation for peer-mobile UUV acoustic communication. In each cycle, the MAC layer evaluates a finite set of candidate frames. Each frame consists of reusable slot groups, where a slot may contain one or multiple mutually non-conflicting transmission opportunities. Given a delay-state interface and a receiver-side conflict graph, the proposed method calibrates ordered conflict-pair guards from differential residual histories, computes a residual-calibrated frame timing model (RC-FTM), evaluates packet delay through a variable-slot periodic residual-calibrated packet delay model (RC-PDM), and selects the frame for the current communication interval.

The main contributions are summarized as follows.

1. **Reusable variable-slot frame formulation.** We formulate peer-mobile UUV communication as candidate reusable variable-slot periodic frame evaluation, where each slot may contain one or multiple non-conflicting transmission opportunities under a receiver-side conflict graph.
2. **Conflict-pair residual guard.** We develop an ordered conflict-pair differential residual guard that calibrates receiver-side arrival separation from historical delay residuals, capturing one-sided compression and residual correlation without assuming Gaussian perturbations.
3. **RC-FTM and RC-PDM integration.** We embed the residual guard into RC-FTM and a variable-slot periodic RC-PDM, enabling evaluation against deterministic variable-slot scheduling, equal-slot TDMA, fixed guard, link-level residual guard, AS-MAC-style sequence-slot baselines, and Gaussian robust baselines.

The rest of the paper is organized as follows. Section II reviews underwater acoustic MAC, mobile UACN broadcast scheduling, spatial reuse and packet delay modeling, and residual-robust scheduling. Section III defines the peer-mobile system model. Section IV presents the differential residual guard. Section V develops RC-FTM. Section VI develops RC-PDM and frame selection. Section VII gives algorithmic complexity. Section VIII describes the evaluation design, and Section IX concludes the paper.

## II. Related Work

### A. Underwater Acoustic MAC and Scheduled Access

Underwater MAC design is shaped by long propagation delay, low data rate, half-duplex modems, weak carrier sensing, and rapidly changing acoustic conditions [4]-[7]. Contention protocols designed for terrestrial radio cannot be transferred directly because a node may sense an idle channel while a distant acoustic packet is still propagating. Aloha-based underwater MAC protocols introduce collision avoidance to reduce repeated packet loss [8]. MACA-U adapts RTS/CTS-style handshaking to underwater acoustic networks [9], while Slotted FAMA aligns handshaking and data exchange to slotted operation [10]. These works improve random access behavior, but their control exchanges and waiting intervals become costly under periodic high-load state exchange.

This limitation explains the continuing importance of scheduled access. TDMA and scheduled MAC protocols can exploit known or estimated propagation delay and can coordinate reuse in advance. Practical underwater MAC studies also show that sea-trial behavior may differ from ideal simulations because modem timing, wake-up overhead, and collision recovery affect the real update interval [7]. For peer-mobile UUV teams, the scheduled design question is no longer whether slots exist, but how the frame should be timed and reused when topology and delay state roll forward from cycle to cycle.

### B. Mobile UACN Broadcast and Variable-Slot Scheduling

Mobile underwater networks have motivated scheduled MAC protocols that adapt timing to changing propagation delay. DOTS uses local delay maps to exploit opportunistic transmissions in mobile underwater networks [11]. Interference-free graph-based TDMA updates conflict relations and permits simultaneous non-interfering transmissions [12]. Broadcast-oriented designs such as two-phase broadcast, super-TDMA, spatial reuse TDMA, and AST-TDMA further demonstrate that propagation delay can be used to overlap transmissions or compress broadcast schedules when topology permits [13]-[16].

AB-MAC is the closest variable-slot mobile AUV formation reference [17]. It considers broadcast information exchange in fully connected mobile UACNs and uses a control node to update frame timing and transmission sequence according to predicted topology. This narrative is valuable for peer-mobile UUV communication because it connects formation control, periodic state exchange, variable slot length, and frame-by-frame scheduling. The limitation is also clear: AB-MAC mainly targets broadcast information exchange with deterministic geometry-based timing. It optimizes variable slot lengths and transmission sequence, but it does not calibrate receiver-side timing constraints from empirical non-Gaussian, correlated, or bursty propagation-delay residuals. In this paper, AB-MAC is therefore treated as an important reference and deterministic variable-slot baseline, not as the proposed method.

### C. Frame Timing, Spatial Reuse, and Packet Delay Modeling

The next step after variable slot timing is to make receiver-side conflicts and packet delay explicit. Space-time-coupled MAC shows that underwater access decisions must jointly consider transmission time and propagation delay [18]. Packet-level slot scheduling moves from node turns to packet opportunities and queue-aware timing [19]. Spatial-reuse scheduling uses interference relations to allow transmissions that do not collide at receivers, and robust spatial reuse studies add protection against uncertain conflict behavior [20], [21]. These works support using a receiver-side conflict graph as a frame-level abstraction.

AS-MAC contributes a different but important modeling lesson [22]. In AUV-assisted networks with bidirectional traffic, the direction relationship between the scheduling sequence and data flow changes both packet waiting delay and slot length. Although its scenario is fixed-node-dominated and chain-like, its sequence-slot and packet-delay modeling motivates this paper's RC-PDM: packet delivery must be evaluated through opportunity order, payload aggregation, forwarding precedence, and frame repetition. The present work shifts this coupling from deterministic sequence-slot evaluation to peer-mobile reusable variable-slot frame timing.

Multi-AUV broadcast scheduling and parity group-graph coloring for AUV-aided data collection further show that topology-dependent scheduling remains important when AUV motion, graph constraints, and repeated data exchange are coupled [23], [24]. These studies motivate candidate-frame generation and graph-based feasibility checks, while the proposed framework focuses on residual-calibrated timing and packet-delay evaluation for each candidate frame.

### D. Delay Uncertainty and Residual-Robust Scheduling

Propagation-delay uncertainty can invalidate a deterministic schedule even when nominal geometry suggests no collision. Fixed guard intervals are simple, but they waste channel time when applied uniformly. Link-level residual margins are more adaptive, yet they still miss the pairwise nature of receiver-side collision: two residuals may cancel when they move together or compress a separation when they move in opposite directions. Robust spatial reuse scheduling recognizes uncertainty at the conflict level [21], while NSPP-MAC models node position perturbation using Gaussian chance constraints in a star-topology scheduled MAC [25].

Delay-state uncertainty is also connected to synchronization and localization. High-latency acoustic time synchronization, joint synchronization/localization, AUV navigation, underwater localization, and multi-UUV ranging studies show that TOA/TDOA, modem timestamps, navigation filters, and localization outputs can all feed the propagation-delay state used by a MAC scheduler [26]-[30]. This paper treats those estimators as delay-state providers rather than as part of the MAC contribution. The gap is that existing works have not jointly considered reusable variable-slot periodic frame evaluation and conflict-pair residual-calibrated timing for peer-mobile UUV communication under non-Gaussian, correlated, and bursty propagation-delay residuals.

For evaluation support, SUNSET, Aqua-Sim, Aqua-Psim, and real-sea MAC comparison studies provide simulation, emulation, and field-test references [31]-[34]. POMDP-based dynamic slot management is also useful as a candidate-generation or adaptive baseline reference, but it is not the main optimization layer in this paper [35].

## III. System Model

### A. Rolling Peer-Mobile Communication Cycle

Consider a small team of $N$ mobile UUVs. At communication cycle $k$, the current directed peer graph is

$$
\mathcal G_k=(\mathcal V,\mathcal E_k),
$$

where $\mathcal V=\{1,\ldots,N\}$ and $\mathcal E_k$ contains feasible acoustic links during the current communication interval. The graph is treated as quasi-static only within $[t_{0,k},t_{0,k}+T_k^{\mathrm{int}}]$. A new cycle updates the graph, delay-state records, residual windows, traffic, and candidate frames.

One UUV may act as a temporary schedule organizer in cycle $k$. The organizer collects delay-state summaries, evaluates candidate frames, and broadcasts the selected schedule. It is a control-plane role for the current cycle, not a fixed sink or permanent center. Organizer selection is outside the main contribution and may depend on mission role, connectivity, residual energy, previous-cycle state, or an external mission controller.

The packet set in cycle $k$ is

$$
\mathcal P_k=\mathcal P_k^{\mathrm{state}}
\cup
\mathcal P_k^{\mathrm{meas}}
\cup
\mathcal P_k^{\mathrm{cmd}},
$$

where state packets support navigation or formation control, measurement packets support sensing or ranging, and command packets carry scheduling or mission-control information. Each UUV may be a source, relay, or destination. Routing, organizer selection, and packet assignment are treated as input interfaces; this paper evaluates candidate frames.

### B. Candidate Reusable Variable-Slot Periodic TDMA Frame

The candidate frame set is

$$
\Pi_k=\{\pi_k^{(1)},\pi_k^{(2)},\ldots,\pi_k^{(B)}\}.
$$

A candidate reusable variable-slot periodic TDMA frame is

$$
\pi=(\mathcal O_1,\mathcal O_2,\ldots,\mathcal O_M),
$$

where $\mathcal O_m$ is the set of transmission opportunities assigned to slot $m$. A slot may contain a single opportunity or multiple mutually non-conflicting opportunities. This is the main frame object: the frame is not restricted to one transmitter per slot.

Each opportunity is

$$
o=(e_o,\mathcal B_o,L_o,T_o^{\mathrm{tx}}),
$$

where $e_o=(i,j)$ is the directed acoustic link, $\mathcal B_o\subseteq\mathcal P_k$ is the packet set carried by the opportunity, $L_o$ is the aggregated payload length, and $T_o^{\mathrm{tx}}$ is the transmission duration. Let $m(o)$ denote the slot index of opportunity $o$.

The reusable slot condition is

$$
(o,u)\notin\mathcal C_k^\pi,\qquad
\forall o,u\in\mathcal O_m,\ o\ne u.
$$

Thus, slot reuse is controlled by the receiver-side conflict graph. If a slot has only one opportunity, this condition is trivially satisfied. If it has multiple opportunities, the candidate-frame generator must ensure that all opportunities in the slot are mutually non-conflicting. The proposed method evaluates such candidate frames; it does not optimize all possible opportunity groupings.

### C. Payload Aggregation and Packet Precedence

Payload aggregation is modeled as

$$
L_o=L_{\mathrm{hdr}}+\sum_{p\in\mathcal B_o}L_p,
$$

$$
T_o^{\mathrm{tx}}=T_{\mathrm{pre}}+\frac{L_o}{R},
$$

where $L_{\mathrm{hdr}}$ is header length, $T_{\mathrm{pre}}$ is preamble or acquisition time, and $R$ is acoustic data rate. The set $\mathcal B_o$ is given by the candidate-frame generator and packet precedence rules. A non-preemptive aggregated transmission assumption is used: all packets in an aggregated opportunity are considered available for forwarding only after the entire aggregated transmission is completed. Packet-level ordering inside an aggregated opportunity is left to future extensions.

Each packet $p\in\mathcal P_k$ is described by

$$
p=(s_p,d_p,g_p,L_p,w_p,\mathcal H_p),
$$

where $s_p$ and $d_p$ are the source and destination, $g_p$ is the generation time, $L_p$ is the payload length, $w_p\ge0$ is a mission weight, and

$$
\mathcal H_p=(o_{p,1},o_{p,2},\ldots,o_{p,h_p})
$$

is the opportunity chain used by packet $p$ in the candidate frame. The chain is an input to the evaluation layer. If a required opportunity is absent, or if precedence cannot be satisfied within the communication interval, the frame is infeasible for that packet.

### D. Delay-State Interface

For each candidate link $e\in\mathcal E_k$, the MAC layer receives

$$
\mathcal I_{e,k}
=
(\hat d_{e,k}, r_{e,k-L:k-1}, \bar r_{e,k}, \tilde d_{e,k}, p^{link}_{e,k}, \nu_{e,k}).
$$

Here $\hat d_{e,k}$ is the nominal propagation delay, $r_{e,k-L:k-1}$ is a residual window, $\bar r_{e,k}$ is the residual center, $\tilde d_{e,k}$ is the residual-centered nominal delay, $p^{link}_{e,k}$ is an optional link-quality score, and $\nu_{e,k}$ is an optional NLOS or bias indicator. The residual-centered delay is

$$
\tilde d_{e,k}=\hat d_{e,k}+\bar r_{e,k}.
$$

The delay-state provider may use TOA/TDOA, modem timestamps, synchronization and localization filters, residual replay from Bellhop/NS-3, or other estimators. The MAC layer uses the output and does not require the estimator's internal optimization model.

### E. Receiver-Side Conflict Graph

For a candidate frame $\pi$, define the ordered opportunity conflict graph

$$
\mathcal C_k^\pi
\subseteq
\{(o,u):o,u\in\cup_{m=1}^{M}\mathcal O_m,\ o\ne u\}.
$$

The ordered pair $(o,u)$ means that when $o$ is earlier than $u$ in the cyclic frame order, the receiver-side arrival of $u$ must be separated from the arrival interval of $o$. The conflict set can be decomposed as

$$
\mathcal C_k^\pi
=
\mathcal C_{k,\mathrm{rx}}^\pi
\cup
\mathcal C_{k,\mathrm{int}}^\pi
\cup
\mathcal C_{k,\mathrm{hd}}^\pi.
$$

The set $\mathcal C_{k,\mathrm{rx}}^\pi$ contains same-receiver conflicts, $\mathcal C_{k,\mathrm{int}}^\pi$ contains interference-domain conflicts, and $\mathcal C_{k,\mathrm{hd}}^\pi$ contains half-duplex conflicts. The main contribution starts after this graph is available: given $\mathcal C_k^\pi$, the paper calibrates residual guards and computes frame timing. The main experiments may use same-receiver plus optional interference-domain conflicts, while half-duplex edges can be added as an ablation.

## IV. Conflict-Pair Differential Residual Guard

### A. Ordered Differential Residual

For opportunities $o$ and $u$, let their links be $e_o$ and $e_u$. The centered differential residual is

$$
z_{ou,\tau}
=
(r_{e_o,\tau}-\bar r_{e_o,k})
-
(r_{e_u,\tau}-\bar r_{e_u,k}),
\qquad
\tau\in\mathcal W_{ou,k},
$$

where $\mathcal W_{ou,k}$ is the common residual window of the two links. A positive $z_{ou,\tau}$ indicates historical compression for the ordered separation from $o$ to $u$, because the earlier arrival residual increased relative to the later arrival residual. This pairwise quantity is different from adding two independent link margins.

### B. Guard Components

The one-sided tail component is

$$
q_{ou,k}^{\mathrm{tail}}
=
\gamma
\max_{\tau\in\mathcal W_{ou,k}}
[z_{ou,\tau}]_+,
$$

where $\gamma\ge1$ controls conservatism and $[x]_+=\max\{x,0\}$. The covariance-scale component uses empirical residual covariance. For links $e_o$ and $e_u$,

$$
s_{ou,k}^2
=
S_{e_o e_o,k}
+
S_{e_u e_u,k}
-
2S_{e_o e_u,k},
$$

$$
q_{ou,k}^{\mathrm{cov}}=\rho s_{ou,k},
$$

where $\rho\ge0$ is a validation-tuned scale parameter. Positive residual correlation reduces the differential scale, while negative or weak correlation increases it.

The final ordered guard is

$$
q_{ou,k}
=
q_{\min}
+
\max\{q_{ou,k}^{\mathrm{tail}},q_{ou,k}^{\mathrm{cov}}\},
$$

where $q_{\min}$ accounts for timestamping, synchronization, and modem timing uncertainty. If the residual window is too short, a fallback guard based on fixed design margin or link-level residual envelopes may be used and logged separately.

### C. Interpretation

The guard $q_{ou,k}$ serves receiver-side arrival separation. It does not assume Gaussian perturbations and does not claim a deterministic collision-free guarantee under all residual realizations. Instead, it uses empirical residual evidence to protect the timing relation most relevant to collision: the differential arrival residual of an ordered conflict pair. Its effect must be validated through empirical collision rate, cross-frame collision rate, guard overhead, delay, and utilization.

## V. RC-FTM: Residual-Calibrated Frame Timing Model

### A. Variable Slot Start Times

For a candidate frame $\pi=(\mathcal O_1,\ldots,\mathcal O_M)$, define relative slot start times

$$
s_1=0,\quad s_2,\ldots,s_M,
$$

and frame length $F_\pi$. Slot durations are

$$
\tau_m=s_{m+1}-s_m,\qquad m=1,\ldots,M-1,
$$

and the cyclic interval from the last slot to the first slot of the next frame is

$$
\tau_M=F_\pi-s_M.
$$

For any slots $m$ and $n$, the periodic interval from slot $m$ to slot $n$ is

$$
\Delta s_{mn}=
\begin{cases}
s_n-s_m, & n>m,\\
F_\pi-s_m+s_n, & n\le m.
\end{cases}
$$

This definition makes cross-frame timing constraints explicit.

### B. Slot Duration Constraints

Each slot must be long enough for the longest opportunity assigned to that slot:

$$
s_{m+1}-s_m
\ge
\max_{o\in\mathcal O_m}T_o^{\mathrm{tx}},
\qquad m=1,\ldots,M-1,
$$

$$
F_\pi-s_M
\ge
\max_{o\in\mathcal O_M}T_o^{\mathrm{tx}}.
$$

If a hardware minimum slot duration $T_s^{\mathrm{hw}}$ is required, the right-hand side can be replaced by $\max\{\max_{o\in\mathcal O_m}T_o^{\mathrm{tx}},T_s^{\mathrm{hw}}\}$.

### C. Cyclic Residual-Calibrated Conflict Constraints

For any ordered conflict pair $o\in\mathcal O_m$ and $u\in\mathcal O_n$ with $m\ne n$, RC-FTM imposes

$$
\Delta s_{mn}
+
\tilde d_{e_u,k}
-
\tilde d_{e_o,k}
\ge
T_o^{\mathrm{tx}}
+
q_{ou,k}.
$$

The left-hand side is the residual-centered separation between the arrival start of $u$ and the transmission-start-aligned arrival of $o$. The right-hand side includes the transmission duration of $o$ and the ordered residual guard. Opportunities in the same slot do not use this timing separation; they must satisfy the non-conflict condition during frame construction.

### D. RC-FTM Optimization

Given a candidate frame $\pi$, RC-FTM computes

$$
F_\pi^\star
=
\min_{\{s_m\},F_\pi} F_\pi
$$

subject to slot duration constraints, cyclic residual-calibrated conflict constraints, optional hardware minimum slot duration, and optional schedule deadline constraints. The corresponding optimized timing is $\{s_m^\star\}_{m=1}^M$ and $F_\pi^\star$.

Variable-slot scheduling itself is not the core novelty. The key point is that conflict-pair residual guards are embedded into frame timing constraints. Equal-slot TDMA is used only as a constrained baseline or ablation. AB-MAC-style deterministic variable-slot scheduling can be interpreted as a baseline that removes residual guards or replaces them with nominal geometry-based margins.

## VI. RC-PDM and Frame Selection

### A. Variable-Slot Periodic Packet Delay

For packet $p$ with opportunity chain

$$
\mathcal H_p=(o_{p,1},o_{p,2},\ldots,o_{p,h_p}),
$$

let $o_{p,\ell}\in\mathcal O_{m(p,\ell)}$. In frame repetition $c$, the start time of this opportunity is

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

The residual-centered arrival time is

$$
A_{p,\ell}
=
S_{p,\ell}
+
T_{o_{p,\ell}}^{\mathrm{tx}}
+
\tilde d_{e_{p,\ell},k}.
$$

Packet delay is

$$
D_p=A_{p,h_p}-g_p.
$$

If a packet exceeds the communication interval or maximum frame repetition number, then $D_p=+\infty$ or the candidate frame is marked infeasible. RC-PDM computes nominal residual-centered delivery delay. Collision risk is controlled through RC-FTM constraints; empirical collision statistics require residual realization sampling in simulation or replay.

### B. Frame Selection Objective

The default objective is

$$
J(\pi)
=
\sum_{p\in\mathcal P_k}w_pD_p
+
\lambda_{\max}\max_{p\in\mathcal P_k}D_p.
$$

When the mission also penalizes update interval or channel occupation, the optional form is

$$
J(\pi)
=
\sum_{p\in\mathcal P_k}w_pD_p
+
\lambda_{\max}\max_{p\in\mathcal P_k}D_p
+
\lambda_F F_\pi,
$$

where $\lambda_FF_\pi$ represents frame occupation or update-interval cost. This term should be used carefully because packet delays already include waiting across frame repetitions.

The selected frame is

$$
\pi_k^\star
=
\arg\min_{\pi\in\Pi_k}J(\pi),
$$

with timing

$$
(\{s_m^\star\},F_{\pi_k^\star}^\star).
$$

## VII. Algorithm and Complexity

**Algorithm 1: Residual-Calibrated Reusable Variable-Slot Frame Evaluation**

**Input:** rolling peer graph $\mathcal G_k$, packet set $\mathcal P_k$, candidate frame set $\Pi_k$, delay-state records $\{\mathcal I_{e,k}\}$, receiver-side conflict graphs $\{\mathcal C_k^\pi\}$, residual window length $L$, guard parameters $\gamma,\rho,q_{\min}$, processing time $T_{\mathrm{proc}}$, and interval constraints.

**Output:** selected frame $\pi_k^\star$, timing $\{s_m^\star\}$, frame length $F_{\pi_k^\star}^\star$, packet-delay estimates, infeasible packet set, and objective value.

1. Update the rolling peer graph and packet set for communication cycle $k$.
2. Receive or generate candidate reusable variable-slot frames $\Pi_k$.
3. For every candidate opportunity link, compute $\bar r_{e,k}$ and $\tilde d_{e,k}$ from the delay-state interface.
4. Check within-slot non-conflict conditions for each reusable slot group.
5. For each ordered conflict pair, compute $q_{ou,k}$ from differential residual histories.
6. Solve RC-FTM for each candidate frame to obtain $\{s_m^\star\}$ and $F_\pi^\star$.
7. Evaluate packet delays through RC-PDM.
8. Reject infeasible frames and select the minimum-objective frame.

Residual-center computation costs $O(|\mathcal E_k|L)$. Guard construction costs $O(|\mathcal C_k^\pi|L)$ per frame. RC-FTM has $M$ timing variables plus $F_\pi$ and linear slot-duration and conflict constraints; for small UUV teams it can be solved directly as a compact linear program or difference-constraint timing problem. RC-PDM costs $O(H_k)$, where

$$
H_k=\sum_{p\in\mathcal P_k}h_p.
$$

For $B=|\Pi_k|$, the dominant evaluation cost is

$$
O\left(
|\mathcal E_k|L
+
B(|\mathcal C_k^\pi|L+\mathrm{LP}_\pi+H_k)
\right),
$$

where $\mathrm{LP}_\pi$ is the cost of solving the RC-FTM timing problem for candidate $\pi$. Candidate generation is reported separately because it may come from geometry, traffic priority, previous-frame perturbation, enumeration, or learning-based slot management [35].

## VIII. Performance Evaluation Design

### A. Scenarios

The main evaluation should use rolling communication cycles in small peer UUV teams. Recommended scenarios are:

1. **Corridor / chain peer UUV:** multi-hop forwarding and order-dependent delay dominate.
2. **Diamond / mesh peer UUV:** multiple paths and receiver-side conflicts test conflict-pair guard behavior.
3. **Local cluster with spatial reuse:** reusable slot groups can contain multiple mutually non-conflicting opportunities.
4. **Mobile topology update across cycles:** graph, delay state, residual windows, and selected frame change across cycles.
5. **Formation-broadcast extension:** a fully connected formation broadcast scenario is used only to test adaptability against AB-MAC-style deterministic variable-slot scheduling.

### B. Baselines

Baselines should use the same packet set, delay-state input, candidate set when possible, and objective definition. Recommended baselines are:

1. deterministic variable-slot scheduling without residual guards;
2. AB-MAC-style deterministic variable-slot scheduling in the formation-broadcast extension scenario [17];
3. equal-slot TDMA constrained baseline;
4. fixed-guard variable-slot scheduling;
5. link-level residual guard;
6. NSPP-MAC-style Gaussian guard adapted to the same candidate frames [25];
7. AS-MAC-style sequence-slot baseline in chain-like cases [22];
8. proposed conflict-pair residual-calibrated reusable variable-slot frame timing.

### C. Ablations and Metrics

Ablations should include variable-slot versus equal-slot; reusable slot groups versus one-opportunity-per-slot; deterministic geometry-based timing versus residual-calibrated timing; tail-only, covariance-only, and full guard; same-receiver conflict versus interference-domain conflict; with and without payload aggregation; and non-cyclic versus cyclic timing constraints.

Metrics should include empirical collision rate, cross-frame collision rate, frame length, update interval, weighted packet delay, maximum packet delay, command packet delay, channel utilization, average guard overhead, selected frame stability, residual-window sensitivity, computation time, and infeasible-frame ratio. Simulation can start with controlled residual models and then move to SUNSET, Aqua-Sim, Aqua-Psim, or sea-trial-inspired replay frameworks [31]-[34].

## IX. Discussion and Limitations

The framework evaluates finite candidate frames. It does not jointly optimize routing, organizer selection, and packet assignment. This scope is intentional: in small peer-mobile UUV teams, frame evaluation must be repeated frequently, and the candidate generator may be mission-specific. The proposed RC-FTM/RC-PDM layer provides a timing and delay evaluation interface that can sit below different candidate generators.

The residual guard is empirical. It can reduce collision risk under correlated and bursty delay residuals, but it cannot guarantee collision-free operation under arbitrary environmental shifts. Sudden sound-speed profile changes, long observation gaps, or unmodeled modem timing errors may require fallback guards or schedule expiration. These cases should be reported explicitly in evaluation rather than hidden in average delay metrics.

The conflict graph is assumed to be available to the timing layer. Same-receiver conflicts are straightforward; interference-domain and half-duplex edges depend on modem behavior, acoustic interference thresholds, and decoding capability. They are therefore evaluated as configurable conflict sets rather than as a new physical interference model.

## X. Conclusion

This paper reformulated peer-mobile UUV scheduled communication as residual-calibrated reusable variable-slot periodic TDMA frame evaluation. The model uses slot groups of mutually non-conflicting transmission opportunities, a delay-state interface, receiver-side conflict graphs, ordered conflict-pair differential residual guards, RC-FTM, and a variable-slot periodic RC-PDM. The central mechanism is not variable-slot scheduling alone, but residual-calibrated conflict-pair timing.

By moving from an equal-slot slot-length model to variable-slot RC-FTM, the framework can represent spatial reuse, frame-by-frame timing, payload aggregation, cyclic conflict constraints, and slot rollover within one evaluation pipeline. It positions AB-MAC as a deterministic variable-slot reference, AS-MAC as a sequence-slot and packet-delay modeling reference, and NSPP-MAC as a Gaussian robust scheduling baseline. The resulting paper direction is a peer-mobile residual-calibrated MAC evaluation framework that remains compatible with practical delay-state providers and simulation or sea-trial validation.

## References

[1] Y. Yang, Y. Xiao, and T. Li, "A Survey of Autonomous Underwater Vehicle Formation: Performance, Formation Control, and Communication Capability," *IEEE Communications Surveys & Tutorials*, vol. 23, no. 2, pp. 815-841, 2021, doi: 10.1109/COMST.2021.3059998.

[2] J. Connor, B. Champion, and M. A. Joordens, "Current Algorithms, Communication Methods and Designs for Underwater Swarm Robotics: A Review," *IEEE Sensors Journal*, vol. 21, no. 1, pp. 153-169, Jan. 2021, doi: 10.1109/JSEN.2020.3013265.

[3] T. Qiu, Z. Zhao, T. Zhang, C. Chen, and C. L. P. Chen, "Underwater Internet of Things in Smart Ocean: System Architecture and Open Issues," *IEEE Transactions on Industrial Informatics*, vol. 16, no. 7, pp. 4297-4307, Jul. 2020, doi: 10.1109/TII.2019.2946618.

[4] D. B. Kilfoyle and A. B. Baggeroer, "The State of the Art in Underwater Acoustic Telemetry," *IEEE Journal of Oceanic Engineering*, vol. 25, no. 1, pp. 4-27, Jan. 2000, doi: 10.1109/48.820733.

[5] M. Stojanovic and J. Preisig, "Underwater Acoustic Communication Channels: Propagation Models and Statistical Characterization," *IEEE Communications Magazine*, vol. 47, no. 1, pp. 84-89, Jan. 2009, doi: 10.1109/MCOM.2009.4752682.

[6] S. Jiang, "State-of-the-Art Medium Access Control (MAC) Protocols for Underwater Acoustic Networks: A Survey Based on a MAC Reference Model," *IEEE Communications Surveys & Tutorials*, vol. 20, no. 1, pp. 96-131, First Quarter 2018, doi: 10.1109/COMST.2017.2768802.

[7] Y. Zhu, Z. Peng, J.-H. Cui, and H. Chen, "Toward Practical MAC Design for Underwater Acoustic Networks," *IEEE Transactions on Mobile Computing*, vol. 14, no. 4, pp. 872-886, Apr. 2015, doi: 10.1109/TMC.2014.2330299.

[8] N. Chirdchoo, W.-S. Soh, and K. C. Chua, "Aloha-Based MAC Protocols With Collision Avoidance for Underwater Acoustic Networks," in *Proc. IEEE INFOCOM*, 2007, pp. 2271-2275, doi: 10.1109/INFCOM.2007.263.

[9] H.-H. Ng, W.-S. Soh, and M. Motani, "MACA-U: A Media Access Protocol for Underwater Acoustic Networks," in *Proc. IEEE GLOBECOM*, 2008, pp. 1-5, doi: 10.1109/GLOCOM.2008.ECP.165.

[10] M. Molins and M. Stojanovic, "Slotted FAMA: A MAC Protocol for Underwater Acoustic Networks," in *Proc. OCEANS 2006 - Asia Pacific*, 2006, pp. 1-7, doi: 10.1109/OCEANSAP.2006.4393832.

[11] Y. Noh et al., "DOTS: A Propagation Delay-Aware Opportunistic MAC Protocol for Mobile Underwater Networks," *IEEE Transactions on Mobile Computing*, vol. 13, no. 4, pp. 766-782, Apr. 2014, doi: 10.1109/TMC.2013.2297703.

[12] R. Zhang, X. Cheng, X. Cheng, and L. Yang, "Interference-Free Graph Based TDMA Protocol for Underwater Acoustic Sensor Networks," *IEEE Transactions on Vehicular Technology*, vol. 67, no. 5, pp. 4008-4019, May 2018, doi: 10.1109/TVT.2017.2778752.

[13] H. Mo, Z. Peng, Z. Zhou, and J.-H. Cui, "A Two-Phase Broadcast Scheme for Underwater Acoustic Networks," in *Proc. IEEE GLOBECOM*, 2014, pp. 289-294, doi: 10.1109/GLOCOM.2014.7036822.

[14] S. Lmai, M. Chitre, C. Laot, and S. Houcke, "Throughput-Efficient Super-TDMA MAC Transmission Schedules in Ad Hoc Linear Underwater Acoustic Networks," *IEEE Journal of Oceanic Engineering*, vol. 42, no. 1, pp. 156-174, Jan. 2017, doi: 10.1109/JOE.2016.2537659.

[15] R. Diamant and L. Lampe, "Spatial Reuse Time-Division Multiple Access for Broadcast Ad Hoc Underwater Acoustic Communication Networks," *IEEE Journal of Oceanic Engineering*, vol. 36, no. 2, pp. 172-185, Apr. 2011, doi: 10.1109/JOE.2011.2107950.

[16] G. E. Burrowes, J. Brown, and J. Y. Khan, "Adaptive Space Time - Time Division Multiple Access (AST-TDMA) Protocol for an Underwater Swarm of AUV's," in *Proc. MTS/IEEE OCEANS - Bergen*, 2013, pp. 1-10, doi: 10.1109/OCEANS-Bergen.2013.6608031.

[17] M. Liu, X. Zhuo, Y. Yuan, Y. Lu, Y. Wei, X. Tu, and F. Qu, "Adaptive Scheduling MAC Protocol in Underwater Acoustic Broadcast Communications for AUV Formation," *IEEE Internet of Things Journal*, vol. 10, no. 8, pp. 6887-6901, Apr. 2023, doi: 10.1109/JIOT.2022.3227265.

[18] W. Chen, Q. Guan, H. Yu, F. Ji, and F. Chen, "Medium Access Control Under Space-Time Coupling in Underwater Acoustic Networks," *IEEE Internet of Things Journal*, vol. 8, no. 15, pp. 12398-12409, Aug. 2021, doi: 10.1109/JIOT.2021.3063462.

[19] M. Liu, X. Zhuo, Y. Wei, Y. Wu, and F. Qu, "Packet-Level Slot Scheduling MAC Protocol in Underwater Acoustic Sensor Networks," *IEEE Internet of Things Journal*, vol. 8, no. 11, pp. 8990-9004, Jun. 2021, doi: 10.1109/JIOT.2021.3056052.

[20] R. Diamant, P. Casari, F. Campagnaro, and M. Zorzi, "Leveraging the Near-Far Effect for Improved Spatial-Reuse Scheduling in Underwater Acoustic Networks," *IEEE Transactions on Wireless Communications*, vol. 16, no. 3, pp. 1480-1493, Mar. 2017, doi: 10.1109/TWC.2016.2646682.

[21] R. Diamant, G. N. Shirazi, and L. Lampe, "Robust Spatial Reuse Scheduling in Underwater Acoustic Communication Networks," *IEEE Journal of Oceanic Engineering*, vol. 39, no. 1, pp. 32-46, Jan. 2014, doi: 10.1109/JOE.2013.2239812.

[22] J. Guo, S. Song, J. Liu, M. Pan, J.-H. Cui, and G. Han, "AS-MAC: An Adaptive Scheduling MAC Protocol for Reducing the End-to-End Delay in AUV-Assisted Underwater Acoustic Networks," *IEEE Transactions on Mobile Computing*, vol. 24, no. 2, pp. 1197-1211, Feb. 2025, doi: 10.1109/TMC.2024.3475428.

[23] T. Qiu, Y. Li, and X. Feng, "Optimal Broadcast Scheduling Algorithm for a Multi-AUV Acoustic Communication Network," *IEEE/ACM Transactions on Networking*, vol. 31, no. 5, pp. 2058-2069, Oct. 2023, doi: 10.1109/TNET.2022.3232956.

[24] J. Jiang, W. Tian, G. Han, and F. Zhang, "A Medium Access Control Protocol Based on Parity Group-Graph Coloring for Underwater AUV-Aided Data Collection," *IEEE Internet of Things Journal*, vol. 11, no. 4, pp. 5967-5979, Feb. 2024, doi: 10.1109/JIOT.2023.3309251.

[25] M. Yu, Y. Jin, Q. Wei, C. He, and J. Han, "A Robust Underwater Scheduled MAC Protocol Against Node Position Perturbation," *IEEE Wireless Communications Letters*, vol. 15, pp. 3333-3337, 2026, doi: 10.1109/LWC.2026.3697758.

[26] A. A. Syed and J. Heidemann, "Time Synchronization for High Latency Acoustic Networks," in *Proc. IEEE INFOCOM*, 2006, pp. 1-12, doi: 10.1109/INFOCOM.2006.161.

[27] J. Liu, Z. Wang, J.-H. Cui, S. Zhou, and B. Yang, "A Joint Time Synchronization and Localization Design for Mobile Underwater Sensor Networks," *IEEE Transactions on Mobile Computing*, vol. 15, no. 3, pp. 530-543, Mar. 2016, doi: 10.1109/TMC.2015.2410777.

[28] L. Paull, S. Saeedi, M. Seto, and H. Li, "AUV Navigation and Localization: A Review," *IEEE Journal of Oceanic Engineering*, vol. 39, no. 1, pp. 131-149, Jan. 2014, doi: 10.1109/JOE.2013.2278891.

[29] H.-P. Tan, R. Diamant, W. K. G. Seah, and M. Waldmeyer, "A Survey of Techniques and Challenges in Underwater Localization," *Ocean Engineering*, vol. 38, no. 14-15, pp. 1663-1676, Oct. 2011, doi: 10.1016/j.oceaneng.2011.07.017.

[30] G. Cario, A. Casavola, V. Djapic, P. Gjanci, M. Lupia, C. Petrioli, and D. Spaccini, "Clock Synchronization and Ranging Estimation for Control and Cooperation of Multiple UUVs," in *Proc. OCEANS 2016 - Shanghai*, 2016, pp. 1-9, doi: 10.1109/OCEANSAP.2016.7485481.

[31] C. Petrioli, R. Petroccia, J. R. Potter, and D. Spaccini, "The SUNSET Framework for Simulation, Emulation and At-Sea Testing of Underwater Wireless Sensor Networks," *Ad Hoc Networks*, vol. 34, pp. 224-238, Nov. 2015, doi: 10.1016/j.adhoc.2014.08.012.

[32] P. Xie, Z. Zhou, Z. Peng, H. Yan, T. Hu, J.-H. Cui, Z. Shi, Y. Fei, and S. Zhou, "Aqua-Sim: An NS-2 Based Simulator for Underwater Sensor Networks," in *Proc. OCEANS 2009*, 2009, pp. 1-7, doi: 10.23919/OCEANS.2009.5422081.

[33] J. Guo, J. Liu, S. Song, C. Zhang, H. Chen, and J.-H. Cui, "Aqua-Psim: A Semi-Physical Simulation Platform Based on NS3 for Underwater Acoustic Network," in *Proc. 15th International Conference on Underwater Networks & Systems*, 2021, pp. 1-5, doi: 10.1145/3491315.3491337.

[34] L. Pu, Y. Luo, H. Mo, S. Le, Z. Peng, J.-H. Cui, and Z. Jiang, "Comparing Underwater MAC Protocols in Real Sea Experiments," *Computer Communications*, vol. 56, pp. 47-59, Feb. 2015, doi: 10.1016/j.comcom.2014.09.006.

[35] W. Xie, X. Shen, L. Sun, C. Wang, Y. Yan, and H. Wang, "Dynamic Optimization of Slot Management MAC Protocol for Large-Scale IoUT Based on POMDP," *IEEE Internet of Things Journal*, vol. 12, no. 15, pp. 29784-29796, Aug. 2025, doi: 10.1109/JIOT.2025.3568929.
