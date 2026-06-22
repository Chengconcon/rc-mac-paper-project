# Paper RC-FTM/PDM Directed Risk Reframed v3 With Packet Evaluation

**Evaluation update.** This v3 integrates the packet-attempt outcome matrix in `codex_runs/2026-06-18_packet_level_matrix_final_eval/`. The packet evidence is bounded: native NS3Factory packet events are used as audit traces, while the full scheduler comparison is a packet-attempt replay over WOA/Bellhop/NS-3 residual traces. The paper must not claim direct AB-MAC/AS-MAC superiority, sea-trial validation, or native NS-3 DRR-RAFO packet delivery until those traces are implemented.

## Updated Abstract Boundary

Under the tested WOA-Bellhop-NS3 residual replay scenarios, Full DRR-RAFO improves the packet-attempt delivery and delay-risk tradeoff relative to nominal and partial residual baselines in mismatch/stress cases, while avoiding part of fixed guard's delay conservatism. The result is a bounded scheduler-replay packet outcome, not field validation.

## Updated Section VI Evaluation Insert

| scenario | Nominal PDR | Fixed PDR | Full DRR-RAFO PDR | Full-Nominal |
| --- | --- | --- | --- | --- |
| aligned_benign | 0.9376 | 1.0000 | 0.9995 | 0.0619 |
| seasonal_mismatch | 0.9435 | 1.0000 | 0.9997 | 0.0562 |
| spatial_mismatch | 0.9365 | 1.0000 | 1.0000 | 0.0635 |
| compound_mismatch | 0.9401 | 1.0000 | 0.9993 | 0.0592 |
| heavy_tail_stress | 0.9400 | 1.0000 | 0.9997 | 0.0598 |

Main figures: `fig_packet_pdr_by_scenario`, `fig_packet_drop_reason_breakdown`, `fig_packet_delay_percentiles`, `fig_timing_collision_vs_pdr_tradeoff`, `fig_guard_overhead_frame_length`, `fig_route_switch_packet_outcome`, and `fig_runtime_packet_eval`.

## Claim Boundary Update

- Allowed: bounded packet-attempt replay evidence over WOA/Bellhop/NS-3 residual traces.
- Not allowed: universal underwater MAC superiority, direct numerical superiority over original AB-MAC/AS-MAC, sea-trial validation, or native NS-3 DRR-RAFO packet delivery.

---

# Directed Residual-Risk-Aware Frame Organization for Peer-Mobile UUV Relay Updates

## Abstract

Scheduled underwater acoustic MAC can exploit long propagation delay and known topology, but peer-mobile UUV relay updates remain fragile when nominal propagation delays hide receiver-side residual risk. This paper studies an acoustic-mismatch-aware peer-mobile UUV relay update scenario in which candidate relay organizations can have similar nominal cost while their recent residual histories differ by direction, receiver, and ordered conflict pair. The key observation is that receiver-side collision risk is governed by an ordered differential residual, not by either marginal link residual alone. We formulate a stochastic receiver-side arrival model, derive a pairwise chance-constrained temporal separation guard, and identify directed residual-risk anisotropy as a scheduling-relevant structure. This structure can create ordering and reuse degrees of freedom, justify a nominally longer but residual-stable relay opportunity, and naturally degenerate to calibrated guard sizing under isotropic residual risk. We then describe RAFO, a causal residual-risk-aware frame organization solver that evaluates candidate relay opportunities, reusable slot groups, packet-delay cost, and risk-calibrated temporal separation using historical residual evidence only. Evaluation is organized by the lemma and propositions, with controlled residual cases and NS3Factory timing-residual replay used as bounded evidence rather than packet-delivery or direct AS-MAC/AB-MAC superiority claims.

**Index Terms**: Underwater acoustic networks, scheduled MAC, UUV relay update, receiver-side collision, residual delay, chance constraint, frame organization.

## I. Introduction

Peer-mobile unmanned underwater vehicle (UUV) teams exchange navigation state, ranging updates, sensing packets, and task information through acoustic links. This traffic is not a static many-sensor-to-sink collection workload. A node may be a source, relay, receiver, or temporary schedule organizer in different update cycles. Candidate relay opportunities can have close nominal delay costs, yet their receiver-side arrival uncertainty can differ because sound-speed mismatch, node motion, first-arrival ambiguity, multipath, and modem timestamp variation leave different residual traces.

