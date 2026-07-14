# Residual-Differential Variable-Slot MAC for Periodic State Broadcast in Mobile UUV Formations

## Abstract

Periodic state broadcast in a mobile unmanned underwater vehicle (UUV) formation requires every member to deliver one fresh packet to every other member over long-delay, time-varying acoustic links. Deterministic propagation-aware schedules can overlap packets at a receiver when realized propagation deviates from its nominal value, whereas independent per-link margins discard correlation between packets arriving at the same receiver. This paper presents a residual-calibrated broadcast-frame model (RC-BFM) and residual-differential variable-slot MAC (RDVS-MAC). RC-BFM constructs an asymmetric transition cost from causal directed-link residual histories. Each cost jointly covers all common receivers and the half-duplex state of the next transmitter, and the resulting cost matrix determines both the cyclic broadcast order and nonuniform transmission intervals. The fixed-order optimum is a cyclic cost sum, which converts the joint design into an asymmetric traveling-salesman problem solved exactly for small formations and by bounded local search at larger scales. A full-link WOA-Bellhop packet-level study calibrates Gaussian and empirical differential models to comparable held-out risk, selecting empirical tail indices of 0.03 and 0.05, respectively. In the common-mode case, paired empirical residuals require 26 ms less average common-receiver margin than independent marginal tails, although the complete cycle can remain limited by half duplex. In persistent NLOS, residual-aware ordering recovers 4.04% of the empirical cycle, and RDVS-MAC shortens the cycle by 3.24% relative to the risk-matched Gaussian model while incurring a small, statistically indistinguishable increase in receiver overlap. A 240-cycle moving-formation experiment further shows how missing residual observations trigger conservative fallback and determine recovery time. The results characterize RDVS-MAC as a tunable receiver-risk and cycle-length mechanism rather than a uniformly throughput-maximizing protocol.

**Index Terms:** underwater acoustic networks, UUV formation, broadcast MAC, propagation-delay residual, variable-slot scheduling, asymmetric traveling-salesman problem.

## I. Introduction

Cooperative UUV formations depend on repeated exchange of navigation states, sensing summaries, and control variables [1]-[3]. Acoustic communication makes this exchange difficult: propagation delay is long, available bandwidth is narrow, and multipath structure changes with sound-speed profile, geometry, and boundary interaction [4]-[8]. A broadcast packet may therefore remain in propagation while another member begins transmitting. This space-time coupling can be used to shorten a periodic frame, but only if reception intervals remain separated at every intended receiver.

This paper considers a single mobile formation containing \(N\) members. Each member generates one equal-length state packet in every broadcast cycle and transmits it once to the other \(N-1\) members. A temporary organizer computes and announces a cyclic schedule. The organizer is not a permanent sink: every state packet is a direct all-member broadcast, and each node alternates between receiving other states and transmitting its own. The geometry is quasi-static within a cycle and may change between cycles.

Propagation-aware broadcast protocols such as AB-MAC exploit nominal travel time to pack transmission opportunities [15]. Nominal timing, however, does not determine the realized receiver window. Sound-speed mismatch, motion, timestamp uncertainty, ray switching, late multipath, and NLOS episodes introduce a directed residual. If transmitter \(i\) is followed by \(j\), their reception windows must be separated at every node that receives both packets. The relevant random quantity at common receiver \(k\) is the residual difference \(r_{ik}-r_{jk}\), not two unrelated single-link errors. Shared receiver-side effects can cancel in this difference, while an asymmetric late path enlarges one directional tail.

Broadcast operation adds a second constraint. Node \(j\) must finish receiving \(i\)'s packet before entering its pre-transmission switching interval. Thus, a transition \(i\rightarrow j\) is governed by the maximum of several common-receiver constraints and one next-transmitter half-duplex constraint. Different transitions may be dominated by different receivers, so their costs are asymmetric and do not generally cancel around the full cycle.

RC-BFM and RDVS-MAC are developed around this structure. Their contributions are:

1. A causal multi-receiver transition model that derives an empirical directed cost from an \(H\times N\times N\) residual history, Bellhop reception-window extension, all common receivers, and next-transmitter half duplex.
2. A joint cyclic order and variable-slot formulation in which the same residual-cost matrix determines both decisions. A fixed-order optimality result yields an ATSP, with exact Held-Karp and bounded heuristic solvers.
3. A continuous-cycle packet-level evaluation that separates marginal protection, Gaussian differential protection, empirical differential protection, geometry-driven ordering, and residual-driven ordering. It includes moving geometry, observable residual updates, control overhead, missing-sample fallback, and cross-cycle reception.

