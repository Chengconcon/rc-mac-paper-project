# NS3 Scheduler Comparison Audit

Questions from the prompt:

1. same-frame fixed candidate frame? The code fixes the candidate/conflict-pair evaluation path by leaving `scheduler_factor=1.0`. Reported frame length can still vary with guard overhead, so the stricter description is fixed candidate/conflict evaluation rather than fixed final frame length.
2. full-scheduler different feasible frame? Yes at the timing model level. `scheduler_factor` is scheme-dependent in `full_scheduler`, so frame length and delay differ by scheme.
3. timing-collision recalculated in both modes? Yes. `run_ns3_replay_scheduler_comparison.py` calls `evaluate_closed_loop` for each `(scheme, comparison)` pair.
4. same-frame collision result reused? No. The identical collision values come from deterministic recomputation with the same residual compression and guard checks.
5. why identical reasonable? In `utils_metrics.evaluate_closed_loop`, collision checks are completed before `scheduler_factor` changes frame length. The collision metric is guard adequacy under the same conflict checks; full scheduler changes frame length, update interval, utilization, and delay.
6. bug fixed? No code fix was applied because this is a documented metric boundary, not stale CSV reuse. A future packet-level scheduler should recompute receiver arrival separation after actual slot times are selected.

Observed averages from `summary.csv`:

| Scheme | same collision | full collision | same frame | full frame | same delay | full delay |
|---|---:|---:|---:|---:|---:|---:|
| covariance_only | 0.00016369 | 0.00016369 | 14.4785 | 14.2617 | 7.9635 | 7.8442 |
| fixed_guard | 0.00000000 | 0.00000000 | 14.5758 | 14.8649 | 8.0167 | 8.1757 |
| full_rc_mac_max_tail | 0.00013393 | 0.00013393 | 14.4838 | 13.8333 | 7.9664 | 7.6086 |
| nominal | 0.02757440 | 0.02757440 | 14.4558 | 14.4558 | 8.0059 | 8.0059 |
| tail_only | 0.00013393 | 0.00013393 | 14.4837 | 14.2669 | 7.9663 | 7.8471 |
