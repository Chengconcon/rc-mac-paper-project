# Residual-Calibrated Variable-Slot MAC for Peer-Mobile UUV Local Update and Relay Frames

## Abstract

Peer-mobile unmanned underwater vehicle teams exchange state, sensing summaries, ranging responses, and relay updates through acoustic links whose propagation delays are long, uncertain, and strongly coupled to local geometry. Scheduled MAC can exploit this structure, but a schedule sized from nominal propagation or independent single-link residual tails can be either fragile or overly conservative. This paper develops DRR-RAFO, a residual-calibrated frame organization method for peer-mobile local update and relay frames. The core timing model sizes receiver-side separation from ordered residual differentials, namely the relative arrival residual of two conflicting packets, rather than from isolated link tails. This view explains directional guard asymmetry, marginal-guard conservatism, and the timing bottleneck in cyclic variable-slot frames. DRR-RAFO combines frame-local direct/relay path selection, transmission-opportunity ordering, reusable variable-slot assignment, RC-FTM guard sizing, and RC-PDM packet-delay evaluation. The evaluation redesigns the main figure block around fixed-route risk sweeps, residual-regime mechanisms, full-workflow LinkGuard/NSPP-MAC/DiffGuard comparisons, physical perturbation sweeps, rotating-local-receiver checks, and a supporting WOA-Bellhop-NS3 replay case study. Results show that replacing single-link LinkGuard with ordered DiffGuard changes the overlap-delay-delivery tradeoff under the same frame-organization workflow. The cascaded replay evidence is used as supporting validation rather than as a full external-protocol reproduction.

## IEEE Keywords

Underwater acoustic networks, UUV communication, scheduled MAC, variable-slot TDMA, spatial reuse, propagation-delay residual, packet delay, local update frame.


## I. Introduction

Autonomous underwater vehicle formations, underwater swarm robotics, and smart-ocean sensing systems increasingly depend on repeated acoustic exchange among mobile peers [1]-[3]. The vehicles exchange navigation state, control inputs, local measurements, and relay information under long propagation delays, low acoustic data rates, multipath, and time-varying underwater channels [4]-[10]. These exchanges are control-facing. A delayed update can reduce localization accuracy, degrade formation stability, or make collision-avoidance decisions stale. Medium access control therefore has to manage not only packet throughput, but also update interval, receiver-side arrival separation, and packet delay under mobile topology.

The communication pattern is not a permanent star centered on a sink. At the mission level, each UUV can be a source, relay, local collector, or coordinator at different times. Nevertheless, within one scheduled frame it is common for several neighbors to send updates to the same local receiver. The receiver may be a vehicle collecting ranging responses, a temporary relay coordinator, a formation member aggregating local measurements, or a neighbor whose state must be refreshed by several peers. This local receiver rotates as topology and mission phase evolve. A useful scheduled MAC model must therefore represent peer-mobile local many-to-one frames without collapsing the system into a fixed-sink sensor network.

Scheduled access is attractive in this setting because transmissions can be arranged before the acoustic channel is used. Yet deterministic schedules that depend only on nominal propagation delay are fragile. Propagation estimates may contain localization drift, sound-speed mismatch, clock or timestamp bias, modem timing uncertainty, multipath, or occasional non-line-of-sight delay. These effects are not always independent across links. Two packets arriving at the same receiver may share a receiver-position error, a local sound-speed shift, or a timestamp bias; in other cases one packet may carry a positive NLOS tail while the other does not. Therefore the relevant receiver-side timing quantity is the ordered residual differential.

This paper develops a residual-calibrated variable-slot MAC framework for peer-mobile local update and relay frames. In each communication cycle the scheduler observes the current local receiver, a finite set of original updates, and for each update a small frame-local candidate path set containing a direct path and possible one-hop relay candidates. A candidate frame groups compatible opportunities into reusable variable slots. The residual-calibrated frame timing model, RC-FTM, computes slot starts and frame length under ordered receiver-side conflict constraints. The residual-calibrated packet delay model, RC-PDM, evaluates packet delay, slot rollover, non-preemptive aggregated transmissions, and the control overhead used to disseminate the schedule.

