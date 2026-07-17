# Metric Definitions and Fairness Contract

The main experiment uses source transactions rather than delivered receiver copies.

| Metric | Frozen definition |
|---|---|
| Per-reception PDR | Successful intended receptions divided by all intended reception copies for attempted source packets. |
| Scheduling-conflict rate | Intended receptions whose receive window overlaps another transmission, or whose receiver is half duplex, divided by all intended reception copies. Capture does not erase the scheduling conflict. |
| All-member success | One attempted source packet succeeds only if all other N-1 nodes receive that generation. |
| All-member throughput | Successful all-member source packets divided by elapsed time and N. This is the main throughput. |
| Receiver-copy throughput | Successful reception copies divided by elapsed time and N. It is supplementary because it scales one broadcast by N-1. |
| Average AoI | Time integral of age over every ordered source-receiver pair and the full evaluation horizon. Failed or never-updated pairs remain in the average. A reset uses the actual generation-to-reception delay. |

The evaluator also records generated packets, attempted packets, replaced unsent states, failure causes, frame length, control duration, residual observability, and receiver-copy goodput. The implementation is covered by tests for all-member counting, failed-pair AoI, periodic replacement, adjacent-cycle settlement, and half-duplex conflicts.
