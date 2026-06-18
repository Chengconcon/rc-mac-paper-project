
# WOA Mini Case Report

Boundary definitions:

- WOA-native / Bellhop-adapter benign: uses the existing aligned Bellhop adapter run as benign context where available.
- WOA-derived: uses WOA profile metadata and derived nominal-delay mismatch.
- WOA-stress: adds tail and NLOS-like residual deviations on top of the derived mismatch.

Residual statistics:

| Case | Boundary | Residual Tail (s) | Differential Tail (s) | Arrival Count | Ray Spread Proxy (s) | Nominal Delay Difference (s) |
|---|---|---:|---:|---:|---:|---:|
| `woa_native_benign` | `WOA-native/Bellhop-adapter benign` | 0.0033 | 0.0032 | 588 | 1.6031 | 0.0000 |
| `woa_derived_stress` | `WOA-derived plus WOA-stress mismatch` | 0.0194 | 0.0269 | 588 | 1.6031 | 0.0081 |

Mini-case outcome:

| Case | Scheme | Route Mode | Frame Length (s) | Collision Rate | Guard Overhead (s) |
|---|---|---|---:|---:|---:|
| `woa_derived_stress` | `Full-RAFO` | `S:B,D:B` | 0.1955 | 0.0000 | 0.0159 |
| `woa_derived_stress` | `Serial-RCGuard-Full` | `serial-local` | 0.3659 | 0.0057 | 0.1648 |
| `woa_native_benign` | `Full-RAFO` | `S:A,D:A` | 0.2471 | 0.0057 | 0.0131 |
| `woa_native_benign` | `Serial-RCGuard-Full` | `serial-local` | 0.2950 | 0.0000 | 0.0238 |


In the stress mini case, `Full-RAFO` selects `S:B,D:B` and keeps collision rate at `0.0000` with lower frame length than serial RCGuard (`0.3659` s for serial versus `0.1955` s for Full-RAFO). This is pipeline feasibility evidence only; broad WOA/Bellhop/NS-3 packet-matrix validation remains outside this mini run.
