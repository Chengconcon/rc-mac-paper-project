# WOA Robustness Limitations

- Execution mode: `timing_replay_only`.
- The runner audits external WOA/Bellhop/NS-3 assets, then runs the maximum imported timing-replay submatrix available in this repository.
- Current imported replay rows contain WOA/Bellhop/NS-3 timing residuals and acoustic metadata, but they do not provide formal packet delivery/failure outcomes.
- Traffic-smoke event summaries are not used as packet-outcome evidence.
- Scheduler summary rows generated: 60.
- Results can support timing-collision, frame-length, update-interval, and packet-delay timing claims under imported WOA/Bellhop/NS-3 residuals.
- Results cannot yet support end-to-end packet delivery, throughput, or failure-rate claims for a complete WOA robustness matrix.
