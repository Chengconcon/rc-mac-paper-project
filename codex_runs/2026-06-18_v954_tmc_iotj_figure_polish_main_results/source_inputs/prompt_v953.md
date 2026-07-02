ڼĲֿ `Chengconcon/rc-mac-paper-project`

ǰ֧Ϊ

```bash
codex/round-v953-figure-system-two-level-cascaded-eval
```

봴·֧

```bash
git checkout codex/round-v953-figure-system-two-level-cascaded-eval
git pull
git checkout -b codex/round-v954-tmc-iotj-figure-polish-main-results
```

 **v9.5.4 ͼͼع**
ע⣺**Fig. 1  Fig. 2 ʹûѾɲȷϵİ汾ټ顢ػ Codex ֮ǰɵ Fig. 1 / Fig. 2**

صֻ

```text
Fig. 3
Fig. 4
Fig. 5
Fig. 6
Fig. 7
Fig. 8
Fig. 9
Fig. 10
```

Ŀ Fig. 3CFig. 10 ͼ߼Ӿӽ AS-MACAB-MAC Լ IEEE TMC / IEEE IoTJ ˮ MAC / ĵַʽ

룺

```text
codex_runs/2026-06-18_v954_tmc_iotj_figure_polish_main_results/
```

ͬʱ£

```text
paper_latest.md
overleaf/main.tex
overleaf/figures/*
overleaf/tables/*
overleaf.zip
```

---

# 0. Permanent Git Submission Rule

ÿһ Codex ύġͼݡűͱ档°ûύ Gitʧܡ

ֱύ

```text
1.  Markdown ģ
   - codex_runs/2026-06-18_v954_tmc_iotj_figure_polish_main_results/paper_RC_FTM_PDM_full_manuscript_v954_figure_polished.md
   - paper_latest.md

2. Overleaf ̣
   - overleaf/main.tex
   - overleaf/references.bib
   - overleaf/figures/*
   - overleaf/tables/*
   - overleaf/README_overleaf.md
   - overleaf.zip

3. ͼݡű
   - figures/*
   - tables/*
   - data/*
   - scripts/*
   - scripts/figures/*
   - scripts/baselines/nspp_mac.py
   - scripts/baselines/nspp_mac_adapter.py
   - scripts/tests/test_nspp_mac.py

4. ±棺
   - figure_style_audit_tmc_iotj_report.md
   - figure_redundancy_audit_report.md
   - fig3_to_fig10_redesign_report.md
   - fig5_physical_regime_explanation_report.md
   - fig8_main_tradeoff_redesign_report.md
   - fig9_robustness_simplification_report.md
   - fig10_boundary_check_simplification_report.md
   - figure_quality_gate_report.md
   - figure_reference_consistency_report.md
   - final_quality_gate_report.md
```

ɺִУ

```bash
git status
git diff --stat
git add .
git commit -m "Polish Fig. 3-10 for TMC IoTJ style and main-result clarity"
git push -u origin codex/round-v954-tmc-iotj-figure-polish-main-results
```

ջظ

```text
branch = codex/round-v954-tmc-iotj-figure-polish-main-results
commit = <actual commit hash>

latest_paper_path = codex_runs/2026-06-18_v954_tmc_iotj_figure_polish_main_results/paper_RC_FTM_PDM_full_manuscript_v954_figure_polished.md
paper_latest_path = paper_latest.md
overleaf_path = overleaf/main.tex
overleaf_zip_path = overleaf.zip

overall_status = complete / failed
```

---

# 1. ضļ

ʼǰĶ

```text
paper_latest.md
overleaf/main.tex

codex_runs/2026-06-18_v953_figure_system_two_level_cascaded_eval/final_quality_gate_report.md
codex_runs/2026-06-18_v953_figure_system_two_level_cascaded_eval/figure_reference_consistency_report.md
codex_runs/2026-06-18_v953_figure_system_two_level_cascaded_eval/fig5_nonredundancy_and_regime_report.md
codex_runs/2026-06-18_v953_figure_system_two_level_cascaded_eval/nspp_costed_fairness_report.md
codex_runs/2026-06-18_v953_figure_system_two_level_cascaded_eval/full_drr_rafo_eval_report.md

overleaf/tables/table_figure_claim_alignment.tex
overleaf/tables/table_fig8_cascaded_full_algorithm_summary.tex
overleaf/tables/table_fig5_residual_regime_nonredundant.tex
```

