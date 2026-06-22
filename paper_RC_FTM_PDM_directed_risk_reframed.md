# Directed Residual-Risk Frame Organization for Peer-Mobile UUV Acoustic MAC

## Abstract

Scheduled underwater acoustic MAC can exploit slow propagation and known topology, but peer-mobile UUV relay updates remain fragile when nominal propagation delays hide receiver-side residual risk. This paper studies an acoustic-mismatch-aware peer-mobile UUV relay update scenario in which several relay opportunities can have similar nominal cost while their residual delay histories differ across direction, receiver, and time. The central observation is that a collision at a receiver is governed by the differential residual between two conflicting arrivals, not by either marginal link residual alone. We therefore formulate directed residual-risk anisotropy as a scheduling resource: a frame that is slightly longer in nominal delay can be preferable if it reduces the ordered residual tail that compresses receiver-side separation. The proposed directed residual-risk frame organization combines bias-corrected nominal delays, pairwise chance constraints, union-bound frame-risk allocation, and a residual-aware frame optimizer (RAFO). The model yields three propositions: directed anisotropy creates scheduling degrees of freedom, residual-risk reduction can justify a nominally longer relay opportunity, and the method naturally degenerates to guard sizing under isotropic residual risk. Evaluation is framed through controlled residual experiments and NS3Factory timing-residual replay, with AS-MAC and AB-MAC used as structural references rather than direct performance baselines.

**Index Terms**: Underwater acoustic networks, scheduled MAC, UUV relay update, receiver-side collision, residual delay, chance constraint, variable-slot TDMA.

## I. Introduction

Peer-mobile unmanned underwater vehicle (UUV) teams exchange navigation state, local sensing summaries, ranging packets, and command updates through acoustic links. The traffic is not well described by a static many-sensor-to-sink collection model. A UUV may act as source, relay, receiver, or temporary schedule organizer in different cycles. A relay opportunity that is attractive in one cycle can become risky in the next because geometry, sound-speed mismatch, timestamp bias, and multipath history change together.

Scheduled MAC is attractive in this setting because acoustic propagation is slow enough to be planned around. A frame can place transmissions before they enter the channel, exploit spatial or receiver-side reuse, and reduce repeated acoustic handshakes. Prior scheduled underwater MAC studies show this pattern clearly. Graph TDMA, spatial reuse TDMA, Super-TDMA, AS-MAC, AB-MAC, and robust scheduled MAC variants all exploit some structural property of the underwater network rather than treating the channel as a purely random access medium. The relevant question for this paper is therefore not whether scheduling helps. The question is which structural property is still unused in peer-mobile relay updates.

The unused property is posterior residual structure. In practical UUV operation, the MAC layer may receive a nominal delay estimate from localization, synchronization, ranging, channel replay, or a navigation filter. The same process also leaves residual histories. These histories are not merely estimator diagnostics. They describe how two receiver-side arrivals can move relative to each other after the nominal schedule has been fixed. If one arrival is biased late and another is biased early, the receiver-side separation between the two packets can collapse even when both marginal delays appear acceptable. Conversely, if two residuals move together, a link-by-link guard can be overly conservative because the differential compression is smaller than the two marginal tails suggest.

This paper therefore reframes the current RC-FTM / RC-PDM line of work around directed residual-risk anisotropy. The earlier internal term "residual polarization" is avoided because it can be confused with physical acoustic polarization; the intended concept is directional and pairwise residual-risk anisotropy at the scheduling layer. The model focuses on an acoustic-mismatch-aware peer-mobile UUV relay update scenario. A temporary organizer evaluates candidate relay and frame opportunities whose nominal timing cost may be close. It then asks which ordered receiver-side conflict pairs have residual tails that are likely to compress the arrival interval. A nominally longer relay can be selected when it reduces this directed residual risk enough to improve the delay-risk objective.

The paper makes four contributions.

1. It formulates receiver-side collision protection through pairwise chance constraints over ordered conflicting opportunities. The separation guard depends on a bias-corrected nominal delay and a centered differential residual quantile.
2. It introduces directed residual-risk anisotropy as the structural proposition behind the method. The resulting scheduling gain is distinct from merely increasing a global guard.
3. It maps the theory to a residual-aware frame optimizer, RAFO, that evaluates candidate relay-frame organizations using pairwise guard construction, frame-risk allocation, packet-delay accounting, and bounded candidate search.
4. It separates evidence boundaries. AS-MAC and AB-MAC are used as structural references for scheduled underwater MAC, not as direct performance baselines. Existing experiments support controlled residual mechanisms and NS3Factory timing-residual replay, while packet-level delivery matrices and fully matched protocol comparisons remain future work.

