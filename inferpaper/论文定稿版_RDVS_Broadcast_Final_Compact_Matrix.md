<div class="IEEEkeywords">

Underwater acoustic networks, unmanned underwater vehicles, medium
access control, broadcast scheduling, age of information, empirical
quantiles.

</div>

# Introduction

Mobile unmanned underwater vehicle (UUV) formations depend on repeated
state exchange for coordinated sensing, motion, and safety functions .
This paper considers periodic one-hop all-member broadcast: every
vehicle produces an equal-length state packet and sends it directly to
every peer. A source transaction is useful only when all intended
members receive the packet. The access protocol must therefore control
several reception windows created by one acoustic transmission, rather
than only a transmitter-side channel state.

Underwater acoustic links combine long propagation delay with
direction-dependent geometry, multipath spread, motion, and
environmental mismatch . A nominally safe spacing can fail when a late
arrival extends one receiver window or when a persistent
non-line-of-sight (NLOS) state shifts several consecutive packets.
Uniformly increasing every slot protects these cases at the cost of a
longer broadcast cycle. A useful scheduler must instead spend protection
where measured transition behavior requires it and expose the resulting
reliability–freshness tradeoff.

Contention protocols avoid maintaining a schedule, but long propagation
weakens carrier sensing and makes retransmission expensive .
Propagation-aware TDMA and formation-broadcast protocols use nominal
delay to compress deterministic schedules . Robust schedulers further
protect uncertain positions or delays . These designs motivate variable
spacing, but a fixed light-tail uncertainty model does not directly
retain the skewness and persistence observed in late-multipath and NLOS
residuals.

RDVS-MAC builds each required transmitter separation from aligned
residual observations at the affected receivers. The physical transition
includes both common-receiver window separation and the half-duplex
state of the next transmitter. Its empirical upper quantile becomes a
directed variable-slot cost. This construction does not presume a
Gaussian residual law and allows a compact set of candidate cyclic
orders to be scored under the same receiver-window model. Calibration,
scenario definition, and independent evaluation use disjoint random
seeds, so the reported operating point is not selected from the final
test traces.

The contributions are threefold. First, a broadcast transition model
combines common-receiver windows with the next transmitter’s half-duplex
constraint, and its empirical tail produces link-specific variable slots
without imposing a Gaussian residual law. Second, the same directed
transition costs evaluate a bounded candidate-order set; this mechanism
is shown to be valuable specifically when directional late arrivals or
persistent NLOS create transition asymmetry. Third, a reproducible
WOA–Bellhop packet experiment closes parameter calibration,
network-scale comparison, six-condition comparison, a strict two-factor
ablation, and computational validation under the all-member transaction.

The rest of the paper reviews related acoustic MAC work, defines the
broadcast transaction, presents RDVS-MAC, and evaluates its operating
point and limitations.

# Related Work

## Formation Communication and Acoustic Evidence

UUV formation surveys identify communication delay, intermittent
connectivity, and state freshness as constraints on distributed
coordination . Underwater-network architectures extend these concerns to
sensing and ocean-observation applications . Acoustic telemetry studies
describe bandwidth limitation, path loss, multipath, and Doppler effects
. Statistical channel reviews further show that environmental and
geometric changes produce time-varying arrivals that are not captured by
a single propagation delay . We use World Ocean Atlas temperature and
salinity fields and Bellhop ray arrivals to ground the nominal link
matrix and multipath scale .

## Contention and Synchronization

Pure and slotted Aloha establish a contention reference without schedule
maintenance . Underwater-network and MAC surveys organize the resulting
delay, topology, and handshake tradeoffs . Underwater adaptations reduce
avoidable overlap or add propagation-aware handshakes, including Aloha
collision avoidance, Slotted FAMA, DACAP, MACA-U, and DOTS . Their
flexibility is useful at low load, but long feedback delay and repeated
attempts become costly as the formation grows. Acoustic-clock
synchronization and joint synchronization/localization methods reduce
timestamp error ; residual delay nevertheless remains after nominal
alignment and is the observable input considered here.

## Scheduled and Propagation-Aware Access

