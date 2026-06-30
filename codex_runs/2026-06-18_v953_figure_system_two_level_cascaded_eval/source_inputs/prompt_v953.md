ڼĲֿ `Chengconcon/rc-mac-paper-project`

ǰ֧Ϊ

```bash
codex/round-v952-fair-nspp-full-drr-rafo-eval
```

ǰ commit Ϊ

```bash
46f2a89ed1d34d011a36589f083b35a7c9367d89
```

봴·֧

```bash
git checkout codex/round-v952-fair-nspp-full-drr-rafo-eval
git pull
git checkout -b codex/round-v953-figure-system-two-level-cascaded-eval
```

Ŀǣ**عͼϵʵ½£ʹ Fig. 1 ⳡFig. 2 ʵƽ̨ʵƣFig. 3CFig. 10 ʵ**

ֲǼ򵥸ͼţҪƪĵͼ߼ɣ

```text
Fig. 1ʲô
Fig. 2ʵôƣ
Fig. 3CFig. 7ɿط㣬ۡơڣ
Fig. 8CFig. 10ƽ̨㣬֤κ㷨
```

룺

```text
codex_runs/2026-06-18_v953_figure_system_two_level_cascaded_eval/
```

ͬʱ£

```text
paper_latest.md
overleaf/main.tex
overleaf/references.bib
overleaf.zip
```

---

# 0. Permanent Git Submission Rule

ÿһ Codex  Git ύĺȫ֧Ųϡ°ûύ Gitʧܡ

ֱύ

```text
1.  Markdown ģ
   - codex_runs/2026-06-18_v953_figure_system_two_level_cascaded_eval/paper_RC_FTM_PDM_full_manuscript_v953_two_level_cascaded_eval.md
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
   - scripts/baselines/nspp_mac.py
   - scripts/baselines/nspp_mac_adapter.py
   - scripts/tests/test_nspp_mac.py

4. ±棺
   - figure_system_restructure_report.md
   - fig1_problem_scenario_report.md
   - fig2_platform_two_level_design_report.md
   - controlled_vs_cascaded_evidence_report.md
   - fig5_nonredundancy_and_regime_report.md
   - nspp_costed_fairness_report.md
   - full_drr_rafo_eval_report.md
   - figure_reference_consistency_report.md
   - final_quality_gate_report.md
```

ձִУ

```bash
git status
git diff --stat
git add .
git commit -m "Restructure figures for two-level cascaded evaluation design"
git push -u origin codex/round-v953-figure-system-two-level-cascaded-eval
```

ջظ

```text
branch = codex/round-v953-figure-system-two-level-cascaded-eval
commit = <actual commit hash>

latest_paper_path = codex_runs/2026-06-18_v953_figure_system_two_level_cascaded_eval/paper_RC_FTM_PDM_full_manuscript_v953_two_level_cascaded_eval.md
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

codex_runs/2026-06-18_v951_nspp_mac_name_overleaf_hotfix/final_quality_gate_report.md
codex_runs/2026-06-18_v951_nspp_mac_name_overleaf_hotfix/figure_reference_consistency_report.md

codex_runs/2026-06-18_v952_fair_nspp_full_drr_rafo_eval/final_quality_gate_report.md
codex_runs/2026-06-18_v952_fair_nspp_full_drr_rafo_eval/nspp_costed_fairness_report.md
codex_runs/2026-06-18_v952_fair_nspp_full_drr_rafo_eval/full_drr_rafo_eval_report.md
codex_runs/2026-06-18_v952_fair_nspp_full_drr_rafo_eval/figure_reference_consistency_report.md
```

ĳЩ v9.5.2 ·ڣֿ¹ؼصļ

```bash
find . -iname "*v952*" -o -iname "*nspp*fair*" -o -iname "*full*drr*rafo*" -o -iname "*quality*gate*"
```

ʵ·д룺

```text
codex_runs/2026-06-18_v953_figure_system_two_level_cascaded_eval/input_file_audit_report.md
```

---

# 2. ֺԭ

ֱʵԭ