Scheduled underwater MAC is attractive because acoustic propagation is slow enough to be planned around. Existing underwater TDMA and scheduled MAC studies often exploit a structural property of a specific network form. Chain-like or AUV-assisted designs can exploit forwarding-delay decomposition and sequence-slot structure. Fully connected AUV formation broadcast designs can exploit geometric or variable-slot tightening. Spatial-reuse TDMA and graph-based approaches exploit receiver and interference compatibility. The peer-mobile UUV relay update setting considered here has a different exploitable structure: directed residual-risk anisotropy in receiver-side arrivals. AS-MAC and AB-MAC are therefore used as structural references for scheduled underwater MAC reasoning, not as direct performance baselines.

[Fig. 1 about here]

The central issue is that a nominal schedule can be short but fragile. Suppose a candidate organization $\Pi_A$ uses a nominally shorter relay route, while another organization $\Pi_B$ uses a slightly longer route. If $\Pi_A$ creates an ordered receiver-side conflict pair with a heavy differential residual tail, its apparent nominal advantage can disappear after risk-calibrated guards and residual-risk cost are accounted for. Conversely, if all candidate pairs have nearly isotropic residual risk, a residual-risk-aware scheduler should not force route switching. This conditional behavior is the paper's intended claim boundary.

The paper makes three contributions.

1. It formulates receiver-side stochastic arrival intervals for peer-mobile UUV relay updates and derives a pairwise chance-constrained temporal separation condition based on ordered differential residuals.
2. It identifies directed residual-risk anisotropy as a scheduling-relevant structure and shows that it creates ordering/reuse degrees of freedom, can justify a nominally longer but residual-stable relay opportunity, and naturally degenerates under isotropic residual risk.
3. It develops RAFO, a causal residual-risk-aware frame organization solver that evaluates candidate relay opportunities, slot order, reusable grouping, packet-delay cost, and risk-calibrated temporal separation using only historical residual evidence.

The evidence boundary is explicit. Current experiments support the receiver-side guard mechanism, route-switch behavior under controlled residual-risk structure, negative-control degeneration, and timing-residual replay scheduling behavior. They do not prove packet-delivery superiority, real-sea robustness, or direct performance dominance over original AS-MAC or AB-MAC.

The remainder of the paper is organized as follows. Section II reviews scheduled underwater MAC from a structural-proposition perspective. Section III gives the receiver-side stochastic model and Lemma 1. Section IV develops the directed residual-risk propositions. Section V maps the model to RAFO. Section VI rewrites evaluation around the lemma and propositions. Section VII discusses boundaries. Section VIII concludes.

## II. Related Work

Underwater acoustic communication is shaped by long propagation delay, low bandwidth, multipath, Doppler, and environment-dependent sound-speed structure [1]-[8]. Random access and handshake methods such as Aloha-based collision avoidance, MACA-U, and Slotted FAMA reduce contention under sparse or irregular traffic, but their waiting and control costs are expensive for repeated UUV update traffic [9]-[13].

Scheduled underwater MAC exploits structure more directly. DOTS uses propagation-delay awareness for mobile underwater networks [14]. Super-TDMA compresses schedules in linear networks [15]. AST-TDMA, two-phase broadcast scheduling, and multi-AUV broadcast optimization use topology and frame timing to improve update behavior [16]-[18]. AB-MAC is a relevant AUV formation reference because it uses variable slots and frame-by-frame scheduling in underwater acoustic broadcast communication [19]. Space-time-coupled MAC and packet-level slot scheduling make packet timing and propagation delay explicit [20]-[22]. Spatial-reuse TDMA, near-far reuse, robust spatial reuse, and graph-coloring MAC show that receiver-side conflict structure can allow reuse when interference is screened properly [23]-[26]. AS-MAC is a relevant sequence-slot and packet-delay reference for AUV-assisted scheduled networks [27].

This paper follows that structural tradition but changes the scheduling resource. It does not use AS-MAC or AB-MAC as direct protocol-level baselines, because the native assumptions differ from peer-mobile relay updates with multiple candidate relay organizations. Instead, Table I states how the paper relates to scheduled underwater MAC work.

**Table I. Structural Propositions in Scheduled Underwater MAC Studies**

