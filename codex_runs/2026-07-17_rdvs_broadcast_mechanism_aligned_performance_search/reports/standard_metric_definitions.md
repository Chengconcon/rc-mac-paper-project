# Standard Metric Definitions

1. **Network throughput (packet/s/node):** total successfully received packet copies divided by elapsed time and node count.
2. **Average update interval (s):** for each ordered source--destination pair, the mean interval between consecutive successful receptions; the reported value averages the pair means and then independent realizations.
3. **Collision rate:** receptions failed by half-duplex conflict or failed collision capture divided by all expected receptions. Low-SINR, stochastic-PER, and no-arrival failures are excluded from the numerator.
4. **Packet delivery ratio:** successful expected receptions divided by all expected receptions.

The receiver settles exactly one mutually exclusive outcome per expected reception: success, half-duplex conflict, collision-capture failure, low SINR, stochastic PER drop, or no arrival. Internal frame length, all-destination success, residual observation ratio, runtime, and control overhead are supplementary metrics.