The paper focuses on direct periodic state broadcast. Routing, relaying, traffic priorities, clustering, and spatial-reuse activation are not introduced into the frame.

## II. Related Work

### A. Underwater Contention and Scheduled MAC

Contention-based protocols avoid maintaining a global schedule. ALOHA variants, MACA-U, and Slotted FAMA established collision-avoidance and handshake mechanisms for long-delay acoustic networks [9]-[11]. Their flexibility is useful for sparse or irregular traffic, but repeated contention becomes costly when every formation member is active in every cycle. Scheduled MAC is consequently a natural operating point for periodic state exchange.

Propagation-aware schedules treat acoustic travel time as a design variable. DOTS, Super-TDMA, AST-TDMA, graph-based TDMA, packet-level slot scheduling, and spatial-reuse approaches show that simultaneous in-water propagation can be compatible with receiver separation [12]-[18]. These methods motivate an explicit receiver timeline, but deterministic propagation information alone does not represent time-varying residual tails.

### B. Formation Broadcast and Uncertainty-Aware Scheduling

AB-MAC organizes broadcast communication in an AUV formation using deterministic propagation geometry [15]. It is the closest structural reference for the all-member transaction considered here. The comparison implementation in this paper is denoted AB-style deterministic scheduling because it adapts the deterministic variable-slot principle to a common evaluation interface rather than reproducing every component of AB-MAC.

Robust scheduling adds protection against uncertain timing and interference [19]. Gaussian position-perturbation models are appropriate when timing uncertainty is adequately described by a parametric Gaussian tail. NSPP-MAC provides an important example of such uncertainty-aware underwater scheduling. The Gaussian-Differential baseline used here is a controlled implementation on the same transition samples as RDVS-MAC; it is not labeled as a complete NSPP-MAC reproduction.

Time synchronization and localization studies provide mechanisms from which propagation residual observations can be obtained [21]-[23]. RDVS-MAC does not redesign these services. It uses detected packet arrivals as an interface: a receiver estimates a propagation residual, and newly observed residuals are periodically reported or piggybacked to the organizer.

## III. System Model and Problem Formulation

### A. Periodic All-Member Broadcast

Let \(\mathcal V=\{1,\ldots,N\}\). During cycle \(q\), node \(i\) broadcasts one \(B\)-byte state packet to

\[
\mathcal R_i=\mathcal V\setminus\{i\}.
\]

A schedule is

\[
\mathcal S_q=(\boldsymbol\pi_q,\mathbf s_q,F_q),
\]

where \(\boldsymbol\pi_q=(\pi_1,\ldots,\pi_N)\) is a cyclic transmitter order, \(s_i\) is the transmission start of node \(i\), and \(F_q\) is the data-frame length. Only one transmission opportunity starts at a time, although packets may coexist while propagating.

Fig. 1 illustrates the resulting all-member broadcast transaction. A transmission has receiver-dependent arrival windows, and each ordered transmitter pair therefore induces several common-receiver constraints together with a half-duplex constraint at the next transmitter.

![Periodic all-member broadcast and the directed transition constraint induced by receiver windows.](../figures/fig1_broadcast_scenario.pdf)

Nodes use a common frame reference supplied by periodic underwater synchronization. RDVS-MAC operates after this reference has been established and publishes one cyclic broadcast schedule for the next update interval.

### B. Directed Link State and Residual Observation

For directed link \(i\rightarrow k\), let \(\widehat{\tau}_{ik,q}\) be the nominal propagation delay obtained from current geometry and acoustic propagation data. The realized delay is

\[
\breve{\tau}_{ik,q}=\widehat{\tau}_{ik,q}+r_{ik,q}.
\]

The organizer maintains a sliding history

\[
\mathcal H_q=
\{r_{ik,t}:i\ne k,\ q-H\le t\le q-1\}.
\]

Each receiver estimates a residual from a detected packet arrival. A successful packet or detectable preamble produces an observation; an undetectable arrival is marked missing. Unknown simulated truth is never substituted for a missing observation. Quantile estimation ignores missing entries, and a conservative fallback is used when a transition has fewer than the required aligned samples.

Let \(\mu_{ik,q}\) be the median of the available history and define

\[
\widetilde{\tau}_{ik,q}
=\widehat{\tau}_{ik,q}+\mu_{ik,q},\qquad
\xi_{ik,t}=r_{ik,t}-\mu_{ik,q}.
\]