Scheduled protocols avoid contention by reserving transmissions.
Super-TDMA, graph scheduling, packet-level slot scheduling, and spatial
reuse exploit propagation differences or conflict graphs . AST-TDMA and
AB-MAC address formation broadcast with geometry-dependent intervals
and, for AB-MAC, broadcast-order adaptation . AS-MAC studies end-to-end
delay in AUV-assisted networks rather than the direct all-member
transaction used here . We therefore compare only the transferable
AST-TDMA and AB-MAC scheduling cores and state their omitted control and
recovery mechanisms explicitly.

## Uncertainty, Freshness, and Evaluation

Robust spatial-reuse scheduling and node-position-perturbation
scheduling add deterministic or Gaussian protection to propagation
constraints . RDVS-MAC differs in estimating the tail of the paired
receiver-window transition directly from aligned residual history. The
marginal and Gaussian references in our experiments use the same
broadcast transaction and history interface, isolating statistical
protection rather than protocol plumbing. Age of information (AoI)
measures freshness over time and retains failed source–destination pairs
that successful-update intervals can omit . The continuous-time event
layer uses explicit SINR/PER outcomes instead of treating every
geometric overlap as a successful capture. This layered review positions
RDVS-MAC as measurement-calibrated uncertainty protection for direct
formation broadcast.

# System Model and Problem Formulation

## Periodic All-Member Broadcast

Let $`\mathcal V=\{1,\ldots,N\}`$ denote a mobile UUV formation. Node
$`i`$ generates one $`L`$-bit state packet every $`T_g`$ seconds, and
every $`k\ne i`$ is an intended receiver. Each node keeps only its
newest unsent state, so a newly generated sample replaces an older
queued sample. A transmission lasts $`T_p=L/R`$ at acoustic data rate
$`R`$. Nodes are half duplex and require switching allowance $`T_{sw}`$.

A schedule contains a cyclic order
$`\boldsymbol\pi=(\pi_1,\ldots,\pi_N)`$, data-frame starts
$`\mathbf s`$, and data-frame length $`F`$. A control stage of duration
$`T_{ctrl}`$ follows the data frame. The complete cycle is
``` math
\begin{equation}
T_{cyc}=F+T_{ctrl}.
\label{eq:cycle}
\end{equation}
```
The control stage disseminates the next schedule and also provides
propagation time before the first transmission of the following cycle.

<figure id="fig:transaction" data-latex-placement="t">
<embed src="fig1_broadcast_transaction_model.pdf" style="width:96.0%" />
<figcaption>All-member broadcast transaction and one variable-slot
cycle. Each source transmission is intended for all peers; adjacent
transmitters must separate common-receiver windows and respect the next
transmitter’s half-duplex state. The control stage contributes to
settlement of the wrap transition.</figcaption>
</figure>

## Receiver-Window Transition

Let $`d_{ik}`$ be the nominal first-arrival delay, $`w_{ik}`$ the
multipath-window extension, and $`r_{ik,t}`$ the directed residual in
observation epoch $`t`$. The realized reception window of source $`i`$
at receiver $`k`$ is
``` math
\begin{equation}
\mathcal I_{ik,t}=[s_i+d_{ik}+r_{ik,t},\ s_i+d_{ik}+r_{ik,t}+T_p+w_{ik}].
\label{eq:window}
\end{equation}
```
If $`i`$ precedes $`j`$, placing $`j`$ after $`i`$ at a common receiver
$`k\notin\{i,j\}`$ requires
``` math
\begin{equation}
C^{(k)}_{ij,t}=T_p+w_{ik}+d_{ik}-d_{jk}+r_{ik,t}-r_{jk,t}.
\label{eq:common}
\end{equation}
```
The next transmitter $`j`$ must also finish receiving $`i`$ and switch
before it transmits:
``` math
\begin{equation}
H_{ij,t}=T_p+w_{ij}+d_{ij}+r_{ij,t}+T_{sw}.
\label{eq:halfduplex}
\end{equation}
```
The transition observation is therefore
``` math
\begin{equation}
Y_{ij,t}=\max\!\left\{T_p+T_{sw},\ H_{ij,t},\ \max_{k\notin\{i,j\}}C^{(k)}_{ij,t}\right\}.
\label{eq:transition}
\end{equation}
```
Equation <a href="#eq:common" data-reference-type="eqref"
data-reference="eq:common">[eq:common]</a> retains the aligned
difference at a common receiver, whereas
<a href="#eq:halfduplex" data-reference-type="eqref"
data-reference="eq:halfduplex">[eq:halfduplex]</a> remains a marginal
link term. This maximum is evaluated before any statistical interval
model is chosen.