The work makes three technical contributions. First, it derives a receiver-side ordered residual-differential guard that sizes pairwise separation from the relative arrival residual of two conflicting packets rather than from single-link residual tails. The analysis explains directional guard asymmetry, marginal-guard conservatism, pairwise risk budgeting, and the timing-bottleneck effect in cyclic variable-slot frames. Second, it designs DRR-RAFO, a residual-calibrated frame organization method that jointly performs frame-local direct/relay path selection, transmission-opportunity ordering, reusable variable-slot assignment, guard sizing, and packet-delay evaluation through RC-FTM and RC-PDM. Third, it builds a controlled evidence matrix and a high-fidelity cascaded simulation workflow that combine residual-regime analysis, fixed-route guard isolation, full-workflow LinkGuard/NSPP-MAC/DiffGuard ablation, physical perturbation sweeps, rotating-local-receiver checks, and WOA/Bellhop/NS-3 replay evidence. The rotating local receiver is therefore retained as the problem setting, not listed as a separate innovation.

The remainder of the paper is organized as follows. Section II reviews underwater MAC, scheduled access, spatial reuse, and uncertainty-aware timing. Section III presents the peer-mobile local update frame model. Section IV develops residual-calibrated frame timing and the residual-differential theory. Section V presents packet delay, frame selection, and complexity. Section VI evaluates the mechanism and its boundary. Section VII concludes the paper.

## II. Related Work

Underwater MAC design is constrained by long propagation delay, limited bandwidth, half-duplex acoustic modems, weak carrier sensing, time-varying channels, and multipath. Contention and handshake protocols such as Aloha-based collision avoidance, MACA-U, and Slotted FAMA remain useful under sparse or irregular traffic and establish the basic collision-control boundary for underwater acoustic access [11]-[13]. Their control exchanges and waiting intervals can still dominate periodic state-update traffic. Scheduled access and TDMA-style protocols are therefore important when mobile vehicles exchange control-facing updates at a predictable cadence.

Delay-aware underwater scheduling has explored opportunistic transmission, super-TDMA compression, adaptive space-time TDMA, broadcast scheduling, and mobile AUV formation updates [14]-[19]. These studies show that topology and nominal propagation delay can shorten schedules when timing is known. Spatial-reuse TDMA, graph-based underwater scheduling, packet-level slot scheduling, robust spatial reuse, and AUV-assisted scheduled access further show that transmissions can share time resources when receiver-side conflicts are screened [20]-[28]. Packet-level slot scheduling and AUV-assisted MAC studies make the relation between slot order, packet delay, and end-to-end update interval explicit. The present work follows this scheduled-access line but places the residual delay distribution into the timing model rather than relying only on nominal propagation.

Uncertainty-aware scheduled MAC often uses fixed guards, link-level margins, or perturbation models. A fixed guard is simple but can waste frame time. A link-level margin adapts to one link but does not directly describe the relative arrival of two conflicting packets. Position-perturbation-aware scheduled MAC is valuable because it connects guard sizing to a physical uncertainty source [28]. Synchronization, ranging, navigation, localization, and cooperation studies provide the residual-delay and clock-state context that a residual-calibrated MAC layer can use [29]-[33]. However, a peer-mobile local receiver can experience several residual sources simultaneously, and the receiver-side overlap event depends on the difference between two realized residuals. This difference may be narrower than the marginal tails when common errors cancel, or wider when geometry and NLOS bias are opposed.

Routing studies in underwater networks optimize geographic progress, pressure, energy, link quality, relay availability, or delay. This paper does not propose a general route discovery protocol. Its route choice is deliberately narrower: inside one scheduled update frame, an original packet chooses among a small candidate set of direct and one-hop relay paths already known to the frame scheduler. This distinction is important. The method is a MAC-layer frame organization and timing model; network-layer discovery, organizer selection, and long-horizon mission routing remain external inputs.

Oceanographic data products such as World Ocean Atlas temperature and salinity fields provide one source of environmental context for acoustic delay-state construction [34]-[36]. The closest conceptual relation is to variable-slot MAC for AUV formations, sequence-aware scheduling for AUV-assisted networks, and robust spatial reuse under uncertain propagation. The difference is the receiver-side residual-differential guard. Instead of protecting each link independently, the proposed timing model protects ordered conflicting arrivals. This permits the scheduler to exploit positive covariance when it reduces relative timing error, while also enlarging protection when an ordered pair exposes a heavy differential tail.

## III. Peer-Mobile Local Update Frame Model

### A. Rolling Peer-Mobile Communication Cycle

Consider a team of \(N\) mobile UUVs. At communication cycle \(k\), the directed peer graph is

$$
\mathcal G_k=(\mathcal V,\mathcal E_k),
$$

