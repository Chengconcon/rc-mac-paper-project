# Directed Residual-Risk-Aware Frame Organization for Peer-Mobile UUV Relay Updates

## Abstract

Scheduled underwater acoustic MAC can exploit long propagation delay, but peer-mobile UUV relay updates remain fragile when nominal delay estimates hide direction-dependent residual risk. This paper studies a setting in which each update frame must choose route opportunities, slot order, reuse, and guard sizes before the current packet outcomes are observed. We formulate receiver-side residual-risk timing, derive a pairwise chance-guard condition from ordered differential residuals, and develop DRR-RAFO, a causal directed residual-risk-aware frame organization method. A deep baseline search finds strong adjacent scheduling MAC and link-quality routing work, but no verified direct same-scenario baseline that preserves the same peer-mobile external-schedule semantics. We therefore add an internal channel-quality route-only ablation. In native NS3-Bellhop external-schedule execution, Full DRR-RAFO reaches `1.0000` original-packet delivery, compared with `0.6000` for nominal and `0.8333` for the route-only ablation, while using much less guard than fixed guard. The claim is bounded: the current native platform supports route/no-path and delay-risk evidence, not direct timing-collision subclass proof.

**Index Terms**: Underwater acoustic networks, scheduled MAC, UUV relay update, residual delay, frame organization, packet-level evaluation.

## I. Introduction

Peer-mobile unmanned underwater vehicles exchange navigation state, ranging updates, sensing packets, and task information over acoustic links. A node can be a source, relay, receiver, and schedule participant in different update cycles. Candidate frame organizations may have similar nominal propagation costs but different receiver-side risk because sound-speed mismatch, node motion, multipath, first-arrival ambiguity, and timestamp variation leave directional residual traces.

Scheduled MAC is attractive in underwater networks because propagation delay is slow enough to plan around. However, a nominally short frame can be fragile when it selects a direct route or order that recent residual evidence says is unstable. Conversely, a longer relay path or a different ordering can be safer if it avoids a high-risk residual direction or receiver-side conflict. The scheduling problem is therefore not only slot sizing. It is a causal route/order/reuse/guard decision made before the frame executes.

This paper makes three contributions:

1. It formulates receiver-side residual-risk timing and a pairwise chance-guard condition using ordered differential residuals.
2. It introduces DRR-RAFO, a directed residual-risk-aware frame organization method that chooses routes, ordering, reuse, and guard sizes using historical residual evidence only.
3. It evaluates the method through external schedules executed by the native NS3-Bellhop packet-event loop, adds original-packet delivery statistics, and adds a channel-quality route-only internal baseline.

The evidence boundary is explicit. This paper does not claim direct superiority over AB-MAC, AS-MAC, CARP, HydroCast, DBR, VBF, or sea-trial protocols. It studies a same-scenario external-schedule comparison inside one native packet execution loop.

## II. Related Work

Underwater acoustic MAC is shaped by long propagation delay, limited bandwidth, multipath, Doppler, and environment-dependent sound speed. Scheduling MAC protocols exploit propagation delay, topology order, variable slots, graph coloring, and AUV-assisted collection. AS-MAC, recent AUV formation scheduling, propagation-aware scheduling MAC, packet-level slot scheduling MAC, and graph-based asynchronous scheduling are close scheduling references. They motivate packet-level delay-aware scheduling, but their control assumptions and AUV-assisted data-collection models are not the same as the peer-mobile relay-update external schedule used here.

Routing and relay-selection work forms a second adjacent family. CARP and E-CARP use channel and energy information for route selection. HydroCast, DBR, VBF, and GEDAR represent pressure, depth, vector, and geographic/opportunistic forwarding families. Recent link-quality and cooperative routing papers further support the idea that link state can improve relay selection. These works are important related work, but reproducing them fairly would require their route discovery, void handling, forwarding, energy, and control-message semantics rather than a simple replacement inside this paper's fixed external frame schedule.

The baseline search therefore separates three categories. Scheduling MAC papers are adjacent baselines. Link-quality routing papers are nearest-neighbor route-selection references. None is a verified direct same-scenario baseline. To test whether DRR-RAFO's native gain is only a link-quality route choice, this paper adds an internal ablation named `channel_quality_route_only`.

## III. System Model

At update frame \(k\), a directed opportunity is \(o=(e_o,b_o,d_o)\), where \(e_o=(u_o,v_o)\) is a directed acoustic link, \(b_o\) is a packet or packet bundle, and \(d_o\) is transmission duration. A candidate frame organization \(\Pi_k\) assigns opportunities to ordered slots or reusable groups. The scheduler uses only the causal information set \(\mathcal F_k\) available before frame execution.

For directed link \(e\), define residual

\[
r_{e,k}=\tau^{act}_{e,k}-\hat{\tau}_{e,k}.
\]

The conditional residual mean \(\mu_{e,k}=E[r_{e,k}\mid\mathcal F_k]\) gives the bias-corrected nominal delay \(\bar{\tau}_{e,k}=\hat{\tau}_{e,k}+\mu_{e,k}\). For ordered conflicting opportunities \((i,j)\), the differential residual is

\[
Z_{i\rightarrow j,k}=\tilde r_{i,k}-\tilde r_{j,k}.
\]

If \(g_{i\rightarrow j,k}^{(\epsilon)}\) upper-bounds this differential residual tail, then the receiver-side separation condition is

\[
s_j-s_i \ge d_i + (\bar{\tau}_{i,k}-\bar{\tau}_{j,k}) + g_{i\rightarrow j,k}^{(\epsilon)}.
\]

