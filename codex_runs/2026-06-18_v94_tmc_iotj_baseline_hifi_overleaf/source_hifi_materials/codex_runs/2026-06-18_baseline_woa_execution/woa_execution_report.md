# WOA Execution Report

Execution mode: `timing_replay_only`.
Timing replay only: `True`.
Full matrix completed: `False`.
Packet outcome available: `False`.

Availability:

- woa_netcdf: available=True, recorded=3
- annual_fields: available=False, recorded=0
- seasonal_fields: available=False, recorded=0
- monthly_fields: available=True, recorded=30
- grid_metadata: available=True, recorded=6
- bellhop_arrivals: available=True, recorded=40
- transmission_loss: available=True, recorded=40
- ns3_packet_outcomes: available=False, recorded=0
- packet_events: available=True, recorded=40
- existing_timing_replay_samples: available=True, recorded=1

Key full-scheduler timing replay averages:

| Scheme | Collision (%) | Delay (s) | Frame (s) | Use |
|---|---:|---:|---:|---|
| Nominal | 2.757 | 8.0059 | 14.4558 | timing replay only |
| Fixed | 0.000 | 8.1757 | 14.8649 | timing replay only |
| Link-level | 0.001 | 8.0492 | 14.6348 | timing replay only |
| Gaussian-2sigma | 0.006 | 7.7784 | 14.1422 | timing replay only |
| Full RC-MAC | 0.013 | 7.6086 | 13.8333 | timing replay only |

Can enter main manuscript: residual characteristics, timing-collision matrix, frame/delay timing metrics with timing-replay-only qualifier.
Supplement only or blocked: packet outcome, throughput, packet failure, modem-level robustness, and complete WOA matrix claims.