| Work type | Network form | Structural proposition | Optimization object | This paper's relation |
|---|---|---|---|---|
| Propagation-delay-aware opportunistic MAC | Mobile underwater links | Propagation delay can create access opportunities | Opportunistic transmission timing | Uses the timing premise, then protects ordered differential residual risk |
| Linear or chain scheduled MAC | Linear or chain networks | Topology order can compress deterministic TDMA | Frame length and slot sequence | Generalizes nominal compression to residual-risk-aware organization |
| Spatial reuse / graph TDMA | Broadcast or ad hoc acoustic networks | Compatible receiver/interference relations allow reuse | Conflict graph and reuse groups | Keeps conflict screening, then adds residual-risk verification |
| AB-MAC-style AUV formation scheduling | Formation-like AUV broadcast | Variable slots and topology update reduce broadcast delay | Slot length and broadcast sequence | Structural reference only |
| AS-MAC-style AUV-assisted scheduling | AUV-assisted underwater networks | Sequence-slot design shapes end-to-end packet delay | Scheduling order and packet delay | Structural reference only |
| Robust scheduled MAC | Scheduled networks with uncertain position or conflict | Perturbation requires safety margin | Robust guard or chance constraint | Shares uncertainty-aware premise but uses empirical directed residual histories |
| This paper | Peer-mobile UUV relay update | Directed residual-risk anisotropy creates scheduling degrees of freedom | Relay/order/reuse/guard frame organization | Adds posterior residual-risk direction as the scheduling object |

The delay-state interface is related to synchronization, localization, and ranging work [28]-[32]. These methods can produce nominal delay estimates, clock-bias estimates, and residual histories. RAFO consumes those causal outputs but does not require a particular localization algorithm.

## III. System Model and Receiver-Side Risk

### A. Causal Peer-Mobile Relay Update Model

At update frame $k$, a peer-mobile UUV team has a directed acoustic opportunity set $\mathcal E_k$. A transmission opportunity is

$$
o=(e_o,b_o,d_o),
$$

where $e_o=(u_o,v_o)$ is a directed link, $b_o$ is a packet or packet bundle, and $d_o$ is the transmission duration. A candidate frame organization is

$$
\Pi_k=(\mathcal O_1,\mathcal O_2,\ldots,\mathcal O_M),
$$

where $\mathcal O_m$ is a slot group. A slot group may contain multiple opportunities only if the conflict graph screens them as reusable. Let $s_o$ denote the planned transmitter-side start time.

The scheduler uses the causal information set $\mathcal F_k$ available before frame $k$. Current-frame realized residuals are not in $\mathcal F_k$ and are used only after execution for evaluation and future residual-history updates.

For each directed link $e$, define

$$
r_{e,k}=\tau_{e,k}^{act}-\hat{\tau}_{e,k},
$$

where $\hat{\tau}_{e,k}$ is the nominal propagation-delay estimate and $\tau_{e,k}^{act}$ is the actual propagation delay. The causal conditional residual mean is

$$
\mu_{e,k}=E[r_{e,k}\mid \mathcal F_k].
$$

The bias-corrected nominal delay is

$$
\bar{\tau}_{e,k}=\hat{\tau}_{e,k}+\mu_{e,k},
$$

and the centered residual is

$$
\tilde r_{e,k}=r_{e,k}-\mu_{e,k}.
$$

The receiver-side arrival interval is

$$
I_{o,k}
=
[
s_o+\bar{\tau}_{e_o,k}+\tilde r_{e_o,k},
s_o+\bar{\tau}_{e_o,k}+\tilde r_{e_o,k}+d_o
].
$$

The mean correction is causal and is estimated from previous residual histories. It is not an oracle. The stochastic part used for guard construction is the centered residual.

[Fig. 2 about here]

### B. Ordered Conflict-Pair Set

For a candidate organization $\Pi_k$, $B(\Pi_k)$ contains ordered conflicting opportunity pairs that are adjacent, near-adjacent within a receiver-side interference window, cyclic-boundary pairs, or reusable-group pairs requiring residual-risk verification. Unsafe same-slot receiver or half-duplex conflicts are rejected by conflict-graph screening. They cannot be repaired by temporal guards after being placed at the same slot start.

For $(i,j)\in B(\Pi_k)$, opportunity $i$ is scheduled before opportunity $j$ in the evaluated receiver-side order. A collision occurs if the start of $j$'s arrival interval precedes the end of $i$'s arrival interval. Equivalently,

