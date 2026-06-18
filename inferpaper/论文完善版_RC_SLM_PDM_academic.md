# Residual-Calibrated Slot-Length and Packet-Delay Modeling for Robust TDMA Scheduling in Peer UUV Networks

> Academic rewrite for an IEEE Transactions on Mobile Computing style manuscript. The technical route is kept unchanged, while the writing is compressed, formalized, and decentered from individual prior protocols.

---

## Abstract

Peer unmanned underwater vehicle networks require predictable acoustic communication for cooperative localization, environmental sensing, seabed inspection, and distributed mission control in infrastructure-limited marine environments. In such mobile peer networks, underwater acoustic propagation delay is long, time-varying, and difficult to model deterministically, so a transmission order and slot length selected from nominal delays may either waste channel time or expose receivers to packet overlap. The key observation is that a receiver-side collision is governed by the differential arrival-time error between conflicting transmissions, rather than by the absolute delay error of each link in isolation. This paper develops a residual-calibrated scheduled access framework that uses historical delay residuals to construct conflict-pair guard intervals and embeds these guards into order-aware slot-length and packet-delay models for candidate sequence-slot evaluation. By exploiting both tail behavior and residual correlation, the proposed modeling approach reduces the conservatism of link-level guard addition while maintaining robust scheduling behavior under non-Gaussian, correlated, drifting, and bursty delay disturbances.

**Index Terms**: Underwater acoustic networks, peer UUV networks, scheduled MAC, TDMA, propagation delay uncertainty, residual calibration, packet delay modeling.

---

## I. Introduction

Underwater acoustic networks provide the communication substrate for cooperative marine missions in which unmanned underwater vehicles (UUVs) must exchange state, sensing, and control information without persistent infrastructure. In cooperative localization, environmental sensing, seabed inspection, and distributed mission control, the vehicles may operate beyond the reach of radio-frequency positioning and fixed seafloor anchors. Each UUV can therefore serve as an information source, a relay, and a destination within the same communication cycle. Compared with fixed underwater sensor networks, this peer setting introduces stronger topology variation, bidirectional traffic, and scheduling dependence on the current acoustic link state.

Scheduled medium access remains important in underwater acoustic channels because contention-based access is difficult to control under long propagation delay and limited bandwidth. The acoustic propagation speed in seawater is roughly five orders of magnitude lower than electromagnetic propagation in air; consequently, propagation delay may be comparable to or larger than packet transmission time. Weak carrier sensing, half-duplex operation, and repeated handshake overhead further reduce the efficiency of random access protocols in delay-sensitive missions [REF needed]. Time-division and packet-level scheduled MAC protocols avoid much of this contention overhead and can exploit space-time coupling by assigning transmission opportunities according to receiver-side arrival separation.

Existing scheduled underwater MAC designs show that transmission ordering, slot length, and packet forwarding direction have a significant impact on end-to-end delay. For example, AS-MAC demonstrates in an AUV-assisted underwater acoustic network that the alignment between scheduling sequence and bidirectional traffic direction affects both packet waiting delay and required slot length. More broadly, packet-level slot scheduling, graph-based TDMA, and broadcast scheduling methods have shown the value of order-aware channel allocation [REF needed]. However, many of these designs assume deterministic propagation delays, fixed-node chains, star topologies, known forwarding paths, or limited mobility. These assumptions become restrictive in peer UUV networks, where all nodes move and the effective propagation delay changes with localization error, sound-speed mismatch, multipath, and transient link conditions.

Robust scheduled MAC protocols address part of this problem by adding protection against propagation-delay uncertainty. A representative line of work considers node position perturbation and converts probabilistic collision constraints into deterministic scheduling constraints under Gaussian assumptions. Such formulations are useful for quantifying the cost of uncertainty, but they are often tied to a star topology, a fixed sink, or an analytical distribution model. In peer UUV networks, delay residuals can be biased by NLOS propagation, compressed by multipath, correlated across links through common environmental drift, or heavy-tailed under sudden sound-speed profile changes. A guard interval designed from independent single-link errors or a Gaussian quantile may therefore be either overly conservative or insufficiently protective.

