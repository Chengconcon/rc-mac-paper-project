# Quality Gate Report

| check | status |
| --- | --- |
| packet-level event extraction | completed for audit trace (678 native rows) and scheduler replay (235200 rows) |
| packet_outcome_matrix.csv | generated (150 rows) |
| at least 5 scenarios | True |
| at least 6 schedulers | True |
| PDR / delay / drop / utilization / runtime | present |
| same-scenario fairness report | present |
| main figures | present |
| v3 manuscript | present |
| remaining packet-level evidence gap | native NS-3 DRR-RAFO packet success is unavailable |
| ready for human author review | yes, with boundary note |

packet_level_eval_status = partial
figure_quality_status = manuscript_ready
manuscript_status = packet_eval_integrated

The status is `partial` rather than `complete` because native NS-3 packet outcomes exist only as audit traces, while the full scheduler comparison is a packet-attempt replay over WOA/Bellhop/NS-3 residual traces.
