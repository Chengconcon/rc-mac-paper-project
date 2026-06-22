# Next Round Research Plan

## Route A: Manuscript Restructuring

Priority: high.

Actions:

1. Rewrite the introduction around the acoustic-mismatch-aware peer-mobile UUV relay update scenario.
2. Replace "residual polarization" with "directed residual-risk anisotropy" in theory-facing sections.
3. Move the receiver-side random arrival model before RAFO.
4. Introduce the pairwise chance constraint and directed residual-risk margin before the algorithm.
5. Recast RAFO as the practical solver for the chance-constrained frame organization problem.
6. Reorder evaluation as proposition-driven validation.

Deliverable:

```text
paper_RC_FTM_PDM_directed_risk_reframed.md
```

## Route B: Minimal Additional Experiment

Priority: medium, only if manuscript reviewers need statistical calibration evidence.

Experiment:

```text
finite-sample / window-length guard calibration sanity check
```

Purpose:

- connect empirical quantile guard to history-window length;
- show whether DKW-inflated quantiles reduce under-guarding;
- keep it small and supplemental.

Avoid:

- adding more scheme variants;
- expanding WOA matrices;
- claiming finite-sample optimality.

## Route C: Figure and Table Redesign

Priority: high after manuscript structure is settled.

Main figures:

1. Fig. 1: typical peer-mobile relay update scenario.
2. Fig. 2: receiver-side random arrival interval and differential residual guard.
3. Fig. 3: directed residual-risk anisotropy illustration.
4. Fig. 4: RAFO pipeline.
5. Fig. 5: proposition-driven experiment map.
6. Fig. 6: route-gap threshold / false-short-route evidence.

Main tables:

1. Table I: comparison with AB-MAC / AS-MAC structural propositions.
2. Table II: notation.
3. Table III: ablation summary with claim boundary.

Style guidance:

- use single IEEE-style figures where possible;
- avoid multi-panel clutter unless a figure directly maps to a proposition;
- keep WOA-derived evidence in supplementary or appendix figures.
