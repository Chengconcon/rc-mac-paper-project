# Residual-Differential Variable-Slot MAC for Periodic State Broadcast in Mobile UUV Formations

## Abstract

Periodic state broadcast in a mobile unmanned underwater vehicle (UUV) formation requires every member to deliver one fresh packet to every other member. Long acoustic propagation delay permits concurrent in-water propagation, but nominal-delay schedules fail when time-varying residual delay shifts or extends receiver-side packet windows. This paper develops a residual-calibrated broadcast-frame model (RC-BFM) and residual-differential variable-slot MAC (RDVS-MAC). RC-BFM keeps a causal residual history for every directed link and constructs an ordered broadcast-transition sample from all common receivers and the half-duplex state of the next transmitter. An empirical upper quantile converts these samples into an asymmetric transition-cost matrix. The resulting joint order-slot problem is an asymmetric Hamiltonian cycle: Held-Karp dynamic programming gives exact solutions for small formations, while a bounded multi-start local-search solver supports larger formations. A matched WOA-Bellhop packet-level cascade evaluates all \(N(N-1)\) directed reception events using common interference, EESM-SINR, capture, packet-error, and half-duplex rules. A preregistered feasibility gate confirms nontrivial order value, and independent calibration selects a transition-risk budget \(\epsilon=0.02\). In the evaluated severe multipath and NLOS residual regimes, RDVS-MAC reduces mean receiver overlap to 0.03% and 0.10%, respectively, and keeps transition-violation rates below 6%; the required protection lengthens the cycle and therefore does not maximize throughput in those regimes. The results support residual-differential scheduling as a risk-cycle tradeoff mechanism when directed residual tails create order value, rather than as a universally throughput-optimal MAC.

**Index Terms:** underwater acoustic networks, UUV formation, broadcast MAC, propagation-delay residual, variable-slot scheduling, asymmetric traveling-salesman problem, Bellhop.

## Introduction

Mobile UUV formations repeatedly exchange navigation state, local measurements, and control summaries. Acoustic links make this exchange difficult because propagation is slow, usable bandwidth is narrow, multipath extends reception, and channel state changes over time [1]-[8]. In the transaction studied here, every one of \(N\) formation members generates one equal-length state packet per broadcast cycle and transmits it once to the other \(N-1\) members. A temporary organizer computes and announces the cycle schedule; it is not a permanent sink, and all state packets remain direct one-hop broadcasts.

Propagation delay is not only overhead. If two packets travel toward different receivers while remaining separated at every receiver, their in-water propagation can overlap and the transmission starts can be packed more tightly than conventional equal-slot TDMA. Formation broadcast protocols such as AB-MAC exploit this deterministic space-time structure [15]. The difficulty is that nominal propagation delay does not determine the realized reception interval. Sound-speed mismatch, movement, timestamp error, ray switching, late multipath, and NLOS episodes create directed, time-varying residuals [5]-[8].

A single-link guard misses an important broadcast property. If transmitter \(i\) is followed by \(j\), their packets must be separated at every receiver that hears both packets. At a common receiver \(k\), shared clock error, sound-speed bias, or environmental drift can cancel in the difference between the two incoming residuals. Conversely, an asymmetric late arrival on only one directed link enlarges one directional tail. The next transmitter \(j\) also has to finish receiving \(i\)'s packet before it switches to transmit. Consequently, each ordered pair \(i\rightarrow j\) has a multi-receiver, directional transition cost.

This paper introduces RC-BFM and RDVS-MAC to expose and use that structure. The contributions are:

1. **A multi-receiver residual-differential transition model.** RC-BFM converts an \(H\times N\times N\) history of directed residuals into a causal ordered cost that jointly enforces common-receiver interval separation and next-transmitter half duplex.
2. **Joint cyclic order and variable-slot scheduling.** The same asymmetric cost matrix determines both slot intervals and the broadcast order. The fixed-order optimum is proved to be a cyclic cost sum, yielding an ATSP; exact and bounded heuristic solvers separate order value from solver error.
3. **Full-link packet-level evidence.** A matched WOA-Bellhop cascade materializes all directed formation links and settles \(N(N-1)\) reception outcomes per cycle under common packet physics. Calibration, scale, environment, ablation, optimality, runtime, and causal-transition experiments test distinct theoretical claims.