Current-cycle residuals are used only by packet reception and cannot affect the schedule of the same cycle.

### C. Receiver Window and Half Duplex

If node \(i\) starts at \(s_i\), its arrival at receiver \(k\) is

\[
a_{ik,q}=s_i+\widetilde{\tau}_{ik,q}+\xi_{ik,q}.
\]

Bellhop may return several arrivals. Let \(w_{ik,q}\) denote the effective late-arrival extension and \(T_p\) the packet airtime. The occupied interval is

\[
\mathcal I_{ik,q}
=[a_{ik,q},a_{ik,q}+T_p+w_{ik,q}].
\]

Node \(j\)'s transmission at \(s_j\) creates an unavailable receive interval

\[
[s_j-T_{\rm sw},s_j+T_p],
\]

where \(T_{\rm sw}\) is modem switching time.

### D. Control Overhead and Metrics

The temporary organizer receives quantized residual information and publishes a schedule every \(K_{\rm upd}\) cycles. A compact overhead model is

\[
T_{\rm ctrl}=
\frac{
8[L_0+NL_{\rm sch}+N(N-1)L_{\rm res}/K_{\rm upd}]
}{R_{\rm ctrl}},
\]

where \(L_0\) is a fixed header, \(L_{\rm sch}\) a per-node schedule item, \(L_{\rm res}\) an average residual item, and \(R_{\rm ctrl}\) the control rate. Field-level control design is not needed for the scheduling argument.

Receiver overlap is the fraction of intended receptions in the evaluated cycle whose occupied window intersects another current or adjacent-cycle packet at the same receiver. Broadcast reception ratio (BRR) is successful delivered receptions divided by \(N(N-1)\) opportunities. Aggregate delivered-reception goodput counts every successfully delivered receiver copy:

\[
G_{\rm agg}
=\frac{8B\,n_{\rm delivered}}{\sum_q(F_q+T_{\rm ctrl})}.
\]

Because one source packet may contribute several delivered copies, this quantity is not source-level throughput. The all-destination broadcast success ratio separately counts a source broadcast as successful only when all \(N-1\) destinations receive it.

## IV. Residual-Differential Broadcast Transition Model

### A. Common-Receiver Constraint

Suppose \(j\) follows \(i\). At each common receiver

\[
k\in\mathcal V\setminus\{i,j\},
\]

the end of \(i\)'s window must precede the beginning of \(j\)'s:

\[
s_j-s_i
\ge
T_p+w_{ik}
+\widetilde{\tau}_{ik}
-\widetilde{\tau}_{jk}
+\xi_{ik}-\xi_{jk}.
\]

Define

\[
Z_{ij}^{(k)}=\xi_{ik}-\xi_{jk}.
\]

A receiver-common clock component, sound-speed bias, or environmental shift appears in both incoming residuals and can cancel in \(Z_{ij}^{(k)}\). An isolated late path on \(i\rightarrow k\), by contrast, enlarges its upper tail. In general, \(Z_{ij}^{(k)}\) and \(Z_{ji}^{(k)}\) have different upper tails.

This cancellation does not imply that all uncertainty disappears around a cycle. Different ordered transitions can be dominated by different receivers. Moreover, the next transmitter is excluded from the common-receiver set and enters through a distinct half-duplex term.

### B. Next-Transmitter Constraint

Node \(j\) must finish receiving \(i\)'s packet before switching:

\[
s_j-s_i
\ge
T_p+w_{ij}
+\widetilde{\tau}_{ij}
+\xi_{ij}
+T_{\rm sw}.
\]

A minimum transmitter separation also requires

\[
s_j-s_i\ge T_p+T_{\rm sw}.
\]

### C. Directed Empirical Transition Cost

For historical index \(t\), combine the constraints:

\[
\begin{aligned}
Y_{ij,t}=\max\{&
T_p+T_{\rm sw},\\
&T_p+w_{ij}+\widetilde{\tau}_{ij}+\xi_{ij,t}+T_{\rm sw},\\
&\max_{k\in\mathcal V\setminus\{i,j\}}
[T_p+w_{ik}+\widetilde{\tau}_{ik}-\widetilde{\tau}_{jk}
+\xi_{ik,t}-\xi_{jk,t}]
\}.
\end{aligned}
\]

The empirical transition cost is