The remainder of the paper is organized as follows. Section II reviews structural scheduled MAC work. Section III gives the system model and receiver-side risk condition. Section IV develops directed residual-risk frame organization and the main propositions. Section V describes RAFO. Section VI presents the evaluation design and current evidence boundary. Section VII discusses limitations. Section VIII concludes.

## II. Related Work

Underwater acoustic communication is shaped by long propagation delay, low bandwidth, multipath, Doppler, and environment-dependent sound-speed structure [1]-[8]. These constraints make MAC design different from terrestrial wireless networks. Random access and handshake methods such as Aloha-based collision avoidance, MACA-U, and Slotted FAMA reduce contention under sparse traffic, but their waiting and control costs become expensive for repeated UUV update traffic [9]-[13].

Scheduled underwater MAC exploits propagation structure more directly. DOTS uses propagation-delay awareness for mobile underwater networks [14]. Super-TDMA compresses schedules in linear networks [15]. AST-TDMA, two-phase broadcast scheduling, multi-AUV broadcast optimization, and AB-MAC all show that mobility, topology, and slot sequence can be used to shorten frame time or improve update behavior [16]-[19]. Space-time-coupled MAC and packet-level slot scheduling make packet timing and propagation delay explicit in the schedule [20]-[22]. Spatial reuse TDMA, near-far reuse, robust spatial reuse, and graph-coloring MAC further show that receiver-side conflict structure can allow concurrent opportunities when interference is screened properly [23]-[26]. AS-MAC is a strong structural reference because it connects AUV-assisted scheduling order, packet-delay modeling, and variable access timing [27].

The present work follows the same scheduled-MAC tradition, but changes the structural object. Prior work mainly exploits nominal topology, propagation delay, sequence order, graph coloring, spatial reuse, or position perturbation. This paper exploits posterior residual-risk direction. The distinction matters because two candidate relay opportunities can have similar nominal delay but very different ordered residual tails at the receiver. A deterministic schedule or a global guard cannot express this difference.

Table I summarizes the structural relationship. The table is not a direct performance ranking. It identifies what each work type treats as the scheduling resource and how this paper relates to it.

**Table I. Structural Propositions in Scheduled Underwater MAC Studies**

| Work type | Network form | Structural proposition | Optimization object | This paper's relation |
|---|---|---|---|---|
| Propagation-delay-aware opportunistic MAC | Mobile underwater links | Propagation delay can create transmission opportunities if local timing is known | Opportunistic access timing | Uses the same timing premise, but protects receiver-side differential residual risk |
| Super-TDMA / linear scheduled MAC | Linear or chain networks | Topology order can compress deterministic TDMA schedules | Frame length and slot sequence | Generalizes from nominal compression to residual-risk-aware compression |
| Spatial reuse TDMA / graph TDMA | Broadcast or ad hoc acoustic networks | Non-conflicting receiver/interference relations permit concurrent reuse | Conflict graph, slot coloring, reuse groups | Keeps conflict screening, then adds ordered residual-risk guards between reusable or adjacent opportunities |
| AB-MAC-style AUV formation scheduling | Fully connected or formation-like AUV broadcast | Frame-by-frame topology and variable slots reduce update delay | Variable slot length and broadcast sequence | Used as structural analogy for variable-slot scheduled AUV communication, not as a direct baseline here |
| AS-MAC-style AUV-assisted scheduling | AUV-assisted underwater networks | Sequence-slot design and packet-delay modeling reduce end-to-end delay | Scheduling order, slot allocation, packet delay | Used as structural analogy for packet-delay-aware scheduled MAC, not as a direct baseline here |
| Robust scheduled MAC under perturbation | Scheduled networks with uncertain position or conflict | Distributional perturbation requires safety margin | Robust guard or chance-constrained timing | Shares the uncertainty-aware premise, but uses empirical directed residual histories rather than only position perturbation |
| This paper | Peer-mobile UUV relay update | Directed residual-risk anisotropy creates scheduling degrees of freedom beyond guard sizing | Candidate relay-frame organization with pairwise residual-risk guards | Adds posterior residual-risk direction as the scheduling resource |