The contribution is deliberately narrow: direct all-member periodic broadcast with one active transmission opportunity at a time. The reported improvement is a receiver-risk versus cycle-length tradeoff. No routing, relay selection, traffic priority, clustering, or spatial-reuse graph is introduced.

## Related Work

Contention protocols including ALOHA variants, MACA-U, and Slotted FAMA avoid a centralized schedule but pay for collision recovery and handshakes under long delay [9]-[11]. Scheduled underwater MAC instead exploits predictable periodic traffic. Propagation-aware TDMA, graph scheduling, packet-level slot scheduling, and spatial-reuse work show that acoustic delay can be treated as a scheduling variable [12]-[18].

AB-MAC addresses broadcast communication in an AUV formation and uses deterministic propagation geometry to arrange transmissions [15]. It motivates the present broadcast transaction and an external deterministic baseline. Because this study adapts only its deterministic variable-slot principle to a different implementation and evidence pipeline, the baseline is named **AB-style Det.**, not AB-MAC.

Robust and chance-constrained schedules add margins for uncertain arrival time. A Gaussian position-perturbation model is useful when link error is approximately independent and Gaussian. The **Gaussian-Chance** baseline in this paper implements that principle using the same causal history but a fitted Gaussian tail; it is not presented as a complete reproduction of NSPP-MAC. RDVS-MAC instead estimates the empirical tail of an ordered multi-link transition. This preserves common-mode cancellation and non-Gaussian directional tails without assuming a parametric distribution.

WOA temperature and salinity products support sound-speed construction [24]-[26], while Bellhop supplies propagation arrivals and transmission loss. The missing interface addressed here is how full-link propagation evidence becomes a causal broadcast schedule and then receiver-specific packet outcomes.

## System Model

### A. Broadcast Transaction

Let \(\mathcal V=\{1,\ldots,N\}\). In cycle \(q\), each node \(i\) produces one fixed \(B\)-byte state packet and broadcasts it once to

\[
\mathcal R_i=\mathcal V\setminus\{i\}.
\]

A schedule is

\[
\mathcal S_q=(\boldsymbol\pi_q,\mathbf s_q,F_q),
\]

where \(\boldsymbol\pi_q=(\pi_1,\ldots,\pi_N)\) is a cyclic transmitter order, \(s_i\) is node \(i\)'s transmission start, and \(F_q\) is the cycle length. At most one node starts an opportunity at a time, but acoustic packets already in propagation may coexist. Each source packet therefore produces exactly \(N-1\) intended reception events and each complete cycle produces \(N(N-1)\).

### B. Directed Propagation Residual

For every \(i\ne k\), the organizer has a nominal directed delay \(\widehat{\tau}_{ik,q}\). The measured delay is \(\breve{\tau}_{ik,t}\), and its residual before cycle \(q\) is

\[
r_{ik,t}=\breve{\tau}_{ik,t}-\widehat{\tau}_{ik,t},\qquad t<q.
\]

Let \(\mu_{ik,q}\) be the causal residual center and

\[
\xi_{ik,t}=r_{ik,t}-\mu_{ik,q},\qquad
\widetilde{\tau}_{ik,q}=\widehat{\tau}_{ik,q}+\mu_{ik,q}.
\]

The scheduler input is

\[
\mathcal H_q=\{r_{ik,t}:i\ne k,\ q-H\le t\le q-1\}.
\]

Thus the state dimension is \(H\times N\times N\), with diagonal links excluded. Current-cycle residuals are used only for held-out packet settlement and never for the current schedule.

### C. Receiver Intervals and Packet Outcome

If node \(i\) starts at \(s_i\), its packet begins at receiver \(k\) at

\[
a_{ik,t}=s_i+\widetilde{\tau}_{ik,q}+\xi_{ik,t}.
\]

Bellhop-derived late-arrival spread is represented by \(w_{ik,q}\ge0\), so the occupied interval is

