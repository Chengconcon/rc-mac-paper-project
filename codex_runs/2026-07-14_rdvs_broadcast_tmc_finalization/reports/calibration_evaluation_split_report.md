# Calibration-Evaluation Split

Calibration seeds: `[2026071501, 2026071502, 2026071503, 2026071504, 2026071505, 2026071506, 2026071507, 2026071508, 2026071509, 2026071510]`.

Evaluation seeds: `[2026071601, 2026071602, 2026071603, 2026071604, 2026071605, 2026071606, 2026071607, 2026071608, 2026071609, 2026071610]`.

Dynamic seeds: `[2026071701, 2026071702, 2026071703, 2026071704, 2026071705, 2026071706, 2026071707, 2026071708, 2026071709, 2026071710]`.

The three sets are pairwise disjoint. Risk parameters are selected only from the calibration set; final method comparisons use the evaluation set. Each calibration, full-comparison, ablation, and tail-scan case uses 60 evaluated cycles per seed. Scale cases use 30 cycles per seed.
