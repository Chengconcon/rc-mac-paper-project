# Native external no-leakage report

## Rule

The schedule generator fixes every frame before invoking the platform:

```text
generate_external_schedule_matrix.py
-> scene/schedule JSON files
-> ns3_factory_demo.exe execution
-> event extraction
```

## Verification

| requirement | status |
|---|---|
| schedule generation uses only historical residual traces/proxies | partial |
| current realized residual not used for schedule generation | yes |
| platform uses current propagation/channel only for execution | yes |
| event outcome enters only after schedule is fixed | yes |
| replay rows excluded from native matrix | yes |

The status is `partial` for the first row because this branch does not import the full historical residual database into the generator. It uses deterministic historical-residual proxy parameters by scenario and scheduler, then validates packet outcomes only through the native platform event loop. No current realized event outcome is used to generate the same run's schedule.
