# Baseline Deep Research Protocol

## Scope

This round evaluates whether a true direct same-scenario baseline exists for the DRR-RAFO external-schedule native packet evaluation. The search prioritizes 2018-2026 work, while retaining older canonical underwater routing protocols when they define the baseline family.

## Sources And Tools

- ScanSci PDF 1.6.1 installed under Python 3.12 and validated with `scansci-pdf check`.
- ScanSci coverage audit run on 15 nearest-neighbor DOI candidates; all 15 routed to publisher/source workflows.
- PDF download extraction was attempted with `scansci-pdf get`; the attempt timed out in publisher/browser access without producing a stable PDF corpus.
- Fallback workflow: Crossref DOI metadata, Semantic Scholar metadata where reachable, publisher DOI pages, prior local link-quality routing map, and title/venue/objective screening.

## Search Queries

The query set covered:

- underwater acoustic MAC relay scheduling
- underwater acoustic link quality routing
- underwater acoustic channel-aware routing
- underwater opportunistic routing relay selection
- UUV relay selection acoustic network
- AUV aided underwater MAC scheduling
- cross-layer MAC routing underwater acoustic networks
- packet scheduling underwater acoustic networks propagation delay
- time slot scheduling underwater acoustic networks relay
- TDMA underwater acoustic networks route selection
- link-quality-aware relay selection UAN
- CARP underwater routing
- E-CARP underwater routing
- HydroCast underwater routing
- DBR underwater routing
- VBF underwater routing
- QELAR underwater routing
- R-ERP2R underwater acoustic routing
- GEDAR underwater routing
- adaptive TDMA underwater acoustic network relay

## Direct Baseline Test

A direct baseline must simultaneously satisfy:

1. underwater acoustic network;
2. scheduled or cross-layer MAC/routing protocol;
3. relay or route selection under changing acoustic conditions;
4. packet-level evaluation;
5. comparable peer-mobile, AUV, or UUV topology;
6. implementable in the external_schedule interface without changing original protocol meaning;
7. PDR and delay metrics;
8. no incompatible control-message or topology assumptions.

## Decision Rule

The screened literature contains strong adjacent baselines in scheduling MAC and link-quality/opportunistic routing, but no verified protocol that simultaneously matches peer-mobile UUV relay updates, directed residual-risk guard scheduling, external frame schedules, and native packet-level execution. Therefore this round uses the Case B internal baseline `channel_quality_route_only`.
