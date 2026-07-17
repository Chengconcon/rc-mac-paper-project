# Residual-Differential Variable-Slot MAC for Periodic State Collection in Mobile UUV Formations

## Abstract

Periodic state collection in a mobile unmanned underwater vehicle (UUV) formation requires every member to deliver one fresh packet to a temporary coordinator within a short acoustic frame. Nominal propagation-delay scheduling can compress such a frame, but residual delay caused by sound-speed mismatch, mobility, timestamp error, and multipath can make nominally separated receptions overlap. This paper develops a residual-calibrated collection-frame model (RC-CFM) and a residual-differential variable-slot medium access protocol (RDVS-MAC). RC-CFM models each packet as a receiver-side arrival interval and sizes every ordered guard from the empirical quantile of the residual difference between two consecutive members. RDVS-MAC jointly selects a transmission order and nonuniform slot starts, while explicitly accounting for Bellhop-derived receive-window extension. A WOA-Bellhop-NS-3 cascade evaluates random access, fixed TDMA, an AB-MAC-style deterministic variable-slot baseline, NSPP-MAC, and RDVS-MAC using common packet-level SINR, capture, PER, and half-duplex settlement. Calibration selects a risk budget of 0.05. Across six physically motivated residual conditions, RDVS-MAC keeps mean pairwise overlap between 0.33% and 1.22% and achieves the highest mean reliable throughput, exceeding the strongest competing mean by 1.4% to 7.2%. From 5 to 50 members, its mean throughput gain over NSPP-MAC is 2.4% to 4.4%. Exact small-network enumeration and causal dynamic experiments further verify the sequence heuristic and short-term freshness behavior.

## IEEE Keywords

Underwater acoustic networks, UUV formation, medium access control, variable-slot TDMA, propagation-delay residual, state collection, Bellhop.

## I. Introduction

Mobile UUV formations rely on repeated exchange of navigation state, local measurements, and control summaries [1]-[3]. Acoustic communication makes this exchange difficult: propagation is slow, bandwidth is limited, carrier sensing is unreliable, and multipath can extend a packet's effective reception window [4]-[10]. For periodic formation control, a communication cycle is useful only when the current member states reach the coordinating vehicle quickly enough to remain fresh. The MAC layer must therefore balance receiver-side collision exposure against the duration of the complete collection frame.

This paper studies a concrete formation transaction. At each collection epoch, one temporary coordinator broadcasts a control message, and every other formation member transmits one fresh state packet directly to that coordinator. The member set and coordinator are known for the current epoch. The coordinator computes and disseminates a transmission sequence and slot starts, then opens receiver windows for the scheduled packets. This one-hop many-to-one transaction is common in formation-state aggregation and cooperative control, and it matches the deterministic frame organization used by formation-oriented scheduled MAC protocols such as AB-MAC [19].

Nominal propagation delay creates an opportunity to use nonuniform slots. If a distant member transmits earlier and a near member transmits later, their arrivals can be tightly packed at the coordinator. The difficulty is that the realized delay is not nominal. Localization drift, sound-speed-profile mismatch, timestamp uncertainty, modem timing, and late multipath arrivals produce a residual that varies across members and frames [7], [8], [29]-[36]. A common fixed guard is robust but lengthens every slot. A deterministic propagation-aware schedule is efficient in stable water but cannot react to residual tails. A Gaussian position-perturbation model, represented here by NSPP-MAC [28], is well matched to approximately Gaussian uncertainty but does not directly represent correlated common-mode error, ray switching, stratified drift, or bursty non-line-of-sight (NLOS) delay.

The collision event is governed by a relative quantity. When member \(i\) is scheduled before member \(j\), the coordinator needs the end of \(i\)'s receive window to precede the start of \(j\)'s receive window. The required guard depends on the ordered differential \(r_i-r_j\), not on two independent single-link margins. Shared delay error cancels in this difference, whereas asymmetric multipath or NLOS delay enlarges one directional tail. The order of the members and the guard estimator are consequently coupled.