The guard is built from historical residual evidence. Current realized outcomes are used only by the native execution loop and future history, not by same-frame planning.

## IV. DRR-RAFO

DRR-RAFO evaluates route opportunities, slot order, reuse groups, and guard assignments. The method is compared with:

- `nominal`: direct nominal route/slot choice without residual guard;
- `fixed_guard`: conservative uniform guard;
- `tail_only`: directed residual tail cue without the full route/reuse objective;
- `covariance_only`: variance/covariance proxy without ordered tail evidence;
- `channel_quality_route_only`: route availability / link-quality route choice with a small fixed guard;
- `full_drr_rafo`: directed residual-risk route/order/reuse/guard organization.

The method is not embedded inside the simulator core. The paper-side scheduler writes an external schedule JSON. The platform executes that schedule through native packet events.

## V. Native External-Schedule Execution

Each experiment follows:

```text
scheduler decision -> external_schedule JSON -> scene JSON
-> ns3_factory_demo.exe -> native events JSON
-> normalized event log -> hop-level and original-packet matrices
```

The native matrix excludes replay rows. Packet records retain `packet_id`, `original_packet_id`, route path, hop index, guard, risk score, route choice, and reuse group. Multi-hop schedules expand into hop packets, so this version reports original-packet delivery as the primary metric and hop-level PDR only as an auxiliary diagnostic.

## VI. Evaluation

### A. Evidence Scope and Baseline Selection

The baseline search screened 35 candidate papers and mapped at least 12 high-quality relevant works. It found no direct same-scenario external-schedule baseline. The decision is therefore Case B: add `channel_quality_route_only` as an internal route-quality ablation, not as a CARP, E-CARP, HydroCast, DBR, VBF, AB-MAC, or AS-MAC reproduction.

### B. Deep Baseline Search and Same-Scenario Fairness

All evaluated schedulers share the same scenarios, topology, channel model, external schedule format, offered original workload, platform event loop, and extraction rule. Schedulers may choose different routes, ordering, reuse, and guards because those are the decisions under test. The route-only baseline isolates route availability / link-quality selection from directed residual-risk guard organization.

### C. External-Schedule Native NS3-Bellhop Execution

The prior Tier-2 native matrix contains five scenarios, five schedulers, and five seeds per scenario, for 125 native platform runs and 6290 normalized events. This round adds only the missing `channel_quality_route_only` runs: 25 native runs and 1180 events. The combined with-baseline matrix has 150 hop-level rows and 7470 native event rows.

### D. Original-Packet Delivery

The primary result is original-packet delivery:

| scheduler | original-packet delivery | hop-level PDR | route-failed originals/run |
|---|---:|---:|---:|
| Nominal | 0.6000 | 0.6000 | 4.80 |
| Channel-quality route-only | 0.8333 | 0.8607 | 2.00 |
| Tail-only | 0.9267 | 0.9450 | 0.88 |
| Covariance-only | 0.9000 | 0.9193 | 1.20 |
| Fixed guard | 1.0000 | 1.0000 | 0.00 |
| Full DRR-RAFO | 1.0000 | 1.0000 | 0.00 |

The route-only baseline improves over nominal but does not close the gap to Full DRR-RAFO in the current matrix. This supports the statement that the native route/no-path improvement is not explained solely by simple link-quality route choice.

### E. Delay-Risk and Guard/Frame Tradeoff

Full DRR-RAFO matches fixed guard reliability but uses less guard and shorter frames. Mean guard is `0.055 s` for Full DRR-RAFO and `0.160 s` for fixed guard. Mean frame length is `4.190 s` versus `5.072 s`. Full DRR-RAFO also has higher goodput in this matrix (`2050.44 bps`) than fixed guard (`1694.21 bps`).

### F. Channel-Quality Routing-Inspired Baseline

`channel_quality_route_only` uses a small fixed guard of `0.025 s` and route availability / quality proxy. Its original-packet delivery is `0.8333`, with `2.00` route-failed originals per run. It is useful because it tests a direct objection: whether DRR-RAFO merely selects better links. The answer in this matrix is no, but the comparison remains an internal ablation rather than a published protocol reproduction.

### G. Residual-Risk Route/Guard Behavior

Tail-only and covariance-only reduce nominal failures but remain below Full DRR-RAFO. This is consistent with the mechanism: residual tails, covariance proxies, and link-quality routing each capture part of the risk structure, while the full route/order/reuse/guard organization removes route/no-path exposure in the tested native runs.

### H. Runtime and Practicality

Native platform execution time remains on the order of tens of milliseconds per small generated scene. This is not a claim about full Bellhop field precomputation or sea-trial deployment.

### I. Limitations

The current external-schedule platform exposes route/no-path and native channel/drop evidence. It does not expose timing-collision, same-receiver collision, or half-duplex conflict subclasses for external schedules. Therefore the native matrix must not be described as direct proof of timing-collision subclass reduction. That part remains theoretical and schedule-generation evidence until the platform logs those subclasses.

## VII. Conclusion

The v6 draft tightens the evidence chain. A baseline search finds no verified direct same-scenario external-schedule protocol baseline, so the paper adds a link-quality route-only internal ablation. Original-packet delivery is now the primary metric. In the tested native NS3-Bellhop external-schedule runs, Full DRR-RAFO improves over nominal and route-only ablations, matches fixed guard delivery, and avoids much of fixed guard's guard/frame conservatism. The claim remains bounded to the tested peer-mobile relay-update external-schedule setting.
