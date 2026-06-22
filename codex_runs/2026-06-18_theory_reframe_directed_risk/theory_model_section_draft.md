# Theory Model Section Draft

## Acoustic-Mismatch-Aware Peer-Mobile Relay Updates

This work considers an acoustic-mismatch-aware peer-mobile UUV relay update scenario. A small team of mobile UUVs periodically exchanges state, ranging, sensing, or task-update packets through several candidate relay opportunities. The network is neither a fixed chain nor a fully connected single-hop broadcast graph. In each update cycle, candidate paths may have similar nominal propagation costs, while their recent propagation residuals can exhibit different tail risks, correlation structures, and order-dependent differential risks due to sound-speed profile mismatch, node motion, first-arrival uncertainty, local disturbances, multipath, or modem timestamp variation.

The MAC organizer plans the next frame using only causal information. Current-frame realized residuals are not available at planning time and are used only after schedule execution for evaluation and future residual-history updates. The central modeling question is therefore not whether a realized residual can explain a collision after the fact, but how historical residuals induce a receiver-side chance constraint for the next frame.

## Causal Information Set

Let \(k\) denote the frame index. Before planning frame \(k\), the scheduler has access to the causal information set

```latex
\mathcal F_k =
\left\{
\hat{\tau}_{e,t}, r_{e,t}, \mathcal G_t, \mathcal D_t
\right\}_{t<k}.
```

Here \(\hat{\tau}_{e,t}\) is the nominal propagation-delay estimate for opportunity \(e\), \(r_{e,t}\) is the historical propagation residual observed after an acoustic timing event, \(\mathcal G_t\) records historical or currently announced connectivity and conflict information, and \(\mathcal D_t\) records traffic or update demand. Optional uncertainty descriptors, including covariance estimates from a localization or synchronization module, may be included when they are causal outputs from previous frames. The model does not require a specific localization algorithm.

The planning rule must satisfy

```latex
\Pi_k = \pi(\mathcal F_k),
```

where \(\Pi_k\) is the selected frame plan. The realized residual vector \(r_{\cdot,k}\) can be used only in the post-schedule evaluation stage.

## Receiver-Side Random Arrival Interval

For a selected transmission opportunity \(e\) in frame \(k\), let \(s_{e,k}\) be the planned transmitter-side start time, \(\hat{\tau}_{e,k}\) be the nominal propagation-delay estimate available to the scheduler, \(r_{e,k}\) be the unobserved current-frame residual, and \(d_e\) be the packet transmission duration. The receiver-side arrival interval is

```latex
\mathcal A_{e,k}
=
[
s_{e,k}+\hat{\tau}_{e,k}+r_{e,k},
s_{e,k}+\hat{\tau}_{e,k}+r_{e,k}+d_e
].
```

The receiver observes collisions through overlap of arrival intervals. Scheduling only transmitter-side slot indices is therefore insufficient in a long-delay acoustic channel. Propagation-delay residuals can compress nominally separated receiver-side arrivals, especially when two conflicting opportunities have unfavorable differential residuals.

## Pairwise Chance-Constrained Separation

For two conflicting transmission opportunities \(e_i\) and \(e_j\), consider the scheduling order \(e_i\rightarrow e_j\). Receiver-side non-overlap requires

```latex
s_{j,k}+\hat{\tau}_{j,k}+r_{j,k}
\ge
s_{i,k}+\hat{\tau}_{i,k}+r_{i,k}+d_i .
```

Equivalently,

```latex
s_{j,k}-s_{i,k}
\ge
d_i + (\hat{\tau}_{i,k}-\hat{\tau}_{j,k}) + (r_{i,k}-r_{j,k}).
```

The causal planning version is a conditional chance constraint:

```latex
\Pr
\left[
s_{j,k}-s_{i,k}
\ge
d_i + (\hat{\tau}_{i,k}-\hat{\tau}_{j,k}) + (r_{i,k}-r_{j,k})
\mid \mathcal F_k
\right]
\ge 1-\epsilon .
```

Let \(\mu_{i,k}=E[r_{i,k}\mid \mathcal F_k]\) and define centered residuals \(\tilde r_{i,k}=r_{i,k}-\mu_{i,k}\). A risk-calibrated directed margin can be written as

```latex
g_{i\rightarrow j,k}^{(\epsilon)}
=
Q_{1-\epsilon}
\left(
(r_{i,k}-\mu_{i,k})-(r_{j,k}-\mu_{j,k})
\mid \mathcal F_k
\right).
```

The scheduler should therefore use pairwise differential residual tails rather than marginal single-link residual magnitude alone. The one-sided tail of \(r_i-r_j\) determines the additional temporal separation required for the ordered pair \(i\rightarrow j\).

## Directed Residual-Risk Anisotropy

Define the ordered differential residual

```latex
\Delta r_{i\rightarrow j,k}
=
(r_{i,k}-\mu_{i,k})-(r_{j,k}-\mu_{j,k}).
```

Directed residual-risk anisotropy exists when

```latex
Q_{1-\epsilon}(\Delta r_{i\rightarrow j,k})
\ne
Q_{1-\epsilon}(\Delta r_{j\rightarrow i,k}).
```

The arrow \(i\rightarrow j\) denotes the scheduling order, not a physical propagation direction. The anisotropy can arise from skewed residual tails, bursty NLOS-like residuals, asymmetric delay uncertainty, or non-Gaussian differential residual distributions. It is a statistical risk object defined over receiver-side arrivals. It is not an acoustic polarization phenomenon.

## From Risk Margins to Frame Organization

A frame organizer can use \(g_{i\rightarrow j,k}^{(\epsilon)}\) and related directed risk costs to compare candidate relay opportunities, slot orders, reusable slot groupings, and temporal guards. If two links have compatible residuals, compact scheduling may be feasible with smaller risk-calibrated separation. If a nominally shorter relay path has a heavy differential residual tail, the scheduler may prefer a nominally longer but more stable relay opportunity. If residual risk is nearly isotropic across candidate frames, the organizer should naturally degenerate toward nominal or guard-oriented scheduling.