\[
c_{ij}^{(\epsilon)}
=Q_{1-\epsilon}
\left(\{Y_{ij,t}:t\in\mathcal H_q\}\right).
\]

Here \(\epsilon\) is an empirical tail index and design-risk parameter. It is not by itself a finite-sample probability guarantee. The achieved transition risk is measured on independent residual traces, and its 95% upper confidence bound is used for calibration.

Three protection models clarify the source of performance differences. Marginal-Guard estimates upper tails of \(\xi_{ik}\) and \(-\xi_{jk}\) separately and adds them, so it does not exploit paired correlation. Gaussian-Differential uses the same \(Y_{ij,t}\) samples but fits a Gaussian tail. RDVS-MAC uses their empirical quantile.

## V. Joint Broadcast Order and Variable-Slot Scheduling

### A. Fixed-Order Minimum Cycle

For cyclic order \(\boldsymbol\pi\), choose \(s_{\pi_1}=0\) and

\[
s_{\pi_{\ell+1}}
=s_{\pi_\ell}
+c_{\pi_\ell,\pi_{\ell+1}}^{(\epsilon)}.
\]

The boundary between adjacent cycles must satisfy

\[
F+s_{\pi_1}-s_{\pi_N}
\ge c_{\pi_N,\pi_1}^{(\epsilon)}.
\]

**Proposition 1.** The minimum feasible frame length for fixed cyclic order \(\boldsymbol\pi\) is

\[
F(\boldsymbol\pi)
=\sum_{\ell=1}^{N}
c_{\pi_\ell,\pi_{\ell+1}}^{(\epsilon)},
\qquad \pi_{N+1}=\pi_1.
\]

**Proof.** Summing the \(N-1\) consecutive transition inequalities and the wrap-around inequality gives the stated cyclic sum as a lower bound. The recursive starts set every consecutive inequality to equality. Selecting \(F\) as the cyclic sum also sets the wrap inequality to equality; hence the lower bound is attainable. \(\square\)

### B. ATSP Formulation and Solvers

The joint order-slot problem becomes

\[
\boldsymbol\pi^\star
=\arg\min_{\boldsymbol\pi\in\Pi_N}
\sum_{\ell=1}^{N}
c_{\pi_\ell,\pi_{\ell+1}}^{(\epsilon)}.
\]

The ATSP follows from the residual-calibrated physical transition matrix; ATSP itself is not the contribution. For \(N\le10\), Held-Karp dynamic programming obtains the exact cycle in \(O(N^2 2^N)\) time and \(O(N2^N)\) memory. Larger formations use a bounded candidate set formed from nominal-delay orders, minimum outgoing edges, and multi-start nearest-neighbor tours, followed by directed relocate, 2-opt, and Or-opt improvement.

### C. Separating Geometry and Residual Order Value

Let \(F^R(\pi)\) evaluate any order on the same empirical residual-cost matrix. Geometry-driven and residual-driven gains are

\[
G_{\rm geom}
=
\frac{
F^R(\pi_{\rm fixed})-F^R(\pi_{\rm det}^{\star})
}{
F^R(\pi_{\rm emp}^{\star})
},
\]

\[
G_{\rm residual-order}
=
\frac{
F^R(\pi_{\rm det}^{\star})-F^R(\pi_{\rm emp}^{\star})
}{
F^R(\pi_{\rm emp}^{\star})
}.
\]

The first measures the benefit of ordering already available from broadcast geometry. The second isolates the additional change caused by directed residual tails.

## VI. Performance Evaluation

### A. Evaluation Methodology

World Ocean Atlas temperature and salinity fields provide the sound-speed input [24]-[26]. A persisted Bellhop arrival grid supplies directed nominal delay, received power, and multipath spread for every formation pair. Each source packet produces \(N-1\) intended receiver events. A local packet-level receiver-event simulator applies cross-link interference, EESM-SINR, capture, length-scaled PER, half duplex, and continuous-cycle wrap-around. It provides an NS-3-compatible event interface but is not an execution of an unmodified native NS-3 program.

Fig. 2 summarizes the evaluation path from environmental fields and directed arrivals to observable residual histories, schedule construction, and held-out packet reception. Schedule construction sees only measurements available before the evaluated cycle; realized residuals enter the receiver model first and become scheduler observations only when a packet or preamble is detectable.

![Data and event flow used to evaluate broadcast scheduling with observable residual histories.](../figures/fig2_broadcast_evaluation_pipeline.pdf)

