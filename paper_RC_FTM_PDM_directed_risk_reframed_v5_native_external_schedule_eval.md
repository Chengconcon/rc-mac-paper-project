# Directed Residual-Risk-Aware Frame Organization for Peer-Mobile UUV Relay Updates

## Abstract

Scheduled underwater acoustic MAC can exploit long propagation delay and known topology, but peer-mobile UUV relay updates remain fragile when nominal propagation-delay estimates hide receiver-side residual risk. This paper studies a peer-mobile UUV relay-update setting in which candidate frame organizations may have similar nominal cost while their recent residual histories differ by direction, receiver, and ordered conflict pair. The key observation is that receiver-side collision and route-risk exposure are governed by directed residual-risk structure rather than by marginal link delay alone. We formulate a stochastic receiver-side arrival model, derive a pairwise residual-risk guard condition, and develop DRR-RAFO, a causal directed residual-risk-aware frame organization method that chooses route opportunities, ordering, reuse, and guard sizes using historical residual evidence only. The v5 evaluation uses externally generated schedules executed by the native NS3-Bellhop packet-event loop. Under the tested scenarios, Full DRR-RAFO improves native packet delivery over nominal scheduling, matches fixed guard reliability, and avoids part of fixed guard's frame/guard conservatism. The evidence supports a bounded native external-schedule packet-level delay-risk tradeoff claim, not universal underwater MAC superiority or direct AB-MAC/AS-MAC dominance.

**Index Terms**: Underwater acoustic networks, scheduled MAC, UUV relay update, residual delay, frame organization, packet-level evaluation.

## I. Introduction

Peer-mobile unmanned underwater vehicle teams exchange navigation state, ranging updates, sensing packets, and task information through acoustic links. A node may be a source, relay, receiver, or temporary schedule participant in different update cycles. Candidate relay organizations can have close nominal delay costs, yet their receiver-side risk can differ because sound-speed mismatch, node motion, first-arrival ambiguity, multipath, and modem timestamp variation leave directional residual traces.

Scheduled underwater MAC is attractive because acoustic propagation is slow enough to plan around. However, a nominally short schedule can be fragile when it selects a direct route or ordering that is unstable under recent residual evidence. Conversely, a slightly longer route may be safer if it avoids a high-risk residual direction or receiver-side conflict. The scheduling question is therefore not only how long a slot should be, but which route/order/reuse organization should be selected before the current frame executes.

This paper makes three contributions.

1. It formulates receiver-side residual-risk timing for peer-mobile UUV relay updates and derives a pairwise guard condition using ordered differential residuals.
2. It identifies directed residual-risk anisotropy as a scheduling-relevant structure that can justify route/order/reuse changes or naturally degenerate in benign cases.
3. It evaluates DRR-RAFO through native external-schedule execution: paper-side schedulers generate frame schedules, and the NS3-Bellhop platform executes them through its native packet event loop.

The evidence boundary is explicit. The native packet matrix supports packet-level behavior under externally generated schedules in the tested scenarios. It does not claim direct superiority over the original AB-MAC or AS-MAC protocols, field validation, or universal underwater MAC dominance.

## II. Related Work

Underwater acoustic communication is shaped by long propagation delay, limited bandwidth, multipath, Doppler, and environment-dependent sound-speed structure. Random-access and handshake MACs reduce contention under sparse traffic, but repeated UUV relay updates often benefit from schedule-level structure. Scheduled underwater MAC studies exploit propagation-delay awareness, topology order, variable slots, and spatial reuse. AB-MAC and AS-MAC remain useful structural references: AB-MAC motivates variable-slot scheduling in AUV formations, while AS-MAC motivates packet-delay-aware sequence scheduling in AUV-assisted networks. They are not direct baselines here because the present setting is peer-mobile relay update with externally generated route/order/guard schedules.

Link-quality routing, localization, and ranging studies provide the delay-state interface used by this work. DRR-RAFO does not require a specific localization algorithm. It consumes causal nominal delay and historical residual evidence, then fixes a schedule before the native packet event loop observes current outcomes.

## III. System Model

At update frame \(k\), a directed opportunity is \(o=(e_o,b_o,d_o)\), where \(e_o=(u_o,v_o)\) is a directed acoustic link, \(b_o\) is a packet or packet bundle, and \(d_o\) is transmission duration. A candidate frame organization \(\Pi_k\) assigns opportunities to ordered slots or reusable slot groups. The scheduler uses only the causal information set \(\mathcal F_k\) available before frame execution.

For directed link \(e\), define residual

\[
r_{e,k}=\tau^{act}_{e,k}-\hat{\tau}_{e,k}.
\]

The conditional residual mean \(\mu_{e,k}=E[r_{e,k}\mid\mathcal F_k]\) gives the bias-corrected nominal delay \(\bar{\tau}_{e,k}=\hat{\tau}_{e,k}+\mu_{e,k}\). For ordered conflicting opportunities \((i,j)\), the differential residual is

\[
Z_{i\rightarrow j,k}=\tilde r_{i,k}-\tilde r_{j,k}.
\]

If \(g_{i\rightarrow j,k}^{(\epsilon)}\) upper-bounds this differential residual tail, then the pairwise receiver-side separation condition is