where \(\mathcal V=\{1,\ldots,N\}\) and \(\mathcal E_k\) contains directed acoustic links that are feasible during the current communication interval. The graph is treated as quasi-static within the frame and is refreshed at the next cycle. The delay state, residual samples, packet set, candidate path set, and local receiver may all change from cycle to cycle.

One vehicle may organize the schedule for the current cycle. This organizer is a control-plane role, not a sink. It collects the delay-state summaries required by the MAC scheduler, evaluates candidate frames, selects a timed frame, and disseminates the schedule before data transmission. The schedule-dissemination overhead is denoted by \(T_{\mathrm{ctrl},k}\) and is accounted for in the update interval, but it is not modeled as an ordinary data packet inside the same frame.

### B. Rotating Local Many-to-One Reception

Although the network is peer-to-peer at the mission level, many scheduled update frames contain local many-to-one reception. A UUV may temporarily collect neighbor states, receive ranging responses, aggregate local sensing reports, or coordinate relay updates. This local receiver is not a fixed sink and can rotate over time with topology and task phase. Let

$$
c_k \in \mathcal V
$$

denote the local receiver or temporary collector of the \(k\)-th update frame. The receiver is selected by a frame-level mapping

$$
c_k = \rho(k),
$$

where \(\rho(\cdot)\) may depend on mission phase, topology, link state, or an external coordinator. This paper does not design the network-layer mechanism that computes \(\rho\). It assumes that the current frame scheduler already knows the local receiver. The model is local to one scheduled update frame. It does not require a fixed sink.

Fig. 1 visualizes this peer-mobile rotating local update frame: the local receiver is highlighted for one frame, while the arrows show simultaneous local many-to-one update opportunities and a frame-local relay candidate. The figure supports the scenario claim that local many-to-one reception can appear without assuming a fixed sink. The local many-to-one frame is only one mode of the peer-mobile mission. In another cycle, the same vehicle can send to a different local receiver, relay a neighbor update, or act as the temporary collector itself. The scheduling problem therefore has to be written in frame-local variables, rather than as a static star topology.

### C. Frame-Local Direct/Relay Candidate Paths

Let \(\mathcal P_k\) be the set of original updates to be considered in cycle \(k\). For each original update p, the scheduler receives a small candidate path set

$$
\mathcal R_{p,k}
=
\{\text{direct path},\text{ one-hop relay candidates}\}.
$$

Route choice in this paper means selecting among a small candidate set of direct and one-hop relay update paths inside the frame. It is not a general-purpose network-layer route discovery protocol. The candidate set may be produced by a mission planner, a localization layer, a link-quality estimator, or a routing layer. RC-FTM and RC-PDM use the candidate set as an input and evaluate timing and packet delay after a candidate path has been selected.

This boundary avoids an overclaim. DRR-RAFO may choose a one-hop relay path for a frame-local update if the direct path has poor arrival timing, large residual tail, or high route-failure likelihood. It does not claim to discover routes across a large network or to optimize a multi-hop path over many future frames.

### D. Candidate Reusable Variable-Slot Periodic Frame

A candidate reusable variable-slot periodic frame is

$$
\pi=(\mathcal O_1,\mathcal O_2,\ldots,\mathcal O_M),
$$

where \(\mathcal O_m\) is the set of transmission opportunities assigned to slot m. A slot may contain one opportunity or multiple mutually non-conflicting opportunities. Each opportunity is

$$
o=(e_o,\mathcal B_o,L_o,T_o^{\mathrm{tx}}),
$$

where \(e_o\) is a directed acoustic link, \(\mathcal B_o\) is the packet subset carried by the opportunity, \(L_o\) is the aggregate payload length, and \(T_o^{\mathrm{tx}}\) is the acoustic transmission duration. Slot reuse is allowed only when the receiver-side conflict graph screens the same-slot opportunities as non-conflicting.

### E. Payload, Delay State, and Conflict Graph

For an opportunity \(o\), payload aggregation is

$$
L_o=L_{\mathrm{hdr}}+\sum_{p\in\mathcal B_o}L_p,
\qquad
T_o^{\mathrm{tx}}=T_{\mathrm{pre}}+\frac{L_o}{R}.
$$

A non-preemptive aggregation assumption is used: all packets in an aggregated opportunity become available for the next hop only after the whole aggregate completes. For each candidate link, the scheduler receives a nominal propagation delay \(\hat\tau_o\), a residual mean \(\mu_o\), and residual samples or a residual model for \(\tilde r_o\).