```text
1. ΡԷۻƽͿʹÿɿط棻
2. ֮㷨Աȱ WOACBellhopCNS-3 ƽ̨нУ
3. Ҫʵ鶼˵ɼƽ̨ʵ飻
4. ҪѼƽֻ̨д supporting replay case study
5. Ҫȷдʵƣ
   һ㣺controlled simulation۽͡ΡԷƸ룻
   ڶ㣺cascaded high-fidelity evaluationڹ̶㷨ƽԱȣ
6. NSPP-MAC ʹ v9.5.2 ޸ͬȴģͣ
7. DRR-RAFO ʹ v9.5.2 ޸ order / reuse / frame-selection ̣
8. 㷨ͼвҪֻѱķ DiffGuardҪ DRR-RAFO
9. DiffGuard ֻΪ guard ƻ۲֣
10. Fig. 1 ʵƽ̨
11. Fig. 2 ⳡ
12. Fig. 3CFig. 10 ʵƣҪɢҶͼ
```

---

# 3. ͼϵ

ȫͼϵΪ 10 ͼ

## Fig. 1ⳡͼڵ

λã

```text
Section III. Peer-Mobile Local Update Frame Model
```

ã

```text
̻Ҫⳡʵƽ̨
```

ݣ

```text
Fig. 1. Peer-mobile local update and relay scenario.

(a) ˮ񳡾
    -  UUV
    - ǰֲն c_k
    -  source  c_k ״̬֪ժҪ
    - direct update
    - one-hop relay
    - receiver-side conflict domain
    - һ֡ receiver ֻΪ c_{k+1}

(b) ͨģͣ
    - source set
    - local receiver c_k
    - direct candidate links
    - relay candidate paths
    - ordered conflict pair at c_k
    - frame-local scheduling
    - variable-slot TDMA with spatial reuse
```

Ҫ

```text
1. Fig. 1 ⳡ + ģ˫ͼ
2. ɾϲɵģͼҪþģͼ³ͼظ
3. Fig. 1  WOABellhopNS-3ʵ̣
4. Fig. 1 ֻش𡰱оʲôͨ⡱
5. ͼ־٣صͻ peer-mobilerotating receiverdirect/relayreceiver-side conflict
```

ļ

```text
figures/fig1_problem_scenario_model.pdf
figures/fig1_problem_scenario_model.svg
figures/fig1_problem_scenario_model.png
overleaf/figures/fig1_problem_scenario_model.pdf
```

---

## Fig. 2ʵƽ̨ʵͼʵ½ڵһ˳λ

λã

```text
Section VI.A. Experimental Design and Cascaded Evaluation Platform
```

ã

```text
̻ɿط桢ƽ̨ܹʵơ
```

ݣ

```text
Fig. 2. Two-level evaluation design and WOACBellhopCNS-3 cascaded platform.

(a) Two-level evaluation design
    Level 1: Controlled simulation
        - Theory validation
        - Parameter tuning
        - Sensitivity analysis
        - Mechanism isolation
    ̶ Level 2
    Level 2: Cascaded high-fidelity evaluation
        - Final algorithm comparison
        - Robustness under environmental mismatch
        - Topology variation / rotating receiver
        - Packet-event realism

(b) Cascaded platform architecture
    WOA data
     Temperature / Salinity / Depth
     Sound-speed profile
     Bellhop ray tracing
     propagation delay / multipath / attenuation / NLOS-like mismatch
     NS-3 / NS3Factory packet-event replay
     residual extraction and delay-state interface
     evaluated MAC algorithms

(c) Algorithm evaluation and metrics
    Algorithms:
        - PropOnly
        - FixedGuard-RAFO
        - GaussGuard-RAFO
        - LinkGuard-RAFO
        - NSPP-MAC
        - DRR-RAFO
    Metrics:
        - receiver-side overlap rate
        - frame completion time
        - original delivery
        - route-failed originals
        - update interval
        - goodput
        - p95 delay
        - runtime
    Common metric interface:
        - controlled simulation  cascaded replay ʹͬһָӿڡ
```

Ҫ

