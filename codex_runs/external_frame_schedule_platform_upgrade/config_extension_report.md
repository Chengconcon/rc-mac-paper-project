# Config extension report

Implemented:

- `MacProtocolType::kExternalSchedule`
- `mac.protocol = external_schedule`
- alias `mac.protocol = frame_schedule`
- `external_schedule_file`, `strict_schedule`, and `emit_scheduler_events` as MAC parameters
- schema enum and field extensions in `schemas/scene.schema.json`
- clear parser failure for unknown MAC protocols
- clear runtime failure when `external_schedule_file` is missing
- clear runtime failure when schedule node names are not present in the scene
- strict failure for packets scheduled after simulation duration

The existing config loader already preserves unknown MAC object keys as `KeyValueParameter`, so no new typed `MacConfig` fields were required.