$$
\tilde r_{i,k}-\tilde r_{j,k}
>
s_j-s_i-d_i-(\bar{\tau}_{i,k}-\bar{\tau}_{j,k}).
$$

Define the ordered differential residual

$$
Z_{i\rightarrow j,k}=\tilde r_{i,k}-\tilde r_{j,k}.
$$

This is the random variable that compresses receiver-side separation.

### C. Lemma 1: Pairwise Receiver-Side Separation Condition

Let $g_{i\rightarrow j,k}^{(\epsilon)}$ satisfy

$$
\Pr\{Z_{i\rightarrow j,k}>g_{i\rightarrow j,k}^{(\epsilon)}\mid\mathcal F_k\}\le \epsilon.
$$

Then the pairwise chance constraint

$$
\Pr\{I_{i,k}\cap I_{j,k}\ne\emptyset\mid \mathcal F_k\}\le \epsilon
$$

is satisfied if

$$
s_j-s_i
\ge
d_i
+
(\bar{\tau}_{i,k}-\bar{\tau}_{j,k})
+
g_{i\rightarrow j,k}^{(\epsilon)}.
$$

If the expression is written before bias correction, the equivalent form is

$$
s_j-s_i
\ge
d_i
+
(\hat{\tau}_{i,k}-\hat{\tau}_{j,k})
+
(\mu_{i,k}-\mu_{j,k})
+
g_{i\rightarrow j,k}^{(\epsilon)}.
$$

If $\hat{\tau}$ is later used as shorthand for the bias-corrected nominal delay, the shorter form must still preserve the plus sign:

$$
s_j-s_i
\ge
d_i
+
(\hat{\tau}_{i,k}-\hat{\tau}_{j,k})
+
g_{i\rightarrow j,k}^{(\epsilon)}.
$$

Frame-level risk is allocated through

$$
\sum_{(i,j)\in B(\Pi_k)}\epsilon_{ij}\le \epsilon_{frame},
$$

so the union bound controls evaluated receiver-side timing collisions at frame level.

The notation separates guard and score. $G_{guard}$ is the actual temporal protection inserted into frame timing constraints. $\Psi_{risk}$ is a scalar risk or tail-severity score used to rank candidate frames. Two candidate frames can have similar total guard overhead but different residual-risk geometry; $\Psi_{risk}$ preserves this ranking information, while $G_{guard}$ accounts for timing overhead.

## IV. Directed Residual-Risk Frame Organization

### A. Directed Residual-Risk Anisotropy

Directed residual-risk anisotropy exists when the ordered residual tail differs by scheduling order:

$$
Q_{1-\epsilon}(Z_{i\rightarrow j,k}\mid\mathcal F_k)
\ne
Q_{1-\epsilon}(Z_{j\rightarrow i,k}\mid\mathcal F_k).
$$

The arrow denotes scheduling order, not physical propagation direction. This anisotropy can arise from skewed residual tails, asymmetric first-arrival uncertainty, local multipath, or correlated residual histories.

[Fig. 3 about here]

For a Gaussian explanatory case,

$$
\mathrm{Var}(\tilde r_i-\tilde r_j)
=
\sigma_i^2+\sigma_j^2-2\rho_{ij}\sigma_i\sigma_j.
$$

Positive correlation can reduce the differential residual spread, while negative correlation can enlarge it. The empirical quantile remains the primary guard object because heavy tails can override second-moment intuition.

### B. Proposition 1: Directed Residual-Risk Anisotropy Creates Scheduling Degrees of Freedom

If two feasible organizations have similar nominal delay but different ordered residual-risk geometry, the one with lower directed residual tail can be preferred under a risk-aware objective. This creates an ordering, reuse, or relay-opportunity degree of freedom beyond global guard sizing.

The proposition does not say that directed risk always improves realized collisions. It says that a symmetric or marginal residual metric cannot represent order-dependent risk when ordering is a decision variable.

### C. Proposition 2: Residual-Risk Reduction Can Justify a Nominally Longer Relay Opportunity

Let $\Pi_A$ denote a nominally shorter but residual-riskier organization, and $\Pi_B$ denote a nominally longer but residual-safer organization. A route switch to $\Pi_B$ is justified when