```text
1. Fig. 2 ʵ½ڵһͼ
2. Fig. 2 ȷ controlled simulation  cascaded high-fidelity evaluation
3. Fig. 2 ˵ΡԷڿɿط棻
4. Fig. 2 ˵κ㷨Աڼƽ̨
5. Fig. 2 ֻ supporting replay
6. Fig. 2 вҪžֻܽʵƽ̨ܹ
7. ͼб WOACBellhopCNS-3 / NS3Factory
8. ͼб common metric interface
9. ͼбͻ DRR-RAFO Ϊ㷨
```

ļ

```text
figures/fig2_two_level_cascaded_platform.pdf
figures/fig2_two_level_cascaded_platform.svg
figures/fig2_two_level_cascaded_platform.png
overleaf/figures/fig2_two_level_cascaded_platform.pdf
```

---

## Fig. 3в۶

ʵͣ

```text
Controlled simulation
```

ݣ

```text
single-link residual vs receiver-side ordered residual differential
```

ã

```text
˵Ϊʲôֻ· residual tailҪͬһնͻԵв
```

Ҫ

```text
1. ۶ͼ
2.  NSPP-MAC
3. 㷨ܱȽϣ
4. ͼעǿ controlled simulation / residual-window evidence
```

---

## Fig. 4ͻ

ʵͣ

```text
Controlled simulation
```

ݣ

```text
ordered pair guard asymmetry
Z_{i->j}  Z_{j->i}
ת quantile / lower bound 仯
```

ã

```text
֧ ordered residual-differential guard ķۡ
```

Ҫ

```text
1. Fig. 4 ֻͻԣ
2. 㷨Աȣ
3.  NSPP-MAC
4. ͼࡣ
```

---

## Fig. 5residual regime cancellation / amplification

ʵͣ

```text
Controlled simulation
```

ǰ⣺

```text
 Fig. 5 ͼֻͬһݵĲͬʽ guard overhead  frame completion time ߶أϢظ
```

ֱ Fig. 5ʹÿͼشͬ⡣

ṹ

```text
Fig. 5(a)residual covariance / differential tail indicator
Fig. 5(b)DiffGuard-to-LinkGuard guard ratio
Fig. 5(c)receiver-side overlap rate
Fig. 5(d)frame completion time
```

 residual regimes

```text
common-cancel
independent
opposed-geometry
one-link-NLOS
heavy-tail
anti-correlated / asymmetric bursty NLOS
```

ؼҪ

```text
1. һ regime ʾ DiffGuard > LinkGuard
2. common-cancel regime Ҫʾ DiffGuard Զ LinkGuard
3. ֻ guard overhead  frame completion time ߶ظͼ
4. ͼעд
   DiffGuard is not uniformly shorter. It shrinks protection under common-mode cancellation and expands it when the ordered differential tail is amplified.
5. Fig. 5 ֻͻƣе㷨ʤ
```

ɱ棺

```text
fig5_nonredundancy_and_regime_report.md
```



```text
old_fig5_issue = repeated expression / not repeated / unclear
new_fig5_panels = <list>
regimes_included = <list>
diffguard_smaller_than_linkguard_regime = <list>
diffguard_larger_than_linkguard_regime = <list>
fig5_nonredundancy_status = complete / failed
```

---

## Fig. 6fixed-route guard-level Pareto

ʵͣ

```text
Controlled simulation
```

ݣ

```text
fixed-route guard-level Pareto under risk sweep
```

ã

```text
 guard ƣ route/order/reuse жϡ
```



```text
PropOnly
FixedGuard
GaussGuard
LinkGuard
DiffGuard
```

Ҫ

```text
1. Fig. 6  NSPP-MAC
2. Fig. 6  DRR-RAFO 㷨
3. Fig. 6 ֻشͬһ fixed route £DiffGuard Ƿı overlap-delay tradeoff
4. ҪⲿЭ guard-level isolation
```

---

## Fig. 7route-slot decomposition / parameter fixing

ʵͣ

```text
Controlled simulation
```

ݣ

```text
route-slot decomposition + parameter fixing before cascaded evaluation
```



```text
LQ-Prop
LQ-Diff
DRR-Prop
DRR-Diff
```

ã

```text
 path selectionorder/reuse  guard selection Ĺף뼶ƽ̨ǰĹ̶á
```

Ҫ

