# Test report

## Build

Command:

```bash
cmake --build build-vs --config Release
```

Result: passed.

## Parser positive test

Command:

```bash
build-vs/bin/Release/ns3_factory_demo.exe examples/external_schedule/external_schedule_demo_scene.json
```

Result: passed. The schedule loaded with `frames=2` and `packets=4`.

## Parser negative test

Temporary bad schedule:

```json
{"frames":[]}
```

Result: failed as expected with:

```text
Missing or invalid string field `schedule_id` in external schedule
```

## Event execution smoke test

External schedule demo emitted:

| event | count |
|---|---:|
| scheduler_plan | 2 |
| slot_admit | 4 |
| tx | 4 |
| rx | 4 |

Required fields confirmed in RX event: `packet_id`, `scheduler_name`, `frame_id`, `slot_id`, `guard_used`, `risk_score`, `failure_reason`, `delay_s`.

## Backward compatibility smoke test

Command:

```bash
build-vs/bin/Release/ns3_factory_demo.exe examples/external_schedule/backward_compat_no_mac_scene.json
```

Result: passed.

Observed old no_mac event counts:

| event | count |
|---|---:|
| tx | 8 |
| rx | 8 |
