# Baseline Problem Audit

This audit records the state of commit `b627894` before any mechanism-aligned redesign or new experiment is run. All values below come from the copied 2026-07-16 raw or summary CSV files.

## 1. Tail-parameter boundary

The previous scan stops at `alpha=0.10`. Both Gaussian Differential and RDVS-MAC show monotonically decreasing survivor-only update interval over the scanned range, so the old rule necessarily selects the upper boundary. For RDVS-MAC, the mean update interval falls from 58.82 s at 0.005 to 50.17 s at 0.10 while scheduling-related failure rises from 0.10% to 0.64% and PDR falls from 99.85% to 99.30%. The scan neither reaches a throughput/AoI reversal nor applies the new 99% PDR and 1% conflict feasibility rule. Therefore 0.10 is not an interior operating point.

## 2. Scale-sweep efficiency and reliability

At 20 nodes, AB-MAC scheduling core obtains 0.474 receiver-copy packet/s/node, 43.42-s update interval, 5.88% collision, and 93.97% PDR. RDVS-MAC obtains 0.379, 50.18 s, 0.60%, and 99.35%, respectively. Fixed-TDMA obtains 0.318, 59.79 s, approximately 0.11% collision, and 99.85% PDR. RDVS-MAC therefore occupies an intermediate reliability-efficiency point, but it does not turn its reliability gain over AB-MAC core into better efficiency under the old metrics. Receiver-copy throughput also rises with node count for reliable scheduled methods because each successful source packet contributes up to `N-1` copies.

## 3. Excess conservatism at high residual severity

At severity 1.0 and 20 nodes, RDVS-MAC provides 99.31% PDR and 0.61% collision but only 0.252 receiver-copy packet/s/node and a 75.31-s update interval. AB-MAC scheduling core provides 77.91% PDR, 21.63% collision, 0.393 packet/s/node, and 57.39 s. The old quantile policy converts nearly all severity growth into interval expansion. Reliability is preserved, but both throughput and freshness become worse than AB-MAC core.

## 4. Fig. 5 overlap and weak attribution

In Common-Mode, Marginal Quantile and Empirical Differential produce the same 37.584-s frame and 38.585-s update interval; Gaussian Differential differs by only 0.003 s. The same near-overlap occurs in Gaussian residuals. In the order ablation, fixed-ID and geometry orders differ by only 0.001 s in Common-Mode and 0.002 s in Gaussian. The old categorical scatter therefore spends two panels on almost coincident points and compares mechanisms without independently tuning them to a common reliability target.

## 5. Why Common-Mode does not verify differential cancellation

The residual generator includes receiver-common error, and this component cancels algebraically in common-receiver residual differences. However, the complete transition cost is the maximum of common-receiver separation and the next-transmitter half-duplex requirement. In the old Common-Mode condition, the half-duplex lower bound dominates most scheduled transitions, so cancellation cannot reduce the maximum. The scenario therefore demonstrates algebraic cancellation but not a protocol-level efficiency gain.

## 6. Receiver-copy throughput scale bias

`network_throughput_packets_per_s_per_node` is implemented as successful reception copies divided by elapsed time and node count. One source packet can contribute `N-1` successes, so the metric changes its transaction value with formation size. It is useful as an auxiliary delivered-copy rate, but it is not the correct primary throughput for a direct all-member broadcast transaction.

## 7. Freshness survivor bias

`average_update_interval_s` includes only ordered source-destination pairs with at least two successful receptions. Permanently failed or sparsely updated pairs disappear from the average. Pair coverage is computed internally, but the main summary CSV and figures omit it. The apparent update interval can therefore improve when the worst pairs stop contributing. Time-average pair AoI over every ordered pair is required as the primary freshness metric.

## 8. Unequal Aloha offered load

Aloha independently places one attempt per node in every fixed 12-s interval. Scheduled methods place one attempt per node in frames of roughly 38-100 s. There is no common periodic state-generation process or common replacement rule. Aloha therefore receives a different offered update rate and elapsed-time structure from scheduled methods.

## 9. Main experiments are not online RDVS-MAC

The scale, severity, and mechanism workers generate a complete independent history once, build one schedule, and repeat that schedule for all evaluation frames. Packet events do not update the history or schedule. These runs are stationary steady-state experiments with independently acquired histories, not online adaptation experiments.

## 10. Control/update inconsistency

Residual-report bytes are divided by the configured update period when computing per-cycle control duration, but main experiments never recompute the schedule every update period. Schedule metadata is charged every cycle for AB-MAC and RDVS, while history insertion and recomputation are absent. The overhead formula, update operation, and evaluation timeline therefore do not describe one executable protocol.

## 11. Dynamic pseudo-replication and smoothing

The dynamic CSV stores frame-level rows, but paired significance correctly aggregates by seed before bootstrapping. The inferential unit is therefore valid. The plotted trajectory, however, applies a centered five-frame rolling mean, which uses future values and is not causal. Recovery hysteresis is not reported explicitly. The dynamic experiment remains supplementary.

## 12. Wrap and control-stage mismatch

The theoretical wrap constraint assigns the entire last-to-first transition cost to the data-frame wrap, so the optimized frame is the sum of all directed transition costs. The packet evaluator then adds the control stage to the inter-cycle elapsed time and thereby supplies extra protection not represented in that optimization. The manuscript simultaneously says control enters adjacent-cycle settlement. The theory, scheduler, and evaluator are not using one wrap convention. This run will adopt the explicit convention that control is part of cross-cycle protection and will update the wrap constraint, frame construction, packet timeline, and tests together.

## 13. Literature and manuscript structure

The bibliography contains 30 entries, but only 19 are cited; 11 entries are unused. Related Work has only two subsections and does not provide the requested formation, general MAC, broadcast scheduling, robust scheduling, and research-gap hierarchy. Introduction contains model symbols and equations before System Model. The three contribution bullets occupy substantially more than six final-column lines. The one-paragraph conclusion contains many symbols, parameters, percentages, and engineering values. `main.tex` uses both `\clearpage` before the conclusion and a one-proof appendix, producing an avoidable structural break.

## Baseline verification

- Isolated run tests: 26 passed.
- Compiled manuscript: 9 US-Letter IEEEtran pages.
- Fonts: embedded; no Type 3 fonts observed.
- Baseline main figures use five figures and two tables, but Fig. 2-5 do not yet satisfy the mechanism-aligned acceptance criteria.