```text
1. Fig. 7 ǿɿطһͼ
2. ˵Ϊʲôʹĳ epsilonwindowguard policy  frame-selection
3. Ҫ Fig. 7 㷨ƽԱȣ
4. չƽԱȷŵ Fig. 8
```

---

## Fig. 8ƽ̨㷨ƽԱ

ʵͣ

```text
Cascaded high-fidelity evaluation
```

ݣ

```text
fixed parameters after controlled simulation
full algorithm comparison on WOACBellhopCNS-3 / NS3Factory cascaded platform
```



```text
PropOnly
FixedGuard-RAFO
GaussGuard-RAFO
LinkGuard-RAFO
NSPP-MAC
DRR-RAFO
```

ؼҪ

```text
1. NSPP-MAC ʹ v9.5.2 ͬȴģͣ
2. NSPP-MAC ֻ timing-only adapter
3. NSPP-MAC ƽȴpacket-event ·/мشۣ
4. DRR-RAFO ʹ order / reuse / frame-selection
5. DRR-RAFO ֻ DiffGuard + greedy order
6. ͼбķΪ DRR-RAFO
7. DiffGuard ֻΪ guard component ֡
```

ͼ

```text
Fig. 8(a)receiver-side overlap rate
Fig. 8(b)frame completion time / update interval
Fig. 8(c)original delivery and route-failed originals
Fig. 8(d)costed goodput
```

ͼע˵

```text
All complete algorithms are evaluated under the same cascaded packet-event interface and the same cost accounting after parameters are fixed by controlled simulation.
```

---

## Fig. 9ƽ̨Ŷ³

ʵͣ

```text
Cascaded high-fidelity evaluation
```

ݣ

```text
environmental / physical mismatch robustness on cascaded platform
```

ŶάȽ飺

```text
WOA profile variation
sound-speed mismatch
position perturbation sigma_p
NLOS probability p_nlos
communication range / topology density
```



```text
NSPP-MAC
LinkGuard-RAFO
DRR-RAFO
Ҫʱ PropOnly / FixedGuard-RAFO / GaussGuard-RAFO
```

ָ꽨飺

```text
receiver-side overlap rate
original delivery
update interval
p95 packet delay
```

Ҫ

```text
1. Fig. 9 ֻǲԷ棻
2. Fig. 9 Լƽ̨ replay ݣ
3. ͼע˵Ŷ WOA/Bellhop/packet-event replay ӿڣ
4. ĳЩά controlled perturbationҪͼעȷ֡
```

---

## Fig. 10ƽ̨ rotating receiver / topology variation

ʵͣ

```text
Cascaded high-fidelity evaluation
```

ݣ

```text
rotating local receiver and topology variation under cascaded packet-event evaluation
```

ã

```text
֤ķ fixed sink / static star topology
```

ͼ

```text
Fig. 10(a)receiver rotation sequence and tested topologies
Fig. 10(b)overlap rate across receivers
Fig. 10(c)original delivery / route-failed originals across receivers
Fig. 10(d)frame completion or p95 delay across receivers
```

Ҫ

```text
1. Fig. 10 Ǳ߽֤ͼ
2. Ҫƽ̨ܹͼ
3. ƽ̨ܹѾ Fig. 2
4. Fig. 10 Ҫ˵ local receiver rotation  DRR-RAFO ıȻȶ
```

---

# 4. ʵ½д

ʵ½дΪṹ

```text
VI. Performance Evaluation

A. Two-Level Evaluation Design and Cascaded Platform
   -  Fig. 2
   - ˵Ϊʲôʵ飺
     controlled simulation ۡΡԷ
     cascaded platform ڶκ㷨ƽԱȣ
   - ȷʵ鶼Լƽ̨
   - ȷ㷨ԱԼƽ̨

B. Controlled Simulation for Theory and Mechanism
   - Fig. 3вֶ
   - Fig. 4ԣ
   - Fig. 5residual regime
   - ˵Щ㷨ʤ۽͡

C. Controlled Simulation for Guard and Route-Slot Decomposition
   - Fig. 6fixed-route guard-level Pareto
   - Fig. 7route-slot decomposition / parameter fixing
   - ˵ЩʵڶκͻƲ⡣

D. Cascaded Platform Full-Algorithm Comparison
   - Fig. 8
   - صȽ costed NSPP-MAC  full DRR-RAFO
   - ȷ NSPP-MAC  timing-only
   - ȷ DRR-RAFO  greedy DiffGuard

E. Cascaded Robustness and Topology Variation
   - Fig. 9 / Ŷ
   - Fig. 10rotating receiver / topology variation

F. Validity Boundary
   - ȷ controlled simulation  cascaded platform ķֹ
   -  AS-MAC / AB-MAC ֣
   -  DRR-RAFO  general network-layer routing protocol
   - ʵ鶼Ǽƽ̨
   -  DRR-RAFO ָȫ NSPP-MAC
   - صд tradeoffNSPP-MAC ڵʱ / goodput ǿDRR-RAFO  receiver-side overlaproute-failed originalsdelivery ȽԺ¸ơ
```

