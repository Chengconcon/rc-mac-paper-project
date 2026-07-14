# Claim Boundary Report

## Supported

- The evaluated directed transition matrices contain nontrivial cyclic order value.
- At \(\epsilon=0.02\), RDVS-MAC controls held-out transition-violation risk under the preregistered requirement.
- In E4/E6, empirical residual transitions lower receiver overlap relative to deterministic scheduling and slightly improve risk control relative to the Gaussian-tail baseline.
- Order optimization recovers part of the cycle cost introduced by residual protection.
- The bounded solver is operational through \(N=20\) and matched exact solutions in all 90 pilot instances.

## Not Supported

- Universal throughput superiority.
- A general zero optimality gap or approximation ratio for the heuristic.
- Frequencies of E1-E6 in the ocean.
- Complete reproduction of AB-MAC or NSPP-MAC.
- Execution of the full matrix by an unmodified native NS-3 program.
- Routing, relay, clustering, traffic-priority, or spatial-reuse performance.

In E4 and E6, RDVS throughput is 26.27% and 60.07% below the strongest throughput baseline because residual protection lengthens the cycle while physical PER limits BRR. This negative result is stated in the abstract, evaluation, and conclusion.