This paper is motivated by a receiver-side view of packet collision. For two conflicting transmissions, the collision event depends on whether their arrival intervals overlap at the receiver. The relevant uncertainty is therefore the error in the difference between their arrival times. A guard constructed by adding two single-link margins ignores this structure: positively correlated delay residuals partially cancel in the arrival-time difference, whereas oppositely moving residuals can enlarge the compression. Thus, a robust scheduled MAC for peer UUV communication should calibrate guard intervals at the conflict-pair level rather than at the individual-link level.

To address this issue, this paper develops a residual-calibrated sequence-slot modeling framework for peer UUV scheduled communication. The scheduler receives a finite set of candidate transmission sequences, a packet-flow model, and a delay-state interface containing nominal link delays and recent residual histories. For each receiver-side conflict pair, it constructs an ordered guard interval from historical differential residuals, combining one-sided tail information and residual correlation. These guards are then embedded into slot-length and packet-delay models to evaluate each candidate sequence-slot pair. The main contributions are summarized as follows.

1. We formulate a peer-UUV scheduled communication problem for localization-oriented information exchange, where candidate transmission sequences are evaluated under residual propagation-delay uncertainty rather than deterministic nominal delays.
2. We develop a conflict-pair residual calibration mechanism that constructs receiver-side guard intervals from historical differential delay residuals, combining tail behavior and residual correlation without relying on Gaussian chance constraints.
3. We derive residual-calibrated slot-length and packet-delay models for candidate sequence-slot evaluation, and design a validation framework with deterministic, fixed-guard, probabilistic-guard, link-level-guard, and ablation baselines under non-Gaussian, correlated, drifting, and bursty delay disturbances.

The rest of the paper is organized as follows. Section II reviews scheduled underwater MAC, delay-uncertainty-aware scheduling, and localization-assisted peer UUV communication. Section III defines the system model, candidate sequence set, traffic model, delay-state interface, and conflict abstraction. Section IV derives the conflict-pair residual calibration mechanism. Section V presents the residual-calibrated slot-length and packet-delay models. Section VI describes the evaluation algorithm and complexity. Section VII gives the experimental design. Section VIII discusses scope and limitations, and Section IX concludes the paper.

---

## II. Related Work

### A. Scheduled MAC Protocols for Underwater Acoustic Networks

Scheduled MAC protocols are widely studied in underwater acoustic networks because long propagation delay and limited bandwidth make contention-based access inefficient under many sensing and coordination workloads. TDMA-based designs pre-allocate channel access and avoid repeated collision resolution, while packet-level scheduling refines the access decision from coarse slots to individual transmissions. Spatial-reuse and graph-based TDMA methods further exploit the fact that non-conflicting acoustic transmissions can proceed concurrently if their receiver-side arrival intervals remain separated [REF needed]. These protocols provide a useful foundation for UUV communication because they offer predictable channel access and can be implemented with modest control overhead.

Order-aware scheduling is particularly relevant when packets traverse multiple hops or when traffic flows in both directions. Prior work has shown that scheduling sequence can change packet waiting delay, queue accumulation, and the slot length needed to carry aggregated packets. AS-MAC is a representative example: it studies AUV-assisted underwater acoustic networks with dynamic bidirectional streams and develops slot-length and packet-delay models to allocate sequence and slot length. Its setting is nevertheless a fixed-node-dominated chain with a unique path. The present work adopts the broader principle that transmission ordering and slot allocation should be evaluated jointly, but studies peer UUV networks with residual propagation-delay uncertainty and multiple candidate sequences.

### B. Delay-Uncertainty-Aware MAC Scheduling

Propagation-delay uncertainty has been recognized as a major source of scheduling failure in underwater acoustic networks. A fixed guard interval is simple and robust against bounded errors, but it applies the same protection to all links and can substantially reduce channel utilization. More adaptive methods introduce link-dependent or uncertainty-dependent margins so that the scheduled receiver-side interval can tolerate imperfect delay knowledge. These methods highlight the fundamental tradeoff between collision risk and channel efficiency.

Probabilistic robust scheduling provides one systematic way to size guard intervals. NSPP-MAC, for example, models node position perturbation in a star-topology underwater sensor network and uses Gaussian chance constraints to construct safety margins before solving a mixed-integer linear scheduling problem. This approach is valuable as a baseline because it explicitly integrates delay uncertainty into MAC scheduling. Its reliance on Gaussian perturbations, normal quantiles, and a single-sink topology, however, makes it less suitable as the main model for peer UUV networks with correlated, biased, or heavy-tailed residuals.

