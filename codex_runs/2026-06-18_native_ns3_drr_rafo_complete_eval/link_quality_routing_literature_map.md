# Link-quality-to-routing literature map

This scan is used only to position the route/relay decision pathway. It does
not provide direct experimental comparison claims.

| theme | representative source | role for this paper |
|---|---|---|
| Geographic/depth forwarding | Yan et al., DBR, https://doi.org/10.1007/978-3-540-79549-0_7 | Shows routing decisions driven by depth progress, not pair-specific timing residual risk. |
| Vector-based forwarding | Xie et al., VBF, https://doi.org/10.1007/11502593_14 | Establishes location/geographic forwarding under sparse underwater links. |
| Opportunistic pressure routing | Noh et al., HydroCast, https://doi.org/10.1109/TMC.2015.2410764 | Connects local progress and opportunistic relay choice; useful contrast to MAC-time guard decisions. |
| Channel-aware routing | Basagni et al., CARP, https://doi.org/10.1109/INFCOMW.2012.6193515 | Direct precedent for feeding channel quality into relay selection. |
| Energy/channel-aware routing extension | Basagni et al., E-CARP, https://doi.org/10.1016/j.comcom.2015.04.018 | Shows residual energy and channel quality as routing inputs, distinct from frame-level timing risk. |
| Survey context | Coutinho et al., survey on geographic/opportunistic routing, https://pmc.ncbi.nlm.nih.gov/articles/PMC4813989/ | Broad taxonomy for why link quality, void avoidance, and relay selection are treated together. |

Positioning statement: DRR-RAFO can be described as a MAC-scheduler-side use of
pair-directed residual risk and link-quality state. The literature above uses
link or channel quality primarily for routing and relay selection; this paper
should not imply that those works solve the same frame guard allocation problem.
