# Directed Residual-Differential Frame Organization for Peer-Mobile UUV Relay Updates

## Abstract

Peer-mobile UUV relay updates require scheduled acoustic transmissions under uncertain propagation. Nominal propagation-delay scheduling and link-quality route selection address part of the problem, but neither directly measures how ordered residual delay changes receiver-side overlap risk. This paper develops DRR-RAFO, a directed residual-risk-aware frame organization method that couples route choice, slot order, reuse, and guard allocation. The v8 evaluation focuses on the mechanism itself. A fixed-route experiment holds topology, packets, routes, hop attempts, nominal delays, and residual samples unchanged, and shows that ordered residual-differential guard design reaches the target overlap level with shorter frames than fixed, Gaussian, and marginal-tail guards. In a representative setting with `sigma_p = 20 m`, `p_nlos = 0.10`, and `epsilon = 0.05`, Diff guard reduces frame completion by 28.4% relative to Fixed and by 33.6% relative to Marginal. A route-slot decomposition then shows that residual-differential slotting and directed route organization provide distinct gains. Position perturbation and NLOS bias sweeps replace the earlier abstract sensitivity axis with physically interpretable arrival uncertainty. Native packet-event delivery is retained as a delivery check rather than as a timing-collision taxonomy claim.

## I. Introduction

UUV relay-update frames are shaped by long propagation delay, vehicle motion, and slowly varying acoustic mismatch. A schedule that is safe under nominal propagation can still place two receiver-side arrivals too close after residual delay is realized. The important quantity is ordered: the residual error of the packet that arrives first must be compared with the residual error of the packet that follows.

This paper uses ordered residual differentials to organize frame timing. The idea is simple but consequential. Two packets may have similar marginal uncertainty, yet the distribution of their ordered residual difference can make one ordering safer than the reverse ordering. DRR-RAFO uses this evidence to choose routes, slot order, reuse, and guard allocation before packet outcomes are observed.

The v8 evaluation narrows the evidence to the innovation claims. First, fixed-route slotting isolates residual-differential guard design. Second, a route-slot decomposition separates link-quality route choice, directed route organization, propagation-aware slotting, and differential guard. Third, position perturbation and NLOS bias sweeps test physically interpretable arrival uncertainty.

## II. Related Work

Existing scheduled MAC protocols optimize propagation-delay-aware slotting, packet-level scheduling, formation broadcast, AUV-assisted collection, or position-perturbation-aware guard design. Channel-aware routing protocols improve next-hop or relay selection using link quality, energy, pressure, or geographic progress. These studies motivate the classical, channel-aware, and robust-slotting baselines used here. DRR-RAFO differs by using ordered residual-differential evidence to jointly organize route choice, slot order, reuse, and guard allocation for peer-mobile relay-update frames.

## III. Residual-Differential Guard Model

For a scheduled hop event `e`, let the residual arrival error be `r_e = actual_propagation_delay - nominal_propagation_delay`. For two ordered arrivals `i -> j`, the relevant random variable is `Z_{i->j} = r_i - r_j`. A guard based on the marginal tail of `r_i` or `r_j` can be conservative when the residuals share common environmental components. A guard based on `Z_{i->j}` directly estimates the receiver-side overlap tail for that ordering.

Receiver-side overlap is measured by Monte Carlo arrival intervals. With scheduled starts `s_i` and `s_j`, nominal propagation delays `tau_i` and `tau_j`, residuals `r_i` and `r_j`, and packet duration `d`, an overlap occurs when `[s_i + tau_i + r_i, s_i + tau_i + r_i + d]` intersects `[s_j + tau_j + r_j, s_j + tau_j + r_j + d]`.

## IV. DRR-RAFO Frame Organization

DRR-RAFO combines route choice, slot order, reuse, and guard allocation. Link-quality route selection asks whether a route is available. Propagation-aware slotting sizes slots from nominal delay. DRR-RAFO instead asks whether a route and ordering jointly reduce ordered residual overlap risk while avoiding a large uniform guard.

## V. Evaluation Setup

The evaluation uses three innovation-focused experiments. Fixed-route residual-differential slotting compares Nominal, Fixed, Gauss, Marginal, and Diff guards under identical routes and residual samples. Route-slot decomposition compares LQ+Prop, LQ+Diff, DRR+Prop, and DRR-RAFO across seasonal, spatial, compound, and heavy-tail scenarios. Physical perturbation sensitivity varies `sigma_p`, the node-position perturbation standard deviation in meters, and `p_nlos`, the probability of a non-line-of-sight positive propagation residual.

The primary timing metric is receiver-side overlap rate. The primary delivery metric remains original-packet delivery, because relay updates may expand into multiple hop-level attempts.

## VI. Evaluation

### A. Metrics and Innovation-Focused Baselines

Nominal uses propagation timing without statistical guard. Fixed uses a uniform conservative guard. Gauss uses an isotropic Gaussian chance margin. Marginal uses single-event residual tails. Diff uses the ordered residual differential. The route-slot decomposition then combines link-quality or directed route basis with propagation or differential slot basis.

### B. Fixed-Route Residual-Differential Slotting

In the fixed-route experiment, only slot order and guard construction change. At `epsilon = 0.05`, Diff observes overlap rate 0.0069, compared with Fixed at 0.0028 and Marginal at 0.0005. Diff reduces guard overhead from 0.443 s to 0.195 s and shortens frame completion from 1.770 s to 1.267 s. Fig. 2 shows the overlap-delay Pareto relation; lower-left is better.

### C. Route and Slot Contribution Decomposition

The decomposition separates the route basis from the slot basis. LQ+Diff changes the overlap rate from 0.0871 to 0.0070 under the same route basis. DRR+Prop changes route-failed originals from 1.45 to 0.10 under propagation slotting. DRR-RAFO combines the two and reaches original delivery 0.9805, compared with 0.8680 for LQ+Diff and 0.8996 for DRR+Prop.

### D. Physical Perturbation Sensitivity

The position sweep varies `sigma_p` over 0, 5, 10, 20, and 40 m. The NLOS sweep varies `p_nlos` over 0.00, 0.05, 0.10, 0.20, and 0.30. These parameters have direct physical meaning: position perturbation changes projected range error, while NLOS bias adds a non-negative heavy-tailed propagation residual. Diff remains close to the target overlap region with lower frame completion than fixed or marginal-tail guard across the sweep.

### E. Native Packet-Event Delivery Check

The native packet-event matrix from the previous evaluation is retained as a delivery check. DRR-RAFO achieved original-packet delivery 1.0000, while LQ-PS achieved 0.8333. This supports the route/no-path and delivery side of the evaluation, while the receiver-side timing mechanism is evaluated through controlled arrival-interval Monte Carlo analysis.

### F. Discussion and Limitations

The current native event interface does not expose timing-collision subclasses for external schedules. Therefore, receiver-side overlap risk is evaluated through controlled arrival-interval Monte Carlo analysis, while native packet-event execution is used to check packet delivery and route/no-path outcomes.

## VII. Conclusion

The innovation-focused evaluation shows that ordered residual differentials provide a measurable timing benefit under fixed routes, that route and slot contributions are distinct, and that physical perturbations can be handled without relying on an abstract sensitivity axis. DRR-RAFO is therefore best understood as a joint frame organization method rather than as only link-quality routing or propagation-aware slot sizing.
