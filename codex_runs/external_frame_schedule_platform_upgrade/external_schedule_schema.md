# External schedule schema

The platform accepts a generic JSON schedule referenced by scene node MAC config:

```json
{
  "mac": {
    "protocol": "external_schedule",
    "external_schedule_file": "examples/external_schedule/external_schedule_demo_schedule.json",
    "strict_schedule": true,
    "emit_scheduler_events": true
  }
}
```

Supported schedule fields:

| field | level | required | notes |
|---|---|---|---|
| `schedule_id` | root | yes | Emitted in every schedule-derived event |
| `scheduler_name` | root | no | Descriptive external scheduler name |
| `frames[].frame_id` | frame | yes | Emitted in `scheduler_plan`, TX/RX/drop, and slot events |
| `frames[].frame_start_time` | frame | yes | Seconds |
| `frames[].frame_duration` | frame | no | Seconds |
| `slots[].slot_id` | slot | yes | Emitted in packet events |
| `slots[].start_time` | slot | yes | Relative to `frame_start_time` |
| `slots[].duration` | slot | no | Seconds |
| `slots[].guard_before` / `guard_after` | slot | no | Added to scheduled packet start and metadata |
| `slots[].reuse_group` | slot | no | Metadata only |
| `packets[].packet_id` | packet | yes | Primary packet identity for paper aggregation |
| `packets[].flow_id` | packet | no | Flow identity |
| `packets[].src`, `dst`, `tx_node`, `rx_node` | packet | yes | Supports `node_0` or numeric ids |
| `packets[].packet_size_bytes` | packet | no | Defaults to 128 |
| `packets[].metadata.risk_score` | packet | no | Metadata only; not interpreted by platform |
| `packets[].metadata.guard_used` | packet | no | Metadata only |
| `packets[].metadata.route_choice` | packet | no | Metadata only |

The platform does not implement DRR-RAFO objectives. It only executes supplied packets through the native route, MAC, channel, and event logging path.