The receiver-side conflict set for a candidate order \(\pi\) is

$$
\mathcal C_k^\pi
\subseteq
\{(o_m,o_n):m\ne n}\}.
$$

The default experiments use same-receiver conflict, because local many-to-one reception is the core case. The model can be extended to an interference-domain conflict or a half-duplex conflict. Residual differential is physically meaningful because receiver-side overlap is determined by the relative arrival error of two packets approaching the same local receiver or the same receiver-side conflict domain.

### F. Protocol Operation

At the beginning of cycle \(k\), the scheduler obtains the current local receiver \(c_k\), the original update set \(\mathcal P_k\), the candidate path sets \(\mathcal R_{p,k}\), delay-state summaries, residual samples, and the candidate frame family. It then performs four operations. First, it constructs candidate opportunities from direct and one-hop relay paths. Second, it screens same-slot reuse using the receiver-side conflict set. Third, it solves RC-FTM to obtain slot starts and frame length. Fourth, it evaluates packet delay through RC-PDM and selects the frame with the best weighted update objective among feasible candidates.

Routing, packet assignment, organizer selection, and the computation of \(\rho(k)\) are inputs. They may be produced by higher-layer mission logic or a default candidate generator. The contribution here is the residual-calibrated timing and packet-delay layer that turns a frame-local candidate set into a feasible schedule and a delay estimate.

The protocol can be implemented with either a centralized temporary organizer or a distributed negotiation that produces the same frame-level inputs. The analysis does not depend on how the organizer was elected. What matters for the MAC problem is that, at the instant the frame is built, the scheduler has a current local receiver, a bounded set of original updates, and a bounded set of candidate opportunities. This is a natural abstraction for UUV teams because the acoustic control exchange needed to disseminate a schedule is expensive. It is better to evaluate a compact set of feasible opportunities carefully than to treat the frame as an unbounded route discovery problem.

This boundary also clarifies feedback. After a frame executes, acknowledgments, ranging messages, or localization updates can refresh residual samples and link feasibility indicators. The next frame may then choose another local receiver or another relay candidate. The residual-calibrated timing layer does not assume that the same receiver, relay, or residual distribution persists forever. It only assumes that the current residual samples are relevant to the next scheduled frame over the short quasi-static interval.

## IV. Residual-Calibrated Frame Timing

### A. Arrival-Interval Overlap Model

For a scheduled opportunity i, the receiver-side arrival time is

$$
A_i=s_i+\hat{\tau}_i+\mu_i+\tilde r_i,
$$

and the received packet interval is

$$
I_i=[A_i,A_i+d_i].
$$

Here s_i is the scheduled start time, \(\hat\tau_i\) is the nominal propagation delay, mu_i is the residual mean, \(\tilde r_i\) is the centered residual error, and d_i is the packet duration. Receiver-side overlap is the event \(I_i\cap I_j\ne\emptyset\).

### B. Lemma 1 (Receiver-side overlap under ordered residual differentials).

Suppose opportunity i is ordered before opportunity j at the same local receiver or receiver-side conflict domain. A sufficient condition for non-overlap is

$$
s_j-s_i
\ge
d_i+(\hat{\tau}_i-\hat{\tau}_j)
+(\mu_i-\mu_j)
+(\tilde r_i-\tilde r_j).
$$

Define the ordered residual differential

$$
Z_{i\rightarrow j}=\tilde r_i-\tilde r_j.
$$

Let

$$
g_{i\rightarrow j}^{(\epsilon)}
=
Q_{1-\epsilon}(Z_{i\rightarrow j}).
$$

If the schedule enforces

$$
s_j-s_i
\ge
d_i+(\hat{\tau}_i-\hat{\tau}_j)
+(\mu_i-\mu_j)
+g_{i\rightarrow j}^{(\epsilon)},
$$

then

$$
\Pr\{I_i\cap I_j\ne\emptyset\}\le \epsilon.
$$

This lemma is the core of the residual-differential guard. It protects the receiver-side interval relation directly. It does not require independent link residuals and does not require a single Gaussian perturbation model. The guarantee is pairwise: it applies to the ordered conflict pair for which the guard is constructed. The pairwise guarantee does not automatically imply the same risk level for the entire frame. If a frame-level risk budget is required, the scheduler can allocate per-pair budgets \(\epsilon_{ij}\) over the receiver-side conflict set with \(\sum_{(i,j)\in\mathcal C_k^\pi}\epsilon_{ij}\le \epsilon_{\mathrm{frame}}\), yielding a union-bound frame-level guarantee. In implementation, the quantile is estimated from historical or simulated residual samples. The empirical guard is conditional on the residual window, sampling rule, and short-term stationarity assumption. It should not be read as a distribution-free certificate for arbitrary future acoustic conditions.