### C. Localization-Assisted Communication in Peer UUV Networks

Peer UUV communication is closely related to underwater localization because acoustic ranging and communication share timing information. In underwater environments, GNSS is unavailable, and range-based methods based on TOA or TDOA are commonly used for relative localization. The project materials on peer UUV localization emphasize several phenomena that are also important for MAC scheduling: sound-speed profile mismatch produces slow delay drift, NLOS and multipath create positive delay bias, and link interruptions make recent residual history uneven across links. These observations support the use of delay-state information at the MAC layer.

This paper does not formulate a localization estimator. Instead, localization, ranging, modem timestamping, or filtering modules are treated as possible providers of delay-state summaries. The MAC scheduler only requires nominal link delays, historical delay residuals, and optional link-quality or bias indicators. This separation keeps the proposed method within scheduled MAC design while allowing future implementations to use delay information from different estimation pipelines.

---

## III. System Model and Scenario Modeling

### A. Peer UUV Network and Communication Cycle

Consider a peer UUV network with node set

$$
\mathcal V=\{1,2,\ldots,N\}.
$$

At communication cycle $k$, the available directed acoustic links are represented by

$$
\mathcal G_k=(\mathcal V,\mathcal E_k),
$$

where $e=(i,j)\in\mathcal E_k$ denotes a feasible transmission from node $i$ to node $j$ during the current cycle. The graph may change across cycles because of node mobility, acoustic shadowing, link interruption, and mission-dependent communication range.

The cycle supports localization-oriented information exchange. Upstream packets may contain local state, time-of-arrival observations, delay residual summaries, or link-quality reports; downstream packets may contain a schedule, command, or localization update. Let

$$
\mathcal P_k=\mathcal P_k^{\mathrm{up}}\cup\mathcal P_k^{\mathrm{down}}
$$

denote the packet set in cycle $k$. The upstream and downstream labels specify packet-flow direction and delay accounting; they do not require the MAC layer to optimize routing trees as its main objective.

### B. Candidate Transmission Sequence Set

The scheduler evaluates a finite set of candidate transmission sequences,

$$
\Pi_k=\{\pi_k^{(1)},\pi_k^{(2)},\ldots,\pi_k^{(B)}\}.
$$

Each sequence $\pi\in\Pi_k$ is an ordered list of transmission opportunities,

$$
\pi=(e_{\pi_1},e_{\pi_2},\ldots,e_{\pi_M}),
$$

where $e_{\pi_m}$ is the link scheduled in the $m$-th position and $M$ is the sequence length. The set $\Pi_k$ may be generated by distance-based ordering, task priority, forward or reverse chain ordering, small-scale enumeration, or an upper-layer route planner. The generation of $\Pi_k$ is treated as an input interface; the contribution of this paper lies in residual-calibrated evaluation of sequence-slot pairs.

### C. Traffic and Packet-Flow Model

Each packet $p\in\mathcal P_k$ is described by

$$
p=(s_p,d_p,g_p,w_p,\mathcal H_p),
$$

where $s_p$ and $d_p$ are the source and destination, $g_p$ is the generation time, $w_p\ge 0$ is a mission weight, and

$$
\mathcal H_p=(e_{p,1},e_{p,2},\ldots,e_{p,h_p})
$$

is the forwarding chain of packet $p$ under the candidate sequence being evaluated. The hop sequence may be direct in a near-star cycle or multi-hop in a corridor, chain, or mesh formation. A candidate sequence is feasible for packet $p$ only if it contains the required hops and respects the corresponding precedence relations.

The precedence set is

$$
\mathcal R_k=\{(p,\ell-1,\ell):p\in\mathcal P_k,\ \ell=2,\ldots,h_p\}.
$$

For $(p,\ell-1,\ell)\in\mathcal R_k$, hop $\ell$ cannot be transmitted before packet $p$ has arrived through hop $\ell-1$ and completed a processing interval.

### D. Delay-State Interface

For each candidate link $e\in\mathcal E_k$, the scheduler receives a delay-state record

$$
\mathcal I_{e,k}=
\left(
\hat d_{e,k},
r_{e,k-L:k-1},
\bar r_{e,k},
\tilde d_{e,k},
p^{\mathrm{link}}_{e,k},
\nu_{e,k}
\right).
$$