The delay-state interface is also related to synchronization, localization, and ranging work [28]-[32]. Those methods can produce nominal propagation delays, clock-bias estimates, position estimates, and residual histories. This paper does not propose a new localization algorithm. It assumes the MAC layer consumes a causal delay-state record and uses it to schedule acoustic updates.

## III. System Model and Receiver-Side Risk

### A. Peer-Mobile Relay Update Scenario

Consider a set of UUVs $\mathcal V=\{1,\ldots,N\}$ operating in cycle $k$. The directed acoustic link set is $\mathcal E_k$. A candidate communication opportunity is

$$
o=(e_o,b_o,d_o),
$$

where $e_o=(u_o,v_o)\in\mathcal E_k$ is a directed link, $b_o$ is the payload or packet bundle, and $d_o$ is the transmission duration. Candidate opportunities may represent direct state updates, relay forwarding, ranging-assisted update packets, or schedule-control packets. A frame organization is

$$
\Pi_k=(\mathcal O_1,\mathcal O_2,\ldots,\mathcal O_M),
$$

where $\mathcal O_m$ is a slot group. A slot group may contain multiple opportunities if the receiver-side conflict graph permits reuse. Let $s_o$ be the scheduled start time of opportunity $o$ within the frame.

For each directed link $e$, the MAC layer receives a causal delay-state record

$$
F_{e,k}=\{\hat{\tau}_{e,k},\mu_{e,k},\mathcal R_{e,k},\eta_{e,k}\}.
$$

Here $\hat{\tau}_{e,k}$ is the nominal propagation delay, $\mu_{e,k}$ is the causal conditional residual mean estimated from information available before scheduling cycle $k$, $\mathcal R_{e,k}$ is a recent residual window, and $\eta_{e,k}$ contains optional quality indicators such as NLOS flags, SNR summaries, or sound-speed mismatch labels. The bias-corrected nominal delay is

$$
\bar{\tau}_{e,k}=\hat{\tau}_{e,k}+\mu_{e,k}.
$$

Let the actual residual be

$$
r_{e,k}=\tau_{e,k}^{act}-\hat{\tau}_{e,k}.
$$

The centered residual is

$$
\tilde r_{e,k}=r_{e,k}-\mu_{e,k}.
$$

The receiver-side arrival interval of opportunity $o$ is therefore

$$
I_{o,k}=
[s_o+\bar{\tau}_{e_o,k}+\tilde r_{e_o,k},
s_o+\bar{\tau}_{e_o,k}+\tilde r_{e_o,k}+d_o].
$$

The mean correction is not an oracle. It is estimated causally from $F_{e,k}$ using only previous-cycle residuals or estimator outputs. The random part remaining in the collision model is the centered residual $\tilde r_{e,k}$.

### B. Ordered Conflicting Pairs

For a frame $\Pi_k$, define $B(\Pi_k)$ as the set of ordered conflicting opportunity pairs that require residual-risk evaluation. It includes adjacent or near-adjacent opportunities whose receiver-side intervals can overlap, cyclic boundary pairs between the end of one frame and the beginning of the next, and reusable slot groups whose interference, same-receiver, or half-duplex screening leaves an ordered residual risk to evaluate. Pairs that are screened as non-conflicting by receiver, interference, and half-duplex rules are not included.

For an ordered pair $(i,j)\in B(\Pi_k)$, opportunity $i$ must clear the receiver before opportunity $j$ can arrive. A receiver-side collision occurs when

$$
s_j+\bar{\tau}_{j,k}+\tilde r_{j,k}
<
s_i+\bar{\tau}_{i,k}+\tilde r_{i,k}+d_i.
$$

Equivalently,

$$
\tilde r_{i,k}-\tilde r_{j,k}
>
s_j-s_i-d_i-(\bar{\tau}_{i,k}-\bar{\tau}_{j,k}).
$$

This shows why marginal residuals are not the right object. The ordered differential residual

$$
Z_{i\rightarrow j,k}=\tilde r_{i,k}-\tilde r_{j,k}
$$

is the variable that compresses the receiver-side separation.

### C. Lemma 1: Pairwise Separation Condition

Let $g_{i\rightarrow j,k}^{(\epsilon)}$ be an upper $\epsilon$-tail guard satisfying

$$
\Pr\{Z_{i\rightarrow j,k}>g_{i\rightarrow j,k}^{(\epsilon)}\}\le \epsilon .
$$

