# Claim Boundary Checklist

## Allowed Core Claim

Directed residual-risk anisotropy can provide scheduling gain beyond risk-calibrated guard sizing when candidate relay opportunities exhibit heterogeneous, directed, or asymmetric receiver-side residual risk.

Status: used.

## Forbidden or Unsupported Claims

| Claim | Status in new manuscript |
|---|---|
| RAFO is universally better than existing MAC protocols | avoided |
| Directed residual risk is always better than undirected or fixed guards | avoided |
| Full RAFO outperforms original AB-MAC or AS-MAC | avoided |
| WOA-derived stress replay is sea-trial validation | avoided |
| The solver uses oracle future residuals | avoided |
| Pair-type labels independently drive gains | avoided |
| RAFO requires the proposed localization algorithm | avoided |
| RAFO is globally optimal underwater MAC | avoided |
| Packet-delivery superiority has been proven | avoided |

## Evidence-Supported Statements

- Controlled residual experiments support the mechanism that nominal scheduling is vulnerable to residual mismatch.
- NS3Factory timing-residual replay supports a timing-collision and delay tradeoff claim.
- Fixed guard can be safer on timing collisions but more conservative in delay.
- Covariance-only is not consistently best.
- IEEE single-figure outputs exist and supersede the older multi-panel layout drafts.

## Statements Requiring Future Evidence

- Packet delivery ratio or packet failure improvement.
- Matched performance against native AS-MAC or AB-MAC.
- Field or sea-trial validation.
- Full WOA/Bellhop/NS-3 packet-level replay matrix.
- Robustness over aligned, seasonal, spatial, and compound mismatch cases.
