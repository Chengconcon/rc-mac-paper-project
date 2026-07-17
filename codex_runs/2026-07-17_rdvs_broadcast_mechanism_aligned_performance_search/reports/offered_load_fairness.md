# Offered-Load Fairness

- Every node generates state periodically. The main medium-load period is 45.0 s; low and high supplementary periods are 90.0 s and 25.0 s.
- Each source has a one-packet latest-state buffer. A newer state replaces any older state that has not reached a transmission opportunity.
- All methods share packet size (256 bytes), data rate (2000 bit/s), generation epochs, WOA-Bellhop link evidence, residual truth seed, target SNR, PER law, and evaluation duration (1800 s).
- Aloha uses the same generation period and one attempt per generated state. Only its contention backoff window is calibrated; the selected value is 42.0 s.
- Scheduled methods receive one opportunity per source in each data frame. When a frame is slower than state generation, intermediate states are replaced and the resulting AoI/throughput loss remains visible.
- Calibration seeds and evaluation seeds are disjoint. No independent-evaluation result changes a frozen parameter.
