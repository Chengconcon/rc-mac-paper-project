# Native complete quality gate report

| gate | status |
|---|---|
| native_ns3_scheduler_status | not_integrated |
| packet_level_eval_status | partial |
| figure_quality_status | manuscript_ready |
| manuscript_status | native_packet_eval_integrated |
| backport_status | documented |

Executed native NS3Factory runs: 18

Unsupported native scheduler records: 36

Failed native runs: 0

Blockers:

- DRR-RAFO and residual-aware variants are not registered in NS3Factory BuildMacScheduler.

Decision: this round is a native built-in MAC subset plus a concrete backport
plan. It is not a complete native DRR-RAFO integration and should not be
presented as such.