ʵ½ڱ˼

```text
Controlled simulations are used to explain the theory, tune parameters, and isolate mechanisms. After the parameters are fixed, full algorithm comparisons are performed on the WOACBellhopCNS-3 cascaded platform under a common packet-event and metric interface.
```

ӢдʱҪ̫ҪȻ

---

# 5. NSPP-MAC ƽԱȱ뱣 v9.5.2 ޸

ֲܻ v9.5.2 ޸

뱣

```text
1. NSPP-MAC ͬȴģͣ
2. full DRR-RAFO order / reuse / frame-selection
```

ڱм飺

```text
nspp_mac_costed_model_status = complete / failed
nspp_mac_timing_only_adapter_used_in_main_figures = yes / no
full_drr_rafo_order_reuse_frame_selection_status = complete / failed
diffguard_greedy_used_as_main_method = yes / no
```

Ŀ꣺

```text
nspp_mac_costed_model_status = complete
nspp_mac_timing_only_adapter_used_in_main_figures = no
full_drr_rafo_order_reuse_frame_selection_status = complete
diffguard_greedy_used_as_main_method = no
```

ɣ

```text
nspp_costed_fairness_report.md
full_drr_rafo_eval_report.md
```

---

# 6. Ĺױ

Contribution 3 ҪӾɱ

```text
controlled evidence matrix + supporting high-fidelity replay
```

ĳɣ

```text
two-level evaluation framework with controlled mechanism validation and cascaded high-fidelity full-algorithm evaluation
```

˼

```text
The evaluation is organized into two levels. Controlled simulations explain the residual-differential timing mechanism, tune parameters, and isolate route-slot components. After parameters are fixed, the complete DRR-RAFO algorithm and baselines are compared on a WOACBellhopCNS-3 cascaded platform with common packet-event and metric accounting.
```

Ҫдɣ

```text
All experiments are conducted on the cascaded platform.
```

Ҫдɣ

```text
The cascaded platform only provides a supporting replay case.
```

ȷǣ

```text
Controlled simulation and cascaded platform have different roles.
The final complete algorithm comparison is conducted on the cascaded platform.
```

---

# 7. ͼעҪ

ͼעȷʵ㼶

磺

```text
Fig. 3. Controlled residual-window evidence for residual-differential timing.
Fig. 4. Controlled evidence for ordered guard asymmetry.
Fig. 5. Controlled residual-regime mechanism analysis.
Fig. 6. Controlled fixed-route guard-level Pareto sweep.
Fig. 7. Controlled route-slot decomposition and parameter fixing before cascaded evaluation.
Fig. 8. Cascaded-platform full-algorithm comparison under fixed parameters.
Fig. 9. Cascaded-platform robustness under environmental and physical mismatch.
Fig. 10. Cascaded-platform rotating-receiver and topology-variation check.
```

---

# 8. ͼļ Overleaf

ȷ

```text
1. Fig. 1CFig. 10  PDF / SVG / PNG ڣ
2. Overleaf ʹ PDF ͼ
3. Markdown  Fig. 1CFig. 10
4. Overleaf  Fig. 1CFig. 10
5. ͼźһ£
6. ھͼŴλ
7. ھ Fig. 10 supporting replay Ĳ
8. Fig. 2 Ѿʵ½ڵһͼ
9. Fig. 1 ڵ£
10. Fig. 8CFig. 10 ȷΪƽ̨ͼ
```

