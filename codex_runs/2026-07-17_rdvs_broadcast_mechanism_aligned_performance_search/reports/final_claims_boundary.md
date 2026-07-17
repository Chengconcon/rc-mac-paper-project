# Final Claims Boundary

## Supported Claims

1. RDVS-MAC forms receiver-window transition samples from prior observable directed residuals and assigns empirical upper-quantile variable slots without a Gaussian fit.
2. Calibration produces a reproducible reliability-oriented operating point under all-member throughput, full-pair AoI, scheduling-conflict, and PDR metrics.
3. Relative to deterministic AST-TDMA and AB-MAC scheduling cores, RDVS strongly suppresses timing conflicts in the tested late-multipath and persistent-NLOS conditions.
4. Causal history updates improve conflict, PDR, and transaction throughput after heavy-tail changes, while expanding the frame.

## Partially Supported Claims

1. Relative to the NSPP-style Gaussian scheduler, RDVS generally provides a larger conflict/PDR margin. The associated throughput and AoI depend on scale and residual mechanism.
2. Empirical quantiles relax the distribution assumption and preserve reliability, but their equal-reliability frame reduction is at most 1.00% in the tested mechanism conditions.
3. Candidate-order evaluation is mathematically valid and computationally reproducible, but its measured frame reduction is too small to constitute a separate contribution.

## Unsupported Claims

- Pointwise dominance on throughput or AoI.
- A material protocol-level gain from receiver-common cancellation.
- A standalone directed-order optimization contribution.
- A 3--5% or larger universal efficiency gain over Gaussian transition costs.
- An online adaptation guarantee beyond the tested observation and update model.

## Removed Claims

- Joint ATSP/order optimization as a headline novelty.
- Full reproduction of AST-TDMA, AB-MAC, or NSPP-MAC.
- Risk-constrained, chance-constrained, or finite-sample risk-guarantee language.
- Current-cycle residual availability in the main protocol.

## Application Boundaries

The result applies to periodic one-hop direct all-member broadcast with equal packet sizes, half-duplex nodes, available directed residual history, and a temporary schedule publisher. It does not establish performance for relaying, routing, spatial reuse, mixed priorities, sparse connectivity, or abrupt changes faster than the configured history can forget.