Щļ·ڣʵ·

```bash
find . -iname "*fig5*" -o -iname "*fig8*" -o -iname "*figure*claim*" -o -iname "*nspp*fair*" -o -iname "*drr*rafo*"
```

ʵ·д룺

```text
codex_runs/2026-06-18_v954_tmc_iotj_figure_polish_main_results/input_file_audit_report.md
```

---

# 2. ͼԭ

## 2.1  Fig. 1  Fig. 2

ֱأ

```text
1. Fig. 1 ʹûɵհ汾
2. Fig. 2 ʹûɵհ汾
3. ػ Fig. 1
4. ػ Fig. 2
5.  Codex ֮ǰɵ Fig. 1 / Fig. 2
6. ֻȷ Overleaf  Markdown  Fig. 1 / Fig. 2 ļ·ú caption ȷ
```

ֿ Fig. 1 / Fig. 2 ûɵİ汾벻Ҫƾµͼֻڱд

```text
fig1_user_final_asset_missing = yes / no
fig2_user_final_asset_missing = yes / no
```

ûʲѾֿ⣬븴Ƶ

```text
figures/fig1_problem_scenario_model.pdf
figures/fig1_problem_scenario_model.svg
figures/fig1_problem_scenario_model.png
overleaf/figures/fig1_problem_scenario_model.pdf

figures/fig2_two_level_cascaded_platform.pdf
figures/fig2_two_level_cascaded_platform.svg
figures/fig2_two_level_cascaded_platform.png
overleaf/figures/fig2_two_level_cascaded_platform.pdf
```

## 2.2 Fig. 3CFig. 10 Ŀ

Fig. 3CFig. 10 γ߼

```text
Fig. 3ΪʲôҪ residual differential
Fig. 4ԣΪʲô i->j  j->i һ
Fig. 5Ʊ߽磬ʲôʱ DiffGuard ̣ʲôʱ䳤
Fig. 6guard-level isolationͬһ· guard Ե Pareto
Fig. 7route-slot decomposition ͶΣ
Fig. 8ƽ̨㷨ܶԱȣ
Fig. 9ƽ̨ / Ŷ³ԣ
Fig. 10ƽ̨ rotating receiver / topology variation ߽顣
```

## 2.3 ͼ

ֹ Fig. 11 ͼ
ֹбתͼ
ֹ Fig. 3CFig. 10 ɡȫ dashboard

Ŀǣ

```text
ࣻ
ǿͼ
ÿͼֻشһ⣻
 Fig. 8 Ϊǿͼ
 Fig. 9  Fig. 10 Ϊ³ / ߽֤ͼ
```

---

# 3. ģ TMC / IoTJ / ˮ MAC ĵͼ

## 3.1

棺

```text
figure_style_audit_tmc_iotj_report.md
```

ܽ IEEE TMC / IEEE IoTJ / ˮ MAC / scheduled MAC ͼĳ񣬱

```text
1. ͼͨʹͼPareto ɢͼCDF/CCDF״ͼ
2. ÿͼ 3C6 ߣ 8 ϣ
3. ÿʵȷڵҵءƶԡŶǿȡŵ
4. ͼҪᣬҪָ̫ꣻ
5. ؼ䡢׼Ӱ Monte Carlo ˵
6. ɫ marker ȫͼһ£
7. ķʹĿ marker / ܹͣȻڣ
8. baseline ̫࣬ͼȱǿ baseline
9. ͼע˵ʵ㼶controlled simulation  cascaded platform
10. ⲿЭڲ guard ablation ͬһ㼶С
```

ҪѾ AS-MAC  AB-MAC
û AS-MAC / AB-MAC ԭʼͼݣҪ˵ȫԱֻ˵ TMC / IoTJ ĵͼ֯Ӿ񡱡