To address this problem, this paper develops RC-CFM and RDVS-MAC. RC-CFM is tailored to one-hop periodic state collection and connects nominal acoustic delay, receiver-side residual history, multipath window extension, member order, variable slot starts, control overhead, and collection completion in one frame-level formulation. RDVS-MAC uses this model to construct a causal schedule from a finite residual history.

The contributions are threefold.

First, an ordered receiver-side residual-differential guard is derived for chance-constrained separation of consecutive reception windows. The formulation captures common-mode cancellation and directional heavy tails without imposing a Gaussian distribution.

Second, RC-CFM and RDVS-MAC jointly construct a variable-slot collection frame. A bounded candidate-sequence heuristic uses the ordered guard matrix to reduce completion time and remains within 0.802% of exact enumeration in the tested five- to seven-member cases.

Third, a repeatable WOA-Bellhop-NS-3 evaluation closes the chain from environmental evidence to packet events. The experiment matrix separates risk calibration, node-number scaling, complete external comparison, module ablation, sequence complexity, and causal dynamic behavior. Every MAC is settled by the same receive-window, cross-link interference, EESM-SINR, capture, length-scaled PER, and half-duplex rules.

The remainder of the paper is organized as follows. Section II reviews underwater MAC and uncertainty-aware scheduling. Section III defines the formation collection frame and RC-CFM. Section IV derives the residual-differential guard. Section V presents RDVS-MAC and its sequence heuristic. Section VI reports the evaluation. Section VII concludes the paper.

## II. Related Work

Contention-based underwater MAC protocols avoid global schedules and remain useful for sparse or irregular traffic. Aloha variants, MACA-U, and Slotted FAMA establish important collision-avoidance and handshake mechanisms [11]-[13]. In a periodic formation collection, however, every member is active in each epoch, and long propagation delay makes repeated contention and control exchange expensive. A scheduled frame is therefore a natural operating point.

Propagation-aware underwater scheduling exploits known delay to pack transmissions more tightly. DOTS, Super-TDMA, AST-TDMA, broadcast scheduling, packet-level slot scheduling, and graph-based TDMA demonstrate that acoustic propagation can be treated as a scheduling resource [14]-[26]. AS-MAC further relates packet order and service timing to end-to-end delay in an AUV-assisted collection process [27]. These studies motivate explicit timing models, but their deterministic timing states do not by themselves resolve a time-varying receiver-side residual distribution.

AB-MAC targets broadcast communication in an AUV formation and uses deterministic propagation information to organize variable transmission opportunities [19]. Its frame logic is the closest structural reference for the present one-hop collection transaction. For a fair external comparison, this paper adapts that deterministic logic to the same many-to-one interface and labels it Det-VS. The short name is used because the full phrase, deterministic propagation-aware variable-slot MAC, is descriptive rather than a distinct contribution. Det-VS uses nominal delays and a common receive-window allowance; it does not use residual samples.

Uncertainty-aware scheduled MAC adds protection against imperfect timing. Fixed guards are simple but can waste a large fraction of a frame. Robust spatial-reuse methods protect uncertain interference relations [25]. NSPP-MAC models node-position perturbation and converts its Gaussian uncertainty into scheduling protection [28]. This is a strong comparison for E3, where independent Gaussian residuals dominate. The present method instead observes the realized delay residual at the coordinator and estimates an ordered empirical differential. It can therefore use correlation when common environmental error cancels and preserve asymmetric tails when late-ray or NLOS events affect members differently.

WOA products provide temperature and salinity fields from which sound-speed profiles can be formed [34]-[36]. Bellhop then supplies nominal travel time, path loss, and multipath arrivals. The contribution here is the MAC interface that turns those arrivals and observed timing residuals into receiver-window guards and packet schedules.

## III. Residual-Calibrated Collection-Frame Model

### A. One-Hop Formation Collection Transaction