$$
\alpha[
T_{\mathrm{nom}}(\Pi_B)-T_{\mathrm{nom}}(\Pi_A)]
+
\beta[
\bar D_{\mathrm{nom}}(\Pi_B)-\bar D_{\mathrm{nom}}(\Pi_A)]
+
\lambda[
C_{\mathrm{route}}(\Pi_B)-C_{\mathrm{route}}(\Pi_A)]
<
\gamma[
\Psi_{\mathrm{risk}}(\Pi_A)-\Psi_{\mathrm{risk}}(\Pi_B)]
+
\eta[
G_{\mathrm{guard}}(\Pi_A)-G_{\mathrm{guard}}(\Pi_B)].
$$

The left-hand side is the nominal penalty paid by choosing the safer but longer organization. The right-hand side is the residual-risk and guard-overhead reduction gained by avoiding the nominally shorter but riskier organization.

### D. Proposition 3: Natural Degeneration Under Residual-Risk Isotropy

If residual-risk evidence is nearly isotropic across relevant ordered pairs,

$$
g_{i\rightarrow j,k}^{(\epsilon)}\approx g_0,
\quad
\forall (i,j)\in B(\Pi_k),
$$

and candidate frames have comparable pair counts, then

$$
\Psi_{risk}(\Pi_a)\approx \Psi_{risk}(\Pi_b).
$$

The residual-risk terms cancel in candidate comparisons, and RAFO should degenerate toward nominal or guard-oriented scheduling. The uniform residual-risk case is therefore a positive negative-control test, not a failed experiment.

### E. Finite-Sample Guard Note

The empirical guard is estimated from causal residual windows:

$$
g_{i\rightarrow j,k}^{(\epsilon_{ij})}
=
\hat Q_{1-\epsilon_{ij}}(\{Z_{i\rightarrow j,t}:t<k\})
+\Delta_{n,\alpha}.
$$

A Dvoretzky-Kiefer-Wolfowitz style margin can be used when representativeness assumptions are defensible [34], [35]. This remains a discussion-level calibration note rather than a main proposition.

## V. RAFO Solver

RAFO is a causal residual-risk-aware frame organization solver. In the experiment logs, the closest implemented name is "full residual-calibrated max-tail"; in this manuscript, that scheme is referred to as **Full directed residual-risk RAFO (Full DRR-RAFO)**. It is the RAFO variant that uses a max-tail ordered differential residual guard. Fixed guard, link-level guard, covariance-only, and tail-only variants are baselines or partial risk proxies.

RAFO receives candidate opportunities, nominal delays, packet durations, traffic demand, the conflict graph, historical residual windows, and objective weights. It does not receive current realized residuals. Its pipeline is:

1. build a causal directed residual-risk matrix from historical centered differential residuals;
2. generate candidate relay organizations, slot orders, and reusable slot groups;
3. reject unsafe same-slot conflicts using conflict-graph screening;
4. compute $B(\Pi)$ and $G_{guard}(\Pi)$ for each candidate;
5. solve timing constraints such as

$$
s_j-s_i
\ge
d_i
+
(\bar{\tau}_{i,k}-\bar{\tau}_{j,k})
+
g_{i\rightarrow j,k}^{(\epsilon_{ij})},
\quad (i,j)\in B(\Pi);
$$

6. evaluate packet delay, frame length, residual-risk score, guard overhead, and route cost;
7. select the minimum-objective feasible candidate.

RAFO approximates a chance-constrained combinatorial frame organization problem. It is not globally optimal underwater MAC, not an oracle planner, and not dependent on a specific localization algorithm.

## VI. Evaluation

### A. Evaluation Setup and Evidence Boundary

The evaluation is organized by Lemma 1 and Propositions 1-3. The goal is to validate the mathematical implications and their boundaries, not to report an unconditional protocol ranking.

The evidence layers are:

- no-leakage controlled validation, where implementable planners use historical residual information only;
- controlled residual cases that isolate false-short routes, mixed relay residual structure, uniform residual-risk fields, same-direction compatibility, and directed-vs-undirected boundary cases;
- NS3Factory timing-residual replay using WOA/Bellhop/NS-3-derived timing traces;
- scheduler runtime measurements.

AS-MAC and AB-MAC are structural references, not direct baselines. Packet-level delivery and failure matrices remain incomplete, so packet-delivery superiority is not claimed.

### B. Lemma 1 Validation: Risk-Calibrated Differential Residual Guard

The purpose of this validation is not to prove full RAFO superiority. It verifies that pairwise differential residual guards reduce receiver-side timing collision relative to nominal scheduling or fixed/marginal guards.

