# Manuscript Structure Audit

| Layer | Final role | Evidence |
|---|---|---|
| Introduction | Periodic all-member state broadcast under uncertain acoustic arrival windows. | Motivates transaction-level reliability rather than receiver-copy throughput. |
| Related Work | Separates contention, deterministic scheduling, robust Gaussian scheduling, and empirical residual calibration. | 38-source bibliography audit. |
| System Model | Defines source transaction, receiver window, half-duplex transition, control-protected wrap, AoI and all-member objective. | Unit tests and control-wrap report. |
| Method | Forms causal transition samples and empirical upper-quantile variable slots on a given cyclic candidate order. | Fig. 2 and causal supplement. |
| Experiments | Three-stage calibration/freeze/evaluation with external baselines and mechanism gates. | Fig. 2-5, supplementary severity/load/PHY/runtime. |
| Claims | Reliability-oriented, distribution-assumption-relaxed slot calibration. | Fig. 3-5 and claims-boundary report. |

Common-mode cancellation and directed order optimization are removed from the contribution chain because Fig. 5 does not support material gains.