Consider a formation containing one temporary coordinator \(c\) and a member set \(\mathcal V=\{1,\ldots,N\}\) during collection epoch \(k\). Each member generates one \(B\)-bit state packet at the beginning of the epoch. The coordinator sends a synchronization and schedule message, after which members transmit directly according to the announced order and start times. The formation geometry is quasi-static over one frame and can be refreshed before the next epoch.

Fig. 1(a) shows this transaction. Solid arrows denote member state packets received by \(c\); dashed arrows denote the control message that establishes a common frame origin and disseminates the schedule. Fig. 1(b) shows the corresponding variable-slot frame and the nonuniform receive windows at the coordinator. The coordinator role can move with the formation task, while each modeled epoch remains one fully specified collection frame.

Let \(\tau_i\) be the nominal propagation delay from member \(i\) to \(c\), obtained from the current acoustic geometry. Let \(s_i\geq 0\) be the member's transmission start relative to the data phase, \(T_p\) the packet airtime, and \(r_i[k]\) the realized delay residual in frame \(k\). The start of the packet at the receiver is

$$
a_i[k]=s_i+\tau_i+r_i[k].
$$

Bellhop may produce several arrivals for one transmission. Let \(w_i\geq 0\) denote the controlled extension of member \(i\)'s effective receive window beyond the common packet airtime. The occupied receiver interval is

$$
\mathcal I_i[k]=[a_i[k],\,a_i[k]+T_p+w_i].
$$

The window extension ties the timing model to multipath evidence instead of representing a packet as a point arrival.

### B. Collection Frame and Performance Quantities

A schedule is \(\mathcal S=(\boldsymbol\pi,\mathbf s)\), where \(\boldsymbol\pi=(\pi_1,\ldots,\pi_N)\) is a permutation of the members and \(\mathbf s=(s_1,\ldots,s_N)\) contains their starts. The data-phase completion in residual realization \(\mathbf r[k]\) is

$$
C(\mathcal S,\mathbf r[k])=\max_{i\in\mathcal V}\{s_i+\tau_i+r_i[k]+T_p+w_i\}.
$$

With control time \(T_{\mathrm{ctrl}}(N)\), the collection interval is

$$
U(\mathcal S)=T_{\mathrm{ctrl}}(N)+\mathbb E[C(\mathcal S,\mathbf r)].
$$

The implemented control accounting uses a 24-byte synchronization message for ALOHA and a \(32+8N\)-byte schedule for scheduled methods, both at 6 kb/s. These costs are included in every reported interval and throughput result.

Two packets overlap when their receiver intervals intersect. For a held-out trace of \(K\) frames, the mean pairwise overlap probability is

$$
\bar P_{\mathrm{ov}}=\frac{2}{KN(N-1)}
\sum_{k=1}^{K}\sum_{i<j}\mathbf 1\{\mathcal I_i[k]\cap\mathcal I_j[k]\neq\emptyset\}.
$$

Packet delivery is then settled by interference, EESM-SINR, capture, packet error, and half-duplex rules. If \(n_{\mathrm{ok}}\) of the \(KN\) generated packets are delivered, packet interruption is \(1-n_{\mathrm{ok}}/(KN)\), and reliable throughput is

$$
R_{\mathrm{rel}}=\frac{B\,n_{\mathrm{ok}}}{\sum_{k=1}^{K} U_k}.
$$

These definitions distinguish timing exposure from final packet delivery. A long conservative frame can have very low overlap but still lower reliable throughput because it spends more time collecting the same payload.

### C. Residual State and Causal Interface

The coordinator maintains a history matrix \(\mathbf H_k\in\mathbb R^{H\times N}\), where column \(i\) stores the most recent receiver-side residual observations for member \(i\). The experiments use \(H=48\). RDVS-MAC updates the schedule every four frames. When a packet is received, its measured residual enters the history. When a packet is unavailable, the last observation can be retained; Section VI-G evaluates the resulting causal dynamics separately from the stationary main matrix.

RC-CFM maps

