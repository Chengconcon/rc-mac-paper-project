# Reference Insertion Plan

## Introduction

Use [1]-[8] for UUV formation, IoUT, underwater acoustic constraints, and channel mismatch. Keep the narrative short: the introduction should motivate peer-mobile UUV updates and acoustic mismatch, not become a survey.

## Related Work

Use the following grouping:

1. Random and handshake MAC: [9]-[13].
2. Scheduled and variable-slot underwater MAC: [14]-[22].
3. Spatial reuse, robust spatial reuse, and graph coloring: [23]-[26].
4. AB-MAC and AS-MAC as structural references: [19], [27].
5. Delay-state provider context: [28]-[32].

The Related Work table should cite work families rather than overloading each row with many individual citations.

## System Model

Cite synchronization/localization/ranging references when defining `F_{e,k}` as the delay-state interface. Do not claim that RAFO requires a specific localization algorithm.

## Theory and RAFO

Add chance-constrained programming and empirical-quantile references only where needed:

- Chance constraint discussion: [33].
- Finite-sample empirical quantile guard note: [34], [35].

These should remain supporting citations, not the central novelty.

## Evaluation

Use NOAA WOA references only in the WOA/Bellhop/NS-3 timing replay subsection:

- WOA product page: [36].
- WOA temperature: [37].
- WOA salinity: [38].

Do not cite SUNSET, Aqua-Sim, Aqua-Psim, or real-sea MAC comparison unless the text explicitly uses those platforms or compares against those experiments.

## Citations to Defer

- Yu et al. robust scheduled MAC against node position perturbation: defer until official metadata is verified.
- Bellhop reference: add after identifying the exact manual or model reference used by `D:\Desktop\NS3_Factory`.
- Field comparison references: defer unless real sea experiment evidence is introduced.
