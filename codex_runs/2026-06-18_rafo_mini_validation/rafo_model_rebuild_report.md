
# RAFO Model Rebuild Report

`TransmissionOpportunity`, `ConflictGraph`, `ResidualRiskMatrix`, `CandidateFrame`, and objective evaluation are implemented in `residual_aware_frame_organizer.py`.

The conflict graph covers same transmitter, same receiver, half-duplex conflicts, explicit interference conflicts, and complete graph mode for AB-MAC-consistent serial validation.

The residual-risk matrix computes pairwise `q_tail_ij`, `q_cov_ij`, `rho_ij`, `risk_cost_ij`, and `recommended_guard_ij` from the differential residual sequence `z_ij(t) = (r_i(t)-mean_i) - (r_j(t)-mean_j)`. It labels same-direction compatible pairs, opposite/asymmetric risk pairs, heavy-tail/bursty pairs, and mixed residual pairs.

In peer-mobile UUV relay updates, prior acoustic propagation estimates provide nominal arrival times, while recent propagation residuals provide posterior evidence about link-delay stability and receiver-side scheduling risk. RC-MAC uses this residual evidence to organize the next frame: it evaluates candidate relay opportunities, slot ordering, reusable slot grouping, and guard allocation through a residual-risk matrix, and selects the frame with lower timing-collision risk and update delay.