Here $\hat d_{e,k}$ is the nominal propagation delay, $r_{e,k-L:k-1}$ is a recent delay residual window, $\bar r_{e,k}$ is the residual center, $\tilde d_{e,k}$ is the residual-centered nominal delay, $p^{\mathrm{link}}_{e,k}$ is an optional link-quality score, and $\nu_{e,k}$ is an optional bias or NLOS indicator. The residual center is defined over the available index set $\mathcal W_{e,k}$ as

$$
\bar r_{e,k}=\frac{1}{L_e}\sum_{\tau\in\mathcal W_{e,k}}r_{e,\tau},
\qquad
L_e=|\mathcal W_{e,k}|.
$$

Robust statistics such as a trimmed mean or median may replace the empirical mean when outliers dominate the residual window. The residual-centered delay is

$$
\tilde d_{e,k}=\hat d_{e,k}+\bar r_{e,k}.
$$

The next-cycle realized propagation delay is modeled as

$$
d_{e,k}=\tilde d_{e,k}+\xi_{e,k},
$$

where $\xi_{e,k}$ is the unmodeled residual prediction error. No parametric distribution is assumed for $\xi_{e,k}$.

### E. Receiver-Side Conflict Set

The main conflict abstraction is receiver-side packet overlap. For two directed links $e=(i,j)$ and $f=(u,v)$, a same-receiver conflict exists when $j=v$ and $e\ne f$. The conflict set is

$$
\mathcal C_k=
\{(e,f):e,f\in\mathcal E_k,\ e\ne f,\ \mathrm{rx}(e)=\mathrm{rx}(f)\}.
$$

This same-receiver model keeps the main derivation focused on arrival-time separation. A wider interference-domain model can be obtained by adding link pairs whose receivers are within an acoustic interference range or whose simultaneous reception violates a signal-to-interference criterion.

---

## IV. Conflict-Pair Residual Calibration

### A. Receiver-Side Arrival Model

Let $t_{e,k}$ be the start time of link $e$ in cycle $k$. The arrival time at the receiver is

$$
a_{e,k}=t_{e,k}+\tilde d_{e,k}+\xi_{e,k}.
$$

If link $e$ is scheduled before link $f$ and $(e,f)\in\mathcal C_k$, the receiver-side separation must cover the duration of the packet transmitted on $e$ and an additional guard interval:

$$
a_{f,k}-a_{e,k}\ge T_{e,k}^{\mathrm{tx}}+q_{ef,k}.
$$

After substituting the arrival model, the uncertain compression term is $\xi_{e,k}-\xi_{f,k}$. This term is the basis for conflict-pair residual calibration.

### B. Differential Residual Construction

For an ordered conflict pair $(e,f)$, define the centered differential residual

$$
z_{ef,\tau}
=
\left(r_{e,\tau}-\bar r_{e,k}\right)
-
\left(r_{f,\tau}-\bar r_{f,k}\right),
\qquad
\tau\in\mathcal W_{ef,k},
$$

where $\mathcal W_{ef,k}=\mathcal W_{e,k}\cap\mathcal W_{f,k}$ is the common residual window. Positive values of $z_{ef,\tau}$ indicate historical compression for the order $e\rightarrow f$, because the residual of the earlier arrival became larger than that of the later arrival after centering.

### C. Tail and Covariance Guard Components

The tail-calibrated component is defined as

$$
q_{ef,k}^{\mathrm{tail}}
=
\gamma
\max_{\tau\in\mathcal W_{ef,k}}
\left[z_{ef,\tau}\right]_+,
$$

where $\gamma\ge 1$ is a risk-control parameter and $[x]_+=\max\{x,0\}$. This one-sided term captures recent worst observed compression for the ordered pair.

The covariance-scale component uses the empirical residual covariance

$$
S_{ef,k}
=
\frac{1}{|\mathcal W_{ef,k}|-1}
\sum_{\tau\in\mathcal W_{ef,k}}
\left(r_{e,\tau}-\bar r_{e,k}\right)
\left(r_{f,\tau}-\bar r_{f,k}\right).
$$

The differential residual scale is

$$
s_{ef,k}^2=S_{ee,k}+S_{ff,k}-2S_{ef,k},
$$

and the covariance-scale guard is

$$
q_{ef,k}^{\mathrm{cov}}=\rho s_{ef,k},
$$