\[
\mathcal I_{ik,t}=[a_{ik,t},a_{ik,t}+T_p+w_{ik,q}],
\]

where \(T_p\) is packet airtime. A packet is not treated as a point arrival. Each event is settled with receive power, cross-link interference, EESM-SINR, capture, length-scaled PER, and half-duplex status. Broadcast reception ratio (BRR) is successful intended receptions divided by \(N(N-1)\) opportunities. Reliable broadcast throughput is successfully delivered payload bits divided by total cycle time.

## Residual-Calibrated Broadcast-Frame Model

### A. Common-Receiver Constraint

Suppose \(j\) follows \(i\). At every common receiver \(k\in\mathcal V\setminus\{i,j\}\), the end of \(i\)'s interval must precede the start of \(j\)'s:

\[
s_j-s_i\ge T_p+w_{ik}
+\widetilde{\tau}_{ik}-\widetilde{\tau}_{jk}
+\xi_{ik}-\xi_{jk}.
\]

Define the directed differential

\[
Z_{ij}^{(k)}=\xi_{ik}-\xi_{jk}.
\]

Common receiver-clock, sound-speed, or environmental components can cancel in \(Z_{ij}^{(k)}\). An isolated late path or NLOS delay enlarges its upper tail. In general, the upper tails of \(Z_{ij}^{(k)}\) and \(Z_{ji}^{(k)}\) differ, which is the physical source of cost asymmetry.

### B. Half-Duplex Constraint

Node \(j\) must finish receiving \(i\)'s state before switching to transmit:

\[
s_j-s_i\ge T_p+w_{ij}+\widetilde{\tau}_{ij}+\xi_{ij}+T_{\rm sw}.
\]

The minimum transmitter separation also requires

\[
s_j-s_i\ge T_p+T_{\rm sw}.
\]

### C. Empirical Directed Transition Cost

For historical sample \(t\), combine all constraints:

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

The residual-calibrated directed cost is

\[
c_{ij}^{(\epsilon)}
=Q_{1-\epsilon}(\{Y_{ij,t}:t\in\mathcal H_q\}),
\]

where \(\epsilon\) is the ordered broadcast-transition violation-risk budget. It is not an NLOS probability, location error, or traffic parameter. Invalid or insufficient histories invoke a recorded conservative fallback; the evaluated full histories did not require current-cycle substitution.

### D. Fixed-Order Optimum

For order \(\boldsymbol\pi\), set \(s_{\pi_1}=0\) and recurse

\[
s_{\pi_{\ell+1}}
=s_{\pi_\ell}+c_{\pi_\ell\pi_{\ell+1}}^{(\epsilon)}.
\]

The wrap constraint is

\[
F+s_{\pi_1}-s_{\pi_N}\ge c_{\pi_N\pi_1}^{(\epsilon)}.
\]

**Proposition 1.** The minimum feasible cycle for a fixed cyclic order is

\[
F(\boldsymbol\pi)=\sum_{\ell=1}^{N}
c_{\pi_\ell\pi_{\ell+1}}^{(\epsilon)},\qquad \pi_{N+1}=\pi_1.
\]

**Proof.** Summing the \(N-1\) consecutive lower bounds and the wrap lower bound yields \(F\ge\sum_{\ell=1}^N c_{\pi_\ell\pi_{\ell+1}}\). The stated recursion sets every consecutive inequality to equality, and choosing \(F\) as the cyclic sum sets the wrap inequality to equality. The lower bound is therefore attainable and minimal. \(\square\)

The joint problem is consequently

\[
\boldsymbol\pi^\star=\arg\min_{\boldsymbol\pi\in\Pi_N}
\sum_{\ell=1}^{N}c_{\pi_\ell\pi_{\ell+1}}^{(\epsilon)},
\]

an ATSP induced by the physical residual-cost matrix. Slot lengths and order are decided by the same model.

## RDVS-MAC