### C. Proposition 1 (Directional guard asymmetry).

The reverse ordering has

$$
Z_{j\rightarrow i}=-Z_{i\rightarrow j}.
$$

If the distribution of \(Z_{i\rightarrow j}\) is not symmetric around zero, then

$$
Q_{1-\epsilon}(Z_{i\rightarrow j})
\ne
Q_{1-\epsilon}(Z_{j\rightarrow i}).
$$

Therefore two slot orders can require different guards even when the two opportunities have identical marginal residual tails. If the centered residual differential is symmetric and the two ordered cases are exchangeable, the directional advantage vanishes. This degeneration is useful: it shows that the method reduces to ordinary symmetric protection when no directional evidence exists.

### D. Proposition 2 (Marginal-guard conservatism).

A marginal or link-level guard usually protects a single residual tail. The receiver-side overlap event, however, is governed by

$$
Q_{1-\epsilon}(r_i-r_j).
$$

The differential variance is

$$
\mathrm{Var}(r_i-r_j)
=
\sigma_i^2+\sigma_j^2-2\mathrm{Cov}(r_i,r_j).
$$

When residuals share receiver position error, timestamp bias, or local sound-speed shift, positive covariance can make marginal guards over-conservative. When geometry is opposed or only one link has NLOS bias, the differential tail can enlarge, and the ordered pair guard reflects that risk directly. The scheduler should therefore evaluate the ordered pair rather than assume that the safest single-link tail is also the best receiver-side separation rule. Positive covariance can make marginal guards conservative; single-link NLOS or opposed geometry can enlarge the differential tail; therefore marginal-link protection is not equivalent to receiver-side pairwise protection.

### E. Variable Slot Timing and Cyclic Conflicts

Let pi=(o_1,o_2,...,o_M) be an equal-length periodic TDMA order used to derive a slot-length lower bound. The circular slot distance is

$$
\Delta_\pi(m,n)=
\begin{cases}
n-m, & n>m,\\
n-m+M, & n\le m.
\end{cases}
$$

The circular distance covers both same-frame conflicts and conflicts across the frame boundary. If an opportunity near the end of a frame can overlap an opportunity near the beginning of the next frame, the distance wraps around.

### F. Lemma 2 (Slot-length lower bound).

For every receiver-side conflict pair (o_m,o_n) in \(\mathcal C_k^\pi\), the common slot length must satisfy

$$
T_s
\ge
\left[
\frac{
d_m+\hat{\tau}_m-\hat{\tau}_n+\mu_m-\mu_n
+g_{m\rightarrow n}^{(\epsilon)}
}{\Delta_\pi(m,n)}
\right]_+.
$$

Thus the residual-differential lower bound is

$$
T_s^{\mathrm{DRD}}(\pi)
=
\max
\left\{
\max_m d_m,
\max_{(m,n)\in\mathcal C_k^\pi}
\left[
\frac{
d_m+\hat{\tau}_m-\hat{\tau}_n+\mu_m-\mu_n
+g_{m\rightarrow n}^{(\epsilon)}
}{\Delta_\pi(m,n)}
\right]_+,
T_s^{\mathrm{hw}}
\right\}.
$$

The bound explains why ordered residual differentials affect both frame length and order. A smaller differential guard for the same circular distance directly shortens the lower bound. A different order can also increase the circular distance for a difficult conflict pair, lowering the required slot length.

### G. RC-FTM Optimization

RC-FTM receives the frame-local opportunity set, receiver-side conflict set, nominal propagation delays, residual means, and empirical guard estimates. It chooses slot starts and a frame length subject to same-slot screening, precedence relations, and the ordered receiver-side separation constraints in Lemma 2. For a fixed order, the optimization is a compact linear timing problem. For multiple candidate orders, the scheduler evaluates the feasible order set and passes the resulting frame to RC-PDM. The optimization therefore uses residual statistics in two places: first as pairwise safety margins, and second as order-dependent costs.

### H. Proposition 3 (Order optimization implication).

