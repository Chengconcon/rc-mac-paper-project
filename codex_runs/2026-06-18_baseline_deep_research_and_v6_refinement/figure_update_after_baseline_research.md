# Figure Update After Baseline Research

## Generated Figures

All figures were generated from:

```text
tables/native_original_packet_outcome_matrix_with_channel_quality_baseline.csv
```

Output directories:

```text
figures/
figures_with_baseline/
```

Each figure is available as `.svg`, `.pdf`, and `.png`.

| figure | purpose |
|---|---|
| `fig_original_packet_delivery_by_scenario` | scenario-wise original-packet delivery ratio with the route-only baseline |
| `fig_original_packet_delivery_by_scheduler` | scheduler-level original-packet delivery ratio |
| `fig_original_vs_hop_level_pdr` | shows why original-packet delivery is the primary metric and hop-level PDR is auxiliary |
| `fig_baseline_comparison_with_channel_quality_route_only` | compares nominal, route-only, full DRR-RAFO, and fixed guard |
| `fig_guard_frame_tradeoff_with_baseline` | visualizes guard/frame overhead after adding route-only baseline |

## Main Figure Claim

The primary plotted metric is now original-packet delivery ratio. Hop-level PDR remains visible only as an auxiliary diagnostic because multi-hop schedule expansion changes the hop denominator.

## Figure Boundary

The figures do not claim direct superiority over AS-MAC, AB-MAC, CARP, HydroCast, DBR, or VBF. They compare paper-side schedulers and one internal route-only ablation inside the same external-schedule native execution interface.
