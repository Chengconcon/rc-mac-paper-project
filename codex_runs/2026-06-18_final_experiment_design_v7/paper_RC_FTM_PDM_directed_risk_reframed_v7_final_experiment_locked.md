# Directed Residual-Risk-Aware Frame Organization for Peer-Mobile UUV Relay Updates

## Abstract

Peer-mobile unmanned underwater vehicle relay updates are difficult to schedule because nominal propagation delay does not capture directed residual timing risk. A route that appears short under nominal delay may become fragile when the sender, relay, and receiver move with different residual-delay directions. This paper formulates directed residual-risk-aware frame organization (DRR-RAFO), which couples route choice, slot order, reuse grouping, and guard allocation before packet outcomes are observed. We evaluate the design under a native packet-event execution model with classical, link-quality, propagation-aware, randomized, and residual-risk ablation baselines. Original-packet delivery is the primary metric because relay forwarding expands one update into multiple hop-level transmissions. Across the final five-scenario matrix, DRR-RAFO achieves 1.0000 original-packet delivery, compared with 0.6000 for Nominal, 0.8333 for LQ-route, 0.8333 for LQ-PS, and 0.7733 for Rand-RAFO. It matches Fixed guard reliability while reducing mean guard overhead from 0.160 s to 0.055 s and increasing goodput from 1694.2 bps to 2050.4 bps. The claim is bounded to native route/no-path delivery and delay-risk tradeoffs exposed by the external-schedule interface.

## I. Introduction

Peer-mobile UUV networks often exchange relay updates while vehicles move and the acoustic channel changes slowly but unevenly. A schedule based only on nominal propagation delay can underestimate receiver-side arrival overlap and can choose a direct path that is no longer available under mismatch. A link-quality route selector helps, but it does not by itself decide how route choice, slot order, spatial reuse, and guard allocation should be coupled inside one frame.

This work treats relay-update scheduling as a directed residual-risk frame organization problem. The residual risk is directed because the relevant uncertainty is not only the magnitude of a delay error, but also the order in which two packets arrive at a receiver. DRR-RAFO uses this structure to decide when to relay, when to reuse slots, and how much guard is justified.

The contributions are threefold. First, the paper defines a directed residual-risk guard view for peer-mobile relay updates. Second, it introduces DRR-RAFO, a frame organization method coupling route, order, reuse, and guard decisions before current packet outcomes are observed. Third, it evaluates the method with original-packet delivery under native packet-event execution and separates it from link-quality routing, propagation-aware slotting, single-proxy residual ablations, randomized candidate organization, and fixed-guard conservatism.

## II. Related Work

Scheduled underwater MAC protocols reduce acoustic contention by organizing transmissions around long propagation delays. AUV-assisted and formation scheduling methods further exploit predictable movement, collection routes, or formation structure. Packet-level and propagation-aware slot scheduling studies show that slot size and packet order strongly affect delay and throughput when propagation delay is large.

Uncertainty-aware scheduled MAC designs motivate the need to reserve guard time against model mismatch. Channel-aware routing and relay-selection protocols improve next-hop choice using link quality, energy, pressure, geographic progress, or cooperative forwarding. These studies motivate the baselines used in this evaluation. In contrast, DRR-RAFO treats peer-mobile relay updates as a directed residual-risk-aware frame organization problem, where route choice, slot order, reuse, and guard allocation are coupled before current packet outcomes are observed.

## III. System Model and Residual-Risk Guard

The network contains peer-mobile UUV nodes exchanging update packets over acoustic links. A frame consists of scheduled slots. A packet may use a direct path or a relay path, so one original update can generate one or more hop-level transmissions. The schedule is fixed before frame execution.

For two packets approaching a receiver, the nominal arrival interval is corrected by a directed residual term. A guard that is sufficient for one ordering may be insufficient for the reverse ordering. This asymmetry is central to DRR-RAFO: the scheduler considers whether changing route or order reduces the residual tail that must be protected.

## IV. DRR-RAFO Frame Organization

DRR-RAFO evaluates candidate routes, slot orders, reuse groups, and guard allocations jointly. It favors relay paths when a direct route is exposed to residual risk or route unavailability. It avoids relying on a large uniform guard for every slot, because fixed guard improves reliability by increasing frame length even when risk is localized.