At each update, the temporary organizer: (1) collects aligned directed residual histories; (2) updates \(\mu_{ik}\), \(\widetilde{\tau}_{ik}\), and \(w_{ik}\); (3) builds every \(Y_{ij,t}\) and \(c_{ij}^{(\epsilon)}\); (4) solves the cyclic order; (5) obtains starts from the fixed-order recursion; and (6) broadcasts the schedule. Data transmission then proceeds once per member without relay or retransmission routing.

For \(N\le10\), a Held-Karp dynamic program fixes one root and stores the minimum directed path cost for each subset and terminal node, with \(O(N^2 2^N)\) time and \(O(N2^N)\) memory. Exhaustive enumeration tests verify the implementation.

For larger \(N\), the bounded solver constructs seeds from nominal-delay ascending and descending orders, minimum outgoing edges, and multi-start nearest-neighbor tours. Duplicate tours are removed, and each retained candidate receives directed relocate, 2-opt, and Or-opt improvements for a fixed number of rounds. The candidate limit and rounds are fixed before evaluation. Define

\[
G_{\rm order}=\frac{F_{\rm fixed}-F_{\rm exact}}{F_{\rm exact}},\qquad
G_{\rm heur}=\frac{F_{\rm heur}-F_{\rm exact}}{F_{\rm exact}}.
\]

The first measures the optimization space inherent in the order; the second measures solver error. They are not interchangeable.

## Evaluation

### A. Platform, Fairness, and Residual Regimes

Fig. 1 depicts the all-member broadcast transaction and multi-receiver timing constraint. Fig. 2 shows the evidence chain. WOA-derived sound-speed input and Bellhop arrival tables provide geometry-dependent directed nominal delays, transmission losses, and receive-window extensions. The local packet adapter then creates one receiver event for every intended directed pair and applies the same SINR, capture, PER, and half-duplex settlement to every MAC.

![Periodic all-member state broadcast and the receiver-side timing constraints.](../figures/fig1_broadcast_scenario.pdf)

![WOA-Bellhop full-link packet-level broadcast evaluation cascade.](../figures/fig2_broadcast_cascade_platform.pdf)

The compared methods are ALOHA-Broadcast, Fixed-TDMA, AB-style Det., Gaussian-Chance, and RDVS-MAC. They share node trajectories, packets, directed Bellhop links, current residual realizations, packet physics, control-overhead model, seeds, and test cycles. Only information available to the scheduler and its scheduling rule differ. Core experiments use ten independent seeds and same-seed pairing.

Six controlled mechanisms are used: E1 stable small residual; E2 receiver-common-mode error \(r_{ik,t}=b_{k,t}+u_{ik,t}\); E3 independent Gaussian link residual; E4 Bellhop late-ray-driven Markov switching; E5 stratified periodic and slow link drift; and E6 persistent NLOS with exponential excess delay and common bursts. E1-E6 are mechanism tests, not occurrence probabilities for a particular ocean.

### B. Preregistered Order-Value Gate

Before the full matrix, \(N=\{5,7,9\}\), E2/E4/E6, and ten independent seeds were tested. Mean \(G_{\rm order}\) was 15.36%, 12.48%, and 7.57% in E2, E4, and E6. Pooled paired 95% bootstrap lower bounds were 7.18%, 9.71%, and 14.15% for \(N=5,7,9\). The heuristic matched the exact solution in all 90 pilot instances. The preregistered gate therefore passed. This establishes order value for the evaluated matrices; it does not prove zero heuristic gap for arbitrary ATSP instances.

### C. Risk-Budget Calibration

Fig. 3 evaluates \(\epsilon\in\{0.005,0.01,0.02,0.03,0.05,0.08,0.10,0.15\}\) on held-out cycles. The selection rule minimizes mean cycle length subject to the worst-regime 95% upper confidence bound on transition violations not exceeding 10%. The selected \(\epsilon^\star=0.02\) has a 9.37% worst-regime upper bound, 0.021% mean receiver overlap, and a 26.54-s cycle. Larger values shorten the cycle but violate the preregistered risk requirement. This figure calibrates a model parameter and is not an algorithm comparison.

![Held-out calibration of the ordered transition-risk budget.](../figures/fig3_epsilon_calibration.pdf)