In the no-leakage serial setting, `Serial-RCGuard-Full` reduces mean collision from `0.0971` for `Serial-Nominal` and `0.0120` for `Serial-FixedGuard` to `0.0038`. This supports Lemma 1: the guard built from ordered differential residuals is a meaningful receiver-side timing protection. Directed ordering also reduces planned frame length and directed planned risk in that run, but its realized collision is slightly higher than fixed-order RCGuard, which keeps the claim bounded.

### C. Proposition 3 Validation: Natural Degeneration Under Isotropic Residual Risk

The uniform residual-risk case verifies the degeneration property. It is not a failed experiment. When directed residual-risk evidence is nearly isotropic, the planner should not force relay switching or aggressive reordering.

In `uniform_same_direction_control`, Full DRR-RAFO stays mostly near the nominal route and does not produce positive scheduling gain over the RCGuard-only reference. The recorded Full gain versus RCGuard is `-0.00043`, and the stable-route selection ratio is low. This is consistent with Proposition 3: when risk terms are nearly constant, nominal and guard terms dominate.

### D. Proposition 2 Validation: False-Short-Route and Route-Gap Threshold

This experiment verifies the route-switch inequality. A nominally longer candidate can be selected only while residual-risk and guard reductions exceed the nominal route penalty.

In `burst_tail_with_false_short_route`, Full DRR-RAFO selects the residual-stable B route in `100.0%` of cycles and reduces collision from `0.00226` for the RCGuard-only reference to `0.00026`. In `mixed_relay_polarization`, it selects the B route in `100.0%` of cycles and improves collision from `0.00312` to `0.00234`. The route-gap sweep varies only the B-route nominal disadvantage: stable B-route selection remains `100.0%` up to `0.05` s extra delay, becomes mixed near the `0.08` s threshold, drops to `19.6%` at `0.12` s, and reaches `0.0%` at `0.18` s. This supports the inequality rather than a blanket rejection of nominally shorter routes.

### E. Proposition 1 Validation: Directed Risk, Compatibility, and Boundary Cases

Directed risk creates an ordering degree of freedom, not an unconditional realized-collision dominance guarantee. The directed pair-risk sanity case shows asymmetric guards: `guard_i_before_j=0.080599` and `guard_j_before_i=0.052870`, confirming that the two orders can have different chance-constrained margins.

Controlled cases show both positive and boundary behavior. `strong_same_direction_compatible` improves collision from `0.00312` to `0.00260`, supporting residual-delay compatibility. `opposite_direction_asymmetric` records a directed-vs-undirected realized-collision worsening: Full DRR-RAFO collision is `0.00234`, while the undirected-risk variant is `0.00156`. This case must remain visible because it demonstrates that directed risk is a representation and planning lever, not an automatic realized-collision winner.

### F. NS3Factory Timing-Residual Replay as Engineering Evidence

The replay layer validates the timing-residual scheduling mechanism under WOA/Bellhop/NS-3-derived timing traces. It does not establish packet-level delivery or protocol-throughput superiority.

The replay summary covers 30 validation scenarios, 50,630 downsampled timing samples, 16,800 cycle metrics, and 60 summary rows. In the full-scheduler summary, nominal scheduling has an average timing-collision rate of about $2.76\times 10^{-2}$. Full directed residual-risk RAFO reduces this value to about $1.34\times 10^{-4}$. Fixed guard reaches zero timing collisions in that summary but has higher average delay than Full DRR-RAFO. This supports a timing-risk and delay tradeoff claim only.

### G. Runtime and Practicality

Runtime should be interpreted as scheduler computation time, not Bellhop or NS-3 simulation runtime. The current implementation reports candidate generation, guard construction, RC-FTM proxy, and RC-PDM proxy components separately. Deployment real-time claims require a mission update budget and are not made here.

## VII. Discussion

The method is conditional. Directed residual-risk anisotropy is useful when residual histories contain stable heterogeneous or asymmetric information. Under isotropic residual risk, Proposition 3 predicts degeneration. Under finite samples, directed ordering can worsen realized collisions relative to an undirected proxy, so boundary cases must stay in the paper.

The conflict graph remains a prerequisite. Unsafe same-slot receiver or half-duplex conflicts must be rejected before RAFO timing. Temporal guards cannot repair unsafe same-slot placement.

