# Supplementary Experiment Report

## Solver and large scale

On the paired `N=4,6,8,10` instances, the bounded directed local search matches the Held--Karp optimum in every realization (mean and maximum gap 0%). Held--Karp runtime remains below 23 ms through `N=10`. The bounded directed local search averages 0.741 s at `N=20`, 2.543 s at `N=30`, 5.829 s at `N=40`, and 12.104 s at `N=50`. The `N=40/50` packet results preserve the main reliability--efficiency ordering: RDVS-MAC PDR is 99.64%/99.71%, while AB-MAC scheduling-core PDR is 93.59%/93.54%; AB-MAC retains higher throughput and shorter updates.

## Control period

Increasing the update period from 1 to 16 reduces amortized control time from 2.272 to 0.372 s/cycle and shortens average update interval from 51.69 to 49.80 s. Collision remains about 0.61% and PDR about 99.33%. This static-severity test primarily measures overhead amortization; it does not establish that infrequent updates are preferable under abrupt distribution changes.

## PHY sensitivity

Across SNR offsets of -2, 0, and +2 dB and PER-logistic widths of 1.0, 1.35, and 1.7 dB, RDVS-MAC retains approximately 98.90%--99.40% PDR and AB-MAC scheduling core retains approximately 93.40%--93.89% PDR. The main ordering is unchanged because the default 20-dB target SNR leaves timing conflicts, rather than isolated low-SNR losses, as the dominant difference.

## One-factor and all-destination checks

As late-path activation increases from 0.02 to 0.16, AB-MAC scheduling-core collision rises from 5.06% to 12.59%, whereas RDVS-MAC remains between 0.56% and 0.74%. RDVS pays for this protection by increasing its update interval from 50.04 to 58.46 s. The all-destination metric decreases more sharply than per-reception PDR as node count and severity grow, but it does not change the protocol ordering and is therefore supplementary.

## Dynamic history decision

Online history significantly improves collision and PDR only in Persistent-NLOS. Late-Multipath confidence intervals do not show a persistent benefit, and update interval worsens. The dynamic trajectory is therefore supplementary and no broad online-adaptation contribution is claimed.
