# Theory Restructuring Report

The final manuscript uses one optimization chain.

1. **P0:** minimize the direct all-member broadcast frame over cyclic order, starts, and frame length under per-transition chance constraints.
2. **Transition physics:** `Y_ij` is the maximum of every common-receiver window-separation term, the next-transmitter half-duplex term, and the hardware minimum.
3. **P1:** empirical or Gaussian upper-tail estimation converts each chance constraint into one directed edge cost.
4. **Fixed-order result:** summing adjacent inequalities eliminates starts; the attainable lower bound is the cyclic edge-cost sum.
5. **P2:** minimizing that sum over cyclic permutations gives an ATSP and jointly determines the order and variable intervals.

The control stage is included in the actual continuous cycle, adjacent-cycle settlement, and all time-normalized metrics. Sparse-history fallback is the maximum of the deterministic edge and pooled upper tail plus margin. It is described as protective behavior and evaluated dynamically.

The final theory contains no route, relay, node-election, packet-priority, or spatial-reuse decision variable.
