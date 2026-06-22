# Evaluation Rewrite Report

## v1 Problem

v1 Section VI was mostly organized by evidence layers and result files. That was useful for reporting, but it did not make each experiment answer a lemma or proposition.

## v2 Structure

v2 Section VI now uses:

1. Evaluation Setup and Evidence Boundary.
2. Lemma 1 Validation: Risk-Calibrated Differential Residual Guard.
3. Proposition 3 Validation: Natural Degeneration Under Isotropic Residual Risk.
4. Proposition 2 Validation: False-Short-Route and Route-Gap Threshold.
5. Proposition 1 Validation: Directed Risk, Compatibility, and Boundary Cases.
6. NS3Factory Timing-Residual Replay as Engineering Evidence.
7. Runtime and Practicality.

## Evidence Used

- Serial no-leakage validation: nominal `0.0971`, fixed guard `0.0120`, Serial-RCGuard-Full `0.0038`.
- Uniform same-direction control: Full gain vs RCGuard `-0.00043`, treated as degeneration evidence.
- False-short route: Full DRR-RAFO collision `0.00026` versus RCGuard-only `0.00226`, stable B route `100.0%`.
- Mixed relay: Full DRR-RAFO collision `0.00234` versus RCGuard-only `0.00312`, stable B route `100.0%`.
- Route-gap sweep: switch threshold around `0.08` s.
- Directed pair sanity: `guard_i_before_j=0.080599`, `guard_j_before_i=0.052870`.
- Opposite asymmetric boundary: Full collision `0.00234`, undirected collision `0.00156`.
- NS3Factory timing replay: 30 scenarios, 50,630 downsampled timing samples, 16,800 cycle metrics, 60 summary rows.

## Boundary Added

The new Evaluation explicitly states that directed risk creates a planning lever, not unconditional realized-collision dominance. Fixed guard can be more conservative on timing collision, and NS3Factory replay is timing-residual engineering evidence rather than packet-delivery validation.
