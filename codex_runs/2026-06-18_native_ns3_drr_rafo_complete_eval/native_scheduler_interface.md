# Native scheduler interface

The target native integration should add a schedule-producing adapter, not a
post-hoc replay scorer:

```text
NativeSchedulerAdapter.plan_frame(
    scenario_id,
    frame_start_s,
    ready_packets,
    pair_residual_history,
    mobility_state,
    link_quality_state,
    route_state
) -> FrameSchedule
```

`FrameSchedule` should contain explicit slots, guard intervals, relay decisions,
packet admission decisions, and a scheduler trace id. NS3Factory would then
consume the schedule inside the packet event loop before each transmission
attempt. The current binary cannot consume such a schedule; `MacTransmitRequest`
contains only local ready-node and peer information, and `BuildMacScheduler`
registers only `aloha`, `csma`, `tdma`, `polling`, and `no_mac`.

Minimum C++ backport points:

1. Add `drr_rafo` to `MacProtocolType`, schema enum, parser, and `MacProtocolName`.
2. Add a residual/risk state container owned by the simulation loop.
3. Add `FrameSchedule` and `NativeSchedulerAdapter` types in `protocol/`.
4. Call `plan_frame` before `MacScheduler::Evaluate` when a new frame opens.
5. Emit scheduler decision events with frame id, slot id, guard, risk score,
   relay id, and reason fields.
6. Add replay-compatibility tests proving that native event-loop decisions do
   not read future residuals.