### D. Formation Scale

Fig. 4 reports cycle length, receiver overlap, BRR, reliable throughput, and scheduler runtime for \(N=4,6,8,10,12,16,20\). Under the matched scale regime, RDVS-MAC grows from 11.02 s at \(N=4\) to 54.65 s at \(N=20\), while keeping mean overlap at or below 0.06%. Its runtime grows from 1.39 ms to 487.52 ms; at \(N=20\), this is below 0.9% of the scheduled cycle. AB-style Det. has shorter cycles and higher throughput, but mean overlap reaches 0.71% at \(N=4\) and 0.42% at \(N=20\). The scale experiment therefore quantifies the protection-efficiency tradeoff and online computational cost.

![Formation-scale behavior under matched directed links and packet settlement.](../figures/fig4_node_scale.pdf)

### E. Full Environment Comparison

Fig. 5 presents all metrics separately in E1-E6 rather than averaging unlike mechanisms. In E1-E3 and E5, RDVS-MAC and Gaussian-Chance have similar cycle lengths, overlap, BRR, and throughput. Same-seed RDVS throughput differences versus the strongest mean external baseline are -0.13% in E1, -0.05% in E2, -0.01% in E3, and -0.14% in E5; the E2 and E3 paired 95% intervals cross zero.

![Full external comparison in six physically interpretable residual regimes.](../figures/fig5_environment_comparison.pdf)

The model distinction appears most clearly in risk indicators. In E4, AB-style Det., Gaussian-Chance, and RDVS-MAC have transition-violation rates of 79.15%, 5.50%, and 4.40%; mean overlaps are 1.51%, 0.04%, and 0.03%. In E6, the corresponding transition-violation rates are 91.10%, 6.20%, and 5.90%, while overlaps are 3.38%, 0.12%, and 0.10%. This protection lengthens RDVS cycles to 27.92 s in E4 and 52.08 s in E6. Because physical NLOS/PER loss caps BRR near 54.7% in E6, extra timing protection cannot recover the airtime cost; RDVS throughput is 26.27% and 60.07% below the strongest throughput baseline in E4 and E6. The supported claim is improved transition-risk control under asymmetric residual tails, not universal throughput dominance.

ALOHA-Broadcast is included as an unscheduled reference. Its short nominal cycle is accompanied by about 29% receiver overlap and only 10%-11% BRR, illustrating why raw cycle duration alone is not a useful objective.

### F. Two-Factor Ablation

Fig. 6 crosses deterministic versus residual transition costs with fixed versus optimized order: V0 deterministic/fixed, V1 residual/fixed, V2 deterministic/optimized, and V3 residual/optimized. Order optimization alone reduces the cycle by 3.363 s in E2, E4, and E6. Relative to V2, residual protection changes the V3 cycle by +0.142 s, +8.201 s, and +32.365 s, respectively, while reducing overlap and transition violations in the difficult regimes. The interaction is 0, -0.110 s, and -1.565 s, showing that reordering recovers part of the residual-protection cost when directional tails are heterogeneous. This is the direct evidence for a joint model: protection supplies robustness; ordering reduces the cycle implied by that protection.

![Two-factor decomposition of residual protection and cyclic order optimization.](../figures/fig6_two_factor_ablation.pdf)

### G. Optimality and Runtime

Fig. 7 separates \(G_{\rm order}\), \(G_{\rm heur}\), and runtime. Order value remains positive across all pilot combinations and is not a solver artifact. The heuristic matched Held-Karp in all 90 pilot cases, so measured \(G_{\rm heur}=0\) there. Exact optimization is retained for \(N\le10\); the heuristic supports the larger scale points. The result validates the implementation on tested small cases but is not a general approximation-ratio theorem.

![Order value, small-case heuristic gap, and solver runtime.](../figures/fig7_order_value_optimality_runtime.pdf)

### H. Causal Dynamic Adaptation

