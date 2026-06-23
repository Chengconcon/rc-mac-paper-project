# Link-level baseline repair report

## Diagnosis

The previous packet matrix builder mapped `link_level_guard` to the replay scheme `link_level`, but `run_ns3_replay_scheduler_comparison.py` did not include `link_level` in `SCHEMES`. The builder therefore could not find cycle-level metrics for that baseline. Packet outcomes fell back to residual-only defaults, while frame length, guard overhead, utilization, and runtime aggregates became missing or NaN.

## Repair

`link_level` has been added to `SCHEMES`, and `experiments/rc_mac_closed_loop/results/ns3_replay_scheduler_comparison/cycle_metrics.csv` was regenerated. The regenerated manifest reports `cycle_metrics=20160`, including 3360 `link_level` cycle rows.

## Before and after evidence

| source | link-level rows | frame/guard/util status |
|---|---:|---|
| previous packet summary | 5 scenario summaries | `link_level_guard` summaries existed, but metric values inherited missing cycle fields |
| regenerated replay cycle metrics | 6 grouped summaries | `link_level` frame length, guard overhead, utilization, delay, and compute time are present |

Representative regenerated link-level full-scheduler rows:

| case | topology | frame length mean (s) | guard overhead mean (s) | channel utilization | mean packet delay (s) |
|---|---|---:|---:|---:|---:|
| VAL-01 | mesh | 14.811078505642858 | 0.23185670428571414 | 0.48679778582716027 | 8.146271749532144 |
| VAL-02 | mesh | 14.810557389314287 | 0.22838259542857137 | 0.4868149116008186 | 8.145806564122859 |
| VAL-03 | mesh | 14.810696993457144 | 0.22931328971428563 | 0.4868103228753918 | 8.14588334640143 |
| VAL-04 | local_cluster | 15.866468017735716 | 0.2314534515714284 | 0.4868758581129146 | 8.726557409754644 |
| VAL-05 | chain | 13.754864779657144 | 0.22676519771428552 | 0.4867368993687614 | 7.56517562881143 |
| VAL-06 | chain | 13.755029759428572 | 0.22786506285714364 | 0.4867310653558569 | 7.565266367685715 |

## Remaining boundary

This repair fixes the replay-derived link-level baseline. It does not by itself make link-level residual guard a native NS3Factory MAC scheduler; native integration still requires a C++ scheduler API and protocol registration.
