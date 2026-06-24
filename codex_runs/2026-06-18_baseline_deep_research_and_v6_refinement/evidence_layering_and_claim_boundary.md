# Evidence Layering And Claim Boundary

## Layer 1: Theory

This layer supports the mathematical mechanism:

- receiver-side arrival interval;
- ordered differential residual;
- pairwise chance guard;
- directed residual-risk anisotropy.

Allowed claim: directed residual-risk structure can change the required receiver-side guard and can justify route/order/reuse choices even when nominal propagation-delay costs are similar.

Not allowed: saying the native platform has directly classified every theoretical collision subclass.

## Layer 2: Schedule-Generation / Controlled Evidence

This layer covers the paper-side scheduler:

- residual-risk proxy or historical-residual proxy;
- route/order/reuse/guard decision before execution;
- no current outcome leakage into same-frame scheduling;
- schedule files fixed before native platform execution.

Allowed claim: DRR-RAFO uses causal residual-risk proxy information to generate safer frame organizations than nominal and partial ablations in the tested scenarios.

Boundary: no-leakage is partial because the generator uses deterministic historical-residual proxy parameters, not a complete historical residual database.

## Layer 3: Native External-Schedule Packet Evidence

This layer covers the strongest current empirical evidence:

- packet TX/RX/drop/delay through the native NS3-Bellhop event loop;
- route/no-path and channel/native drop fields as emitted by the platform;
- original-packet and hop-level delivery statistics;
- external-schedule packet matrix excluding replay rows.

Allowed claim: in the tested native external-schedule runs, Full DRR-RAFO improves original-packet delivery over nominal and the route-only internal baseline, matches fixed guard reliability, and uses less guard/frame length than fixed guard.

Required boundary:

```text
Do not use native external-schedule matrix as direct proof of timing-collision subclass reduction unless platform exposes those subclasses.
```

The platform currently does not expose timing-collision, same-receiver collision, or half-duplex conflict subclasses for external schedules. Those fields must remain unavailable/zero rather than inferred.
