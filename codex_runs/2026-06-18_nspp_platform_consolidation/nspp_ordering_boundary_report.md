# NSPP Ordering Boundary Report

## Optimizer Boundary

The current NSPPChance optimizer is a `scipy.optimize.milp-backed fixed-order chance scheduler`, also described as a `linear chance-constrained timing optimizer with fixed nominal-delay order`. It optimizes transmission times and frame length after the order has been fixed by nominal delay. It is not a complete joint ordering MILP and must not be described as a full reproduction of NSPP-MAC.

## Bounded Order Search

A small baseline `NSPPChance-OrderSearch-eta093` was added. It evaluates a bounded set of nominal, reversed, adjacent-swap, and random local-perturbation orders, then selects the shortest fixed-order optimized frame.

| N | frame length mean (s) | empirical collision | order count | strategy |
|---:|---:|---:|---:|---|
| 16 | 7.2542 | 0.0674 | 28.0 | bounded_nominal_adjacent_random_order_search |
| 9 | 3.7056 | 0.0704 | 28.0 | bounded_nominal_adjacent_random_order_search |

The order-search baseline is suitable only as a small-scale boundary check for N<=16. Larger N should be treated as a separate combinatorial scheduling study.