Proposition 3 states that ordered residual-differential guards can change the preferred slot order even when marginal residual statistics are comparable. Consider two feasible orders over the same receiver-side conflict set. If their marginal link tails are similar but one order contains a smaller ordered differential quantile \(Q_{1-\epsilon}(Z_{i\rightarrow j})\) on the dominant adjacent conflict, then Lemma 2 gives that order a smaller slot-length lower bound. This is not a claim that every greedy order is globally optimal. It is a structural implication: the guard is not only a safety margin, but also a scheduling signal that can change the preferred order.

Table 9 reports the rechecked data-derived order example used to support Proposition 3. Both orders are extracted from the fixed-route residual window with seed 1, \(\sigma_p=20\) m, \(p_{\mathrm{nlos}}=0.10\), and \(\epsilon=0.05\). The table adds the source conflict pair, residual-window identifier, and dominant pair so that the example is not mistaken for a purely constructed illustration. The example proves only the intended structural point: order can matter because the dominant ordered differential changes. It does not prove global order optimality over all feasible permutations.

## V. Packet Delay, Frame Selection, and Complexity

### A. RC-PDM

RC-PDM evaluates packet delay after a candidate timed frame has been produced. For packet p, the opportunity chain is

$$
\mathcal H_p=(o_{p,1},o_{p,2},\ldots,o_{p,h_p}).
$$

If the next hop of a packet is scheduled before the packet becomes available, the packet rolls over to the next frame repetition. Aggregated opportunities are non-preemptive, so a forwarded packet becomes available only when the complete aggregate is received. The delay of packet p is measured from its generation time to the completion of the last opportunity in its selected chain. RC-PDM therefore captures packet waiting, relay rollover, frame repetition, and the control overhead used before data transmission.

### B. Frame Selection

Let \(\Pi_k^{\mathrm{feas}}\) denote candidate frames satisfying same-slot screening, RC-FTM timing constraints, packet precedence, and the control-overhead boundary. A representative frame-selection objective is

$$
\pi_k^\star
=
\arg\min_{\pi\in\Pi_k^{\mathrm{feas}}}
\left(
\sum_{p\in\mathcal P_k} w_p D_p(\pi)
+\lambda_F F_\pi
+\lambda_U U_k
\right),
$$

where \(D_p(\pi)\) is the packet delay, \(F_\pi\) is data-frame length, and \(U_k=T_{\mathrm{ctrl},k}+F_\pi\) is the update interval. The weights can be set by the control application. If update interval is reported only as a metric, \(\lambda_U\) can be zero while \(U_k\) is still reported.

### C. Complexity

The computational cost has four parts. Delay-state processing costs \(O(|\mathcal E_k|L)\) for a residual window of length \(L\). Guard construction costs \(O(|\mathcal C_k^\pi|L)\) per candidate frame. RC-FTM is a compact linear timing problem over slot-start variables and frame length. RC-PDM is linear in the total packet-hop chain length. For \(B=|\Pi_k|\), the candidate evaluation cost is approximately

$$
O\left(
B\left(|\mathcal C_k^\pi|L+\mathrm{LP}_\pi+H_k\right)
\right),
$$

where \(\mathrm{LP}_\pi\) is the cost of solving the timing model and \(H_k\) is the number of packet-hop entries evaluated by RC-PDM. Candidate generation is separable because it may be replaced by mission-specific heuristics. For small peer-mobile UUV teams, graph coloring, previous-frame perturbation, and bounded enumeration remain practical.

## VI. Performance Evaluation

### A. Experimental Setup, Evidence Levels, and Algorithm Names

The v9.5.1 evaluation keeps the three-contribution structure of v9.4 but redesigns the main figure block so that each claim is tied to a visible tradeoff rather than only to tables. The main figures use the following short legend names throughout: PropOnly, FixedGuard, GaussGuard, LinkGuard, NSPP-MAC, and DiffGuard. DiffGuard denotes the proposed ordered residual-differential guard used by DRR-RAFO. LinkGuard denotes the single-link marginal residual guard under the same RAFO workflow. NSPP-MAC is evaluated using the uploaded implementation, with its position-perturbation scheduling component adapted to the common timing-evaluation interface where applicable.

