# External Baseline Fidelity

| Label | Fidelity decision | Shared RDVS artifacts |
|---|---|---|
| Aloha | Full unslotted contention abstraction for the common periodic-broadcast load. | None |
| Fixed-TDMA | Full fixed-order equal-slot reference. | None |
| AST-TDMA scheduling core | Core timing rule only: fixed order and predecessor-triggered deterministic variable intervals. The original packet-error trigger-chain protocol is not reproduced. | None |
| AB-MAC scheduling core | Core geometry-driven order and deterministic variable-slot scheduler. The original improved GA, rotating controller, and packet-level control-loss recovery are not reproduced. | None |
| RDVS-MAC | Full proposed residual-differential interval and order implementation. | Not applicable |

The terms ``AST-TDMA scheduling core'' and ``AB-MAC scheduling core'' are mandatory in formal tables and first mentions. Internal Gaussian, marginal, and deterministic estimators are confined to ablation and are not external MAC protocols. NSPP is excluded because its sensor-to-sink transaction and optimizer cannot be transferred to direct all-member broadcast without changing the protocol.