ɣ

```text
figure_reference_consistency_report.md
```



```text
fig1_location = Section III / wrong
fig2_location = Section VI.A / wrong
fig3_to_fig7_layer = controlled_simulation / mixed / wrong
fig8_to_fig10_layer = cascaded_platform / mixed / wrong
all_figures_referenced_in_markdown = yes / no
all_figures_referenced_in_overleaf = yes / no
missing_figure_file_count = <number>
old_figure_numbering_residue = yes / no
figure_reference_consistency_status = complete / failed
```

---

# 9.

ɣ

```text
codex_runs/2026-06-18_v953_figure_system_two_level_cascaded_eval/final_quality_gate_report.md
```



```text
latest_full_paper_committed_status = complete / failed
paper_latest_committed_status = complete / failed

v953_figure_system_restructure_status = complete / failed

fig1_problem_scenario_status = complete / failed
fig1_location = Section III / wrong
fig1_old_model_merged_or_removed = yes / no

fig2_platform_two_level_design_status = complete / failed
fig2_location = Section VI.A / wrong
fig2_includes_controlled_simulation = yes / no
fig2_includes_cascaded_platform = yes / no
fig2_includes_common_metric_interface = yes / no

fig3_to_fig7_controlled_layer_status = complete / failed
fig8_to_fig10_cascaded_layer_status = complete / failed

fig5_nonredundancy_status = complete / failed
fig5_diffguard_larger_than_linkguard_regime_present = yes / no
fig5_common_cancel_shorter_guard_status = yes / no

nspp_mac_costed_model_status = complete / failed
nspp_mac_timing_only_adapter_used_in_main_figures = yes / no
full_drr_rafo_order_reuse_frame_selection_status = complete / failed
diffguard_greedy_used_as_main_method = yes / no

two_level_experiment_text_status = complete / failed
controlled_simulation_role_stated = yes / no
cascaded_final_algorithm_eval_role_stated = yes / no
all_experiments_claimed_cascaded = yes / no
cascaded_replay_only_supporting_claim_remaining = yes / no

figure_reference_consistency_status = complete / failed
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
v953_figure_system_restructure_status = complete

fig1_problem_scenario_status = complete
fig1_location = Section III
fig1_old_model_merged_or_removed = yes

fig2_platform_two_level_design_status = complete
fig2_location = Section VI.A
fig2_includes_controlled_simulation = yes
fig2_includes_cascaded_platform = yes
fig2_includes_common_metric_interface = yes

fig3_to_fig7_controlled_layer_status = complete
fig8_to_fig10_cascaded_layer_status = complete

fig5_nonredundancy_status = complete
fig5_diffguard_larger_than_linkguard_regime_present = yes
fig5_common_cancel_shorter_guard_status = yes

nspp_mac_costed_model_status = complete
nspp_mac_timing_only_adapter_used_in_main_figures = no
full_drr_rafo_order_reuse_frame_selection_status = complete
diffguard_greedy_used_as_main_method = no

two_level_experiment_text_status = complete
controlled_simulation_role_stated = yes
cascaded_final_algorithm_eval_role_stated = yes
all_experiments_claimed_cascaded = no
cascaded_replay_only_supporting_claim_remaining = no

figure_reference_consistency_status = complete
overleaf_export_status = complete
git_submission_status = complete
overall_status = complete
```

---

# 10. ս

ɺ Gitջظи

```text
branch = codex/round-v953-figure-system-two-level-cascaded-eval
commit = <actual commit hash>

latest_paper_path = codex_runs/2026-06-18_v953_figure_system_two_level_cascaded_eval/paper_RC_FTM_PDM_full_manuscript_v953_two_level_cascaded_eval.md
paper_latest_path = paper_latest.md
overleaf_path = overleaf/main.tex
overleaf_zip_path = overleaf.zip

fig1_problem_scenario_status = complete / failed
fig2_platform_two_level_design_status = complete / failed
fig3_to_fig7_controlled_layer_status = complete / failed
fig8_to_fig10_cascaded_layer_status = complete / failed
nspp_mac_costed_model_status = complete / failed
full_drr_rafo_order_reuse_frame_selection_status = complete / failed
overall_status = complete / failed
```