## Design Objective

For a candidate cyclic order, RDVS-MAC seeks the shortest data frame
whose adjacent separations protect an empirically selected upper tail of
<a href="#eq:transition" data-reference-type="eqref"
data-reference="eq:transition">[eq:transition]</a>. The performance
objective is not frame length alone: calibration chooses a point that
satisfies packet-delivery and scheduling-conflict criteria and then
maximizes completed all-member transactions. This separates physical
interval construction from the operating-point decision.

# RDVS-MAC Scheduling

## Causal Residual Histories

A decoded packet, or a packet with a detectable preamble, provides a
timestamp residual for its directed link. At update epoch $`u`$, only
observations settled before that update are eligible. The implementation
masks unavailable link observations and delays residual reporting by one
cycle, preventing the current truth realization from constructing its
own schedule. Each link history is median-centered, while the median
updates its nominal delay. Residuals with a common observation index are
then substituted into
<a href="#eq:transition" data-reference-type="eqref"
data-reference="eq:transition">[eq:transition]</a>. The experiments use
an independently acquired history before evaluation, so no truth
realization constructs the schedule used to evaluate itself.

## Empirical Transition Cost

Let $`\mathcal Y_{ij}^{(u)}`$ be the latest $`H`$ observable transition
samples for ordered pair $`(i,j)`$. RDVS-MAC assigns
``` math
\begin{equation}
c^E_{ij}(\alpha)=\max\!\left\{c^{det}_{ij},\widehat Q_{1-\alpha}\!\left(\mathcal Y_{ij}^{(u)}\right)\right\},
\label{eq:empirical}
\end{equation}
```
where $`c^{det}_{ij}`$ is the nominal physical lower bound and
$`\widehat Q`$ is the plain empirical quantile. The tail parameter
$`\alpha`$ controls the efficiency–conflict operating point; it is
calibrated rather than interpreted as a finite-sample guarantee. If
fewer than $`H_{min}`$ aligned samples exist, a pooled empirical reserve
and the deterministic lower bound are used until the edge history
matures.

The controlled Gaussian reference forms the same transition samples but
uses
``` math
\begin{equation}
c^G_{ij}(\alpha)=\max\{c^{det}_{ij},\widehat\mu_{ij}+z_{1-\alpha}\widehat\sigma_{ij}\}.
\label{eq:gaussian}
\end{equation}
```
Thus, the empirical and Gaussian schedulers differ in tail estimation
and their independently calibrated operating points, not in traffic,
packet reception, or available history.

## Candidate-Order Evaluation and Slots

Let $`\Omega`$ be a configured set of deterministic cyclic orders
generated from node ID, nominal geometry, and bounded directed
local-search proposals. For $`\boldsymbol\pi\in\Omega`$, starts satisfy
``` math
\begin{align}
s_{\pi_{m+1}}-s_{\pi_m}&\ge c_{\pi_m\pi_{m+1}},\quad m<N, \label{eq:nonwrap}\\
F+T_{ctrl}+s_{\pi_1}-s_{\pi_N}&\ge c_{\pi_N\pi_1}. \label{eq:wrap}
\end{align}
```
The second inequality is the control-aware wrap condition. Omitting
$`T_{ctrl}`$ would double-count protection already supplied between
cycles.

