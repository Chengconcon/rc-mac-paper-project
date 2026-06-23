# External scheduler implementation report

Code path:

1. `src/config/config_loader.cpp` parses `external_schedule` into `MacProtocolType::kExternalSchedule`.
2. `src/protocol/mac_scheduler.cpp` creates `ExternalScheduleScheduler`.
3. `src/main.cpp` calls `ResolveExternalScheduleConfig` and `LoadExternalSchedule`.
4. The simulation loop emits `scheduler_plan` at frame start.
5. The loop emits `slot_admit` for each due scheduled packet.
6. The due packet is converted into `PendingPacket`.
7. The existing `attempt_transmit_packets` path performs route lookup, MAC evaluation, propagation/channel evaluation, TX/RX/drop logging, and relay/drop handling.

Important boundary:

- `ExternalScheduleScheduler` does not solve DRR-RAFO, tail-only, covariance-only, or fixed-guard objectives.
- The schedule file owns all scheduling decisions.
- The platform owns native execution and packet event logging.
