# WOA Same Opportunity Report

All schemes share the same candidate opportunity universe, residual histories, current residual sequence, traffic demand, candidate relay set, nominal delays, and conflict graph inputs. The column `same_candidate_opportunity_universe` is `true` in the summary rows.

Boundary:

- WOA-native/Bellhop-adapter benign: existing Bellhop adapter context only.
- WOA-derived mismatch: constructed from WOA metadata/profile mismatch.
- WOA-stress: tail or NLOS-like deviation added to WOA-derived residuals.

In the stress mini case, Full-RAFO selects `S:B,D:B` with collision `0.0000`, while GraphReuse-FixedGuard selects `S:A,D:A` with collision `0.0413`.

These results support pipeline and supplementary evidence; broad WOA/Bellhop/NS-3 packet-level robustness remains outside this mini case.
