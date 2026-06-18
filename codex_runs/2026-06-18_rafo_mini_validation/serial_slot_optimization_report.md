
# Serial Slot Optimization Report

The serial validation uses a complete conflict graph, one transmission per slot, fixed transmission order, and identical opportunities/residual histories for all schemes.

Average collision-delay outcome across the five residual scenarios:

| Scheme | Mean Collision Rate | Mean Delay (s) | Mean Guard (s) |
|---|---:|---:|---:|
| `Serial-Nominal` | 0.0983 | 1.0033 | 0.0000 |
| `Serial-FixedGuard` | 0.0131 | 1.0129 | 0.0120 |
| `Serial-GaussianGuard` | 0.0077 | 1.0146 | 0.0148 |
| `Serial-RCGuard-Tail` | 0.0054 | 1.0164 | 0.0157 |
| `Serial-RCGuard-Cov` | 0.0037 | 1.0182 | 0.0195 |
| `Serial-RCGuard-Full` | 0.0027 | 1.0192 | 0.0204 |


`Serial-RCGuard-Full` reduces mean timing collision rate by `79.4` percent relative to `Serial-FixedGuard`, at the cost of a larger residual-aware guard. This supports the narrow claim that residual-calibrated slot separation is effective in a full-conflict serial frame.