Reference and evidence boundaries also remain. The unverified 2026 WCL robust scheduled MAC citation is not included in the main reference list. WOA/Bellhop/NS-3 replay is timing-residual engineering evidence, not sea-trial validation. Packet-level delivery matrices and matched AS-MAC/AB-MAC protocol baselines are still future work.

## VIII. Conclusion

This repair version turns the manuscript from a theory reconstruction draft into a pre-human-review draft. It fixes the pairwise separation formula, compresses the contribution statement to three technical contributions, aligns theory names with experiment names, adds concept-figure placeholders, and reorganizes evaluation around Lemma 1 and Propositions 1-3. The core claim remains bounded: directed residual-risk anisotropy can provide scheduling gain beyond risk-calibrated guard sizing when candidate relay opportunities exhibit heterogeneous, directed, or asymmetric receiver-side residual risk.

## References

[1] Y. Yang, Y. Xiao, and T. Li, "A Survey of Autonomous Underwater Vehicle Formation: Performance, Formation Control, and Communication Capability," *IEEE Communications Surveys & Tutorials*, vol. 23, no. 2, pp. 815-841, 2021, doi: 10.1109/COMST.2021.3059998.

[2] J. Connor, B. Champion, and M. A. Joordens, "Current Algorithms, Communication Methods and Designs for Underwater Swarm Robotics: A Review," *IEEE Sensors Journal*, vol. 21, no. 1, pp. 153-169, Jan. 2021, doi: 10.1109/JSEN.2020.3013265.

[3] T. Qiu, Z. Zhao, T. Zhang, C. Chen, and C. L. P. Chen, "Underwater Internet of Things in Smart Ocean: System Architecture and Open Issues," *IEEE Transactions on Industrial Informatics*, vol. 16, no. 7, pp. 4297-4307, Jul. 2020, doi: 10.1109/TII.2019.2946618.

[4] I. F. Akyildiz, D. Pompili, and T. Melodia, "Underwater Acoustic Sensor Networks: Research Challenges," *Ad Hoc Networks*, vol. 3, no. 3, pp. 257-279, May 2005, doi: 10.1016/j.adhoc.2005.01.004.

[5] J. Heidemann, M. Stojanovic, and M. Zorzi, "Underwater Sensor Networks: Applications, Advances and Challenges," *Philosophical Transactions of the Royal Society A*, vol. 370, no. 1958, pp. 158-175, Jan. 2012, doi: 10.1098/rsta.2011.0214.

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

[19] M. Liu et al., "Adaptive Scheduling MAC Protocol in Underwater Acoustic Broadcast Communications for AUV Formation," *IEEE Internet of Things Journal*, vol. 10, no. 8, pp. 6887-6901, Apr. 2023, doi: 10.1109/JIOT.2022.3227265.

[20] R. Zhang, X. Cheng, X. Cheng, and L. Yang, "Interference-Free Graph Based TDMA Protocol for Underwater Acoustic Sensor Networks," *IEEE Transactions on Vehicular Technology*, vol. 67, no. 5, pp. 4008-4019, May 2018, doi: 10.1109/TVT.2017.2778752.

[21] W. Chen, Q. Guan, H. Yu, F. Ji, and F. Chen, "Medium Access Control Under Space-Time Coupling in Underwater Acoustic Networks," *IEEE Internet of Things Journal*, vol. 8, no. 15, pp. 12398-12409, Aug. 2021, doi: 10.1109/JIOT.2021.3063462.

[22] M. Liu, X. Zhuo, Y. Wei, Y. Wu, and F. Qu, "Packet-Level Slot Scheduling MAC Protocol in Underwater Acoustic Sensor Networks," *IEEE Internet of Things Journal*, vol. 8, no. 11, pp. 8990-9004, Jun. 2021, doi: 10.1109/JIOT.2021.3056052.

[23] R. Diamant and L. Lampe, "Spatial Reuse Time-Division Multiple Access for Broadcast Ad Hoc Underwater Acoustic Communication Networks," *IEEE Journal of Oceanic Engineering*, vol. 36, no. 2, pp. 172-185, Apr. 2011, doi: 10.1109/JOE.2011.2107950.

[24] R. Diamant, P. Casari, F. Campagnaro, and M. Zorzi, "Leveraging the Near-Far Effect for Improved Spatial-Reuse Scheduling in Underwater Acoustic Networks," *IEEE Transactions on Wireless Communications*, vol. 16, no. 3, pp. 1480-1493, Mar. 2017, doi: 10.1109/TWC.2016.2646682.

