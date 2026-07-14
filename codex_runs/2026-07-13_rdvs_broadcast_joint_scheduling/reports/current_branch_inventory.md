# Current Branch Inventory

## Scope audited

The audit starts from `codex/rc-cfm-discussion-20260713` at commit `8fb155d`. The frozen collection snapshot is retained under `legacy_collection_case/`; none of its numerical results are treated as broadcast evidence.

## Directly reusable components

| Component | Source | Reuse decision |
|---|---|---|
| Receiver-side packet settlement | `receiver_window_adapter.py` in the sibling baseline workspace | Reuse. It already supports arbitrary directed `(tx, rx)` observations, cross-link interference, EESM-SINR, capture, length-scaled PER, and half-duplex conflicts. |
| Bellhop arrival database | `woa23_april_18n150e_native_arrivals.json` | Reuse read-only. It contains 5 source depths, 5 receiver depths, and 1001 ranges from 0 to 5000 m at 5 m spacing. |
| WOA/Bellhop source provenance | prior RC-CFM source manifests | Reuse hashes and immutable source files; materialize a new all-directed-pair link table for each broadcast geometry. |
| IEEE plotting style | prior `run_rc_cfm_unified_final.py` | Reuse typography, line widths, markers, export formats, and confidence-interval conventions. |
| Fixed-seed packet randomness | stable packet-id hashing in the receiver adapter | Reuse to preserve same-seed paired fairness. |

## Components that must change from H x N to H x N x N

| Component | Old collection representation | Required broadcast representation |
|---|---|---|
| Residual history | one residual per member-to-coordinator link | one residual for every directed member pair `r[i,k,t]`, `i != k` |
| Nominal delay | vector `tau[i]` | directed matrix `tau[i,k]` |
| Receive-window extension | vector `w[i]` | directed matrix `w[i,k]` |
| Residual generation | member-level/common sink trace | receiver-common and link-specific mechanisms over all directed links |
| Packet events | N intended receptions per frame | N(N-1) intended receptions per broadcast cycle |
| Overlap statistic | pairwise windows at one sink | pairwise receive-window violations pooled over all common receivers |

## Components requiring new implementation

- RC-BFM directed transition sample `Y_ij,t` over every common receiver and the next transmitter's half-duplex constraint.
- Empirical directed transition cost matrix `c_ij^(epsilon)` with conservative fallback accounting.
- Fixed-order cyclic recursion and wrap-around frame boundary.
- Exact asymmetric Hamiltonian cycle solver for N <= 10.
- Bounded multi-start directed heuristic with nearest-neighbor seeds and directed relocate/2-opt/Or-opt improvement.
- Full broadcast packet evaluator that emits N(N-1) intended receptions for each source-packet cycle.
- Broadcast-specific E1-E6 link residual generator, risk calibration, node-scale matrix, external baselines, two-factor ablation, exactness/runtime study, and 120-cycle dynamic sequence.

## Bellhop completeness finding

The materialized legacy table contains all 30 directed links for one six-node geometry, but is not sufficient for N=7, 9, 10, 12, 16, or 20 by itself. The underlying persisted Bellhop arrival database is a range/source-depth/receiver-depth grid rather than a single-sink trace. For any selected geometry within 0--5000 m and depths 500--700 m, it can produce a distinct geometry-indexed observation for every directed pair. The new run must materialize and validate exactly N(N-1) directed rows for each tested geometry and record the nearest Bellhop grid coordinates.

No coordinator-link residual is copied to other receivers, and no random delay substitutes for Bellhop nominal propagation or multipath evidence.

## NS-3/packet-interface finding

The generic receiver settlement interface accepts arbitrary `Transmission(tx_id, rx_id)` objects and a channel mapping keyed by `(tx_id, rx_id)`. It therefore supports one source broadcast represented as N-1 intended receptions and evaluates interference at each receiver. The legacy `cascade_packet_evaluator.py` wrapper is collection-specific because it hard-codes `rx_id=0` and creates only N packet events. The wrapper cannot be reused unchanged.

## Current figure provenance

| Legacy figure | Generator | Data | Broadcast reuse |
|---|---|---|---|
| Fig. 3 calibration | `run_rc_cfm_unified_final.py::run_calibration` | `fig3_calibration_*.csv` | Style only; rerun required. |
| Fig. 4--11 scale/environment | `run_rc_cfm_unified_final.py::run_main_matrix` | `network_scale_*.csv`, `environment_*.csv` | Style only; rerun required. |
| Fig. 12 ablation | `run_rc_cfm_unified_final.py::run_ablation` | `fig12_ablation_*.csv` | No numerical reuse. |
| Fig. 13 order/runtime | `run_rc_cfm_unified_final.py::run_order_validation` | `fig13_order_optimality_runtime.csv` | No numerical reuse; old objective is single-receiver collection. |
| Fig. 14 dynamics | `run_rc_cfm_unified_final.py::run_dynamic` | `fig14_dynamic_frames.csv` | Plot structure only; rerun required. |

## Data or figures without a generator in the Git branch

The discussion branch contains the latest figures, CSV files, and reports, but not the exact RC-CFM generation scripts. Those scripts were located in the sibling `MAC_baseline_v6/experiments/rc_mac_closed_loop` workspace and are copied into the frozen legacy archive for traceability. This is an audit gap in the prior branch, not permission to infer or reuse its values.

