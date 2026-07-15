# Max-Statistic Bootstrap Report

Each propagation realization is resampled as one block. Within every bootstrap replicate, means are computed for all calibration-condition and directed-edge columns, the largest mean is retained, and the one-sided 95th percentile of these maxima is reported. The implementation uses 10,000 replicates and retains cross-edge and cross-condition dependence within each realization. Tests cover determinism, one-sidedness, and edge-order invariance.