Fig. 8 concatenates E1-E6 for 20 cycles each while carrying history forward, for 120 cycles total. The first panel shows a causal trailing failure-rate mean, the second state age in seconds, and the third the CCDF of consecutive failure duration. Background boundaries coincide with the 20-cycle regimes. RDVS-MAC tracks changing residual tails without current-cycle leakage. In E6, age continues to rise within the final 20-cycle segment; the experiment therefore demonstrates persistence under a severe ending regime, not completed convergence or recovery.

![Causal 120-cycle adaptation across E1-E6 and consecutive-failure duration.](../figures/fig8_dynamic_adaptation.pdf)

Across the complete trace, mean reception-failure rates are approximately 11.6% for Fixed-TDMA, 13.0% for AB-style Det., 11.9% for Gaussian-Chance, and 11.8% for RDVS-MAC. Mean ages are 60.6, 42.1, 49.9, and 51.6 s, respectively. The time-domain evidence complements stationary means: a shorter cycle can reduce age even with more failures, while long failure runs can dominate freshness.

### I. Validity and Claim Boundaries

The evaluation uses a packet-level research adapter compatible with NS-3-style receive events; it does not claim that the complete matrix was executed by an unmodified native NS-3 binary. The adapter is unit-tested for event cardinality, half duplex, interference, and directed-link completeness. The WOA/Bellhop source artifacts are hashed and not modified.

The ten seeds quantify Monte Carlo uncertainty within the defined mechanisms. They do not establish global ocean probabilities. The most defensible finding is structural: when directed empirical tails differ, residual-differential costs reveal a nontrivial cyclic order space and can hold transition violations near a calibrated budget. In severe loss-limited regimes, conservative timing can lower overlap without improving throughput.

## Conclusion

This paper formulated periodic all-member state broadcast in a mobile UUV formation as a residual-calibrated cyclic scheduling problem. RC-BFM uses directed multi-receiver residual differences and half-duplex constraints to construct empirical asymmetric transition costs. RDVS-MAC turns those costs into nonuniform slots and an exact or heuristic ATSP order.

Under the evaluated links, residual mechanisms, and formation sizes, the transition model improves the reception-risk versus cycle-length tradeoff and ordering recovers part of the protection cost where order value exists. The same evidence also defines the method's boundary: protection cannot overcome physical PER loss and may reduce reliable throughput when residual tails demand long cycles. These results motivate residual-differential scheduling for risk-controlled formation broadcast without asserting universal optimality.

## References

[1] Y. Yang, Y. Xiao, and T. Li, "A Survey of Autonomous Underwater Vehicle Formation: Performance, Formation Control, and Communication Capability," *IEEE Communications Surveys & Tutorials*, vol. 23, no. 2, pp. 815-841, 2021.

[2] J. Connor, B. Champion, and M. A. Joordens, "Current Algorithms, Communication Methods and Designs for Underwater Swarm Robotics: A Review," *IEEE Sensors Journal*, vol. 21, no. 1, pp. 153-169, 2021.

[3] T. Qiu et al., "Underwater Internet of Things in Smart Ocean: System Architecture and Open Issues," *IEEE Transactions on Industrial Informatics*, vol. 16, no. 7, pp. 4297-4307, 2020.

[4] I. F. Akyildiz, D. Pompili, and T. Melodia, "Underwater Acoustic Sensor Networks: Research Challenges," *Ad Hoc Networks*, vol. 3, no. 3, pp. 257-279, 2005.

[5] J. Heidemann, M. Stojanovic, and M. Zorzi, "Underwater Sensor Networks: Applications, Advances and Challenges," *Philosophical Transactions of the Royal Society A*, vol. 370, no. 1958, pp. 158-175, 2012.

[6] D. B. Kilfoyle and A. B. Baggeroer, "The State of the Art in Underwater Acoustic Telemetry," *IEEE Journal of Oceanic Engineering*, vol. 25, no. 1, pp. 4-27, 2000.

[7] M. Stojanovic and J. Preisig, "Underwater Acoustic Communication Channels: Propagation Models and Statistical Characterization," *IEEE Communications Magazine*, vol. 47, no. 1, pp. 84-89, 2009.