**Proposition 1.** For a fixed order, the minimum data-frame length is
``` math
\begin{equation}
F^*(\boldsymbol\pi)=\sum_{m=1}^{N-1}c_{\pi_m\pi_{m+1}}+
\max\{0,c_{\pi_N\pi_1}-T_{ctrl}\}.
\label{eq:fixedopt}
\end{equation}
```
*Proof:* Summing the $`N-1`$ inequalities in
<a href="#eq:nonwrap" data-reference-type="eqref"
data-reference="eq:nonwrap">[eq:nonwrap]</a> gives
$`s_{\pi_N}-s_{\pi_1}\ge\sum_{m=1}^{N-1}c_{\pi_m\pi_{m+1}}`$.
Substitution into <a href="#eq:wrap" data-reference-type="eqref"
data-reference="eq:wrap">[eq:wrap]</a> yields the lower bound in
<a href="#eq:fixedopt" data-reference-type="eqref"
data-reference="eq:fixedopt">[eq:fixedopt]</a>. Set $`s_{\pi_1}=0`$ and
make each non-wrap inequality tight. Choosing the final term in
<a href="#eq:fixedopt" data-reference-type="eqref"
data-reference="eq:fixedopt">[eq:fixedopt]</a> then satisfies the wrap
inequality with equality when extra wrap time is needed, and otherwise
the control stage alone satisfies it. Hence the lower bound is
attainable. $`\square`$

RDVS-MAC evaluates $`F^*(\boldsymbol\pi)`$ for the candidate set and
uses its minimizer. The order step is deliberately bounded: the ablation
in Section <a href="#sec:results" data-reference-type="ref"
data-reference="sec:results">6</a> determines whether it contributes
materially beyond interval calibration.

## Schedule Update

<div class="algorithm">

<div class="algorithmic">

Nominal directed links and settled residual reports Retain the latest
$`H`$ observable samples and mask missing links. Median-correct each
nominal delay. Form aligned samples using
<a href="#eq:transition" data-reference-type="eqref"
data-reference="eq:transition">[eq:transition]</a>. Assign
<a href="#eq:empirical" data-reference-type="eqref"
data-reference="eq:empirical">[eq:empirical]</a>, or the sparse-history
reserve. Evaluate candidate orders using
<a href="#eq:fixedopt" data-reference-type="eqref"
data-reference="eq:fixedopt">[eq:fixedopt]</a>. Disseminate the selected
order and starts for the next update period.

</div>

</div>

For a bounded candidate set, cost construction is dominated by
transition formation over receivers and history. The implementation
records bounded-search runtime and compares it with exact cyclic
optimization for small formations.

# Experimental Methodology

## Physical Cascade and Packet Events

The experiment couples a World Ocean Atlas 2023 temperature–salinity
profile, Bellhop ray arrivals, and a continuous-time packet-event
evaluator. For every directed link, Bellhop supplies first-arrival
delay, received power, direct-ray status, ray count, and multipath
spread. The event layer settles adjacent-cycle arrivals, half-duplex
conflicts, overlapping receiver windows, SINR capture,
multipath-extended reception, low-SINR loss, stochastic packet error,
and no-arrival loss. Each intended reception receives exactly one
outcome. Fig. <a href="#fig:platform" data-reference-type="ref"
data-reference="fig:platform">2</a> summarizes this causal chain and
Table <a href="#tab:parameters" data-reference-type="ref"
data-reference="tab:parameters">1</a> gives the principal settings.

<figure id="fig:platform" data-latex-placement="t">
<embed src="fig2_woa_bellhop_broadcast_platform.pdf" />
<figcaption>Reproducible physical-to-packet experiment chain. Only
settled reception reports enter subsequent schedule
updates.</figcaption>
</figure>

<div id="tab:parameters">

| Setting                        | Value                 |
|:-------------------------------|:----------------------|
| Packet size / acoustic rate    | 256 byte / 2 kbit/s   |
| Packet / switching duration    | 1.024 s / 12 ms       |
| State-generation period / run  | 45 s / 1800 s         |
| Target SNR                     | 20 dB                 |
| Formation sizes                | 5, 10, 15, 20, 25, 30 |
| Calibration / evaluation seeds | 10 / 10, disjoint     |
| Bootstrap resamples            | 10,000                |
| RDVS tail / history            | 0.05 / 192 samples    |
| RDVS minimum samples / update  | 12 / 8 cycles         |
| Marginal / Gaussian tail       | 0.03 / 0.12           |
| Control header / rate          | 24 byte / 6 kbit/s    |

