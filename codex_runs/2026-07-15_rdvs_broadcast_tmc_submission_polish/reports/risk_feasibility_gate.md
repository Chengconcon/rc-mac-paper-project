# Risk Feasibility Gate

External requirement: `rho=0.1`.

Calibration uses all directed transitions and a one-sided 95% seed-block bootstrap with 10,000 resamples.

- Gaussian-Differential: alpha=0.005, worst calibration UCB=9.33%, feasible=yes.
- RDVS-MAC: alpha=0.03, worst calibration UCB=8.17%, feasible=yes.

The final comparison retains the selected parameters without re-fitting on evaluation realizations.