Then the pairwise chance constraint

$$
\Pr\{I_{i,k}\cap I_{j,k}\ne\emptyset\}\le \epsilon
$$

is satisfied if

$$
s_j-s_i
\ge
d_i+(\bar{\tau}_{i,k}-\bar{\tau}_{j,k})
+g_{i\rightarrow j,k}^{(\epsilon)}.
$$

If the notation is written with nominal delays before bias correction, the same condition becomes

$$
s_j-s_i
\ge
d_i+(\hat{\tau}_{i,k}-\hat{\tau}_{j,k})
(\mu_{i,k}-\mu_{j,k})
g_{i\rightarrow j,k}^{(\epsilon)}.
$$

For the shorter expression used later, $\hat{\tau}$ may denote the bias-corrected nominal delay; then the condition is

$$
s_j-s_i
\ge
d_i+(\hat{\tau}_{i,k}-\hat{\tau}_{j,k})
g_{i\rightarrow j,k}^{(\epsilon)}.
$$

The lemma states that receiver-side collision risk is governed by the tail of a pairwise differential residual, not by independent marginal link residuals. A frame-level risk budget is obtained by choosing $\epsilon_{ij}$ such that

$$
\sum_{(i,j)\in B(\Pi_k)}\epsilon_{ij}\le \epsilon_{frame}.
$$

Then the union bound gives

$$
\Pr\{\text{any evaluated receiver-side timing collision in }\Pi_k\}
\le \epsilon_{frame}.
$$

The guard term $G_{guard}(\Pi_k)=\{g_{i\rightarrow j,k}^{(\epsilon_{ij})}\}$ is the timing-protection input. It is distinct from the scalar risk objective $\Psi_{risk}(\Pi_k)$ used to rank candidate frames.

## IV. Directed Residual-Risk Frame Organization

### A. Directed Residual-Risk Anisotropy

Directed residual-risk anisotropy means that the residual-risk cost of a candidate opportunity depends on direction and ordered receiver-side pairing. In particular,

$$
g_{i\rightarrow j,k}^{(\epsilon)}
\ne
g_{j\rightarrow i,k}^{(\epsilon)}
$$

can hold even when the two opportunities have comparable nominal delay or payload duration. This asymmetry can arise from different receiver clocks, asymmetric acoustic paths, local multipath, sound-speed mismatch, or correlated residual histories.

For a Gaussian explanatory special case, assume

$$
\begin{bmatrix}
\tilde r_i\\
\tilde r_j
\end{bmatrix}
\sim
\mathcal N
\left(
\begin{bmatrix}0\\0\end{bmatrix},
\begin{bmatrix}
\sigma_i^2 & \rho_{ij}\sigma_i\sigma_j\\
\rho_{ij}\sigma_i\sigma_j & \sigma_j^2
\end{bmatrix}
\right).
$$

Then

$$
\mathrm{Var}(\tilde r_i-\tilde r_j)
=
\sigma_i^2+\sigma_j^2-2\rho_{ij}\sigma_i\sigma_j.
$$

Positive correlation can reduce the differential residual spread, while negative correlation can enlarge it. More generally, the empirical quantile may be asymmetric:

$$
Q_{1-\epsilon}(\tilde r_i-\tilde r_j)
\ne
Q_{1-\epsilon}(\tilde r_j-\tilde r_i).
$$

The frame optimizer can exploit this asymmetry by selecting the ordering, relay choice, or reuse pattern that has lower differential residual risk.

### B. Proposition 1: Directed Residual-Risk Anisotropy Creates Scheduling Degrees of Freedom

Consider two feasible candidate organizations $\Pi_a$ and $\Pi_b$ with similar nominal packet-delay cost. If their evaluated pair sets satisfy

$$
\Psi_{risk}(\Pi_a)
<
\Psi_{risk}(\Pi_b),
$$

because the ordered differential guards in $G_{guard}(\Pi_a)$ are smaller or less tail-heavy than those in $G_{guard}(\Pi_b)$, then a scheduler with risk-aware objective

$$
J(\Pi)=\Psi_{delay}(\Pi)+\lambda_r\Psi_{risk}(\Pi)+\lambda_g\sum_{(i,j)\in B(\Pi)}g_{i\rightarrow j,k}^{(\epsilon_{ij})}
$$

can prefer $\Pi_a$ even when nominal timing alone is indifferent. This preference is a scheduling degree of freedom created by directed residual-risk anisotropy.

