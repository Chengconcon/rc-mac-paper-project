# Native external same-scenario fairness report

All scheduler rows in the native matrix share the following controls:

| control | status |
|---|---|
| same scenario | yes, keyed by `scenario_name` |
| same topology | yes, each scheduler in a scenario uses the same scene topology and node positions |
| same channel model | yes, all runs use the same simple propagation model within a scenario |
| same packet IDs or offered workload | yes, workloads are generated from the same original packet set; multi-hop schedules expand into per-hop packet IDs with `original_packet_id` retained |
| same external_schedule format | yes |
| same platform event loop | yes, all run through `ns3_factory_demo.exe` external schedule execution |
| same extraction rule | yes, all use `extract_external_schedule_native_events.py` |
| same no-leakage rule | yes, schedule files are fixed before platform execution |

Schedulers are allowed to choose route/order/guard/reuse differently because those are the scheduling decisions under test. The offered original packet workload remains shared.

## Why AB-MAC / AS-MAC are not direct baselines

AB-MAC and AS-MAC have different native assumptions, control messages, AUV roles, and topology models. This run compares same-scenario paper schedulers inside one external-schedule execution interface. It does not reproduce the original AB-MAC or AS-MAC protocols and must not be described as direct superiority over them.