All methods share geometry, packets, Bellhop links, realized test residuals, receiver physics, control model, seeds, and cycles. The compared methods are Fixed-TDMA, AB-style deterministic scheduling, Marginal-Guard, Gaussian-Differential, and RDVS-MAC. Ten independent seeds are used, and differences are evaluated by same-seed paired bootstrap intervals.

The six residual mechanisms are: E1 stable low residual; E2 receiver-common mismatch; E3 independent Gaussian residual; E4 Bellhop late-ray-driven Markov switching; E5 stratified periodic and slow drift; and E6 persistent NLOS with exponential excess delay and common bursts. They are controlled mechanisms, not estimates of ocean occurrence frequency.

### B. Matched Risk Calibration

Fig. 3 calibrates Gaussian-Differential and RDVS-MAC independently over empirical tail indices from 0.005 to 0.20. The selected point minimizes mean cycle length subject to a worst-regime transition-risk UCB95 no greater than 10%. Gaussian-Differential selects \(\epsilon_G=0.03\), with 9.27% worst-case UCB, 0.382% mean overlap, and a 28.98-s mean cycle. RDVS-MAC selects \(\epsilon_E=0.05\), with 9.88% UCB, 0.417% overlap, and a 28.46-s cycle. Using one common nominal index would therefore compare different achieved risk levels.

![Matched held-out risk calibration for Gaussian and empirical differential transition models.](../figures/fig3_risk_calibration.pdf)

### C. Full Algorithm Comparison

Fig. 4 compares the complete methods. In E1-E3, all protected schedules have zero measured receiver overlap. Gaussian-Differential attains BRR values of 99.45%, 99.35%, and 98.69%, while RDVS-MAC attains 99.08%, 98.92%, and 98.33%. The small reliability difference follows from the slightly more conservative Gaussian calibration rather than a structural advantage of a Gaussian model.

In E4, AB-style deterministic scheduling keeps a 19.92-s cycle but reaches 12.63% overlap and 76.04% BRR. RDVS-MAC expands the cycle to 27.19 s, reduces overlap to 0.37%, and raises BRR to 83.90%. Relative to risk-matched Gaussian-Differential, RDVS-MAC shortens the cycle by 1.48% and increases aggregate goodput by 1.44%; its overlap difference is not statistically distinguishable under the evaluated seeds.

E6 exposes the reliability-efficiency boundary. RDVS-MAC reduces overlap from 24.84% under AB-style scheduling to 0.99%, but physical loss limits both Gaussian-Differential and RDVS-MAC to 58.97% BRR and only 2% all-destination broadcast success. RDVS-MAC uses a 47.63-s cycle, 3.24% shorter than Gaussian-Differential, and improves aggregate goodput by 3.37%. Gaussian-Differential retains lower mean overlap, 0.84%, because its selected tail is more conservative in E6. The short deterministic cycle produces higher aggregate copy goodput despite poor all-destination reliability, illustrating why goodput cannot be interpreted without BRR and source-level success.

![Complete comparison across six environmental residual mechanisms.](../figures/fig4_full_algorithm_comparison.pdf)

### D. Residual-Model Ablation

Fig. 5(a) evaluates the stochastic margin of common-receiver terms directly from the residual histories. In E2, the independent marginal construction uses a 28.00-ms average margin, whereas the paired empirical difference requires 1.98 ms. The 26.03-ms reduction confirms common-mode cancellation. The reduction grows in absolute value under E4 and E6 because independent tails add two extreme marginal excursions.

The complete cycle does not inherit the full E2 reduction: Fig. 5(b) shows nearly identical 20.04-s cycles for Marginal-Guard and RDVS-MAC. Their maximum transition is commonly set by the next-transmitter half-duplex term, where receiver-common error does not cancel. This distinction explains why a valid local differential effect need not create a visible end-to-end cycle gain.

In E3, the Gaussian and empirical models remain close, as expected for matched Gaussian residuals. In E4 and E6, no model dominates both risk and cycle. The empirical model uses shorter cycles than the risk-matched Gaussian model, while Gaussian-Differential has lower overlap in E6. Marginal-Guard is shortest in E6 but reaches 1.30% overlap. The empirical distribution therefore supplies an intermediate operating point rather than automatic heavy-tail superiority.

![Residual-model ablation of marginal, Gaussian-differential, and empirical-differential protection.](../figures/fig5_residual_model_ablation.pdf)

### E. Joint Slot and Order Effects