Principal experiment settings

</div>

Six frozen conditions retain the same WOA–Bellhop link matrix while
changing the residual process: E1 is stable propagation; E2 introduces
receiver-common hydrological mismatch; E3 is stationary low-variance
Gaussian timing uncertainty with a stable active receiver constraint; E4
produces skewed late-multipath arrivals; E5 combines slow stratification
and geometry drift; and E6 introduces compound persistent NLOS.
Geometry, received powers, traffic, target SNR, and the PER law are
identical across methods for each seed.

## References and Metrics

Every node generates a packet every 45 s for an 1800-s run. All methods
receive the same generation times and truth trace.
Table <a href="#tab:baselines" data-reference-type="ref"
data-reference="tab:baselines">[tab:baselines]</a> separates three
protocol scheduling references from two controlled statistical
references. Fixed-TDMA is a complete fixed-order implementation for this
transaction. AST-TDMA and AB-MAC denote transferable scheduling cores
because their original control and recovery protocols are not
reproduced. Marginal-Guard and Gaussian-Differential use the same
broadcast transaction, history, candidate interface, and calibration
rule as RDVS; they isolate independent marginal protection and Gaussian
transition modeling, respectively.

<div class="table*">

| Method | Access | Interval model | Order model | Residual data | Fidelity note |
|:---|:---|:---|:---|:---|:---|
| Fixed-TDMA | Scheduled | Largest equal deterministic slot | Node ID | None | Complete fixed-order reference in the present broadcast transaction. |
| AST-TDMA core | Scheduled | Predecessor-triggered deterministic variable slots | Node ID | None | Scheduling core only; original packet-error trigger chain and recovery are not reproduced. |
| AB-MAC core | Scheduled | Geometry/Bellhop deterministic slots | Geometry candidates | None | Scheduling core only; rotating controller, improved GA, and loss recovery are not reproduced. |
| Marginal-Guard | Scheduled | Independent link-tail guards | Same candidate interface | Directed history | Controlled model reference; paired transition differences are not estimated directly. |
| Gaussian-Diff. | Scheduled | Gaussian transition guard | Same candidate interface | Directed history | Controlled model reference derived from Gaussian robust scheduling, not a full NSPP-MAC reproduction. |
| RDVS-MAC | Scheduled | Empirical transition quantile | Directed candidate scoring | Directed history | Proposed all-member broadcast scheduler with periodic schedule signaling. |

</div>

Let $`B_{all}`$ be the number of source packets received by all $`N-1`$
peers during duration $`T`$. Completed all-member throughput is
``` math
\begin{equation}
S_{all}=\frac{B_{all}}{TN}\quad\text{broadcast packet/s/node}.
\label{eq:throughput}
\end{equation}
```
Per-reception packet delivery ratio (PDR) is the number of successfully
decoded intended copies divided by all intended copies. For ordered pair
$`(i,k)`$, $`u_{ik}(t)`$ is the generation time of its freshest
delivered packet and $`A_{ik}(t)=t-u_{ik}(t)`$. Full-pair freshness is
``` math
\begin{equation}
\overline A=\frac{1}{TN(N-1)}\sum_{i\ne k}\int_0^T A_{ik}(t)\,dt.
\label{eq:aoi}
\end{equation}
```
Every pair remains in the integral, including pairs without a successful
update . Scheduling-conflict rate is retained for risk calibration but
is not repeated throughout the main comparison because it is an upstream
geometric event rather than a final delivery outcome.

## Calibration and Statistics

Ten calibration seeds choose operating points; ten disjoint seeds
produce every formal comparison. The three data-driven references share
a 192-frame history, 12 minimum samples, and an eight-cycle update
period. A point must achieve at least 99% PDR and at most 1% scheduling
conflict on calibration data; feasible points maximize completed
throughput, with AoI and overhead as ties. The selected tail parameters
are 0.03, 0.12, and 0.05 for Marginal-Guard, Gaussian-Differential, and
RDVS-MAC. Confidence intervals use 10,000 seed-level bootstrap
resamples.

