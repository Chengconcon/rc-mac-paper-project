# Route-Slot Mechanism Decomposition Report

The decomposition uses four combinations: LQ+Prop, LQ+Diff, DRR+Prop, and DRR-RAFO.

LQ+Diff versus LQ+Prop: overlap changes from `0.0871` to `0.0070` under the same route basis.
DRR+Prop versus LQ+Prop: route-failed originals change from `1.45` to `0.10` under propagation slotting.
DRR-RAFO versus DRR+Prop: frame completion changes from `0.998` s to `1.293` s after differential guard is added.
DRR-RAFO versus LQ+Diff: delivery changes from `0.8680` to `0.9805` when DRR route/order/reuse is added on top of differential slotting.

route_slot_decomposition_status = complete
