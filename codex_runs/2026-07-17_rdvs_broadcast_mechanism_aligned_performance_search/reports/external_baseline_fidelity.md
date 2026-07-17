# External Baseline Fidelity

| Label | Implemented mechanism | Information unavailable to it | Fidelity boundary |
|---|---|---|---|
| Aloha | Unslotted contention with calibration-only native backoff selection. | Schedule, geometry order, residual reports. | Complete contention abstraction under the common packet process. |
| Fixed-TDMA | Fixed node-ID order and one equal deterministic slot. | Residual history and adaptive intervals. | Complete fixed reference for this transaction. |
| AST-TDMA scheduling core | Fixed order and predecessor-triggered deterministic variable slots. | RDVS residual history and empirical costs. | Original packet-error trigger chain and recovery are not reproduced. |
| AB-MAC scheduling core | Bellhop/geometry deterministic intervals and deterministic candidate order. | RDVS residual samples and empirical costs. | Rotating controller, improved GA, and packet-loss recovery are not reproduced. |
| NSPP-style Gaussian scheduler | Same receiver-window transition and control budget as RDVS, with Gaussian upper-tail costs and equal calibration budget. | Empirical quantile costs. | Gaussian robust idea is adapted to all-member broadcast; this is not full NSPP-MAC. |
| RDVS-MAC | Aligned empirical transition samples and upper-quantile variable slots. | Current-cycle truth. | Only prior observable history is used. |

Every method uses the same generation times, packet size, simulation duration, WOA--Bellhop truth, SINR/PER evaluator, and latest-state replacement rule. Scheduling-core labels are mandatory because the full control/recovery state machines of the source protocols are not implemented.