\[
s_j-s_i
\ge
d_i + (\bar{\tau}_{i,k}-\bar{\tau}_{j,k}) + g_{i\rightarrow j,k}^{(\epsilon)}.
\]

This guard is constructed from historical residual evidence. Current realized residuals are reserved for execution and future history, not for same-frame planning.

## IV. DRR-RAFO

DRR-RAFO evaluates a finite candidate set of route opportunities, slot orders, reuse groups, and guard assignments. Nominal scheduling ignores residual history. Fixed guard applies a uniform guard. Tail-only uses directed residual tails but omits the full route/reuse objective. Covariance-only uses a variance proxy but omits directed tail information. Full DRR-RAFO uses directed residual-risk evidence to choose safer route/order/reuse structures with calibrated guard overhead.

The platform boundary is important: DRR-RAFO is not implemented inside the NS3-Bellhop platform core. The paper project writes an external schedule JSON. The platform reads that schedule and executes packet attempts through native routing, MAC, channel, and event logging.

## V. External-Schedule Native Execution

Each experiment instance follows this path:

```text
scheduler decision -> external_schedule JSON -> scene JSON
-> ns3_factory_demo.exe
-> native events JSON
-> normalized native packet event log
-> packet outcome matrix
```

External schedule packets retain `packet_id`, `original_packet_id`, `frame_id`, `slot_id`, `relay_path`, `hop_index`, `guard_used`, `risk_score`, `route_choice`, and `reuse_group`. Multi-hop routes are expanded into per-hop scheduled packets. Ordinary application traffic is disabled for external-schedule scenes, so the native matrix contains scheduled packets only.

## VI. Evaluation

### A. Evaluation Scope and Evidence Types

The main v5 evidence is native external-schedule execution. The previous replay packet matrix is demoted to preliminary/supplementary context because it did not execute every scheduler through the native packet event loop. The native matrix in this version contains 125 platform runs and 6290 normalized native event rows.

### B. External-Schedule-Driven Native NS3-Bellhop Execution

The platform demo, conflict demo, and TDMA backward smoke all pass. The conflict demo confirms at least one native non-success event: `route_drop` with `failure_reason=no_path`. The platform currently does not classify same-receiver timing collision or half-duplex conflict subclasses for external schedules; those fields remain zero rather than inferred.

### C. Same-Scenario Baselines and Fairness

The evaluation uses five scenarios: `aligned_benign`, `seasonal_mismatch`, `spatial_mismatch`, `compound_mismatch`, and `heavy_tail_stress`. Each scheduler shares the same scenario, topology, channel model, external schedule format, offered original workload, platform event loop, and extraction rule. Schedulers differ only in route/order/reuse/guard choices.

### D. Packet Delivery and Drop Reasons

Mean native PDR by scheduler is:

| scheduler | PDR | route drops/run |
|---|---:|---:|
| Nominal | 0.6000 | 4.80 |
| Fixed guard | 1.0000 | 0.00 |
| Tail-only | 0.9450 | 0.88 |
| Covariance-only | 0.9193 | 1.20 |
| Full DRR-RAFO | 1.0000 | 0.00 |

The primary observed drop reason is native route/no-path failure. This is controllable by route-aware schedule generation in the tested scenarios.

### E. Delay-Risk Tradeoff

Full DRR-RAFO matches fixed guard reliability but uses less guard and shorter frames. Mean frame length is `4.1900 s` for Full DRR-RAFO and `5.0720 s` for fixed guard. Mean guard overhead is `0.0550 s` versus `0.1600 s`. This supports a delay-risk tradeoff claim rather than an unconditional delay dominance claim.

### F. Residual-Risk Route/Guard Behavior

Tail-only and covariance-only reduce nominal failures but do not fully close the gap. Tail-only PDR is `0.9450`; covariance-only PDR is `0.9193`. Full DRR-RAFO removes the remaining route/no-path exposure by using the directed residual-risk route choice represented in the external schedules. In `aligned_benign`, all schedulers deliver successfully, showing natural degeneration when risky direct routes are not risky.

### G. Runtime and Practicality

Mean platform execution time per run is on the order of tens of milliseconds in this small matrix. Scheduler-side runtime claims remain bounded to this generated schedule experiment; Bellhop preprocessing and large-scale acoustic field generation are not included in this runtime number.

### H. Boundary Cases

Full DRR-RAFO does not dominate nominal goodput in aligned benign because nominal uses zero guard and valid direct routes. The allowed claim is therefore conditional: DRR-RAFO improves packet-level delay-risk tradeoff in mismatch/stress settings while degenerating in benign aligned settings.

## VII. Discussion

The native external-schedule interface separates scheduler logic from platform execution. This is useful for a MAC paper because it avoids embedding DRR-RAFO into the simulator core while still producing native packet events. The limitation is that the current platform does not expose all collision subclasses. Future platform work should add same-receiver timing-overlap and half-duplex conflict classification if those subclasses are to be reported separately.

## VIII. Conclusion

The v5 evaluation closes the main evidence gap in the earlier draft. Full DRR-RAFO is now evaluated through externally generated schedules executed by the native NS3-Bellhop packet event loop. In the tested peer-mobile relay-update scenarios, it improves PDR over nominal and partial residual baselines, matches fixed guard reliability, and reduces fixed guard conservatism in guard/frame length. These results support a bounded native packet-level delay-risk tradeoff claim.