[25] R. Diamant, G. N. Shirazi, and L. Lampe, "Robust Spatial Reuse Scheduling in Underwater Acoustic Communication Networks," *IEEE Journal of Oceanic Engineering*, vol. 39, no. 1, pp. 32-46, Jan. 2014, doi: 10.1109/JOE.2013.2239812.

[26] J. Jiang, W. Tian, G. Han, and F. Zhang, "A Medium Access Control Protocol Based on Parity Group-Graph Coloring for Underwater AUV-Aided Data Collection," *IEEE Internet of Things Journal*, vol. 11, no. 4, pp. 5967-5979, Feb. 2024, doi: 10.1109/JIOT.2023.3309251.

[27] J. Guo, S. Song, J. Liu, M. Pan, J.-H. Cui, and G. Han, "AS-MAC: An Adaptive Scheduling MAC Protocol for Reducing the End-to-End Delay in AUV-Assisted Underwater Acoustic Networks," *IEEE Transactions on Mobile Computing*, vol. 24, no. 2, pp. 1197-1211, Feb. 2025, doi: 10.1109/TMC.2024.3475428.

[28] A. A. Syed and J. Heidemann, "Time Synchronization for High Latency Acoustic Networks," in *Proc. IEEE INFOCOM*, 2006, pp. 1-12, doi: 10.1109/INFOCOM.2006.161.

[29] J. Liu, Z. Wang, J.-H. Cui, S. Zhou, and B. Yang, "A Joint Time Synchronization and Localization Design for Mobile Underwater Sensor Networks," *IEEE Transactions on Mobile Computing*, vol. 15, no. 3, pp. 530-543, Mar. 2016, doi: 10.1109/TMC.2015.2410777.

[30] L. Paull, S. Saeedi, M. Seto, and H. Li, "AUV Navigation and Localization: A Review," *IEEE Journal of Oceanic Engineering*, vol. 39, no. 1, pp. 131-149, Jan. 2014, doi: 10.1109/JOE.2013.2278891.

[31] H.-P. Tan, R. Diamant, W. K. G. Seah, and M. Waldmeyer, "A Survey of Techniques and Challenges in Underwater Localization," *Ocean Engineering*, vol. 38, no. 14-15, pp. 1663-1676, Oct. 2011, doi: 10.1016/j.oceaneng.2011.07.017.

[32] G. Cario et al., "Clock Synchronization and Ranging Estimation for Control and Cooperation of Multiple UUVs," in *Proc. OCEANS 2016 - Shanghai*, 2016, pp. 1-9, doi: 10.1109/OCEANSAP.2016.7485481.

[33] A. Charnes, W. W. Cooper, and G. H. Symonds, "Cost Horizons and Certainty Equivalents: An Approach to Stochastic Programming of Heating Oil," *Management Science*, vol. 4, no. 3, pp. 235-263, 1958.

[34] A. Dvoretzky, J. Kiefer, and J. Wolfowitz, "Asymptotic Minimax Character of the Sample Distribution Function and of the Classical Multinomial Estimator," *The Annals of Mathematical Statistics*, vol. 27, no. 3, pp. 642-669, 1956.

[35] P. Massart, "The Tight Constant in the Dvoretzky-Kiefer-Wolfowitz Inequality," *The Annals of Probability*, vol. 18, no. 3, pp. 1269-1283, 1990.

[36] NOAA National Centers for Environmental Information, "World Ocean Atlas 2023," 2024. [Online]. Available: https://www.ncei.noaa.gov/products/world-ocean-atlas. Accessed: Jun. 22, 2026.

[37] A. V. Mishonov et al., *World Ocean Atlas 2023, Volume 1: Temperature*. NOAA Atlas NESDIS 89, 2024, doi: 10.25921/54bh-1613.

[38] T. P. Boyer et al., *World Ocean Atlas 2023, Volume 2: Salinity*. NOAA Atlas NESDIS 90, 2024, doi: 10.25923/70qt-9574.

[39] M. B. Porter and H. P. Bucker, "Gaussian beam tracing for computing ocean acoustic fields," *The Journal of the Acoustical Society of America*, vol. 82, no. 4, pp. 1349-1359, 1987.
