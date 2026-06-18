# NSPP-MAC Experiment Design Extraction

Source reviewed: `inferpaper/D???Jin_WCL0724.pdf`; extracted text is in `logs/nspp_pdf_extracted_text.txt`.

Extracted design elements:

1. Native scenario: star-topology underwater acoustic sensor network with one Sink and multiple sensor nodes.
2. Core mechanism: non-fixed slot scheduling, dynamic transmission moments, Gaussian node positional perturbation prior, and chance-constrained collision-free reception.
3. Optimization form: chance-constrained mixed-integer linear programming; a heuristic/fallback is acceptable when MILP is unavailable or too expensive.
4. Compared protocols: modified TDMA and Polling are explicit; fixed-slot / guard-based TDMA variants are natural matched baselines.
5. Key variables: node number, offered traffic load, packet duration/length, confidence probability eta, perturbation variance/covariance, sound speed, simulation duration, and repetition count.
6. Metrics: collision probability, average packet inter-reception interval, mean end-to-end latency, effective throughput, frame/update interval, and computation time.
7. Directly useful for RC-MAC: chance guard from Gaussian perturbation, non-fixed transmission moments, node-scale and eta sweeps, and delay/throughput/collision tradeoff figures.
8. Not directly transferable: original NSPP-MAC is star-topology UWSN scheduling, while RC-MAC is peer-mobile UUV residual scheduling with conflict-pair differential residuals and reusable variable slots.

Manuscript wording must use `NSPP-MAC-like chance-constrained baseline`, `NSPP-inspired non-fixed slot baseline`, and `NSPP-native star-topology experiment`, not original-protocol reproduction.
