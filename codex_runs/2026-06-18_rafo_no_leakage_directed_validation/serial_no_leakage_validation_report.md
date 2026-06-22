# Serial No-Leakage Validation Report

The AB-MAC-consistent serial setting uses a complete conflict graph, one transmission per slot, fixed opportunity set, and planning from history-derived directed risk.

Fixed-order guard optimization remains effective: `Serial-RCGuard-Full` mean collision `0.0038` is below `Serial-FixedGuard` `0.0120` and `Serial-Nominal` `0.0971`.

Directed ordering provides an additional planning lever. In this run it reduces frame length and directed planned risk relative to fixed order, but realized collision is slightly higher than fixed-order RCGuard. This means the defensible claim is that directed risk can influence serial ordering and delay-risk tradeoff, while oracle-level realized ordering remains an upper bound.

Oracle gap: `Serial-OracleOrder-UpperBound` collision `0.0000` and frame length `0.2428` s. This upper bound uses current realized residual and is excluded from implementable planner claims.