$$
(\boldsymbol\tau,\mathbf H_k,\mathbf w,T_p,\epsilon)
\longmapsto (\boldsymbol\pi_k,\mathbf s_k,U_k),
$$

where \(\epsilon\) is the ordered pairwise risk budget. This is the complete model interface used by the proposed scheduler.

## IV. Ordered Residual-Differential Guard

### A. Chance-Constrained Receiver Separation

Suppose member \(i\) immediately precedes member \(j\) in the selected order. Their reception windows are separated when

$$
s_j+\tau_j+r_j \geq s_i+\tau_i+r_i+T_p+w_i.
$$

Define the ordered residual-window differential

$$
Z_{ij}=r_i+w_i-r_j.
$$

The separation condition is equivalent to

$$
s_j-s_i\geq T_p+\tau_i-\tau_j+Z_{ij}.
$$

Let \(Q_q(Z)\) be the \(q\)-quantile. The empirical guard is

$$
g_{ij}(\epsilon)=\left[Q_{1-\epsilon}(Z_{ij})\right]^+,
$$

where \([x]^+=\max(0,x)\). With this guard,

$$
\Pr\!\left(s_j+\tau_j+r_j\geq s_i+\tau_i+r_i+T_p+w_i\right)\geq 1-\epsilon
$$

under the residual distribution represented by the history. The guarantee is directional because \(Z_{ij}\) and \(Z_{ji}\) have different upper tails.

### B. Common-Mode Cancellation

Assume the residual contains a shared term \(b\) and a member-specific term \(u_i\), so \(r_i=b+u_i\). Then

$$
Z_{ij}=u_i-u_j+w_i.
$$

The common term cancels exactly. A guard constructed from two independent marginal tails cannot use this cancellation and is unnecessarily long in correlated conditions such as E2. Conversely, if member \(i\) enters a late-ray or NLOS state while \(j\) does not, the positive tail of \(Z_{ij}\) grows and the empirical guard expands. The same estimator therefore handles both cancellation and amplification.

### C. Relation to Marginal and Gaussian Guards

A marginal construction can use

$$
g^{\mathrm{marg}}_{ij}=\left[
Q_{1-\epsilon/2}(r_i+w_i)-Q_{\epsilon/2}(r_j)
\right]^+.
$$

By the union bound, the two marginal events jointly hold with probability at least \(1-\epsilon\), so this is a sufficient separation guard. It does not preserve covariance and is conservative when residuals share a common mode. This variant is used as the No DR ablation.

NSPP-MAC is represented by a Gaussian differential fit,

$$
g^{\mathrm{G}}_{ij}=\left[
\mu_{ij}+\Phi^{-1}(1-\epsilon)\sigma_{ij}+\bar w
\right]^+,
$$

where \(\mu_{ij}\) and \(\sigma_{ij}\) are the sample mean and standard deviation of \(r_i-r_j\), \(\Phi^{-1}\) is the standard-normal quantile, and \(\bar w\) is a common receive-window allowance. This approximation is effective in Gaussian conditions but does not retain the empirical shape of a mixture or burst tail.

### D. Order-Dependent Variable Slots

For a candidate order \(\boldsymbol\pi\), RDVS-MAC sets \(s_{\pi_1}=0\) and recursively computes

$$
s_{\pi_{\ell+1}}=s_{\pi_\ell}+\max\left\{\delta_{\min},
T_p+\tau_{\pi_\ell}-\tau_{\pi_{\ell+1}}
+g_{\pi_\ell\pi_{\ell+1}}(\epsilon)\right\},
$$

where \(\delta_{\min}=12\) ms prevents coincident transmitter starts. The expression naturally creates nonuniform slots: a large decrease in nominal propagation delay permits a small transmission-start separation, whereas a large positive residual tail increases it.

Because \(g_{ij}\neq g_{ji}\) in general, two orders containing the same members can have different completion times. The RC-CFM objective is

$$
\boldsymbol\pi^\star=\arg\min_{\boldsymbol\pi\in\Pi_N}
\mathbb E[C(\mathcal S(\boldsymbol\pi),\mathbf r)],
$$

