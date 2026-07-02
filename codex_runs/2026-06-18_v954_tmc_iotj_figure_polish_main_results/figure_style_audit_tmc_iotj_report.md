# Figure Style Audit TMC IoTJ Report

figure_style_audit_tmc_iotj_status = complete
style_basis = borrowed organization and visual style from IEEE TMC / IEEE IoTJ scheduled-MAC figures, not reproduced AS-MAC or AB-MAC results
main_performance_plot_types = line plots; Pareto scatter plots; CDF/CCDF-style residual views; sparse bar charts
method_curve_count_rule = 3-6 curves in main figures; robustness and boundary figures reduced to main baselines
experiment_variable_rule = each figure uses a clear variable such as residual regime, risk budget, environmental mismatch, or receiver index
axis_rule = no dashboard-style metric pileup; each panel has explicit tradeoff axes
statistical_rule = use standard-error bars where multi-seed cascaded data exist
color_marker_rule = consistent colors and markers; DRR-RAFO uses the emphasized orange triangle marker in cascaded figures
baseline_rule = external protocols and internal guard ablations are kept at different semantic layers
caption_rule = captions identify controlled simulation or cascaded platform