The proposition merges two observations. First, the variance formula shows that correlation changes the amount of guard required for a pair. Second, the asymmetric quantile formula shows that reversing or rerouting an ordered conflict pair can change the residual tail even when marginal residual spreads are similar. Therefore residual history affects not only how much guard to add, but also which relay-frame organization should be selected.

### C. Proposition 2: Residual-Risk Reduction Can Justify a Nominally Longer Relay Opportunity

Let candidate organizations $\Pi_a$ and $\Pi_b$ serve the same update packet set. Suppose $\Pi_a$ has a larger nominal delay component:

$$
\Psi_{delay}^{nom}(\Pi_a)>\Psi_{delay}^{nom}(\Pi_b).
$$

RAFO can still prefer $\Pi_a$ if

$$
\Psi_{delay}^{nom}(\Pi_a)-\Psi_{delay}^{nom}(\Pi_b)
<
\lambda_r[\Psi_{risk}(\Pi_b)-\Psi_{risk}(\Pi_a)]
+
\lambda_g[
\sum_{(i,j)\in B(\Pi_b)}g_{i\rightarrow j,k}^{(\epsilon_{ij})}
-
\sum_{(i,j)\in B(\Pi_a)}g_{i\rightarrow j,k}^{(\epsilon_{ij})}
].
$$

This route-switch inequality formalizes the relay-update intuition. A nominally shorter acoustic relay is not necessarily better if it causes a high-risk ordered residual pair near the receiver. A slightly longer relay can improve the final schedule when its differential residual risk and guard overhead are lower.

### D. Proposition 3: Natural Degeneration Under Residual-Risk Isotropy

If residual risk is isotropic across evaluated ordered pairs, then

$$
g_{i\rightarrow j,k}^{(\epsilon)}\approx g_0,
\quad
\forall (i,j)\in B(\Pi_k),
$$

and candidate organizations with comparable pair counts satisfy

$$
\Psi_{risk}(\Pi_a)\approx \Psi_{risk}(\Pi_b).
$$

In this case, directed residual-risk scheduling degenerates to ordinary risk-calibrated guard sizing. RAFO should then behave similarly to a nominal variable-slot scheduler with a uniform or nearly uniform guard. This degeneration is desirable because it prevents the method from inventing a scheduling advantage when the residual-risk structure does not contain directional information.

### E. Empirical Quantile Guard

In implementation, $g_{i\rightarrow j,k}^{(\epsilon)}$ is estimated from the causal residual window in $F_k$. Let

$$
\mathcal Z_{i\rightarrow j,k}
=
\{\tilde r_{i,t}-\tilde r_{j,t}:t<k,\ t\in \mathcal W_{ij,k}\}.
$$

The guard may be the empirical $(1-\epsilon_{ij})$ quantile, optionally inflated by a finite-sample margin:

$$
g_{i\rightarrow j,k}^{(\epsilon_{ij})}
=
\hat Q_{1-\epsilon_{ij}}(\mathcal Z_{i\rightarrow j,k})
+\Delta_{n,\alpha}.
$$

The margin can be calibrated through a Dvoretzky-Kiefer-Wolfowitz style confidence band when the residual-window assumptions support it. This is an appendix-level reliability note rather than a separate main proposition, because the main scheduling effect comes from pairwise differential residual structure.

## V. RAFO Solver

RAFO is a bounded candidate-evaluation solver for directed residual-risk frame organization. It does not claim global optimality over all possible underwater MAC schedules. Its role is to turn a finite candidate set into a timed frame with explicit risk accounting.

### A. Inputs

The solver receives:

- the directed peer-mobile graph $\mathcal G_k$;
- a packet and relay-opportunity set $\mathcal P_k$;
- causal delay-state records $F_{e,k}$;
- a candidate set $\mathcal A_k$ of relay-frame organizations;
- conflict rules for same receiver, acoustic interference domain, and half-duplex constraints;
- risk budget $\epsilon_{frame}$ and allocation rule $\epsilon_{ij}$;
- objective weights for delay, risk, guard overhead, and computation budget.

Routing, organizer selection, and localization are inputs or surrounding modules. RAFO is not a new localization algorithm and does not require the proposed localization method to be used.

### B. Candidate Generation and Screening

