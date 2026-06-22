# Evaluation Text Plan

## Evaluation Claim

Use this main claim:

Directed residual-risk-aware scheduling improves the timing-collision and delay tradeoff in controlled residual experiments and NS3Factory timing-residual replay, under the tested peer-mobile relay update scheduler.

Do not write that RAFO universally outperforms existing underwater MAC protocols.

## Suggested Section VI Structure

1. **Setup and Evidence Layers**
   - Controlled residual mechanism experiments.
   - NS3Factory WOA/Bellhop/NS-3 timing-residual replay.
   - Single-figure IEEE-style output.

2. **Schemes**
   - Nominal variable-slot scheduler.
   - Fixed guard.
   - Link-level guard for controlled experiments.
   - Tail-only guard.
   - Covariance-only guard.
   - Full residual-calibrated max-tail RAFO.

3. **Metrics**
   - Timing collision rate.
   - Cross-frame timing collision rate.
   - Frame length and update interval.
   - Mean and high-percentile packet delay.
   - Guard overhead.
   - Channel utilization.
   - Runtime components.

4. **Controlled Residual Mechanism Results**
   - Nominal has the largest timing-collision rate.
   - Fixed and link-level guards reduce collisions but can be conservative.
   - Full residual-calibrated variants reduce collision substantially.
   - Covariance-only is not always best, so the text should not overclaim covariance superiority.

5. **NS3Factory Timing-Residual Replay**
   - 30 validation scenarios.
   - 50,630 downsampled timing samples.
   - 16,800 cycle metrics.
   - 60 summary rows.
   - Full-scheduler nominal timing-collision mean: about 0.0276.
   - Full residual-calibrated max-tail timing-collision mean: about 0.000134.
   - Fixed guard timing-collision mean: 0 in the summary, but higher average delay than full residual-calibrated max-tail.

6. **Runtime**
   - Report scheduler computation time separately from Bellhop and NS-3 simulation time.
   - Do not claim deployment real-time capability unless a mission update budget is explicitly defined.

## Text Snippet for Results

In the NS3Factory timing-residual replay full-scheduler summary, nominal scheduling leaves an average timing-collision rate of approximately 2.76 percent. The full residual-calibrated max-tail variant reduces this rate to approximately 0.013 percent. A fixed guard removes timing collisions in the same summary, but its mean packet delay is higher than the full residual-calibrated variant. These results support a delay-risk tradeoff claim: directed residual-risk information can reduce receiver-side timing risk without simply expanding every guard.

## Boundary Text

The current replay uses timing residuals derived from NS3Factory WOA/Bellhop/NS-3 validation artifacts. Packet-level delivery and failure traces are not yet complete enough to support packet-delivery superiority claims. Therefore packet-failure metrics are reported only as placeholders or engineering checks, not as main evaluation evidence.