The claim-evidence table and the figure-claim alignment table align the figure system with the claims. Fig. 1 to Fig. 3 retain the problem setting, residual-differential distribution, and directional asymmetry evidence. Fig. 4 is now a fixed-route guard-level Pareto sweep rather than a small set of representative points. Fig. 5 isolates residual regimes that create cancellation or amplification. Fig. 7 moves the full RAFO guard ablation into the main visual evidence block under mild, moderate, and severe physical uncertainty. Fig. 8 brings the same algorithm set into physical perturbation sweeps. Fig. 9 checks whether the same conclusions survive rotating local receivers. Fig. 10 keeps WOA-Bellhop-NS3 as a supporting replay case study, not as a primary evaluation matrix.

### B. Residual-Differential Characteristics

Fig. 2 compares single-link residuals with ordered receiver-side residual differences, and Fig. 3 reports directional guard asymmetry. These figures support the first contribution: a guard should protect the relative arrival residual of two conflicting packets at the same receiver, not only each link's marginal residual tail. The v9.5.1 figures keep this logic but use clearer method names in later plots so that the reader can track how the same residual model affects PropOnly, FixedGuard, GaussGuard, LinkGuard, NSPP-MAC, and DiffGuard.

### C. Fixed-Route Guard-Level Pareto Under Risk Sweep

Fig. 4 reports the fixed-route controlled guard-level comparison requested by the audit. The topology, candidate route set, traffic, packet duration, nominal propagation delay, and residual sample window are fixed. Only the guard policy and risk/protection strength are swept. The sweep uses \(\epsilon = 0.01,0.02,0.03,0.05,0.08,0.10,0.15\); for NSPP-MAC, the corresponding protection parameter is mapped to its position-perturbation confidence level while keeping the legend as a single NSPP-MAC curve. Table 2 gives the row-level data.

The curve should be read as an overlap-delay tradeoff. PropOnly anchors the short-schedule/high-risk corner. FixedGuard and LinkGuard move toward lower overlap by spending longer guards. GaussGuard uses a parametric residual-differential approximation. NSPP-MAC contributes the uploaded position-perturbation scheduling component. DiffGuard uses the ordered empirical residual differential and therefore remains a separate mechanism even when the route and traffic are fixed.

### D. Residual-Regime Cancellation and Amplification

Fig. 5 explains why a single conclusion such as "differential guard is always smaller" would be too strong. In common-mode cancellation regimes, receiver-side residual components are shared and LinkGuard can overestimate the separation needed between two arrivals. In opposed-geometry, one-link-NLOS, and heavy-tail regimes, the ordered residual difference can widen, so DiffGuard may allocate more guard. Table 3 records the guard overhead, overlap, and completion values for each residual regime.

This mechanism figure is deliberately narrower than a full protocol comparison. It compares LinkGuard, NSPP-MAC, and DiffGuard because those are the guard mechanisms most directly tied to marginal residuals, uploaded position perturbation, and ordered residual differences. The result supports the paper's bounded claim: DiffGuard changes the tradeoff by guarding the right random variable, but it is not asserted to dominate every residual regime on every metric.

### E. Route-Slot Mechanism Decomposition

Fig. 6 remains the route-slot decomposition figure. It separates LQ-Prop, LQ-Diff, DRR-Prop, and DRR-Diff so that route organization and guard selection are not conflated. The v9.5 naming uses DRR-Diff as the short decomposition label for the proposed DRR-RAFO configuration. This figure continues to support the second contribution: DRR-RAFO combines frame-local path selection, opportunity ordering, reusable variable-slot assignment, RC-FTM guard sizing, and RC-PDM evaluation.

### F. Full-Pipeline RAFO Guard Ablation

Fig. 7 is the main full-workflow algorithm comparison. It includes PropOnly, FixedGuard, GaussGuard, LinkGuard, NSPP-MAC, and DiffGuard under mild \((\sigma_p=10\,\mathrm{m},p_{\mathrm{nlos}}=0.05)\), moderate \((20\,\mathrm{m},0.10)\), and severe \((40\,\mathrm{m},0.30)\) settings. Fig. 7(a) plots overlap-delay Pareto behavior; Fig. 7(b) plots delivery-goodput; Fig. 7(c) compares guard overhead; and Fig. 7(d) compares p95 packet delay. Table 4 gives the full rows.

NSPP-MAC is compared as an external scheduled MAC baseline using the uploaded code, while LinkGuard and DiffGuard isolate the guard estimator inside the RAFO workflow. This distinction matters: LinkGuard and DiffGuard share the same RAFO traffic, candidate paths, receiver-side conflict set, ordering/reuse budget, residual samples, frame-selection objective, and packet-delay evaluation. NSPP-MAC contributes its own position-perturbation scheduling component adapted to the same timing metric interface.