where $\rho\ge 0$ is a validation-tuned scale parameter. Positive residual correlation reduces $s_{ef,k}$ and reflects common-mode cancellation in the arrival-time difference; negative or weak correlation increases the differential scale.

### D. Guard Composition and Fallback

The final ordered conflict-pair guard is

$$
q_{ef,k}
=
q_{\min}
+
\max\{q_{ef,k}^{\mathrm{tail}},q_{ef,k}^{\mathrm{cov}}\},
$$

where $q_{\min}\ge 0$ accounts for timestamping, synchronization, and modem timing uncertainty. The maximum combines two complementary forms of evidence: a one-sided empirical tail and a correlation-aware scale. When the overlap window $\mathcal W_{ef,k}$ is too short to estimate these quantities reliably, the scheduler uses a fallback guard based on a fixed design margin or link-level residual envelopes. Such fallback cases should be logged separately in the evaluation.

---

## V. Residual-Calibrated Sequence-Slot Evaluation

### A. Slot-Length Model

For a fixed equal-slot sequence $\pi=(e_{\pi_1},\ldots,e_{\pi_M})$, the start time of the $m$-th transmission is

$$
t_{\pi_m,k}=t_{0,k}+(m-1)T_s,
$$

where $T_s$ is the slot length. For a conflicting ordered pair $m<n$ with $(e_{\pi_m},e_{\pi_n})\in\mathcal C_k$, receiver-side separation requires

$$
(n-m)T_s
+\tilde d_{e_{\pi_n},k}
-\tilde d_{e_{\pi_m},k}
\ge
T_{e_{\pi_m},k}^{\mathrm{tx}}
+q_{e_{\pi_m}e_{\pi_n},k}.
$$

The residual-calibrated slot length for sequence $\pi$ is therefore

$$
T_s^{\mathrm{RC}}(\pi)
=
\max
\left\{
\max_{1\le m\le M}T_{e_{\pi_m},k}^{\mathrm{tx}},
\quad
\max_{\substack{m<n\\(e_{\pi_m},e_{\pi_n})\in\mathcal C_k}}
\left[
\frac{
T_{e_{\pi_m},k}^{\mathrm{tx}}
+\tilde d_{e_{\pi_m},k}
-\tilde d_{e_{\pi_n},k}
+q_{e_{\pi_m}e_{\pi_n},k}
}{n-m}
\right]_+,
\quad
T_s^{\mathrm{hw}}
\right\},
$$

where $T_s^{\mathrm{hw}}$ is the minimum slot length allowed by the hardware or modem. If all guards are zero, the model reduces to nominal sequence-slot evaluation. If all guards are equal constants, it reduces to fixed-guard TDMA.

### B. Packet-Delay Model

Let $\sigma_\pi(e)$ denote the first slot index of link $e$ in sequence $\pi$. For packet $p$ with forwarding chain $\mathcal H_p=(e_{p,1},\ldots,e_{p,h_p})$, initialize

$$
A_{p,0}=g_p.
$$

For hop $\ell$, the earliest feasible start time is

$$
S_{p,\ell}(\pi,T_s)
=
\min_{c\in\mathbb Z_{\ge 0}}
\left\{
t_{0,k}
+
\left(\sigma_\pi(e_{p,\ell})-1+cM\right)T_s
:
t_{0,k}
+
\left(\sigma_\pi(e_{p,\ell})-1+cM\right)T_s
\ge
A_{p,\ell-1}+T_{\mathrm{proc}}
\right\},
$$

where $T_{\mathrm{proc}}$ is the forwarding preparation time. The arrival time after hop $\ell$ is

$$
A_{p,\ell}(\pi,T_s)
=
S_{p,\ell}(\pi,T_s)
+
T_{e_{p,\ell},k}^{\mathrm{tx}}(p)
+
\tilde d_{e_{p,\ell},k}.
$$

The delivery time and packet delay are

$$
A_p^{\mathrm{del}}(\pi,T_s)=A_{p,h_p}(\pi,T_s),
\qquad
D_p(\pi,T_s)=A_p^{\mathrm{del}}(\pi,T_s)-g_p.
$$

This recurrence captures waiting caused by sequence direction, slot rollover, and forwarding precedence. It also separates packet-delay accounting from the construction of residual guards.

### C. Objective and Sequence Selection

For each candidate sequence, the scheduler evaluates the slot length $T_s^{\mathrm{RC}}(\pi)$ and the resulting packet delays. A weighted objective can be written as

