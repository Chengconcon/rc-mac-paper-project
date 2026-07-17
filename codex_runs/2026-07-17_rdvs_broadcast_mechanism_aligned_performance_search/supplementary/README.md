# Supplementary Experiment Index

## Current Mechanism-Aligned Evidence

- `figures/figS1_continuous_severity.*`: continuous compound-residual severity; complements categorical Fig. 4.
- `figures/figS2_causal_dynamic_adaptation.*`: causal frozen/online history comparison across Gaussian, late-multipath, NLOS, and recovery phases.
- `figures/figS3_scheduler_runtime.*`: exact and bounded candidate-search runtime.
- `../data/raw/supp_traffic_load_runs.csv`: low, medium, and high traffic generation periods under identical latest-state replacement.
- `../data/raw/supp_large_scale_runs.csv`: 40- and 50-node extension.
- `../data/raw/supp_control_period_runs.csv`: schedule-update/control-period sensitivity.
- `../data/raw/supp_phy_runs.csv`: SNR and PER-width sensitivity.
- `../data/raw/supp_random_order_runs.csv`: random-order boundary.
- `../data/raw/supp_dynamic_*`: seed-level causal dynamic traces and phase metrics.
- `../data/summary/supp_*`: corresponding seed-level summaries and confidence intervals.

## Retained Prior Diagnostics

The additional `figS1_runtime_control`, `figS2_phy_sensitivity`, `figS3_late_activation`, `figS4_all_destination_success`, and `figS_dynamic_online_history` files are retained as provenance from the preceding AB-MAC-style redesign. They are not cited as formal numbers in the mechanism-aligned manuscript.

All current supplementary comparisons use the frozen protocol parameters and the same independent evaluation partition as the main experiment. Dynamic traces use the separate dynamic-seed partition. Trailing smoothing is visualization-only; inference uses unsmoothed seed-level differences.
