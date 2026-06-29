# Evidence Matrix Audit Report

| theory_claim | current_evidence | current_result | support_level | missing_evidence | required_action |
| --- | --- | --- | --- | --- | --- |
| Lemma 1 ordered residual differential controls pairwise overlap | Residual distributions, fixed-route slotting, and ordered-pair asymmetry statistics. | The empirical differential guard changes overlap-delay behavior while preserving the pairwise risk interpretation. | strong | No frame-wide distribution-free guarantee beyond allocated pair budgets. | State pairwise and frame-budget boundary in manuscript. |
| Proposition 1 directional asymmetry | Directional guard matrix and ordered-pair statistics table. | A nonzero fraction of ordered pairs changes slot lower bound when reversed. | strong | None for the modeled residual window. | Add quantitative directional-asymmetry paragraph and figure reference. |
| Proposition 2 marginal guard conservatism | Residual correlation table plus five residual-regime guard matrix. | Positive common-mode correlation compresses pair differentials; opposed geometry and one-link NLOS can make Diff allocate more active protection. | strong | External sea-trial residual windows remain outside this package. | Add residual-regime caution that Diff is not universally smaller than Marginal. |
| Lemma 2 slot-length lower bound | Lower-bound validation table and y=x figure. | Predicted lower bounds track optimized frame completion with small absolute gaps. | moderate | Only representative schedules are validated. | Keep conclusion tied to specified conflict set and tested methods. |
| Proposition 3 order optimization implication | Dedicated directional order example table. | Different ordered quantiles alter predicted and observed frame completion even under comparable marginal tails. | moderate | Full combinatorial optimality is not exhaustively proven for all orders. | Separate Proposition 3 from RC-FTM optimization and cite the direction-order table. |
| Scenario model | Peer-mobile rotating receiver figure and rotating local receiver check. | The local receiver changes across frames and each frame remains local many-to-one. | strong | Mission planner details are abstracted. | Keep the local receiver as a frame-local role, not a sink. |
| Route-slot joint organization | Route-slot decomposition table, figure, and CI table. | Route choice and differential slotting improve different metrics and combine in DRR-RAFO. | strong | External protocol reproduction is out of scope. | Preserve frame-local comparison boundary. |
| Physical perturbation sensitivity | Position and NLOS sweeps with CI table. | Diff remains near the target overlap region under interpretable physical uncertainty axes. | moderate | Bellhop and WOA seasonal environment replay is not fully re-run here. | State stationarity and physical residual-model boundary. |
| Native packet-event delivery boundary | Native packet-event delivery check and validity boundary. | Delivery/no-path evidence is separated from timing-collision subclass evidence. | strong | Native trace does not classify timing collision subclasses. | Avoid using native delivery matrix to claim timing subclass reduction. |

core_theory_evidence_status = partial
lemma1_evidence_status = strong
proposition1_evidence_status = strong
proposition2_evidence_status = strong
lemma2_evidence_status = moderate
proposition3_evidence_status = moderate
