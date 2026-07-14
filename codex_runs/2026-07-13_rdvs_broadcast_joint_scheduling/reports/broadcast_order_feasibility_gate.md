# Broadcast Order Feasibility Gate

order_value_gate_pass = yes

## Pre-registered design

- node counts: [5, 7, 9]
- residual regimes: ['E2', 'E4', 'E6']
- independent seeds: 10
- history length: 48 cycles
- epsilon: 0.05
- comparison: fixed nominal-delay order vs exact residual order vs heuristic residual order

## Gate evidence

- mean G_order in E2: 15.358%
- mean G_order in E4: 12.482%
- mean G_order in E6: 7.572%
- pooled paired-bootstrap G_order CI at N=5: [7.181%, 9.176%]
- pooled paired-bootstrap G_order CI at N=7: [9.713%, 12.024%]
- pooled paired-bootstrap G_order CI at N=9: [14.154%, 18.322%]
- regimes meeting mean G_order >= 2.0%: ['E2', 'E4', 'E6']
- node counts with paired-bootstrap lower bound > 0: [5, 7, 9]
- heuristic error smaller than fixed-order gap in every regime/scale group: yes
- at least 80% of seeds positive in every group: yes

## Decision

The gate passes. The residual-calibrated directed transition matrix creates reproducible cyclic-order value without traffic priorities, routes, relays, or artificial deadlines. Full broadcast reconstruction may proceed.