Candidate organizations are generated by combining nominal relay opportunities, previous-frame perturbations, greedy conflict-graph grouping, and bounded enumeration for small teams. Each candidate is screened for same-slot conflicts before residual-risk timing is attempted. Unsafe same-slot receiver or half-duplex conflicts are rejected rather than repaired by guards, because a guard cannot separate transmissions that are intentionally placed at the same slot start.

### C. Pairwise Guard Construction

For each candidate $\Pi$, RAFO constructs $B(\Pi)$ and computes $G_{guard}(\Pi)$. The default allocation is

$$
\epsilon_{ij}=\epsilon_{frame}/|B(\Pi)|
$$

unless a priority-weighted allocation is specified. Pairwise guards use centered residual histories, not raw residual means. This prevents bias from being double counted, because the bias correction already enters $\bar{\tau}_{e,k}$.

### D. Frame Timing

The timing layer solves the difference constraints

$$
s_j-s_i
\ge
d_i+(\bar{\tau}_{i,k}-\bar{\tau}_{j,k})
+g_{i\rightarrow j,k}^{(\epsilon_{ij})},
\quad (i,j)\in B(\Pi).
$$

Slot order, cyclic boundary constraints, processing time, and command-dissemination time are included where relevant. The result is a feasible frame length $F_\Pi$ and opportunity starts $\{s_o\}$. If no feasible timing exists under the candidate order, the candidate is marked infeasible.

### E. Packet Delay and Objective

For packet $p$ with opportunity chain $\mathcal H_p$, RAFO computes non-preemptive packet delay under frame repetition. If a packet misses the next hop because the required opportunity has already passed in the current frame, it rolls to the next frame. The delay objective is

$$
\Psi_{delay}(\Pi)
=
\sum_{p\in \mathcal P_k}w_pD_p
+\lambda_{max}\max_{p\in \mathcal P_k}D_p
+\lambda_cD_{cmd}.
$$

The risk score can be

$$
\Psi_{risk}(\Pi)
=
\sum_{(i,j)\in B(\Pi)}\omega_{ij}
\hat p_{i\rightarrow j,k},
$$

where $\hat p_{i\rightarrow j,k}$ is the empirical exceedance probability under the selected timing, or a normalized tail severity score when the empirical window is small. RAFO selects

$$
\Pi_k^\star=\arg\min_{\Pi\in\mathcal A_k^{feas}}J(\Pi).
$$

### F. Complexity

For $A=|\mathcal A_k|$, residual window length $L$, and evaluated pair count $|B(\Pi)|$, guard construction costs

$$
O\left(A|B(\Pi)|L\right).
$$

The frame timing problem is a compact system of linear difference constraints plus a frame-length variable. Packet delay evaluation is linear in the total number of packet hops. The current implementation reports candidate generation, guard construction, RC-FTM proxy, and RC-PDM proxy times separately so that scheduler runtime is not confused with Bellhop or NS-3 simulation runtime.

## VI. Evaluation

### A. Evidence Boundary

The evaluation is organized around propositions, not around a protocol-ranking claim. The current project contains three evidence layers.

First, controlled residual experiments isolate residual mechanisms such as independent Gaussian residuals, positive correlation, heavy tails, bursts, and drift. These experiments support the claim that nominal scheduling has high timing-collision risk under residual mismatch, and that pairwise residual guards reduce the risk-delay tension.

Second, NS3Factory timing-residual replay imports WOA/Bellhop/NS-3 derived timing residuals and evaluates same-frame and full-scheduler comparisons. The current replay summary covers 30 validation scenarios, 50,630 downsampled timing samples, 16,800 cycle-metric rows, and 60 summary rows. The replay uses real timing residual traces for scheduling comparison, but NS3Factory event traces remain insufficient for a formal packet delivery or packet-loss matrix. Therefore packet failure is not claimed as a validated result.

Third, single-figure IEEE-style plots have been generated for manuscript use. The selected core figures are residual-tail replay, controlled collision rate, controlled packet delay, NS3 replay scheduler collision rate, NS3 replay scheduler packet delay, and scheduler runtime versus node number. Multi-subplot AS-MAC-style drafts are retained only for traceability.

### B. Metrics

The main metrics are:

- timing collision rate for evaluated receiver-side pairs;
- cross-frame timing collision rate;
- frame length and update interval;
- mean packet delay and high-percentile packet delay;
- guard overhead and mean guard;
- channel utilization;
- infeasible-frame ratio;
- computation time with candidate generation, guard construction, RC-FTM, and RC-PDM components.

