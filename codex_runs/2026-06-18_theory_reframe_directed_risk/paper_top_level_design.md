# Paper Top-Level Design

## Title Direction

Possible title:

```text
Directed Residual-Risk-Aware Frame Organization for Peer-Mobile UUV Relay Updates
```

The title should foreground the scenario and the mathematical object. It should avoid making "residual polarization" the headline term.

## I. Introduction

Core movement:

1. Underwater UUV MAC is shifting from fixed sensing collection toward peer-mobile relay update.
2. Existing scheduled underwater MAC work often exploits a structural property of a specific network form.
3. Peer-mobile UUV relay updates introduce receiver-side delay uncertainty and candidate relay opportunities with similar nominal cost.
4. The missing object is directed residual-risk structure in receiver-side arrivals.
5. This paper derives a pairwise chance-constrained model and introduces RAFO as a causal solver.

Contribution summary should use three contributions:

- receiver-side stochastic arrival model;
- directed residual-risk margin / anisotropy proposition;
- RAFO as a causal residual-risk-aware frame organization solver.

## II. Related Work

Suggested subsections:

1. Scheduled underwater MAC and propagation-delay-aware TDMA.
2. Chain-like multi-hop delay decomposition and AS-MAC-like schedule optimization.
3. Fully connected single-hop TDMA and AB-MAC-like geometric slot tightening.
4. Robust / uncertainty-aware scheduling and spatial reuse.
5. Cross-layer localization-MAC interfaces.

Positioning table:

| Work type | Typical network form | Structural proposition | Optimization target |
| --- | --- | --- | --- |
| Chain-like multi-hop MAC, AS-MAC-like | chain-like relay network | end-to-end forwarding delay decomposition | multi-hop transmission schedule / end-to-end delay |
| Fully connected single-hop TDMA, AB-MAC-like | fully connected single-hop broadcast network | geometric / triangle-inequality slot tightening | serial broadcast frame length |
| This work | peer-mobile UUV multi-candidate relay update | directed residual-risk anisotropy in receiver-side arrivals | route/order/reuse/guard frame organization |

The text should explicitly state:

```text
Existing underwater TDMA optimizations often exploit a structural property of a specific network form.
```

## III. System Model and Problem Formulation

Include:

- acoustic-mismatch-aware peer-mobile relay update scenario;
- causal information set \(\mathcal F_k\);
- receiver-side random arrival interval;
- opportunity conflict graph;
- directed residual-risk operator;
- chance-constrained online frame organization problem.

This section should make the problem appear inevitable before RAFO is introduced.

## IV. RAFO Solver

Include:

- causal residual-risk estimation;
- candidate opportunity generation;
- conflict graph;
- candidate frame generation;
- risk-calibrated guard;
- objective evaluation;
- complexity / implementation note;
- no-leakage property.

RAFO should be introduced as an implementable solver:

```text
RAFO approximates the chance-constrained combinatorial frame organization problem.
```

## V. Theoretical Properties / Propositions

Include P1-P5:

- differential residual determines receiver-side guard;
- residual-delay compatibility reduces compact scheduling risk;
- differential residual tail asymmetry creates ordering gain;
- residual-risk reduction can justify nominally longer relay opportunity;
- residual-risk isotropy leads to natural degeneration.

Optionally include finite-sample empirical quantile guard as a lemma or discussion note.

If space is tight, III and V can be partially merged: the derivation appears in III, while V states the propositions and connects them to evaluation design.

## VI. Evaluation

Structure evaluation by proposition:

1. No-leakage causal planning check.
2. Risk-calibrated guard validation.
3. Degeneration under uniform residual field.
4. False-short-route and mixed-relay route selection.
5. Directed-vs-undirected risk ablation with worsening case visible.
6. WOA-derived supplementary sanity check.

Avoid presenting experiments as a collection of positive effects. Each figure should map to a theoretical implication.

## VII. Discussion

Discuss:

- conditional effectiveness;
- finite-sample residual estimation;
- graph reuse boundary;
- pair-type label boundary;
- localization-MAC interface;
- WOA-derived evidence boundary;
- future sea-trial or packet-level NS-3 extension.

## VIII. Conclusion

Restate that the paper identifies and exploits directed residual-risk anisotropy in receiver-side arrivals for peer-mobile UUV relay updates. Conclude with bounded claims rather than universal protocol superiority.
