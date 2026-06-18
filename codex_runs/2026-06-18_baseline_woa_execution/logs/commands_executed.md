# Commands Executed

```powershell
git checkout -b codex/round-baseline-woa-execution
python -m pip install matplotlib
python experiments\rc_mac_closed_loop\make_final_tmc_figures.py
python experiments\rc_mac_closed_loop\run_matched_baseline_comparison.py --config experiments\rc_mac_closed_loop\configs\matched_baseline_comparison.yaml
python experiments\rc_mac_closed_loop\run_woa_robustness_matrix.py --config experiments\rc_mac_closed_loop\configs\woa_robustness_matrix.yaml
python experiments\rc_mac_closed_loop\make_final_tmc_figures_matplotlib.py
python experiments\rc_mac_closed_loop\make_baseline_woa_figures.py
```
