# Final Quality Gate Report

| question | answer |
|---|---|
| 1. ScanSci PDF attempted? | yes; installed and validated |
| 2. If ScanSci unavailable, fallback clearly stated? | yes; ScanSci installed, coverage passed, PDF download timed out, fallback workflow stated |
| 3. At least 30 candidate papers screened, or reason reported? | yes; 35 screened |
| 4. At least 12 high-quality related papers mapped? | yes |
| 5. At least 5 nearest-neighbor baseline candidates evaluated? | yes |
| 6. Any true direct same-scenario baseline found? | no |
| 7. If direct baseline found, was it implemented or marked infeasible? | not applicable |
| 8. If no direct baseline found, was channel_quality_route_only added or justified? | yes; added and executed |
| 9. original-packet matrix generated? | yes |
| 10. original-packet and hop-level PDR distinguished? | yes |
| 11. claim boundary updated? | yes |
| 12. v6 submission draft generated? | yes |
| 13. no unsupported superiority claims? | yes; no direct superiority over AB-MAC, AS-MAC, CARP, HydroCast, DBR, or VBF |

## Status Fields

```text
baseline_research_status = complete
direct_baseline_status = not_found
internal_baseline_status = added
original_packet_matrix_status = complete
v6_manuscript_status = submission_draft
```

## Execution Summary

```text
prior native runs reused = 125
new channel_quality_route_only runs = 25
new baseline native failures = 0
combined native event rows = 7470
combined hop-level matrix rows = 150
original-packet matrix rows without baseline = 125
original-packet matrix rows with baseline = 150
```

## Boundary

Timing-collision, same-receiver collision, and half-duplex conflict subclasses remain unavailable from the current external-schedule platform. The native result is strongest for route/no-path delivery and guard/frame tradeoff evidence.
