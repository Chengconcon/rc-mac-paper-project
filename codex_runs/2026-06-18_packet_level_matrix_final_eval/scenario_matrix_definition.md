# Scenario Matrix Definition

| scenario_name | case_name | WOA profile source | Bellhop condition | NS-3 topology | residual mismatch type | expected difficulty | node count | traffic model | number of runs / seeds / cycles |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| aligned_benign | VAL-01 | WOA profile aligned_proxy | Bellhop dimension5 deep env | mesh_2km | aligned residual field | benign | 8 | medium CBR-style packet workload | 5 available NS3Factory seeds, 56 evaluated cycles/seed |
| seasonal_mismatch | VAL-02 | WOA seasonal_mismatch_proxy | Bellhop dimension5 deep env | mesh_2km | seasonal SSP mismatch | moderate | 8 | medium CBR-style packet workload | 5 available NS3Factory seeds, 56 evaluated cycles/seed |
| spatial_mismatch | VAL-03 | WOA spatial_mismatch_proxy | Bellhop dimension5 deep env | mesh_5km | spatial SSP mismatch | moderate | 8 | medium CBR-style packet workload | 5 available NS3Factory seeds, 56 evaluated cycles/seed |
| compound_mismatch | VAL-04 | WOA compound_mismatch_proxy | Bellhop dimension5 deep env | cluster_5km | compound acoustic mismatch | hard | 8 | medium CBR-style packet workload | 5 available NS3Factory seeds, 56 evaluated cycles/seed |
| heavy_tail_stress | VAL-06 | WOA compound/stress proxy | Bellhop dimension5 deep env | chain_4km | lowest-SNR compound stress proxy | hard | 8 | medium CBR-style packet workload | 5 available NS3Factory seeds, 56 evaluated cycles/seed |

The existing validation replay provides five NS3Factory seeds per selected scenario. The requested twenty-seed target was not fabricated; confidence intervals are computed over the available runs only.
