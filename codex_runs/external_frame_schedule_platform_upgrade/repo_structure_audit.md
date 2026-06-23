# Repository structure audit

Generated scan files:

- `codex_external_schedule_file_inventory.txt`
- `codex_external_schedule_symbol_search.txt`

| file_path | role | important symbols/classes/functions | packet event loop participation | needs modification |
|---|---|---|---|---|
| `schemas/scene.schema.json` | Scenario schema | `nodes[].mac.protocol`, `external_schedule_file`, `strict_schedule`, `emit_scheduler_events` | Validates scene-level MAC config before runtime | Modified |
| `include/ns3_factory/config/scene_config.h` | Typed scene config | `MacProtocolType`, `MacConfig`, `NodeConfig`, `SceneConfig` | Carries parsed MAC protocol into scheduler build and main loop | Modified |
| `src/config/config_loader.cpp` | Scene parser | `ParseMacProtocolType`, `ParseMacConfig`, `CollectParameters` | Reads node MAC config and preserves schedule file path as parameters | Modified |
| `include/ns3_factory/protocol/mac_scheduler.h` | Scheduler API | `MacTransmitRequest`, `MacTransmitDecision`, `MacScheduler`, `BuildMacScheduler` | Existing request/decision hook used by packet loop | Not modified |
| `src/protocol/mac_scheduler.cpp` | Built-in MAC implementation | `AlohaScheduler`, `CsmaScheduler`, `TdmaScheduler`, `PollingScheduler`, `ExternalScheduleScheduler`, `BuildMacScheduler` | Factory now creates the generic external schedule MAC entry | Modified |
| `src/main.cpp` | Runtime and event loop | `WriteTimestampedCsv`, `TraceEventRecord`, `PendingPacket`, `attempt_transmit_packets`, `LoadExternalSchedule` | Loads external schedule, injects scheduled packets into the original transmission path, emits TX/RX/drop/scheduler events | Modified |
| `src/core/bootstrap_scenario_assembler.cpp` | Topology expansion | `BootstrapScenarioAssembler::Assemble` | Expands `p2p`/`star` edges used by route and channel lookup | Not modified |
| `src/propagation/simple_transmission.cpp` | Channel model | `SimpleTransmission::Evaluate` | Used by demo to produce native propagation delay and RX power | Not modified |
| `src/propagation/bellhop_transmission.cpp` | Bellhop channel model | `BellhopTransmission::Evaluate` | Remains available to external schedule scenes when configured | Not modified |
| `examples/external_schedule/` | Runnable example | `external_schedule_demo_scene.json`, `external_schedule_demo_schedule.json` | Demonstrates schedule-driven native packet events | Added |
| `CMakeLists.txt` | Build config | `ns3_factory_demo` target | Builds modified C++ files into runnable binary | Not modified |

Build/run commands used:

```bash
cmake --build build-vs --config Release
build-vs/bin/Release/ns3_factory_demo.exe examples/external_schedule/external_schedule_demo_scene.json
```
