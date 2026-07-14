# Statistical Quality Report

Result: PASS for the declared Monte Carlo population.

- Core conditions use 10 independent seeds.
- Algorithm comparisons are same-seed paired.
- Paired 95% confidence intervals use 10,000 bootstrap resamples.
- No seed was removed after inspection.
- E2 and E3 throughput intervals cross zero and are described as statistically indistinguishable.
- E1, E4, E5, and E6 intervals exclude zero in the negative direction; the paper reports the loss rather than converting it into a favorable claim.
- The feasibility gate pools no hidden post-hoc condition and reports node-count paired intervals separately.

The detailed environment estimates and sample counts are in data/paired_environment_findings.csv. E1-E6 are controlled residual mechanisms and are not weighted as ocean occurrence frequencies.
