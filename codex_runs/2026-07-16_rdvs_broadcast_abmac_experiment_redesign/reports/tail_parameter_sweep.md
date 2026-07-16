# Tail Parameter Sweep

Both estimators selected alpha=0.10 because average update interval decreased monotonically over the prespecified candidate set. The 1% tie rule therefore did not identify an interior compromise. Collision increased with alpha, so the selected point is the update-interval boundary of the tested range rather than a risk-feasible optimum.

- Gaussian-Differential: alpha=0.1; held-out update interval 50.05 s, collision 0.67%, PDR 99.28%.
- RDVS-MAC: alpha=0.1; held-out update interval 50.21 s, collision 0.66%, PDR 99.29%.