$$
J_{\mathrm{RC}}(\pi)
=
\sum_{p\in\mathcal P_k}w_pD_p(\pi,T_s^{\mathrm{RC}}(\pi))
+
\lambda_{\mathrm{up}}
\max_{p\in\mathcal P_k^{\mathrm{up}}}
D_p(\pi,T_s^{\mathrm{RC}}(\pi))
+
\lambda_{\mathrm{down}}
\max_{p\in\mathcal P_k^{\mathrm{down}}}
D_p(\pi,T_s^{\mathrm{RC}}(\pi)).
$$

The selected sequence-slot pair is

$$
\pi_k^\star
=
\arg\min_{\pi\in\Pi_k}J_{\mathrm{RC}}(\pi),
\qquad
T_s^\star=T_s^{\mathrm{RC}}(\pi_k^\star).
$$

The first term represents mission-weighted delay, while the maximum upstream and downstream terms prevent a single critical state or command packet from being hidden by the aggregate objective. Alternative objectives such as completion time or pure maximum delay can be used when required by the mission, but the same objective must be applied across baselines.

---

## VI. Algorithm and Complexity

### A. Evaluation Procedure

The evaluation procedure contains four steps: delay-state preparation, conflict-pair guard construction, sequence-slot evaluation, and selection. It is designed for small peer UUV teams in which a temporary schedule organizer can collect residual summaries before broadcasting the schedule.

**Algorithm 1: Residual-Calibrated Sequence-Slot Evaluation**

**Input:** candidate graph $\mathcal G_k$, packet set $\mathcal P_k$, sequence set $\Pi_k$, delay-state records $\{\mathcal I_{e,k}\}$, residual window length $L$, parameters $\gamma$, $\rho$, $q_{\min}$, and $T_{\mathrm{proc}}$.

**Output:** selected sequence $\pi_k^\star$, slot length $T_s^\star$, packet-delay estimates, and objective value.

1. Compute $\bar r_{e,k}$ and $\tilde d_{e,k}$ for every candidate link.
2. Construct the receiver-side conflict set $\mathcal C_k$.
3. For each ordered conflict pair, align residual windows and compute $q_{ef,k}$.
4. For each candidate sequence, compute the residual-calibrated slot length.
5. Evaluate packet delays through the forwarding-chain recurrence.
6. Select the sequence-slot pair that minimizes the objective.

### B. Complexity Analysis

Residual-center computation over a window of length $L$ costs $O(|\mathcal E_k|L)$. Guard construction costs $O(|\mathcal C_k|L)$ if residual windows are aligned by cycle index. For each sequence, the slot-length model costs $O(|\mathcal C_\pi|)$ when active conflict pairs are pre-indexed, or $O(M^2)$ in a direct implementation. Packet-delay evaluation costs $O(H_k)$, where

$$
H_k=\sum_{p\in\mathcal P_k}h_p
$$

is the total number of packet hops. The overall evaluation cost is

$$
O\left(
|\mathcal E_k|L
+
|\mathcal C_k|L
+
B(|\mathcal C_\pi|+H_k)
\right),
$$

with $B=|\Pi_k|$. This cost is modest for $N=4$ and remains practical for $N=6$ or $N=8$ when the candidate sequence set is pruned. The cost of generating $\Pi_k$ should be reported separately because it depends on the chosen route or ordering heuristic.

---

## VII. Performance Evaluation Design

### A. Simulation Scenarios

The validation should use rolling communication cycles in small peer UUV networks with $N=4,6,8$. Three scenario classes are recommended. The first is a near-star topology in which one temporary organizer can directly reach most peers. The second is a corridor or chain formation, where ordering strongly affects forwarding delay. The third is a diamond or small mesh topology, where multiple candidate sequences are feasible and residual guards can change the selected sequence-slot pair. Default physical parameters may include sound speed $1500~\mathrm{m/s}$, UUV speeds from $0.5$ to $2.0~\mathrm{m/s}$, acoustic data rates from $5$ to $10~\mathrm{kbps}$, and mission-dependent packet sizes [Author Confirm].

### B. Delay Disturbance Models