where \(\Pi_N\) is the set of all permutations. Exact enumeration is used only to validate small cases; RDVS-MAC uses the bounded heuristic in Section V.

## V. RDVS-MAC Protocol

### A. Frame Operation

Each collection epoch has three operations. First, the coordinator establishes the frame origin and updates the nominal delays and receive-window extensions from the current acoustic state. Second, it builds the ordered differential guard matrix from the latest residual history, evaluates candidate member sequences, and broadcasts the selected order and starts. Third, members transmit one fresh state packet in their assigned variable slots, and the coordinator records packet outcomes and available residual observations for a later schedule refresh.

The schedule is causal: only history available before the data frame is used. A newly realized residual affects packet settlement in the current frame and can affect scheduling only after it has been observed.

### B. Candidate-Sequence Heuristic

RDVS-MAC first computes all \(N(N-1)\) ordered empirical guards. It then constructs greedy sequences from several starting members, where the next member minimizes the outgoing guard cost. For \(N\leq 12\), every member is used as a start; for larger formations, six starts distributed across the index set are used. Nominal-delay ascending and descending orders, residual-mean and residual-quantile orders, and up to eight adjacent swaps of the best greedy seed complete the candidate pool. Duplicate sequences are removed and at most 24 candidates are evaluated.

Each candidate is converted to starts by the recursion in Section IV-D and scored by predicted collection completion on the history. The candidate with minimum completion is selected, with total guard as a tie breaker. Computing the guard matrix costs \(O(HN^2)\); evaluating a bounded pool of \(K\leq24\) candidates costs \(O(KN)\) after that matrix is available. This bounded structure is what makes frame refresh practical at formation scale.

### C. Comparison Interfaces

All compared methods generate one schedule for the same member set, nominal delays, packet duration, and physical receive windows.

ALOHA draws starts from a node-dependent contention window and represents unscheduled random access. Fixed-TDMA uses equal slots containing the nominal delay span, the largest current receive-window allowance, and a fixed 10-ms guard. Det-VS is the AB-MAC-style deterministic variable-slot adaptation: it optimizes using nominal propagation delays and a common receive-window allowance only. NSPP-MAC estimates a Gaussian differential guard from the shared observation history. RDVS-MAC uses the empirical ordered differential, member-specific receive-window extension, and residual-aware candidate sequence. Thus each algorithm retains its own timing assumption while sharing the physical packet evaluator.

## VI. Performance Evaluation

### A. Cascaded Platform and Experimental Design

Fig. 2 summarizes the executable platform. WOA23 temperature, salinity, and depth at the April 18 degrees N, 150 degrees E profile form the environmental input. Bellhop arrivals provide nominal delay, receive power, and late-ray spread. The packet adapter converts each schedule into NS-3/NS3Factory packet events and applies cross-link interference, EESM-SINR, capture, length-scaled PER, and half-duplex exclusion. The two immutable Bellhop input artifacts are recorded with SHA-256 hashes in the run manifest.

Packets contain 256 bytes and use a 2-kb/s data rate, giving \(T_p=1.024\) s before multipath extension. Five independent seeds are used. Risk calibration uses 48 held-out frames per condition. The node-scale matrix uses 24 frames for each node-count, condition, method, and seed, while the fixed-size comparison and ablation use 60 frames at \(N=12\). Error bars are 95% confidence intervals across the five seeds. The stationary matrices expose packet loss in their current-frame delivery metrics but use fresh residual observations for the next schedule, isolating the MAC timing and receiver mechanisms. The dynamic experiment separately enables causal loss-to-state feedback.

The six residual conditions are declared before evaluation. E1 is stable propagation with small common error. E2 is correlated Gaussian common-mode mismatch. E3 is independent Gaussian member error and is the condition most closely aligned with NSPP-MAC's assumption. E4 is a Markov late-ray switching mixture whose offsets scale with Bellhop arrival spread. E5 combines spatially stratified bias, sinusoidal environmental drift, and slow member-dependent drift. E6 combines persistent NLOS states, exponential excess delay, and common bursts. These conditions represent stable water, shared profile error, independent navigation error, multipath branch switching, stratified time variation, and bursty obstruction rather than arbitrary difficulty levels.

