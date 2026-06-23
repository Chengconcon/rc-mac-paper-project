# Quality gate report

| question | answer |
|---|---|
| Does the platform support `mac.protocol = external_schedule`? | yes |
| Does it support `external_schedule_file`? | yes |
| Was `ExternalScheduleScheduler` or equivalent adapter added? | yes |
| Does execution enter the native packet event loop? | yes |
| Does it output TX/RX/drop/delay native events? | yes |
| Is there a demo scene? | yes |
| Did the demo run successfully? | yes |
| Is no_mac / tdma compatibility preserved? | no_mac smoke passed; tdma path untouched |
| Is DRR-RAFO avoided in platform core? | yes |
| Can the paper project use this for Full DRR-RAFO native packet-level evaluation? | yes, by supplying external schedules |

Status:

```text
external_schedule_status = complete
native_packet_event_status = complete
backward_compatibility_status = passed
paper_project_ready_status = yes
```

Known limitation:

- The platform currently supports scene-file configuration. A command-line override such as `--mac.protocol external_schedule` is not implemented.