## 3.2 ͳһӾ淶

 Fig. 3CFig. 10 ͳһͼ淶

```text
1. 壺IEEE ɶ 8C10 pt
2. ߿1.4C1.8 pt
3. marker size5C7
4. PDF + SVG + PNG
5. ʹ 3D ͼ
6. ʹ˫ y ᣬǱȷ˵Ҫԣ
7. ʹù
8. ʹòʺɫ
9. ķ DRR-RAFO ʹͳһǿʽ
10. LinkGuard-RAFONSPP-MACDRR-RAFO  Fig. 8CFig. 10 бһɫ marker
11. Controlled simulation ͼ DiffGuard  guard component
12. Cascaded platform ͼ DRR-RAFO 㷨
```

鷽ͳһ

```text
Controlled layer:
PropOnly
FixedGuard
GaussGuard
LinkGuard
DiffGuard

Route-slot decomposition:
LQ-Prop
LQ-Diff
DRR-Prop
DRR-Diff

Cascaded platform:
PropOnly
FixedGuard-RAFO
GaussGuard-RAFO
LinkGuard-RAFO
NSPP-MAC
DRR-RAFO
```

---

# 4.

棺

```text
figure_redundancy_audit_report.md
```

ͼжϣ

```text
Fig. 3 Ƿ Fig. 5 ظ
Fig. 4 Ƿ Fig. 6 ظ
Fig. 5 ͼ֮Ƿظ
Fig. 6  Fig. 7 Ƿͬһ ablation
Fig. 8 Ƿ Fig. 9 ָظ
Fig. 9  Fig. 10 ǷǷ³ԣû֣
```



```text
redundant_or_overlapping_figures = <list>
action = keep / compress / merge / move_to_table
reason = <short reason>
```

Ҫ

```text
1. Fig. 3
2. Fig. 4
3. Fig. 5 ѹΪͼ
4. Fig. 6 Ϊ Pareto
5. Fig. 7 ѹҪͼռ䣻
6. Fig. 8 صػ
7. Fig. 9 Ϊ³ߣ
8. Fig. 10 Ϊ߽顣
```

---

# 5. Fig. 3 ػҪ󣺲в۶

ļ

```text
figures/fig3_residual_differential_theory.pdf
figures/fig3_residual_differential_theory.svg
figures/fig3_residual_differential_theory.png
overleaf/figures/fig3_residual_differential_theory.pdf
```

Ŀ꣺

```text
һ˵receiver-side overlap ȡͻԵв·вԵ tail
```

ṹ

```text
Fig. 3(a)single-link residual distributions
    - link i residual
    - link j residual
    -  marginal quantile

Fig. 3(b)ordered differential residual distribution Z_{i->j}
    -  Q_{1-epsilon}(Z_{i->j})
    - Ӱ tail

Fig. 3(c)arrival intervals at receiver
    -  arrival interval
    - ʾ overlap event  relative residual
```

ͼҪ

```text
1.  NSPP-MAC
2.  DRR-RAFO
3. Ƚ㷨
4. ̫ residual windows
5. ͼעȷControlled residual-window evidence
```

ĶӦӦࣺ

```text
Fig. 3 shows why the scheduling guard must be tied to the ordered receiver-side residual differential rather than to two independent marginal residual tails.
```

---

# 6. Fig. 4 ػҪͻԷ

ļ

```text
figures/fig4_ordered_guard_asymmetry.pdf
figures/fig4_ordered_guard_asymmetry.svg
figures/fig4_ordered_guard_asymmetry.png
overleaf/figures/fig4_ordered_guard_asymmetry.pdf
```

Ŀ꣺

```text
˵ i->j  j->i  guard / lower bound һԻıƿ
```

ṹ

```text
Fig. 4(a)same conflict pair, two orders
    - i before j
    - j before i

Fig. 4(b)Q_{1-epsilon}(Z_{i->j}) vs Q_{1-epsilon}(Z_{j->i})
    -  paired bar  paired point plot
    - ʾת quantile ı

Fig. 4(c)slot lower-bound bottleneck under two orders
    - ʾ lower bound / bottleneck edge 仯
```

Ҫ