Packet delivery ratio, packet failure rate, and matched AS-MAC/AB-MAC protocol throughput are not used as primary claims until a packet-level matrix is completed under matched topology, traffic, control overhead, and channel assumptions.

### C. Baselines and Comparisons

The implemented comparisons include nominal variable-slot scheduling, fixed guard, link-level guard in controlled experiments, tail-only guard, covariance-only guard, and full residual-calibrated max-tail scheduling. AS-MAC and AB-MAC are not treated as direct baselines in the current evidence chain because their native scenarios differ from the peer-mobile relay update setting. They are used to motivate structural scheduled-MAC reasoning and figure style.

In the NS3Factory timing-residual replay full-scheduler summary, nominal scheduling has an average timing-collision rate of about $2.76\times 10^{-2}$. Full residual-calibrated max-tail scheduling reduces this value to about $1.34\times 10^{-4}$, while fixed guard reaches zero timing collisions in the summary at the cost of a higher mean packet delay. The average mean packet delay is about 8.01 s for nominal, 7.61 s for full residual-calibrated max-tail, and 8.18 s for fixed guard. This supports a bounded claim: directed residual-risk-aware scheduling can improve the delay-risk tradeoff in the tested replay cases. It does not establish universal dominance.

Controlled residual experiments show the same mechanism at broader scale. Nominal scheduling has the largest average timing-collision rate in the controlled set. Fixed guard and link-level guard reduce collisions but add conservatism. Full residual-calibrated variants reduce timing collision substantially while avoiding some fixed-guard overhead. Covariance-only is not consistently best, which matches the theory: covariance is useful only when residual structure supports it, while heavy tails require tail protection.

### D. Figure and Table Placement

The manuscript should use the following figures as single-panel IEEE-style plots:

1. residual-tail characteristics from NS3Factory timing replay;
2. controlled timing-collision rate by residual model;
3. controlled packet delay by residual model;
4. NS3Factory replay scheduler timing-collision rate;
5. NS3Factory replay scheduler packet delay;
6. scheduler runtime versus node number.

The main tables should include Table I in Related Work, a notation table in Section III if page budget allows, and an evaluation-boundary table in Section VI. Captions must distinguish controlled residual experiments from NS3Factory timing-residual replay. Traffic-event smoke figures should remain an engineering check, not a paper result.

## VII. Discussion

Directed residual-risk anisotropy is useful only when residual histories contain stable directional information. If residuals are isotropic or sample windows are too small, the method should degenerate to calibrated guard sizing. If residual histories are stale after a sudden environmental change, empirical quantile guards can underprotect the schedule. A finite-sample margin and a conservative fallback guard are therefore required in deployment.

The conflict graph is another boundary. RAFO evaluates ordered conflicting pairs after candidate screening. If the same-slot conflict graph incorrectly declares two unsafe opportunities reusable, pairwise cross-slot guards cannot fix the error. This makes conflict-graph conservatism a primary sensitivity in experiments.

The current evaluation does not establish real-sea performance. WOA/Bellhop/NS-3 timing residual replay is stronger than synthetic residuals, but it is still a replay layer. Packet-level delivery, modem behavior, retransmissions, and matched protocol baselines remain to be completed before making field-performance claims.

Finally, RAFO is a solver mapping for a finite candidate set. It does not claim global underwater MAC optimality. Its value is to expose a structural decision that nominal schedules and global guards hide: two relay-frame organizations with similar nominal delay can have different receiver-side residual-risk geometry.

## VIII. Conclusion

This paper reconstructs the RC-FTM / RC-PDM work around directed residual-risk anisotropy in acoustic-mismatch-aware peer-mobile UUV relay updates. Receiver-side collision risk is modeled through ordered differential residuals and pairwise chance constraints. The resulting frame-risk allocation distinguishes timing guards from the scalar risk objective, allowing RAFO to select relay-frame organizations that trade nominal delay against residual-risk reduction. Three propositions define the theory boundary: directed anisotropy creates scheduling degrees of freedom, residual-risk reduction can justify nominally longer relay opportunities, and the method naturally degenerates to guard sizing under isotropic residual risk. Current evidence supports controlled mechanism validation and NS3Factory timing-residual replay, with strict boundaries on packet-level and direct-protocol claims. The next step is to complete matched packet-outcome experiments and finalize reference verification for submission.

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
