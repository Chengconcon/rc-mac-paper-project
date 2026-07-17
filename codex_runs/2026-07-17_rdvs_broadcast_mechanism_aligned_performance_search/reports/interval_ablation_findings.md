# Interval Ablation Findings

The deterministic interval is shortest in Persistent-NLOS (53.16 s) but incurs 11.61% collision. The empirical differential interval extends the frame to 93.99 s and reduces collision to 0.61%.

Gaussian Differential is still more conservative in Persistent-NLOS (98.59 s) with slightly lower collision. Empirical Differential shortens that frame by 4.60 s at a small collision increase. In Common-Mode, Marginal Quantile and Empirical Differential are practically identical because the next-transmitter half-duplex term, which does not cancel, controls the maximum transition. The former common-mode margin claim is therefore removed.
