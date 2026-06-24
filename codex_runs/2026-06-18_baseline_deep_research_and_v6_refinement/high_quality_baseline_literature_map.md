# High-Quality Baseline Literature Map

## Summary

The screened set contains at least 12 high-quality relevant papers across two adjacent families:

1. scheduling MAC / propagation-delay-aware slot organization;
2. channel-quality, opportunistic, or geographic routing / relay selection.

No paper in the screened set simultaneously matches peer-mobile UUV relay update, external frame schedule semantics, route/order/reuse/guard decision, directed residual-risk evidence, and native packet-level PDR/delay evaluation.

## Scheduling MAC Neighbors

| paper | role | baseline suitability |
|---|---|---|
| AS-MAC, IEEE TMC 2025, DOI `10.1109/tmc.2024.3475428` | AUV-assisted adaptive scheduling MAC for delay reduction | adjacent |
| Adaptive Scheduling MAC for AUV Formation, IEEE IoTJ 2023, DOI `10.1109/jiot.2022.3227265` | AUV formation scheduling reference | adjacent |
| Propagation-Aware Scheduling MAC, IEEE IoTJ 2026, DOI `10.1109/jiot.2025.3642314` | recent propagation-aware AUV scheduling | adjacent |
| Packet-Level Slot Scheduling MAC, IEEE IoTJ 2021, DOI `10.1109/jiot.2021.3056052` | packet-level slot scheduling evidence style | adjacent |
| Graph-based optimal asynchronous scheduling, IJCS 2020, DOI `10.1002/dac.4412` | graph scheduling for large propagation delay | adjacent |
| Joint relay selection and power allocation MAC, IEEE Access 2020, DOI `10.1109/access.2020.2984043` | contains both MAC and relay dimensions | nearest-neighbor |

These works help write Related Work and motivate scheduling baselines. They are not direct baselines because their control message models, AUV-assisted roles, or scheduling semantics differ from the paper's external frame schedule.

## Link-Quality / Relay-Routing Neighbors

| paper | role | baseline suitability |
|---|---|---|
| CARP, Ad Hoc Networks 2015, DOI `10.1016/j.adhoc.2014.07.014` | channel-aware route selection | nearest-neighbor |
| E-CARP, IEEE Sensors Journal 2016, DOI `10.1109/jsen.2015.2437904` | energy and channel-aware route selection | nearest-neighbor |
| HydroCast, IEEE TVT 2016, DOI `10.1109/tvt.2015.2395434` | opportunistic pressure routing | related work only |
| DBR, LNCS 2008, DOI `10.1007/978-3-540-79549-0_7` | canonical depth-based forwarding | related work only |
| VBF, LNCS 2005, DOI `10.1007/11502593_14` | canonical vector-based forwarding | related work only |
| GEDAR, IEEE ICC 2014, DOI `10.1109/icc.2014.6883327` | geographic and opportunistic routing with depth adjustment | related work only |
| Channel-aware two-hop cooperative routing, IEEE Access 2019, DOI `10.1109/access.2019.2916185` | two-hop relay/channel comparator | nearest-neighbor |
| Link Quality-based Routing Protocol, ICCCNT 2020, DOI `10.1109/icccnt49239.2020.9225289` | direct link-quality routing comparator family | nearest-neighbor |
| Enhanced Link Quality-based Routing Protocol, ICCCNT 2023, DOI `10.1109/icccnt56998.2023.10306839` | recent link-quality routing comparator | nearest-neighbor |

These papers motivate the internal `channel_quality_route_only` baseline. They do not define a fair drop-in direct baseline because reproducing them would require their own route discovery, packet forwarding, control-state, void handling, or energy model rather than only changing external frame schedules.

## Baseline Decision

The nearest implementable fair comparator is not a named protocol reproduction. It is an internal route-only ablation:

```text
channel_quality_route_only
```

This baseline selects routes using route availability / link-quality risk proxy, keeps only a small fixed guard, and does not use ordered directed residual-risk differential tails or RAFO order/reuse/guard optimization. It answers whether the native packet gains are only route-quality gains.