# Results and Analysis

## RDVS Operating Point

Fig. <a href="#fig:pareto" data-reference-type="ref"
data-reference="fig:pareto">3</a> varies only the RDVS tail parameter.
The selected point lies at the bend of the freshness–conflict curve:
larger tail probabilities reduce AoI but rapidly increase scheduling
overlap, whereas smaller values add freshness cost with diminishing
conflict reduction. The figure therefore serves only as parameter
calibration; external algorithms are evaluated in the subsequent
independent matrices.

<figure id="fig:pareto" data-latex-placement="t">
<embed src="fig3_rdvs_parameter_calibration.pdf" />
<figcaption>RDVS-MAC parameter calibration. The star marks the frozen
tail parameter used in formal evaluation; no visual threshold is
imposed.</figcaption>
</figure>

## Formation-Size Scaling

Figs. <a href="#fig:scale-throughput" data-reference-type="ref"
data-reference="fig:scale-throughput">4</a>–<a href="#fig:scale-pdr" data-reference-type="ref"
data-reference="fig:scale-pdr">6</a> vary the formation from 5 to 30
nodes under E4, increasing intended directed copies per broadcast round
from 20 to 870. Deterministic AST-TDMA and AB-MAC lose completed
transactions as the all-member success requirement amplifies late-window
failures. RDVS remains within 2.5% of the best throughput at every size
and is highest at 20 nodes. At that point it reaches 0.01603 broadcast
packet/s/node, 7.9% above Gaussian-Differential and 10.3% above
Fixed-TDMA, while preserving 99.64% PDR. Marginal-Guard is slightly more
conservative and remains statistically close at the smallest and largest
sizes. AoI exposes the cost of that protection: the deterministic cores
can be fresher when they deliver, but their lower PDR and completed
throughput show that many peer copies are missing.

<figure id="fig:scale-throughput" data-latex-placement="t">
<embed
src="fig4_network_scale_all_member_throughput_packets_per_s_per_node.pdf" />
<figcaption>Completed all-member throughput versus formation size under
E4.</figcaption>
</figure>

<figure id="fig:scale-aoi" data-latex-placement="t">
<embed src="fig5_network_scale_average_aoi_s.pdf" />
<figcaption>Average full-pair AoI versus formation size under
E4.</figcaption>
</figure>

<figure id="fig:scale-pdr" data-latex-placement="t">
<embed src="fig6_network_scale_packet_delivery_ratio.pdf" />
<figcaption>Per-reception PDR versus formation size under
E4.</figcaption>
</figure>

## Residual Conditions

Figs. <a href="#fig:env-throughput" data-reference-type="ref"
data-reference="fig:env-throughput">7</a>–<a href="#fig:env-pdr" data-reference-type="ref"
data-reference="fig:env-pdr">9</a> hold $`N=20`$ and change only the
residual mechanism. The three residual-aware references cluster in E1–E3
and E5 because their selected frames differ by less than 0.3 s. In
model-matched E3, Gaussian-Differential selects the shortest mean frame
(36.94 s), but its more aggressive calibrated tail reduces PDR to
99.33%; RDVS and Marginal-Guard trade about 0.02 s of frame time for
higher all-member completion. E4 separates the empirical
paired-transition model: RDVS gives the highest throughput and exceeds
Gaussian-Differential by 7.9%. E6 exposes the opposite
reliability–efficiency boundary. Gaussian-Differential gives the highest
throughput, while RDVS raises PDR from 99.36% to 99.60% at a longer
cycle. These outcomes locate the operating region without requiring one
method to dominate every reliability point.

<figure id="fig:env-throughput" data-latex-placement="t">
<embed
src="fig7_environment_all_member_throughput_packets_per_s_per_node.pdf" />
<figcaption>Completed all-member throughput in six residual conditions
at 20 nodes.</figcaption>
</figure>

