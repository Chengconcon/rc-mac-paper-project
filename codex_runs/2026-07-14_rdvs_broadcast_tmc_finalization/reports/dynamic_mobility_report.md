# Observable-History Dynamic Adaptation

Each phase lasts 60 cycles and the residual history contains 48 cycles. Residuals enter the history after successful decoding or detectable preamble, with a one-cycle reporting delay.

- RDVS-MAC stable E1: PDR `99.16%`, mean information age `9.52 s`, residual availability `99.32%`, fallback `0%`.
- E4: PDR `81.94%`, mean age `17.76 s`, availability `94.89%`, fallback `23.97%`.
- E6: PDR `51.79%`, mean age `56.22 s`, availability `71.61%`, fallback `83.93%`.
- Recovery E1: PDR `99.56%`, mean age `10.74 s`, availability `99.68%`.

Gaussian-Differential and RDVS-MAC recover in 90% of dynamic seeds under the joint fallback/availability criterion, with a mean of 26 cycles among recovered seeds. The minimum 24 aligned samples plus causal reporting and schedule update explain the recovery scale.
