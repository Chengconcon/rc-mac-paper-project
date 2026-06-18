# Matched Baseline Timing Models

These modules implement first-pass matched-input baselines for Section VI
experiments. They are not protocol reproductions.

- `ASSeq-*` is an AS-MAC-like sequence-slot timing baseline for chain and
  bidirectional traffic. It adds deterministic sequence-slot waiting delay and
  can be extended with fixed, link-level, or RC-style guards.
- `ABVar-*` is an AB-MAC-like deterministic adaptive variable-slot baseline for
  local-cluster/mobile-formation traffic. It updates slot timing from topology
  and nominal propagation assumptions, without empirical differential-residual
  history except in the explicit RC-guard extension.
- `Gaussian-*sigma` is an NSPP-like Gaussian guard baseline. It shares the same
  candidate frame, traffic, and residual traces as RC-MAC while replacing the
  empirical residual guard with a sigma guard.

Manuscript wording should use "AS-MAC-like sequence-slot timing under matched
inputs" and "AB-MAC-like deterministic variable-slot timing under residual
uncertainty", not "RC-MAC outperforms AS-MAC/AB-MAC".