Fig. 6 compares V0 deterministic/fixed, V1 empirical/fixed, V2 deterministic/optimized, and V3 empirical/optimized. Empirical slot protection sharply lowers overlap in E4 and E6, while deterministic order optimization shortens the cycle without controlling residual tails. V3 combines both effects.

Cross-order evaluation on one empirical matrix separates their sources. Geometry-driven ordering contributes 17.00%, 17.02%, 11.89%, and 4.18% in E2, E3, E4, and E6. Residual-driven ordering adds only 0.01% and 0.02% in E2/E3, rises to 0.71% in E4, and reaches 4.04% in E6. Thus residual ordering is consequential when persistent directional tails alter the relative transition costs; it should not be credited with the much larger gain already available from propagation geometry.

![Two-factor slot/order ablation and cross-order gain decomposition.](../figures/fig6_joint_order_slot_ablation.pdf)

### F. Scale, Runtime, and Control Cost

Fig. 7 evaluates E4 from \(N=4\) to \(20\). RDVS-MAC increases from an 11.35-s to a 55.39-s cycle while keeping mean receiver overlap below 0.26%. Scheduler runtime grows from 1.37 ms to 691.0 ms. At \(N=20\), runtime remains 1.25% of the scheduled cycle, and modeled control overhead is 1.36%. No fallback occurs in the stationary scale experiment because every transition has a complete 48-cycle history. A separate update-period sensitivity table shows that residual-report overhead decreases monotonically as \(K_{\rm upd}\) increases.

![Formation scale, receiver risk, scheduler runtime, control overhead, and fallback.](../figures/fig7_scale_runtime_overhead.pdf)

### G. Moving Formation and Observable-History Adaptation

Fig. 8 uses four 60-cycle phases: stable E1, late-multipath E4, severe-NLOS E6, and recovery E1. Each phase exceeds the 48-cycle history window. Formation coordinates undergo slow rotation and bounded deformation, and Bellhop links are refreshed every four cycles.

Fixed and deterministic schedules do not estimate residual tails and therefore have zero fallback. Gaussian-Differential and RDVS-MAC begin fallback after observation loss accumulates in E4 and reach nearly 100% in E6. The behavior follows from aligned multi-receiver samples: when many preambles become undetectable, a complete transition sample is unavailable even though some individual links remain observed. During recovery, residual observation returns above 96%, but at least 24 aligned samples must repopulate the estimator. Nine of ten seeds satisfy the recovery criterion after 26 cycles; one remains above the fallback criterion within the 60-cycle recovery phase.

The dynamic trace exposes a cost absent from stationary experiments. Conservative fallback protects transitions but increases state-information age during recovery. Improving missing-data estimation could shorten this interval, but replacing unavailable observations with hidden true residuals would make the schedule noncausal.

![Continuous-cycle adaptation under moving geometry and observable residual histories.](../figures/fig8_dynamic_mobility_adaptation.pdf)

## VII. Discussion

### A. What Residual Differencing Changes

Residual differencing acts on a specific part of the broadcast constraint. It can remove receiver-common uncertainty from the separation of two incoming packets, but it cannot remove uncertainty in the packet that the next transmitter itself must finish receiving. Which term dominates depends on geometry, receiver windows, and residual tails. This is why the E2 sample decomposition shows a clear differential benefit while the complete E2 cycle remains nearly unchanged.

### B. Risk Calibration and Distribution Choice

The empirical tail index is a design parameter rather than a formal chance guarantee. Calibration on independent residual traces is essential. Once Gaussian and empirical models are matched by achieved risk, their comparison becomes a choice along the risk-cycle frontier. In the evaluated severe conditions, Gaussian fitting is more conservative, while empirical quantiles shorten the cycle and improve aggregate goodput with slightly higher overlap.

### C. Missing Observations

RC-BFM requires aligned directed information for each transition. Preamble detection makes residual availability higher than full packet delivery, but a severe NLOS phase can still empty the effective transition history. The fallback mechanism preserves a feasible schedule without inventing data. Its recovery delay is determined by the minimum sample count and observation process, not only by acoustic propagation.

### D. Scope of the Evidence

E1-E6 isolate interpretable residual mechanisms around one WOA-Bellhop field. They do not establish occurrence probabilities for a deployment site. The receiver-event simulator applies packet physics consistently and explicitly includes adjacent cycles, but hardware modem effects and an unmodified native NS-3 execution remain separate validation steps. The results apply to direct all-member periodic broadcast with one scheduled transmission start at a time.

## VIII. Conclusion