### B. Risk-Budget Calibration

Fig. 3 plots the average collection interval against the worst E1-E6 mean pairwise overlap for \(\epsilon\in\{0.005,0.01,0.02,0.03,0.05,0.08,0.10\}\). The selection rule first retains candidates whose worst-case overlap does not exceed 2%, then selects the shortest mean interval. The point \(\epsilon=0.08\) reaches 2.001%, while \(\epsilon=0.05\) yields 1.673% at 20.439 s. Therefore all subsequent experiments use \(\epsilon^\star=0.05\). The 2% design criterion is not drawn as a subjective line on the figure.

### C. Node-Number Scaling

Fig. 4 reports reliable throughput for \(N=5,10,\ldots,50\), averaged equally over E1-E6. RDVS-MAC remains the highest-mean method at every size. Its throughput is 1.110 kb/s at \(N=5\) and 1.145 kb/s at \(N=50\); the corresponding gains over NSPP-MAC are 4.35% and 3.61%, with a 2.36%-4.35% range over the complete sweep. ALOHA throughput falls as its contention window and interruptions grow.

Fig. 5 reports mean pairwise overlap probability. RDVS-MAC decreases from 2.07% at \(N=5\) to 0.17% at \(N=50\) under the pair-averaged definition. Fixed-TDMA is often lower because it reserves the full nominal delay span in every equal slot. Fig. 6 explains the cost: at \(N=50\), Fixed-TDMA requires 94.53 s per collection, whereas RDVS-MAC requires 83.39 s. Fig. 7 shows that RDVS-MAC keeps packet interruption near 7%-8% over the sweep, while the deterministic and Gaussian methods expose different condition-dependent losses. Together, these four figures show that RDVS-MAC's throughput gain comes from preserving low overlap without paying the longest frame time.

### D. Mechanism-Specific Complete Comparison

Fig. 8 compares reliable throughput at \(N=12\). RDVS-MAC achieves 1.245, 1.240, 1.199, 1.061, 1.213, and 0.743 kb/s in E1-E6, respectively. Its mean exceeds the strongest competing mean in each condition by 1.4%-7.2%. Det-VS is close in stable E1 but loses efficiency in E4 and E6 because nominal timing does not follow ray switching or NLOS tails. NSPP-MAC becomes the strongest scheduled competitor in E2, E3, E4, E5, and E6, consistent with the value of statistical protection and its particularly suitable Gaussian model in E3.

Fig. 9 shows the corresponding mean pairwise overlap. RDVS-MAC remains between 0.33% and 1.22%. Det-VS rises to 5.99% in E4 and 4.93% in E6. NSPP-MAC reduces those values to 1.64% and 1.71%, while RDVS-MAC retains the empirical mixture and burst tails and reaches 1.17% and 1.22%. Fixed-TDMA reaches still lower overlap in several conditions by construction.

Fig. 10 supplies the necessary efficiency context. Fixed-TDMA uses 22.79-23.49 s, whereas RDVS-MAC uses 19.64-21.80 s. The empirical schedule expands in E4 and E6 instead of keeping a falsely short nominal frame. Fig. 11 shows packet interruption: RDVS-MAC ranges from 0.50% in E1 to 34.14% in E6. E6 affects every method through low SINR, PER, and NLOS delay, so the residual-aware schedule reduces but cannot remove physical channel loss. The four complete-comparison figures jointly support the intended claim: RDVS-MAC selects a favorable collision-duration operating point and consequently yields the highest reliable throughput, rather than minimizing each metric independently.

### E. Module Ablation

