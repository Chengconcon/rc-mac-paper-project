# Native external schedule results narrative

## 1. Full DRR-RAFO PDR over nominal

Full DRR-RAFO improves native packet delivery over nominal in the tested external-schedule runs. The scheduler summary reports mean PDR `1.0000` for Full DRR-RAFO versus `0.6000` for nominal. The nominal losses are native `route_drop/no_path` events caused by risky direct route choices under mismatch and stress scenarios.

## 2. Reliability relative to fixed guard

Full DRR-RAFO matches fixed guard reliability in this native matrix. Both have mean PDR `1.0000` and zero route/channel drops across the Tier-2 set.

## 3. Delay and conservatism relative to fixed guard

Full DRR-RAFO avoids part of fixed guard's conservatism. Mean frame length is `4.1900 s` for Full DRR-RAFO versus `5.0720 s` for fixed guard. Mean guard overhead is `0.0550 s` versus `0.1600 s`. Mean goodput is higher for Full DRR-RAFO (`2050.44 bps`) than fixed guard (`1694.21 bps`) under the generated native schedules.

## 4. Tail-only gap

Tail-only reaches mean PDR `0.9450`, better than nominal but below Full DRR-RAFO. The remaining gap is mainly route/no-path exposure in cases where tail-only still chooses a direct residual-miss route for part of the workload.

## 5. Covariance-only insufficiency

Covariance-only reaches mean PDR `0.9193`. It captures part of the uncertainty structure but still leaves route choices that fail under mismatch/stress. This supports the claim that variance/covariance proxy alone is insufficient for the directed residual-risk scheduling objective used here.

## 6. Aligned benign degeneration

In `aligned_benign`, all five schedulers have PDR `1.0000`. This is the expected boundary behavior: when risky direct routes are valid and residual risk is low, Full DRR-RAFO naturally degenerates toward the same successful outcome, while retaining modest guard overhead.

## 7. Heavy-tail stress behavior

In `heavy_tail_stress`, Full DRR-RAFO and fixed guard have PDR `1.0000`; nominal has PDR `0.5000`, tail-only `0.8750`, and covariance-only `0.8107`. The stress case therefore shows the strongest native packet-level separation between directed residual-risk scheduling and partial baselines.

## 8. Cases where Full DRR-RAFO does not dominate

Full DRR-RAFO does not dominate nominal in aligned benign goodput, because nominal uses zero guard and direct routes that are valid in that boundary scenario. This is not a contradiction; it is the intended degeneration case.

## 9. Drop reasons outside scheduler control

The current platform run exposes route/no-path and channel/native drop fields. It does not expose same-receiver timing collision or half-duplex conflict subclasses for external schedules. Those fields are not inferred. Drop reasons outside the scheduler's controllable route/guard decision remain separated in the matrix.

## 10. Evidence source

All reported packet outcomes in this run come from:

```text
evidence_scope = native_external_schedule_execution
```

Replay packet-attempt rows are excluded from the native matrix.
