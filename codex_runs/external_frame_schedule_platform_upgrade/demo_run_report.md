# Demo run report

Command:

```bash
build-vs/bin/Release/ns3_factory_demo.exe examples/external_schedule/external_schedule_demo_scene.json
```

Return code: `0`

Output files:

- `results/external_schedule_demo/external_schedule_demo_summary.csv`
- `results/external_schedule_demo/external_schedule_demo_summary_events.json`
- `results/external_schedule_demo/external_schedule_demo_summary_rays.json`

Observed event counts:

| event | count |
|---|---:|
| scheduler_plan | 2 |
| slot_admit | 4 |
| tx | 4 |
| rx | 4 |
| drop | 0 |

Mean RX delay: `0.133333 s`

Example event fields observed:

```text
eventCode=rx
packet_id=p_0001
frame_id=frame_0001
slot_id=slot_0001
scheduler_name=TDMA-like External Schedule
failure_reason=success
channel_model=simple
guard_used=0.04
risk_score=0.001
```