```text
1. Э飻
2.  goodput
3.  NSPP-MAC
4. ̫෽ߣ
5.  dominant ordered pair
6. ͼעȷControlled evidence for ordered guard asymmetry
```

---

# 7. Fig. 5 ػҪresidual regime ͼ

ļ

```text
figures/fig5_residual_regime_nonredundant.pdf
figures/fig5_residual_regime_nonredundant.svg
figures/fig5_residual_regime_nonredundant.png
overleaf/figures/fig5_residual_regime_nonredundant.pdf
```

ǰ⣺

```text
 Fig. 5 жΪ repeated expression
ǰ v9.5.3 ȻѸΪĸ panel anti-correlated-bursty regime ϵӽ -0.99ܱΪΪ졣
```

ֱ£

```text
1.  Fig. 5 ķṹ
2.  extreme regime ͣѧ
```

ṹ

```text
Fig. 5(a)residual covariance / differential-tail indicator
    - չʾ common-cancelindependentopposed-geometryone-link-NLOSheavy-tailanti-correlated-bursty
    - ֻʾ correlationҲʾ differential tail indicator

Fig. 5(b)DiffGuard / LinkGuard guard ratio
    - ratio < 1DiffGuard
    - ratio > 1DiffGuard
    -  horizontal line at 1

Fig. 5(c)receiver-side overlap rate
    - ˵ guard ̻Ŵ overlap Ƿɿ

Fig. 5(d)frame completion time
    - ˵ƴ
```



```text
common-cancelDiffGuard < LinkGuard
anti-correlated-bursty  asymmetric severe NLOSDiffGuard > LinkGuard
```

ͼעд

```text
The anti-correlated-bursty regime is a stress-test boundary case, not the default ocean condition. It represents ordered differential-tail amplification caused by asymmetric NLOS delay and opposite residual shifts across the two conflicting arrivals.
```

棺

```text
fig5_physical_regime_explanation_report.md
```



```text
anti_correlated_regime_used = yes / no
anti_correlated_regime_physical_explanation = <text>
anti_correlated_regime_marked_as_stress_test = yes / no
diffguard_smaller_than_linkguard_regime = <list>
diffguard_larger_than_linkguard_regime = <list>
fig5_nonredundancy_status = complete / failed
fig5_extreme_regime_overclaim_risk = low / medium / high
```

---

# 8. Fig. 6 ػҪfixed-route guard-level Pareto

ļ

```text
figures/fig6_fixed_route_guard_pareto.pdf
figures/fig6_fixed_route_guard_pareto.svg
figures/fig6_fixed_route_guard_pareto.png
overleaf/figures/fig6_fixed_route_guard_pareto.pdf
```

Ŀ꣺

```text
 guard ƣͬһ·ɡͬһ trafficͬһ packet durationͬһ residual windowֻı guard policy  risk budget
```

ֻ

```text
PropOnly
FixedGuard
GaussGuard
LinkGuard
DiffGuard
```

ֹ

```text
NSPP-MAC
DRR-RAFO
LinkGuard-RAFO
FixedGuard-RAFO
Эǩ
```

ͼΣ

```text
Fig. 6(a)overlap rate vs frame completion time Pareto
Fig. 6(b)guard overhead vs target risk / epsilon
Fig. 6(c)zoomed target-risk region
```

Ҫ

```text
1.  Pareto Ϊ
2. ֻ״ͼ
3. Ҫֱӱ tradeoff
4. Ŀ epsilon=0.05  target overlap region
5. ˵ DiffGuard ı overlap-delay tradeoffȫš
```

---

# 9. Fig. 7 ػҪroute-slot decomposition + parameter fixing

ļ

```text
figures/fig7_route_slot_parameter_fixing.pdf
figures/fig7_route_slot_parameter_fixing.svg
figures/fig7_route_slot_parameter_fixing.png
overleaf/figures/fig7_route_slot_parameter_fixing.pdf
```

ǰգ

```text
Fig. 7  Fig. 6  controlled layer ablationԵࡣ
```

Ŀ꣺

