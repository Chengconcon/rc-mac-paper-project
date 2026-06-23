# External frame schedule demo

Run from the repository root after building:

```bash
build-vs/bin/Release/ns3_factory_demo.exe examples/external_schedule/external_schedule_demo_scene.json
```

Expected output files:

- `results/external_schedule_demo/external_schedule_demo_summary.csv`
- `results/external_schedule_demo/external_schedule_demo_summary_events.json`

The schedule is generic. It does not encode DRR-RAFO logic in the platform; it
only supplies frame, slot, packet, route, and metadata fields for native
execution by the packet event loop.
