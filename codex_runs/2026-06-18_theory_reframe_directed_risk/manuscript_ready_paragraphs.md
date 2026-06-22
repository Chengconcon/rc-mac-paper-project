# Manuscript-Ready Paragraphs

## 1. Introduction Motivation

Peer-mobile UUV teams increasingly rely on periodic acoustic updates rather than static data collection. In such networks, each node may need to exchange navigation state, ranging updates, sensing packets, or task information through several feasible relay opportunities. These relay opportunities can have similar nominal propagation costs, but their receiver-side arrival uncertainty can differ substantially because recent sound-speed mismatch, node motion, first-arrival ambiguity, multipath, and modem timestamp variation leave different propagation residual traces on different links. A scheduled MAC that only compresses nominal slot timing can therefore select a route or order that is short in prediction but fragile at the receiver. This paper studies frame organization for this acoustic-mismatch-aware peer-mobile relay update scenario.

## 2. AB-MAC / AS-MAC Positioning

Existing underwater TDMA optimizations often exploit a structural property of a specific network form. Chain-like multi-hop MAC designs, including AS-MAC-like studies, can exploit forwarding-delay decomposition along a relay path. Fully connected single-hop TDMA designs, including AB-MAC-like studies, can exploit geometric or triangle-inequality relations to tighten serial broadcast slots. The network considered here has a different structure: a peer-mobile UUV team with multiple candidate relay opportunities and receiver-side residual uncertainty. The exploitable structure is directed residual-risk anisotropy in receiver-side arrivals. The comparison is therefore methodological rather than competitive; this paper does not claim reproduction of, or direct superiority over, the original AB-MAC or AS-MAC protocols.

## 3. Scenario Definition

At each update frame, the organizer observes a small peer-mobile UUV network with candidate transmission opportunities, traffic demands, nominal propagation-delay estimates, and a conflict graph. The candidate topology is neither a fixed chain nor a fully connected broadcast graph. Candidate relay opportunities may have close nominal delay costs, while their historical delay residuals exhibit different tail behavior, correlation, or asymmetric differential risk. The frame organizer uses only causal information available before the frame is planned and reserves current-frame realized residuals for post-schedule evaluation.

## 4. Receiver-Side Arrival Model

For a transmission opportunity \(e\), the receiver-side arrival interval in frame \(k\) is

```latex
\mathcal A_{e,k}
=
[
s_{e,k}+\hat{\tau}_{e,k}+r_{e,k},
s_{e,k}+\hat{\tau}_{e,k}+r_{e,k}+d_e
].
```

This interval makes receiver-side collision the primitive scheduling event. A nominally separated pair of transmitter-side slots can still overlap at the receiver when propagation residuals compress their arrivals. Consequently, frame organization must reason about differential residuals between conflicting opportunities, not only about individual link uncertainty.

## 5. Directed Residual-Risk Operator

For an ordered conflicting pair \(i\rightarrow j\), define the centered differential residual

```latex
\Delta r_{i\rightarrow j,k}
=
(r_{i,k}-\mu_{i,k})-(r_{j,k}-\mu_{j,k}).
```

The risk-calibrated temporal separation uses the conditional upper quantile of this ordered differential residual. When \(Q_{1-\epsilon}(\Delta r_{i\rightarrow j,k})\) differs from \(Q_{1-\epsilon}(\Delta r_{j\rightarrow i,k})\), the pair exhibits directed residual-risk anisotropy. The arrow denotes scheduling order. It is a statistical property of receiver-side arrival risk and not a physical acoustic polarization phenomenon.

## 6. Chance-Constrained Scheduling

If opportunity \(i\) is scheduled before opportunity \(j\), the receiver-side non-overlap condition is expressed as

```latex
s_{j,k}-s_{i,k}
\ge
d_i+(\hat{\tau}_{i,k}-\hat{\tau}_{j,k})
+g_{i\rightarrow j,k}^{(\epsilon)}.
```

The guard \(g_{i\rightarrow j,k}^{(\epsilon)}\) is estimated from the causal residual-history window. This chance-constrained pairwise separation links stochastic residual evidence to deterministic frame timing. It also explains why two schedules with the same nominal frame length can have different collision risk.

## 7. RAFO Solver Positioning

RAFO is introduced as a practical residual-risk-aware frame organizer. Given causal residual histories, candidate opportunities, traffic demand, a conflict graph, and objective weights, RAFO estimates a directed residual-risk matrix, generates candidate frames, assigns risk-calibrated guards, evaluates route/order/reuse/guard tradeoffs, and outputs the next-frame schedule. RAFO approximates the chance-constrained combinatorial frame organization problem; it is not presented as a globally optimal solver.

## 8. Contribution Paragraph

The paper makes three contributions. First, it formulates receiver-side stochastic arrival intervals for peer-mobile UUV relay updates and shows that collision risk is governed by pairwise differential residuals. Second, it derives directed residual-risk margins and identifies directed residual-risk anisotropy as a scheduling-relevant structure that can affect link order and relay-opportunity selection. Third, it develops RAFO, a causal practical solver that jointly selects relay opportunities, slot order, reusable slot grouping, and risk-calibrated guards using only historical residual evidence.

## 9. Claim Boundary Paragraph

The proposed method is not claimed to be universally beneficial. Its scheduling gain is expected when candidate opportunities exhibit heterogeneous, directed, or asymmetric residual-risk structure. Under nearly isotropic residual-risk fields, the method should naturally degenerate toward nominal or guard-oriented scheduling. WOA-derived stress experiments are treated as supplementary pipeline evidence, oracle results are treated as non-implementable references, and pair-type labels are treated as explanatory descriptors or heuristic tie-breakers rather than independently proven performance drivers.