```text
 Fig. 7 ѹɡroute-slot decomposition + parameter fixingͼҪ Fig. 8 ͼĿռ䡣
```

ṹ

```text
Fig. 7(a)route / order / guard decomposition
    - LQ-Prop
    - LQ-Diff
    - DRR-Prop
    - DRR-Diff

Fig. 7(b)parameter fixing summary
    - epsilon
    - residual window interface
    - reuse screening
    - frame selection objective
```

ߣ

```text
Fig. 7(a)delivery-goodput tradeoff for decomposition
Fig. 7(b)route-failed originals / overlap
Fig. 7(c)fixed parameter table embedded as compact panel
```

Ҫ

```text
1. ͼ Fig. 8 С
2.  6 㷨
3.  NSPP-MAC
4.  DRR-RAFO vs NSPP ıȽϣ
5. ֻ񡰽뼶ƽ̨ǰζΡ
```

 Fig. 7 Ե̫أ԰Ѳ

```text
overleaf/tables/table_parameter_fixing_summary.tex
```

---

# 10. Fig. 8 صػƽ̨㷨ͼ

ļ

```text
figures/fig8_cascaded_full_algorithm_comparison.pdf
figures/fig8_cascaded_full_algorithm_comparison.svg
figures/fig8_cascaded_full_algorithm_comparison.png
overleaf/figures/fig8_cascaded_full_algorithm_comparison.pdf
```

ǱҪͼ
Fig. 8 ΪȫͼԱ TMC / IoTJ ġͼ

## 10.1



```text
PropOnly
FixedGuard-RAFO
GaussGuard-RAFO
LinkGuard-RAFO
NSPP-MAC
DRR-RAFO
```

У

```text
NSPP-MAC = costed NSPP-MAC, not timing-only adapter
DRR-RAFO = full order / reuse / frame-selection, not greedy DiffGuard
```

뱣 v9.5.2 / v9.5.3 ޸

```text
nspp_mac_costed_model_status = complete
nspp_mac_timing_only_adapter_used_in_main_figures = no
full_drr_rafo_order_reuse_frame_selection_status = complete
diffguard_greedy_used_as_main_method = no
```

## 10.2 ͼα

Ҫ Fig. 8 ɶָͨ״ͼ
Ҫöҡ˭ǹھ

ĳ **tradeoff ӽ**

Ƽĸ panel

```text
Fig. 8(a)receiver-side overlap rate vs frame completion time
Fig. 8(b)original delivery vs route-failed originals
Fig. 8(c)goodput vs update interval
Fig. 8(d)p95 packet delay and runtime, or p95 delay vs runtime
```

ݲ֧ scatter grouped tradeoff barsۡ桱ϵ

£

```text
NSPP-MAC is strong in low delay and goodput.
LinkGuard-RAFO is conservative in overlap but pays longer frame/update cost.
DRR-RAFO is not universally best on every metric, but improves the costed overlap-delivery-route-failure tradeoff under full RAFO frame selection.
```

## 10.3 ͻ DRR-RAFO Ƶ

ݵǰժҪDRR-RAFO Ҫǣ

```text
1. frame completion time shorter than LinkGuard-RAFO and NSPP-MAC in the summarized full comparison;
2. route-failed originals lower than major baselines;
3. original delivery close to high baselines;
4. receiver-side overlap much lower than PropOnly but not necessarily lower than conservative LinkGuard;
5. not universal dominance, but better costed tradeoff.
```

ͼбöΪ

```text
DRR-RAFO claims all metrics best.
```

ͼעд

```text
Cascaded-platform full-algorithm comparison under fixed parameters. The result should be read as a costed tradeoff: NSPP-MAC remains a strong low-delay baseline, LinkGuard-RAFO is conservative, and DRR-RAFO improves the overlap-delivery-route-failure tradeoff with shorter frame completion under the full RAFO frame-selection model.
```

## 10.4 ͳƿŶ

жݣӣ

```text
error bars
confidence intervals
standard deviation shading
Monte Carlo run count in caption
```

ʱֻժҪݣڱд

```text
fig8_statistical_interval_status = unavailable / partial / complete
```

ɶ seed / ೡͳƣҪֻõ