[8] M. C. Domingo, "Overview of Channel Models for Underwater Wireless Communication Networks," *Physical Communication*, vol. 1, no. 3, pp. 163-182, 2008.

[9] S. Jiang, "State-of-the-Art Medium Access Control Protocols for Underwater Acoustic Networks," *IEEE Communications Surveys & Tutorials*, vol. 20, no. 1, pp. 96-131, 2018.

[10] N. Chirdchoo, W.-S. Soh, and K. C. Chua, "Aloha-Based MAC Protocols With Collision Avoidance for Underwater Acoustic Networks," in *Proc. IEEE INFOCOM*, 2007.

[11] M. Molins and M. Stojanovic, "Slotted FAMA: A MAC Protocol for Underwater Acoustic Networks," in *Proc. OCEANS*, 2006.

[12] Y. Noh et al., "DOTS: A Propagation Delay-Aware Opportunistic MAC Protocol for Mobile Underwater Networks," *IEEE Transactions on Mobile Computing*, vol. 13, no. 4, pp. 766-782, 2014.

[13] S. Lmai, M. Chitre, C. Laot, and S. Houcke, "Throughput-Efficient Super-TDMA MAC Transmission Schedules in Ad Hoc Linear Underwater Acoustic Networks," *IEEE Journal of Oceanic Engineering*, vol. 42, no. 1, pp. 156-174, 2017.

[14] G. E. Burrowes, J. Brown, and J. Y. Khan, "Adaptive Space Time-TDMA Protocol for an Underwater Swarm of AUVs," in *Proc. OCEANS*, 2013.

[15] M. Liu et al., "Adaptive Scheduling MAC Protocol in Underwater Acoustic Broadcast Communications for AUV Formation," *IEEE Internet of Things Journal*, vol. 10, no. 8, pp. 6887-6901, 2023.

[16] R. Zhang et al., "Interference-Free Graph Based TDMA Protocol for Underwater Acoustic Sensor Networks," *IEEE Transactions on Vehicular Technology*, vol. 67, no. 5, pp. 4008-4019, 2018.

[17] M. Liu et al., "Packet-Level Slot Scheduling MAC Protocol in Underwater Acoustic Sensor Networks," *IEEE Internet of Things Journal*, vol. 8, no. 11, pp. 8990-9004, 2021.

[18] R. Diamant and L. Lampe, "Spatial Reuse TDMA for Broadcast Ad Hoc Underwater Acoustic Communication Networks," *IEEE Journal of Oceanic Engineering*, vol. 36, no. 2, pp. 172-185, 2011.

[19] R. Diamant, G. N. Shirazi, and L. Lampe, "Robust Spatial Reuse Scheduling in Underwater Acoustic Communication Networks," *IEEE Journal of Oceanic Engineering*, vol. 39, no. 1, pp. 32-46, 2014.

[20] J. Guo et al., "AS-MAC: An Adaptive Scheduling MAC Protocol for Reducing End-to-End Delay in AUV-Assisted Underwater Acoustic Networks," *IEEE Transactions on Mobile Computing*, vol. 24, no. 2, pp. 1197-1211, 2025.

[21] A. A. Syed and J. Heidemann, "Time Synchronization for High Latency Acoustic Networks," in *Proc. IEEE INFOCOM*, 2006.

[22] L. Paull, S. Saeedi, M. Seto, and H. Li, "AUV Navigation and Localization: A Review," *IEEE Journal of Oceanic Engineering*, vol. 39, no. 1, pp. 131-149, 2014.

[23] H.-P. Tan et al., "A Survey of Techniques and Challenges in Underwater Localization," *Ocean Engineering*, vol. 38, no. 14-15, pp. 1663-1676, 2011.

[24] NOAA National Centers for Environmental Information, "World Ocean Atlas 2023," 2024.

[25] A. V. Mishonov et al., *World Ocean Atlas 2023, Volume 1: Temperature*. NOAA Atlas NESDIS 89, 2024.

[26] T. P. Boyer et al., *World Ocean Atlas 2023, Volume 2: Salinity*. NOAA Atlas NESDIS 90, 2024.
