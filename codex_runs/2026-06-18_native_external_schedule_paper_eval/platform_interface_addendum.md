# Platform interface addendum

## External schedule demo

Command:

```powershell
D:\Desktop\NS3_Factory\build-vs\bin\Release\ns3_factory_demo.exe examples\external_schedule\external_schedule_demo_scene.json
```

Result: passed.

Observed events:

| event_type | count |
|---|---:|
| scheduler_plan | 2 |
| slot_admit | 4 |
| tx | 4 |
| rx | 4 |

The existing demo still confirms that `external_schedule` enters the native packet event loop and emits packet IDs, frame IDs, slot IDs, RX delay, and schedule metadata.

## External conflict demo

Files:

- `examples/external_schedule/external_schedule_conflict_demo_scene.json`
- `examples/external_schedule/external_schedule_conflict_demo_schedule.json`

Command:

```powershell
D:\Desktop\NS3_Factory\build-vs\bin\Release\ns3_factory_demo.exe examples\external_schedule\external_schedule_conflict_demo_scene.json
```

Result: passed.

Observed events:

| event_type | count |
|---|---:|
| scheduler_plan | 1 |
| slot_admit | 2 |
| tx | 1 |
| rx | 1 |
| route_drop | 1 |

Observed non-success reason:

```text
packet_id = conflict_p_0001_hop0
event_type = route_drop
failure_reason = no_path
reason = no_route
```

The current platform does not classify timing overlap, same-receiver collision, or half-duplex conflict for external schedules. The conflict smoke therefore uses a native no-path route failure as the minimally reliable non-success event. This event field is usable for the paper matrix as `route_drops`; timing-collision subclasses remain unavailable and are reported as zero rather than inferred.

## TDMA backward smoke

File:

- `examples/external_schedule/tdma_backward_smoke_scene.json`

Command:

```powershell
D:\Desktop\NS3_Factory\build-vs\bin\Release\ns3_factory_demo.exe examples\external_schedule\tdma_backward_smoke_scene.json
```

Result: passed.

Observed events:

| event_type | count |
|---|---:|
| mac_wait_slot | 6 |
| tx | 4 |
| rx | 4 |

TDMA remains executable after the external schedule platform branch.

## Interface status

```text
external schedule demo still passes = yes
conflict demo result = passed with native route_drop/no_path
drop/failure reason observed = no_path
event field usable for paper matrix = yes
TDMA backward smoke = passed
```