棺

```text
fig8_main_tradeoff_redesign_report.md
```



```text
fig8_plot_type = scatter_tradeoff / grouped_tradeoff / other
main_methods_included = <list>
nspp_mac_costed = yes / no
drr_rafo_full = yes / no
universal_dominance_claim_removed = yes / no
tradeoff_message_status = complete / failed
statistical_interval_status = complete / partial / unavailable
fig8_main_result_quality_status = complete / failed
```

---

# 11. Fig. 9 ػҪ󣺼ƽ̨³ͼ

ļ

```text
figures/fig9_cascaded_robustness.pdf
figures/fig9_cascaded_robustness.svg
figures/fig9_cascaded_robustness.png
overleaf/figures/fig9_cascaded_robustness.pdf
```

Ŀ꣺

```text
ƽ̨» / Ŷǿʱ㷨ǷȽ
```

ǰգ

```text
 Fig. 9 ֻͨ sigma_p / p_nlos sweepƽ̨
̫̫࣬ң
ָ̫࣬ Fig. 8 ظ
```

## 11.1

 Fig. 9 ֻ 3C4

```text
NSPP-MAC
LinkGuard-RAFO
DRR-RAFO
PropOnly  GaussGuard-RAFO
```

ҪĬ 6 ȫȥ
Ҫ 6 ֻڱиͼʾ baseline

## 11.2

ּƽ̨壬ʹã

```text
environmental mismatch level
WOA profile variation
sound-speed mismatch level
Bellhop excess-delay spread
NLOS-like delay severity
```

ʹ (\sigma_p) / (p_{\mathrm{nlos}})ͼע˵ͨ WOA/Bellhop/packet-event interface ע룬ͨ sweep

## 11.3 ͼ

Ƽ

```text
Fig. 9(a)receiver-side overlap rate vs environmental mismatch
Fig. 9(b)original delivery vs environmental mismatch
Fig. 9(c)update interval vs environmental mismatch
Fig. 9(d)p95 delay vs environmental mismatch
```

Ҫ

```text
1.  cascaded-platform robustness controlled tuning
2. ̶
3. ̫෽
4. Ҫ
5.
6. ͼעд fixed parameters from Fig. 7
```

棺

```text
fig9_robustness_simplification_report.md
```



```text
methods_shown = <list>
methods_in_full_table = <list>
cascaded_input_used = yes / no
controlled_tuning_sweep_removed = yes / no
metric_count_in_figure = <number>
fig9_curve_clutter_status = low / medium / high
fig9_robustness_quality_status = complete / failed
```

---

# 12. Fig. 10 ػҪrotating receiver / topology variation ߽֤

ļ

```text
figures/fig10_cascaded_rotating_receiver_topology.pdf
figures/fig10_cascaded_rotating_receiver_topology.svg
figures/fig10_cascaded_rotating_receiver_topology.png
overleaf/figures/fig10_cascaded_rotating_receiver_topology.pdf
```

Ŀ꣺

```text
֤ fixed sink / static star topology
```

ǰգ

```text
Fig. 10  Fig. 9 ܿ³ͼࡣ
```

ֱ Fig. 10 **߽ͼ**һܾ

ṹ

```text
Fig. 10(a)receiver rotation sequence / topology snapshots
Fig. 10(b)overlap rate across local receiver index
Fig. 10(c)route-failed originals or original delivery across local receiver index
Fig. 10(d)frame completion or p95 delay across receiver index
```

ֻ

```text
NSPP-MAC
LinkGuard-RAFO
DRR-RAFO
```

Ҫʱ PropOnly Ϊ½οҪ 6 ߡ

ͼע˵

```text
This figure checks receiver rotation and topology variation under the cascaded packet-event interface. It is a boundary check, not a general routing-protocol evaluation.
```

棺

```text
fig10_boundary_check_simplification_report.md
```



```text
receiver_rotation_sequence_used = yes / no
topology_variation_used = yes / no
methods_shown = <list>
metric_count_in_figure = <number>
fixed_sink_artifact_check_status = complete / failed
general_routing_overclaim_removed = yes / no
fig10_boundary_quality_status = complete / failed
```