The scheduler receives only delay-state summaries, while the simulator generates realized delays. The disturbance suite should include bounded uniform delay error, bursty NLOS-like positive delay, correlated residuals for links sharing a receiver or region, slow common-mode drift induced by sound-speed mismatch, heavy-tailed mixture disturbances, and sudden environment changes. The last case is important because it tests the boundary at which historical residual windows cease to be informative.

### C. Baselines

All baselines should use the same traffic demand, candidate sequence set, and nominal delay input whenever possible. The baseline set includes: the proposed full method; deterministic sequence-slot scheduling without residual guard; fixed-guard TDMA; a probabilistic-guard baseline such as NSPP-MAC-Adapt; a link-level guard variant that replaces conflict-pair guards with summed single-link margins; tail-only and covariance-only ablations; and nominal no-guard scheduling. AS-MAC-Adapt can be used as an implementation of deterministic sequence-slot scheduling in chain-like cases, but the comparison should be reported as a deterministic ordering baseline rather than as the conceptual center of the paper.

### D. Metrics and Ablations

The main metrics are communication-cycle completion time, maximum upstream packet delay, maximum downstream packet delay, weighted packet-delay objective, empirical receiver-side collision rate, channel utilization, average guard interval, selected-sequence stability, computation time, residual-window sensitivity, and sensitivity to $\gamma$ and $\rho$. Ablations should isolate the value of conflict-pair differential residuals, the one-sided tail term, the covariance-scale term, and the residual-window length. The key experimental question is whether conflict-pair calibration improves the delay-utilization-collision tradeoff compared with deterministic, fixed-guard, probabilistic-guard, and link-level guard designs.

---

## VIII. Discussion

### A. Relation to Probabilistic Robust Scheduling

The proposed method does not replace probabilistic robust scheduling as a modeling paradigm; rather, it addresses a different information regime. When the residual distribution is accurately known and close to Gaussian, a chance-constrained guard can provide an analytically convenient safety margin. In peer UUV communication, however, residuals may be biased, correlated, bursty, and heavy-tailed. The proposed guard uses empirical differential residuals and correlation-aware scale information, and its reliability must be assessed through empirical collision and delay metrics rather than through a strict distributional guarantee.

### B. Role of Localization-Derived Delay Information

Delay-state information can be obtained from several sources, including TOA/TDOA ranging, modem timestamps, cooperative localization filters, moving-horizon estimators, or acoustic replay traces. The proposed scheduler only requires summarized delay information: nominal propagation delays, residual windows, and optional quality or bias indicators. This interface allows localization-derived information to improve MAC scheduling without making the MAC protocol dependent on a particular estimator.

### C. Scalability and Applicability

The sequence-slot evaluation step is lightweight when the candidate set is small. The main scalability challenge lies in generating and pruning $\Pi_k$ for larger UUV teams. For $N=4$, exhaustive enumeration of feasible orders can be practical. For $N=6$ or $N=8$, distance, priority, conflict density, or route-quality pruning may be required. Larger networks may require distributed candidate generation or hierarchical scheduling, which is outside the present scope.

### D. Limitations

The method depends on the predictive value of recent residual windows. Under sudden environmental changes, severe link sparsity, or long periods without observations for a conflict pair, the differential residual estimate may be unreliable and fallback guards may dominate. The current conflict model also focuses on receiver-side overlap; broader interference-domain and half-duplex constraints should be incorporated when the acoustic modem or mission requires them. Finally, the method currently evaluates candidate sequences rather than optimizing over all continuous-time schedules, which is a deliberate tradeoff between deployability and global optimality.

---

## IX. Conclusion

This paper presented a residual-calibrated sequence-slot modeling framework for robust TDMA scheduling in peer UUV networks. The framework uses a generic delay-state interface to obtain nominal propagation delays and historical residual windows, constructs conflict-pair guards from differential residual behavior, and embeds these guards into slot-length and packet-delay evaluation for candidate transmission sequences. By accounting for both one-sided residual tails and residual correlation, the method targets the receiver-side physics of packet overlap more directly than link-level guard addition.

The resulting scheduler selects a sequence-slot pair from a finite candidate set, making the approach suitable for small peer UUV teams that require predictable communication within a communication cycle. The proposed validation design includes deterministic, fixed-guard, probabilistic-guard, link-level-guard, and ablation baselines under non-Gaussian, correlated, drifting, bursty, and sudden-change delay disturbances. Future work should implement the evaluation, validate the delay-state interface with acoustic replay or sea-trial traces, and develop scalable candidate sequence generation for larger UUV networks.

