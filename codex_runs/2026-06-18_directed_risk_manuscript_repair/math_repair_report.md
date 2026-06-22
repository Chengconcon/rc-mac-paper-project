# Math Repair Report

## Lemma 1 Formula Repair

v1 still contained a broken nominal-delay expression where nominal delay difference, mean correction difference, and guard appeared as adjacent factors. v2 repairs all three forms.

Bias-corrected form:

```latex
s_j-s_i
\ge
d_i
+
(\bar{\tau}_{i,k}-\bar{\tau}_{j,k})
+
g_{i\rightarrow j,k}^{(\epsilon)}.
```

Pre-bias-correction form:

```latex
s_j-s_i
\ge
d_i
+
(\hat{\tau}_{i,k}-\hat{\tau}_{j,k})
+
(\mu_{i,k}-\mu_{j,k})
+
g_{i\rightarrow j,k}^{(\epsilon)}.
```

Shortened form:

```latex
s_j-s_i
\ge
d_i
+
(\hat{\tau}_{i,k}-\hat{\tau}_{j,k})
+
g_{i\rightarrow j,k}^{(\epsilon)}.
```

The shortened form is valid only when `hat tau` is explicitly used as a shorthand for bias-corrected nominal delay.

## Symbol Consistency

v2 fixes:

- `r_{e,k}=tau_{e,k}^{act}-hat tau_{e,k}`;
- `mu_{e,k}=E[r_{e,k} | F_k]`;
- `bar tau_{e,k}=hat tau_{e,k}+mu_{e,k}`;
- `tilde r_{e,k}=r_{e,k}-mu_{e,k}`;
- receiver-side interval uses `bar tau + tilde r`.

## B(Pi), G_guard, Psi_risk

v2 defines:

- `B(Pi_k)` as ordered conflicting pairs needing residual-risk verification;
- `G_guard` as temporal protection inserted into timing constraints;
- `Psi_risk` as scalar risk/tail-severity score for candidate ranking.

v2 adds the required distinction that similar total guard overhead can still hide different residual-risk geometry.

## Proposition 2 Direction

v2 uses:

- `Pi_A`: nominally shorter but residual-riskier;
- `Pi_B`: nominally longer but residual-safer.

The inequality now compares nominal penalty on the left and residual-risk/guard reduction on the right.

## Remaining Math Notes

- Finite-sample guard calibration is still a discussion note, not a main theorem.
- Dependence in residual windows remains an assumption to address before final theoretical appendix.