<figure id="fig:env-aoi" data-latex-placement="t">
<embed src="fig8_environment_average_aoi_s.pdf" />
<figcaption>Average full-pair AoI in six residual
conditions.</figcaption>
</figure>

<figure id="fig:env-pdr" data-latex-placement="t">
<embed src="fig9_environment_packet_delivery_ratio.pdf" />
<figcaption>Per-reception PDR in six residual conditions.</figcaption>
</figure>

## Two-Factor Mechanism Ablation

Fig. <a href="#fig:ablation" data-reference-type="ref"
data-reference="fig:ablation">10</a> implements a $`2\times2`$ factorial
ablation. V0 uses deterministic receiver-window separations and a
fixed-ID cycle; V1 activates residual-adaptive slots only; V2 activates
cyclic-order optimization only under deterministic costs; and V3
activates both mechanisms. All four variants share physical links,
control time, packet events, seeds, and duration.

Residual-adaptive slots are the general mechanism: V1 increases PDR by
1.7–25.7 percentage points over V0 across E1–E6, converting reliable
copies into completed all-member transactions. Order optimization is
intentionally conditional. V2 changes little when deterministic
transition costs are nearly symmetric. Once V1 creates asymmetric
empirical costs, V3 shortens the E4 and E6 data frames by 9.2% and
16.0%, and raises throughput by 9.2% and 19.2%, respectively. Its effect
is negligible in E1–E3 and E5. Thus, the ablation supports two distinct
theories and their interaction: adaptive slots establish reliability,
and cyclic order extracts additional efficiency only from directed
residual asymmetry.

<figure id="fig:ablation" data-latex-placement="t">
<embed src="fig10_two_factor_ablation.pdf" />
<figcaption>Two-factor ablation across E1–E6. V0: deterministic slots
and fixed cycle; V1: residual-adaptive slots only; V2: optimized cyclic
order only; V3: joint RDVS-MAC. The fourth panel isolates the
conditional order gain. Error bars show 95% seed-level
intervals.</figcaption>
</figure>

## Computational Cost and Scope

Table <a href="#tab:complexity" data-reference-type="ref"
data-reference="tab:complexity">2</a> reports schedule-construction time
on the evaluation host. Mean runtime is 0.62 s at 20 nodes and 2.17 s at
30 nodes, well below the eight-cycle update interval. Exact comparison
for $`N=5`$–8 is reported with the reproducibility artifacts and bounds
the candidate-search approximation in the tractable regime.

<div id="tab:complexity">

|             $`N`$ |   5 |   10 |    15 |    20 |     25 |     30 |
|------------------:|----:|-----:|------:|------:|-------:|-------:|
| Mean runtime (ms) | 1.2 | 40.3 | 200.5 | 615.8 | 1254.0 | 2174.8 |

RDVS schedule-construction runtime

</div>

The evidence separates the method’s two claims from broader protocol
functions. RDVS-MAC calibrates receiver-window separations and scores a
bounded set of cyclic broadcast orders; the measured gains arise from
those operations. The experiment does not attribute control recovery or
contention behavior from the cited full protocols to their
scheduling-core references.

# Conclusion

This paper studied periodic one-hop all-member broadcast in mobile UUV
formations and presented RDVS-MAC. Its empirical receiver-window
transition costs allocate variable slots without a fixed residual law,
and the same directed costs evaluate a bounded set of cyclic orders with
a control-aware wrap condition.

WOA–Bellhop-informed packet experiments show that RDVS remains near the
best throughput over 5–30 nodes and gives the highest 20-node throughput
under skewed late multipath while maintaining high PDR. The two-factor
ablation closes the mechanism argument: residual-adaptive slots provide
the general reliability gain, and cyclic-order optimization adds
throughput only when those slots expose directed late-multipath or
persistent-NLOS asymmetry. The Gaussian throughput boundary under
persistent NLOS further identifies the reliability–efficiency cost of
the selected empirical tail. Together, these results support
receiver-window-calibrated variable-slot broadcast with
condition-dependent cyclic-order evaluation.

[^1]: Manuscript submitted for review.