---

## References

[1] J. Guo, S. Song, J. Liu, M. Pan, J.-H. Cui, and G. Han, "AS-MAC: An Adaptive Scheduling MAC Protocol for Reducing the End-to-End Delay in AUV-Assisted Underwater Acoustic Networks," *IEEE Transactions on Mobile Computing*, vol. 24, no. 2, pp. 1197-1211, Feb. 2025.

[2] M. Yu, Y. Jin, Q. Wei, C. He, and J. Han, "A Robust Underwater Scheduled MAC Protocol Against Node Position Perturbation," *IEEE Wireless Communications Letters*, 2024.

[3] I. F. Akyildiz, D. Pompili, and T. Melodia, "Underwater acoustic sensor networks: Research challenges," *Ad Hoc Networks*, vol. 3, no. 3, pp. 257-279, 2005.

[4] M. Stojanovic and J. Preisig, "Underwater acoustic communication channels: Propagation models and statistical characterization," *IEEE Communications Magazine*, vol. 47, no. 1, pp. 84-89, 2009.

[5] B. Peleato and M. Stojanovic, "Distance aware collision avoidance protocol for ad-hoc underwater acoustic sensor networks," *IEEE Communications Letters*, vol. 11, no. 12, pp. 1025-1027, 2007.

[6] A. A. Syed, W. Ye, and J. Heidemann, "T-Lohi: A new class of MAC protocols for underwater acoustic sensor networks," in *Proc. IEEE INFOCOM*, Phoenix, AZ, USA, 2008, pp. 231-235.

[7] C. Petrioli et al., "SUNSET: Simulation, emulation and real-life testing of underwater wireless sensor networks," *IEEE Wireless Communications*, vol. 20, no. 5, pp. 144-152, 2013.

[8] W. Chen, Q. Guan, H. Yu, F. Ji, and F. Chen, "Medium access control under space-time coupling in underwater acoustic networks," *IEEE Internet of Things Journal*, vol. 8, no. 15, pp. 12398-12409, 2021.

[9] M. Liu, X. Zhuo, Y. Wei, Y. Wu, and F. Qu, "Packet-level slot scheduling MAC protocol in underwater acoustic sensor networks," *IEEE Internet of Things Journal*, vol. 8, no. 11, pp. 8990-9004, 2021.

[10] R. Zhang, X. Cheng, X. Cheng, and L. Yang, "Interference-free graph based TDMA protocol for underwater acoustic sensor networks," *IEEE Transactions on Vehicular Technology*, vol. 67, no. 5, pp. 4008-4019, May 2018.

[11] T. Qiu, Y. Li, and X. Feng, "Optimal broadcast scheduling algorithm for a multi-AUV acoustic communication network," *IEEE/ACM Transactions on Networking*, vol. 31, no. 5, pp. 2058-2069, Oct. 2023.

[12] J. Luo, Y. Chen, M. Wu, and Y. Yang, "A survey of routing protocols for underwater wireless sensor networks," *IEEE Communications Surveys & Tutorials*, vol. 23, no. 1, pp. 137-160, 2021.

[13] P. Xie, J.-H. Cui, and L. Lao, "VBF: Vector-based forwarding protocol for underwater sensor networks," in *Proc. IFIP Networking*, Coimbra, Portugal, 2006, pp. 1216-1221.

[14] R. W. L. Coutinho, A. Boukerche, L. F. M. Vieira, and A. A. F. Loureiro, "GEDAR: Geographic and opportunistic routing with depth adjustment for mobile underwater sensor networks," *IEEE Transactions on Mobile Computing*, vol. 15, no. 11, pp. 2882-2894, 2016.

[15] X. Zhuo, F. Qu, H. Yang, Y. Wei, Y. Wu, and J. Li, "Delay and queue aware adaptive scheduling-based MAC protocol for underwater acoustic sensor networks," *IEEE Access*, vol. 7, pp. 56263-56275, 2019.

[16] L. Paull, S. Saeedi, M. Seto, and H. Li, "AUV navigation and localization: A review," *IEEE Journal of Oceanic Engineering*, vol. 39, no. 1, pp. 131-149, 2014.

[REF needed] Recent peer UUV cooperative localization and communication references.

[REF needed] Underwater NLOS delay, acoustic residual modeling, and sound-speed-profile drift references.