This paper formulated periodic all-member UUV state broadcast as a residual-calibrated cyclic scheduling problem. A directed transition sample combines common-receiver residual differences with next-transmitter half duplex. Its empirical cost determines both nonuniform transmission intervals and an ATSP broadcast order.

The experiments distinguish the mechanisms behind performance. Common-mode cancellation substantially reduces the stochastic margin of common-receiver constraints, although half duplex can hide that reduction in the complete cycle. Geometry supplies most order value in stable conditions, while residual-driven order becomes comparable under persistent directional NLOS tails. At matched held-out risk, empirical and Gaussian differential models occupy different points on the receiver-risk and cycle-length frontier. Continuous moving-formation evidence further shows that missing residual observations and fallback determine adaptation time. These findings define when residual-differential scheduling is useful and which physical constraints limit its benefit.

## References

[1] Y. Yang, Y. Xiao, and T. Li, "A Survey of Autonomous Underwater Vehicle Formation: Performance, Formation Control, and Communication Capability," *IEEE Communications Surveys & Tutorials*, vol. 23, no. 2, pp. 815-841, 2021, doi: 10.1109/COMST.2021.3059998.

[2] J. Connor, B. Champion, and M. A. Joordens, "Current Algorithms, Communication Methods and Designs for Underwater Swarm Robotics: A Review," *IEEE Sensors Journal*, vol. 21, no. 1, pp. 153-169, Jan. 2021, doi: 10.1109/JSEN.2020.3013265.

[3] T. Qiu, Z. Zhao, T. Zhang, C. Chen, and C. L. P. Chen, "Underwater Internet of Things in Smart Ocean: System Architecture and Open Issues," *IEEE Transactions on Industrial Informatics*, vol. 16, no. 7, pp. 4297-4307, Jul. 2020, doi: 10.1109/TII.2019.2946618.

[4] I. F. Akyildiz, D. Pompili, and T. Melodia, "Underwater Acoustic Sensor Networks: Research Challenges," *Ad Hoc Networks*, vol. 3, no. 3, pp. 257-279, May 2005, doi: 10.1016/j.adhoc.2005.01.004.

[5] J. Heidemann, M. Stojanovic, and M. Zorzi, "Underwater Sensor Networks: Applications, Advances and Challenges," *Philosophical Transactions of the Royal Society A*, vol. 370, no. 1958, pp. 158-175, Jan. 2012, doi: 10.1098/rsta.2011.0214.

[6] D. B. Kilfoyle and A. B. Baggeroer, "The State of the Art in Underwater Acoustic Telemetry," *IEEE Journal of Oceanic Engineering*, vol. 25, no. 1, pp. 4-27, Jan. 2000, doi: 10.1109/48.820733.

[7] M. Stojanovic and J. Preisig, "Underwater Acoustic Communication Channels: Propagation Models and Statistical Characterization," *IEEE Communications Magazine*, vol. 47, no. 1, pp. 84-89, Jan. 2009, doi: 10.1109/MCOM.2009.4752682.

[8] M. C. Domingo, "Overview of Channel Models for Underwater Wireless Communication Networks," *Physical Communication*, vol. 1, no. 3, pp. 163-182, Sep. 2008, doi: 10.1016/j.phycom.2008.09.001.

[9] S. Jiang, "State-of-the-Art Medium Access Control (MAC) Protocols for Underwater Acoustic Networks: A Survey Based on a MAC Reference Model," *IEEE Communications Surveys & Tutorials*, vol. 20, no. 1, pp. 96-131, 2018, doi: 10.1109/COMST.2017.2768802.

[10] N. Chirdchoo, W.-S. Soh, and K. C. Chua, "Aloha-Based MAC Protocols With Collision Avoidance for Underwater Acoustic Networks," in *Proc. IEEE INFOCOM*, 2007, pp. 2271-2275, doi: 10.1109/INFCOM.2007.263.

[11] M. Molins and M. Stojanovic, "Slotted FAMA: A MAC Protocol for Underwater Acoustic Networks," in *Proc. OCEANS 2006 - Asia Pacific*, 2006, pp. 1-7, doi: 10.1109/OCEANSAP.2006.4393832.

[12] Y. Noh et al., "DOTS: A Propagation Delay-Aware Opportunistic MAC Protocol for Mobile Underwater Networks," *IEEE Transactions on Mobile Computing*, vol. 13, no. 4, pp. 766-782, Apr. 2014, doi: 10.1109/TMC.2013.2297703.

