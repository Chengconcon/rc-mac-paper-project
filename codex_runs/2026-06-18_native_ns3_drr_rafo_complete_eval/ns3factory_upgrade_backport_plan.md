# NS3Factory upgrade backport plan

Target: make DRR-RAFO a real native NS3Factory MAC scheduler.

1. Schema and config
   - Add `drr_rafo` to `schemas/scene.schema.json`.
   - Add parser support in `src/config/config_loader.cpp`.
   - Add `MacProtocolType::kDrrRafo` in `include/ns3_factory/config/scene_config.h`.

2. Scheduler API
   - Add `FrameSchedule`, `ScheduledPacket`, `GuardDecision`, and
     `SchedulerTraceRecord` structures.
   - Add `NativeSchedulerAdapter.plan_frame(...) -> FrameSchedule`.
   - Persist pair residual history and link-quality state in the simulation
     loop, not in a post-processing script.

3. Event-loop integration
   - At frame boundaries, call `plan_frame` with only historical state.
   - Convert the returned slot into `MacTransmitDecision`.
   - Emit `scheduler_plan`, `slot_admit`, `slot_defer`, and `risk_guard`
     events to `_events.json`.

4. Tests
   - Unit-test schema parsing.
   - Unit-test no-future-residual access.
   - Compare native DRR-RAFO decisions against the replay adapter on a fixed
     trace for deterministic equivalence.
   - Add an end-to-end smoke scene with `mac.protocol=drr_rafo`.

5. Deliverable boundary
   - This repository now contains the adapter, native built-in subset evidence,
     and exact backport plan. The C++ NS3Factory project still needs the
     protocol implementation before `integrated_complete` can be claimed.