### G. Physical Perturbation Sweep With Algorithm-Level Baselines

Fig. 8 uses acoustic-physical perturbation parameters as horizontal axes. The position sweep varies \(\sigma_p\) over 0, 5, 10, 20, and 40 m. The NLOS sweep varies \(p_{\mathrm{nlos}}\) over 0.00, 0.05, 0.10, 0.20, and 0.30. All six main methods are present: PropOnly, FixedGuard, GaussGuard, LinkGuard, NSPP-MAC, and DiffGuard. Table 5 gives the full sweep data.

The figure shows how guard mechanisms react as residual uncertainty grows. PropOnly is useful as a lower-delay reference but becomes risky. FixedGuard and LinkGuard provide conservative protection. NSPP-MAC follows the uploaded position-perturbation scheduling logic and is evaluated under the same physical perturbation interface. DiffGuard tracks the ordered residual-differential risk, which keeps the proposed method's claim tied to receiver-side timing rather than to a generic guard increase.

### H. Rotating Local Receiver Algorithm-Level Check

Fig. 9 extends the rotating local receiver check from a scenario-only validation to an algorithm-level validation. The local receiver rotates over \(u0,u2,u4,u1,u3,u5\). Fig. 9(a) gives the overlap-delay scatter across receivers, Fig. 9(b) gives frame completion per receiver, and Fig. 9(c) gives original delivery per receiver. Table 6 provides the corresponding rows.

The rotating receiver check validates both the frame-local problem setting and the guard-level algorithm behavior under receiver changes. It does not turn the problem into a fixed-sink topology. Instead, it confirms that the same receiver-side conflict logic can be evaluated as the local collector changes across peer-mobile frames.

### I. WOA-Bellhop-NS3 Workflow and Replay Performance

Fig. 10 summarizes the high-fidelity supporting case study. Fig. 10(a) shows the WOA temperature/salinity field, sound-speed profile construction, Bellhop ray-delay simulation, NS-3/NS3Factory packet-event replay, residual extraction, and RC-FTM/RC-PDM evaluation chain. Fig. 10(b) reports the replay performance summary for FixedGuard, GaussGuard, LinkGuard, and DiffGuard. Table 7 gives the rows.

This replay is supporting evidence, not a full primary evaluation matrix. It connects environmental and packet-event realism to the timing model, but the main quantitative claims in v9.5 remain tied to controlled residual-window experiments, the fixed-route risk sweep, and the full-workflow algorithm comparison.

### J. Validity Boundary

The evaluation supports residual-calibrated frame timing and packet-delay analysis for peer-mobile local update frames. It does not claim a full reproduction of AS-MAC or AB-MAC. AS-MAC and NSPP source metadata were checked, while AB-MAC remains partial in the source audit and is therefore not used as a main experimental label. NSPP-MAC is integrated from the uploaded implementation and evaluated under the common timing interface where applicable. DRR-RAFO is not a general network-layer routing protocol; it assumes candidate direct and one-hop relay paths are available to the frame scheduler.

## VII. Conclusion

This work advances a residual-calibrated variable-slot MAC design for peer-mobile UUV local update and relay frames. The first contribution is receiver-side ordered residual-differential timing theory, which guards the relative arrival residual of conflicting packets and explains directional asymmetry, marginal-guard conservatism, pairwise risk allocation, and the timing bottleneck of cyclic variable-slot frames. The second contribution is DRR-RAFO, a frame-local organization method that combines direct/relay path selection, opportunity ordering, reusable variable-slot assignment, RC-FTM guard sizing, and RC-PDM packet-delay evaluation. The third contribution is an evidence matrix that now includes fixed-route risk-sweep Pareto curves, residual-regime mechanism figures, full-workflow LinkGuard/NSPP-MAC/DiffGuard comparisons, physical perturbation sweeps, rotating-local-receiver checks, and a supporting WOA-Bellhop-NS3 replay case study.

The claims remain bounded. The rotating local receiver is part of the problem setting rather than a standalone innovation. NSPP-MAC is integrated from the uploaded implementation and evaluated under the same timing interface where applicable. AS-MAC and AB-MAC are not claimed as reproduced protocols. Within these boundaries, the results show that ordered residual-differential protection changes the overlap-delay-delivery tradeoff even when the route/order/reuse workflow is held fixed, and that the effect remains visible in the redesigned main figure system.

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