[13] S. Lmai, M. Chitre, C. Laot, and S. Houcke, "Throughput-Efficient Super-TDMA MAC Transmission Schedules in Ad Hoc Linear Underwater Acoustic Networks," *IEEE Journal of Oceanic Engineering*, vol. 42, no. 1, pp. 156-174, Jan. 2017, doi: 10.1109/JOE.2016.2537659.

[14] G. E. Burrowes, J. Brown, and J. Y. Khan, "Adaptive Space Time-Time Division Multiple Access Protocol for an Underwater Swarm of AUVs," in *Proc. MTS/IEEE OCEANS - Bergen*, 2013, pp. 1-10, doi: 10.1109/OCEANS-Bergen.2013.6608031.

[15] M. Liu, X. Zhuo, Y. Yuan, Y. Lu, Y. Wei, X. Tu, and F. Qu, "Adaptive Scheduling MAC Protocol in Underwater Acoustic Broadcast Communications for AUV Formation," *IEEE Internet of Things Journal*, vol. 10, no. 8, pp. 6887-6901, Apr. 2023, doi: 10.1109/JIOT.2022.3227265.

[16] R. Zhang, X. Cheng, X. Cheng, and L. Yang, "Interference-Free Graph Based TDMA Protocol for Underwater Acoustic Sensor Networks," *IEEE Transactions on Vehicular Technology*, vol. 67, no. 5, pp. 4008-4019, May 2018, doi: 10.1109/TVT.2017.2778752.

[17] M. Liu, X. Zhuo, Y. Wei, Y. Wu, and F. Qu, "Packet-Level Slot Scheduling MAC Protocol in Underwater Acoustic Sensor Networks," *IEEE Internet of Things Journal*, vol. 8, no. 11, pp. 8990-9004, Jun. 2021, doi: 10.1109/JIOT.2021.3056052.

[18] R. Diamant and L. Lampe, "Spatial Reuse Time-Division Multiple Access for Broadcast Ad Hoc Underwater Acoustic Communication Networks," *IEEE Journal of Oceanic Engineering*, vol. 36, no. 2, pp. 172-185, Apr. 2011, doi: 10.1109/JOE.2011.2107950.

[19] R. Diamant, G. N. Shirazi, and L. Lampe, "Robust Spatial Reuse Scheduling in Underwater Acoustic Communication Networks," *IEEE Journal of Oceanic Engineering*, vol. 39, no. 1, pp. 32-46, Jan. 2014, doi: 10.1109/JOE.2013.2239812.

[20] J. Guo, S. Song, J. Liu, M. Pan, J.-H. Cui, and G. Han, "AS-MAC: An Adaptive Scheduling MAC Protocol for Reducing the End-to-End Delay in AUV-Assisted Underwater Acoustic Networks," *IEEE Transactions on Mobile Computing*, vol. 24, no. 2, pp. 1197-1211, Feb. 2025, doi: 10.1109/TMC.2024.3475428.

[21] A. A. Syed and J. Heidemann, "Time Synchronization for High Latency Acoustic Networks," in *Proc. IEEE INFOCOM*, 2006, pp. 1-12, doi: 10.1109/INFOCOM.2006.161.

[22] J. Liu, Z. Wang, J.-H. Cui, S. Zhou, and B. Yang, "A Joint Time Synchronization and Localization Design for Mobile Underwater Sensor Networks," *IEEE Transactions on Mobile Computing*, vol. 15, no. 3, pp. 530-543, Mar. 2016, doi: 10.1109/TMC.2015.2410777.

[23] L. Paull, S. Saeedi, M. Seto, and H. Li, "AUV Navigation and Localization: A Review," *IEEE Journal of Oceanic Engineering*, vol. 39, no. 1, pp. 131-149, Jan. 2014, doi: 10.1109/JOE.2013.2278891.

[24] NOAA National Centers for Environmental Information, "World Ocean Atlas 2023," 2024. [Online]. Available: https://www.ncei.noaa.gov/products/world-ocean-atlas. Accessed: Jul. 14, 2026.

[25] A. V. Mishonov et al., *World Ocean Atlas 2023, Volume 1: Temperature*. NOAA Atlas NESDIS 89, 2024, doi: 10.25921/54bh-1613.

[26] T. P. Boyer et al., *World Ocean Atlas 2023, Volume 2: Salinity*. NOAA Atlas NESDIS 90, 2024, doi: 10.25921/z356-n111.