---

# 13. ޸

## 13.1 Figure-claim alignment table

£

```text
overleaf/tables/table_figure_claim_alignment.tex
```

ֻ figure / file / layer
 claim / role С

ʽ

```text
figure | layer | role | main claim supported
```

磺

```text
Fig. 3 | controlled | residual variable | receiver-side differential is the relevant timing variable
Fig. 4 | controlled | directionality | ordered pair reversal changes guard/lower bound
Fig. 5 | controlled | regime mechanism | DiffGuard shrinks or expands with differential tail
Fig. 6 | controlled | guard isolation | guard policy changes overlap-delay Pareto under fixed route
Fig. 7 | controlled | decomposition | route/order/guard components fix parameters before cascaded evaluation
Fig. 8 | cascaded | main comparison | DRR-RAFO improves costed overlap-delivery-route-failure tradeoff
Fig. 9 | cascaded | robustness | DRR-RAFO remains stable under environmental mismatch
Fig. 10 | cascaded | boundary check | conclusions are not fixed-sink/static-star artifacts
```

## 13.2 Fig. 8 summary table

ǰԱӣ

```text
goodput
update_interval
p95_packet_delay
runtime
```

Щָݣͼ롣
ûУȱʧд뱨棬Ҫ졣

## 13.3 Fig. 5 mechanism table

ǰ table ֻ corr_link0_link1Ϣ̫١
벹䣺

```text
differential_tail_indicator
linkguard_guard
diffguard_guard
guard_ratio
overlap_rate
frame_completion_time
regime_type = default / stress-test
```

ȱݣ´ӽűɡҪֻ correlation

---

# 14. ޸Ҫ

ʵ½ıͼ

## 14.1 Fig. 8

д tradeoffдȫʤ

˼

```text
Fig. 8 is not intended to show universal dominance. NSPP-MAC remains competitive in low-delay and goodput-oriented regions. LinkGuard-RAFO gives conservative overlap protection with longer update cost. DRR-RAFO provides a shorter-frame, lower-route-failure operating point while keeping overlap and delivery within the desired range.
```

## 14.2 Fig. 5  regime

д

```text
The anti-correlated-bursty regime is included as a stress-test boundary, not as the default ocean condition.
```

## 14.3 Fig. 9 ƽ̨

д

```text
Fig. 9 is not a parameter-tuning sweep. The parameters fixed by the controlled layer are held constant.
```

## 14.4 Fig. 10 ߽

д

```text
Fig. 10 checks receiver rotation and topology variation. It does not claim general network-layer routing.
```

---

# 15. ͼ

ɣ

```text
figure_quality_gate_report.md
```



```text
fig3_status = complete / failed
fig4_status = complete / failed
fig5_status = complete / failed
fig6_status = complete / failed
fig7_status = complete / failed
fig8_status = complete / failed
fig9_status = complete / failed
fig10_status = complete / failed

fig3_theory_variable_clear = yes / no
fig4_directionality_clear = yes / no
fig5_nonredundant_panels = yes / no
fig5_stress_test_explained = yes / no
fig6_guard_level_no_nspp = yes / no
fig7_compressed_auxiliary_role = yes / no
fig8_main_tradeoff_clear = yes / no
fig8_universal_dominance_claim_removed = yes / no
fig9_curve_clutter_status = low / medium / high
fig10_boundary_check_role_clear = yes / no

same_color_marker_mapping_across_figures = yes / no
no_3d_plots = yes / no
no_dual_y_axis = yes / no
error_bars_or_ci_status = complete / partial / unavailable
all_figures_pdf_svg_png = yes / no
overleaf_figure_paths_valid = yes / no
```

Ŀ꣺

```text
fig3_status = complete
fig4_status = complete
fig5_status = complete
fig6_status = complete
fig7_status = complete
fig8_status = complete
fig9_status = complete
fig10_status = complete

fig3_theory_variable_clear = yes
fig4_directionality_clear = yes
fig5_nonredundant_panels = yes
fig5_stress_test_explained = yes
fig6_guard_level_no_nspp = yes
fig7_compressed_auxiliary_role = yes
fig8_main_tradeoff_clear = yes
fig8_universal_dominance_claim_removed = yes
fig9_curve_clutter_status = low
fig10_boundary_check_role_clear = yes

same_color_marker_mapping_across_figures = yes
no_3d_plots = yes
no_dual_y_axis = yes
all_figures_pdf_svg_png = yes
overleaf_figure_paths_valid = yes
```

