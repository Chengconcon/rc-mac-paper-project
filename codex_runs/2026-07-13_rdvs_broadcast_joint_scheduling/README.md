# RDVS-MAC Broadcast Joint Scheduling Study

This run rebuilds the previous many-to-one collection study as periodic all-member one-hop state broadcast in one mobile UUV formation.

The immutable research boundary is:

- every member generates one equal-length state packet per cycle;
- every packet is transmitted once and is intended for all other members;
- one temporary organizer publishes the cyclic order and variable slot starts;
- propagation in water may overlap, while receive windows at every receiver must be separated;
- no relay, routing, multi-cluster coordination, traffic priority, or spatial reuse is optimized.

The run is gated. Full paper reconstruction proceeds only if the residual-driven cyclic ordering has measurable value under the preregistered N=5/7/9 and E2/E4/E6 pilot matrix.

## Status

- Branch audit: complete
- Broadcast feasibility gate: passed
- Full experiment matrix: in progress
- Manuscript rewrite: pending full broadcast evidence

The preregistered gate passed for all three tested regimes and node counts. See `reports/broadcast_order_feasibility_gate.md`; no post-hoc parameter amplification or seed removal was used.
