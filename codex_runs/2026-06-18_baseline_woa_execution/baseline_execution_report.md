# Baseline Execution Report

Completed groups: native ASSeq-like, native ABVar-like, unified peer-mobile, stress-transfer.

Required CSVs:

- `native_asmac_style_summary.csv`
- `native_abmac_style_summary.csv`
- `unified_peer_mobile_summary.csv`
- `stress_transfer_summary.csv`
- `matched_baseline_manifest.json`

Key full-scheduler averages:

| Group | Scheme | Collision (%) | Delay (s) | Frame (s) | Main manuscript? |
|---|---|---:|---:|---:|---|
| ASSeq-like native chain | ASSeq-Nominal | 22.697 | 3.8777 | 5.2250 | yes, with matched-timing qualifier |
| ASSeq-like native chain | ASSeq-Fixed | 0.328 | 3.5307 | 5.4075 | yes, with matched-timing qualifier |
| ASSeq-like native chain | ASSeq-Link | 0.738 | 3.5046 | 5.3452 | yes, with matched-timing qualifier |
| ASSeq-like native chain | ASSeq-RCGuard | 2.057 | 3.3569 | 5.0287 | yes, with matched-timing qualifier |
| ASSeq-like native chain | Full RC-MAC restricted | 2.057 | 2.8069 | 5.0287 | yes, with matched-timing qualifier |
| ABVar-like native formation | ABVar-Nominal | 23.828 | 4.4548 | 7.0524 | yes, with matched-timing qualifier |
| ABVar-like native formation | ABVar-Fixed | 0.378 | 4.1355 | 7.3091 | yes, with matched-timing qualifier |
| ABVar-like native formation | ABVar-Link | 1.085 | 4.1028 | 7.2264 | yes, with matched-timing qualifier |
| ABVar-like native formation | ABVar-RCGuard | 2.670 | 3.8912 | 6.7961 | yes, with matched-timing qualifier |
| ABVar-like native formation | Full RC-MAC restricted | 2.670 | 3.9305 | 7.0492 | yes, with matched-timing qualifier |
| Unified peer-mobile | Nominal | 24.034 | 3.4502 | 5.3992 | yes, with matched-timing qualifier |
| Unified peer-mobile | Fixed | 0.413 | 3.0829 | 5.5902 | yes, with matched-timing qualifier |
| Unified peer-mobile | Link-level | 0.976 | 3.0598 | 5.5279 | yes, with matched-timing qualifier |
| Unified peer-mobile | Gaussian-2sigma | 1.345 | 2.9559 | 5.3255 | yes, with matched-timing qualifier |
| Unified peer-mobile | Full RC-MAC | 2.547 | 2.9110 | 5.2001 | yes, with matched-timing qualifier |

Do not write that RC-MAC outperforms AS-MAC or AB-MAC. Use AS-MAC-like sequence-slot timing and AB-MAC-like deterministic variable-slot timing under matched inputs.