The method differs from link-quality route selection because link quality only decides which path appears available. It differs from propagation-aware slotting because nominal propagation separation does not represent directed residual tails. It differs from randomized candidate organization because candidate routes and guard budget alone do not determine which combinations are safe.

## V. Native Packet-Event Evaluation Setup

We evaluate DRR-RAFO under a native packet-event execution model. The schedule is generated before execution and then submitted to the same external-schedule packet interface for all methods. The scenarios are aligned benign, seasonal mismatch, spatial mismatch, compound mismatch, and heavy-tail stress. The methods are Nominal, Fixed guard, LQ-route, LQ-PS, Tail-only, Cov-only, Rand-RAFO, and Full DRR-RAFO.

Original-packet delivery is used as the primary metric because relay routes may expand one original packet into multiple hop-level attempts. A packet is counted as delivered only when all required hops for the original update are received. Hop-level PDR is retained as an auxiliary metric.

## VI. Evaluation

### A. Baselines and Metrics

The baseline set answers six questions: whether direct nominal scheduling is sufficient; whether fixed guard explains reliability; whether link-quality route choice is enough; whether propagation-aware slotting closes the gap; whether single residual proxies are sufficient; and whether a randomized organization using similar candidates can match directed residual-risk optimization.

### B. Original-Packet Delivery

DRR-RAFO reaches 1.0000 original-packet delivery over the final matrix. Nominal reaches 0.6000, showing that direct nominal scheduling is fragile under mismatch. LQ-route improves to 0.8333, and LQ-PS reaches 0.8333, but neither closes the gap. Tail-only and Cov-only reach 0.9267 and 0.9000, indicating that a single residual proxy captures only part of the risk structure.

### C. Route Quality versus Directed Residual Risk

The difference between LQ-route, LQ-PS, and DRR-RAFO shows that route availability is necessary but not sufficient. LQ-route reduces route-failed originals from 4.80 per run to 2.00, while DRR-RAFO reduces the same metric to 0.00.

### D. Propagation-Aware Slotting versus DRR-RAFO

LQ-PS adds nominal propagation-aware slot sizing to the link-quality route baseline. Its delivery ratio of 0.8333 supports the view that propagation-aware slotting helps frame efficiency but does not replace directed residual-risk coupling.

### E. Guard, Frame Length, and Goodput Tradeoff

Fixed guard achieves 1.0000 delivery, but with 0.160 s mean guard overhead and 5.072 s mean frame length. DRR-RAFO also achieves 1.0000 delivery, with 0.055 s guard overhead and 4.190 s frame length. This is the intended reliability-efficiency tradeoff.

### F. Residual-Risk Intensity Sensitivity

The residual-risk sweep varies the mismatch intensity in the compound scenario. When residual risk is weak, the methods naturally converge because direct paths are less exposed. As the intensity increases, route and residual-risk decisions become more important, and DRR-RAFO keeps delivery high without moving to a large fixed guard.

### G. Traffic Load Sensitivity

The traffic-load sweep varies offered original packets per frame. Higher load increases pressure on frame organization because the scheduler must place more hop-level transmissions within the same acoustic setting. DRR-RAFO preserves a stronger balance between delivery and frame efficiency than direct, fixed, and link-quality-only alternatives.

### H. Runtime

The measured runtime remains small relative to the frame-organization timescale. The randomized and full methods use the same native execution interface, so runtime differences reflect scheduling and route organization complexity rather than a different packet-event model.

### I. Limitations

The current native event interface does not expose timing-collision, same-receiver collision, or half-duplex subclasses for external schedules. Therefore, native packet results are used to support route/no-path delivery and delay-risk tradeoff claims, while the timing-risk mechanism is supported by the analytical model and controlled schedule-generation evidence.

## VII. Conclusion

DRR-RAFO addresses peer-mobile UUV relay updates by coupling route choice, slot order, reuse, and guard allocation under directed residual risk. The final evaluation shows that the gain is not explained by link-quality routing alone, not closed by propagation-aware slotting alone, and not reproduced by randomized candidate organization. Compared with fixed guard, DRR-RAFO keeps reliability while reducing guard and improving goodput. These results support DRR-RAFO as a frame-organization method for residual-risk-sensitive underwater relay updates.