---

# 16.

ɣ

```text
codex_runs/2026-06-18_v954_tmc_iotj_figure_polish_main_results/final_quality_gate_report.md
```



```text
latest_full_paper_committed_status = complete / failed
paper_latest_committed_status = complete / failed

v954_figure_polish_status = complete / failed
fig1_user_version_preserved = yes / no / not_checked
fig2_user_version_preserved = yes / no / not_checked

fig3_to_fig10_redesign_status = complete / failed
figure_style_audit_tmc_iotj_status = complete / failed
figure_redundancy_audit_status = complete / failed

fig5_physical_regime_explanation_status = complete / failed
fig5_stress_test_explained = yes / no
fig5_nonredundancy_status = complete / failed

fig8_main_tradeoff_redesign_status = complete / failed
fig8_main_result_quality_status = complete / failed
fig8_universal_dominance_claim_removed = yes / no

fig9_robustness_simplification_status = complete / failed
fig9_curve_clutter_status = low / medium / high

fig10_boundary_check_simplification_status = complete / failed
fig10_general_routing_overclaim_removed = yes / no

nspp_mac_costed_model_status = complete / failed
nspp_mac_timing_only_adapter_used_in_main_figures = yes / no
full_drr_rafo_order_reuse_frame_selection_status = complete / failed
diffguard_greedy_used_as_main_method = yes / no

figure_claim_alignment_table_status = complete / failed
fig8_summary_table_status = complete / partial / failed
fig5_mechanism_table_status = complete / partial / failed

overleaf_export_status = complete / failed
overleaf_zip_status = complete / failed
latex_syntax_scan_status = complete / failed

figures_committed_status = complete / failed
tables_committed_status = complete / failed
data_committed_status = complete / failed
scripts_committed_status = complete / failed
reports_committed_status = complete / failed
git_submission_status = complete / failed
overall_status = complete / failed
```

Ŀ꣺

```text
v954_figure_polish_status = complete
fig1_user_version_preserved = yes or not_checked
fig2_user_version_preserved = yes or not_checked

fig3_to_fig10_redesign_status = complete
figure_style_audit_tmc_iotj_status = complete
figure_redundancy_audit_status = complete

fig5_physical_regime_explanation_status = complete
fig5_stress_test_explained = yes
fig5_nonredundancy_status = complete

fig8_main_tradeoff_redesign_status = complete
fig8_main_result_quality_status = complete
fig8_universal_dominance_claim_removed = yes

fig9_robustness_simplification_status = complete
fig9_curve_clutter_status = low

fig10_boundary_check_simplification_status = complete
fig10_general_routing_overclaim_removed = yes

nspp_mac_costed_model_status = complete
nspp_mac_timing_only_adapter_used_in_main_figures = no
full_drr_rafo_order_reuse_frame_selection_status = complete
diffguard_greedy_used_as_main_method = no

figure_claim_alignment_table_status = complete
overleaf_export_status = complete
git_submission_status = complete
overall_status = complete
```

---

# 17. ջظʽ

ɺջظ

```text
branch = codex/round-v954-tmc-iotj-figure-polish-main-results
commit = <actual commit hash>

latest_paper_path = codex_runs/2026-06-18_v954_tmc_iotj_figure_polish_main_results/paper_RC_FTM_PDM_full_manuscript_v954_figure_polished.md
paper_latest_path = paper_latest.md
overleaf_path = overleaf/main.tex
overleaf_zip_path = overleaf.zip

fig3_to_fig10_redesign_status = complete / failed
fig8_main_tradeoff_redesign_status = complete / failed
fig9_robustness_simplification_status = complete / failed
fig10_boundary_check_simplification_status = complete / failed
overall_status = complete / failed
```
