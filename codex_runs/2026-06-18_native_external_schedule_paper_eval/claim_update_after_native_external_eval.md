# Claim update after native external evaluation

## Allowed claim

Under externally generated frame schedules executed by the native NS3-Bellhop packet-event loop, Full DRR-RAFO improves packet-level delay-risk tradeoff relative to nominal and partial residual baselines in the tested peer-mobile relay-update scenarios.

## Supported details

- Full DRR-RAFO improves mean PDR over nominal: `1.0000` versus `0.6000`.
- Full DRR-RAFO matches fixed guard reliability: both `1.0000` PDR.
- Full DRR-RAFO reduces fixed guard conservatism: mean guard `0.0550 s` versus `0.1600 s`; mean frame length `4.1900 s` versus `5.0720 s`.
- Tail-only and covariance-only are partial: PDR `0.9450` and `0.9193`.
- Aligned benign is a boundary case where all schedulers deliver successfully.
- Heavy-tail stress is the strongest native packet-level separation case.

## Not supported

- Full DRR-RAFO universally outperforms all underwater MAC protocols.
- Full DRR-RAFO directly outperforms original AB-MAC or AS-MAC.
- The platform result is a sea trial.
- Replay packet-attempt matrix is native packet evidence.
- Timing-collision subclasses are available from the current external-schedule platform.