Fig. 12 removes four RC-CFM components from the full method. No DR replaces the ordered differential with two marginal tails. It retains only 0.118 times the full overlap but lengthens the collection interval by 1.95% and lowers throughput by 0.66%; the differential model therefore recovers time that marginal protection spends on common-mode uncertainty while remaining below the calibrated risk criterion. No VS replaces variable starts with a global equal slot. It drives measured overlap to zero but lengthens the interval by 18.13% and lowers throughput by 13.71%. No RO fixes the nominal-delay order, increasing interval by 0.26%; ordering is a smaller refinement than guard and slot sizing in this one-hop formation. No RW removes Bellhop-derived receive-window extension. It shortens the planned interval by 1.29%, but actual overlap grows by a factor of 8.62 and throughput falls by 8.00%. These four effects map directly to differential calibration, variable slots, sequence selection, and multipath-aware reception.

### F. Sequence Optimality and Runtime

Fig. 13(a) compares the bounded candidate heuristic with exact enumeration for \(N=5,6,7\). Across three seeds, the maximum completion-time gap is 0.802%, and the mean gaps remain below 0.27%. Fig. 13(b) shows why enumeration is unsuitable beyond small cases: its mean runtime grows from 3.74 ms at \(N=5\) to 103.07 ms at \(N=7\), whereas the heuristic takes 4.96 ms at \(N=7\), 33.55 ms at \(N=20\), and 149.94 ms at \(N=50\). This experiment verifies that the candidate pool is a near-exact small-case approximation with bounded formation-scale cost.

### G. Causal Dynamic Behavior

Fig. 14 concatenates E1-E6 into a 72-frame sequence and carries residual history, last observations, and packet-loss state continuously across all five condition boundaries. Its first panel reports five-frame rolling interruption. Its second panel reports mean state age in seconds, so a long conservative collection frame does not receive an artificial advantage from frame-count normalization. Its third panel reports the CCDF of interruption-burst duration in seconds.

RDVS-MAC obtains 11.2% mean interruption over the transition sequence, compared with 17.2% for Det-VS and 14.8% for NSPP-MAC. Its mean state age is 25.50 s, compared with 27.63 s for Det-VS, 25.90 s for NSPP-MAC, and 26.37 s for Fixed-TDMA. The 95th-percentile interruption-burst duration is 251.69 s for RDVS-MAC and 254.37 s for NSPP-MAC; the maximum is 266.93 s for RDVS-MAC, 426.43 s for NSPP-MAC, and 722.78 s for Det-VS. The trajectory therefore adds temporal persistence and freshness evidence to the stationary means in Fig. 4 through Fig. 11.

### H. Validity and Claim Boundary

The environment cases are controlled mechanisms around one persisted WOA/Bellhop field, not frequency estimates of how often each ocean condition occurs. Their purpose is to test model response under interpretable residual structures. The main matrix also separates current-frame packet physics from later state aging. A supporting E5 control-state blackout test changes mean interruption by no more than 0.255 percentage points over 60 frames; under the tested slowly varying history, the calibrated guards absorb this short-horizon staleness. Accordingly, the paper's quantitative claims are based on the main physical comparison and the causal E1-E6 transition, not on an amplified blackout effect.

## VII. Conclusion

This paper presents RC-CFM and RDVS-MAC for one-hop periodic state collection in mobile UUV formations. The model protects ordered receiver-side arrival intervals using empirical residual differentials and Bellhop-derived window extension. The protocol converts those guards into a nonuniform collection frame and uses a bounded candidate-sequence heuristic.

The evidence forms a closed chain. Risk calibration selects \(\epsilon=0.05\); node scaling verifies behavior from 5 to 50 members; six complete comparisons distinguish stable, Gaussian, multipath-mixture, drift, and NLOS-burst conditions; four ablations isolate the timing components; exact enumeration validates the sequence heuristic; and a causal transition experiment measures interruption persistence and state age in seconds. RDVS-MAC achieves the highest mean reliable throughput in every evaluated condition while keeping online pairwise overlap below 1.22% at \(N=12\). The results support residual-differential frame construction as a practical extension of deterministic variable-slot formation scheduling.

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
