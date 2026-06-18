# Consolidated Section VI and Conclusion

## VI. Performance Evaluation

### A. Experimental Setup and Evidence Levels

The evaluation uses four evidence levels. First, controlled residual experiments isolate the effect of residual correlation, tail behavior, slot reuse, and runtime under reproducible peer-mobile topologies. Second, imported WOA/Bellhop/NS-3 timing replay evaluates the timing model on acoustic residual traces derived from the high-fidelity platform. Third, matched timing baselines compare ASSeq-like sequence-slot timing, ABVar-like deterministic variable-slot timing, Gaussian guard timing, NSPP-MAC-like chance timing, and Full RC-MAC under common inputs. Fourth, the platform adapter demonstrates that Bellhop and NS-3 can be invoked from a read-only external platform while writing outputs into this repository.

These evidence levels are intentionally separated. Controlled residual and timing-replay results support timing-collision, frame-length, update-interval, and packet-delay claims. The newly obtained NS-3 smoke-test packet outcome verifies the packet-event pipeline, but it is not a full packet-delivery performance experiment.

### B. Residual Characteristics

Fig. 1 defines the representative peer-mobile topologies used in the controlled study. Fig. 2 shows that timing risk is governed by differential residual compression between conflicting arrivals, not by independent link error alone. This observation motivates residual-calibrated conflict-pair guards rather than a single global guard.

### C. Controlled Timing-Collision and Delay

Fig. 3 reports the controlled timing-collision and delay tradeoff. The residual-calibrated frame timing model reduces receiver-side timing violations while keeping delay close to the shortest feasible variable-slot frame. These results should be read as timing-model evidence, not as packet-delivery evidence.

### D. Matched Baselines

Fig. 4 compares matched timing baselines under peer-mobile residual inputs. ASSeq-like and ABVar-like labels denote locally implemented timing analogues inspired by AS-MAC and AB-MAC scheduling structure; they are not full protocol reproductions. The Gaussian baseline applies a fixed distributional margin. NSPPChance is a star-topology chance-constrained timing baseline adapted for comparison.

The NSPPChance baseline was revised to report Monte Carlo empirical collision probabilities. Fig. 5 uses the empirical receiver-side overlap rate, while preserving the analytical chance value in the source tables. The eta sweep shows empirical collision rates close to the target `1-eta` in the controlled Gaussian star model. This validates the implementation but does not imply superiority over the original NSPP-MAC paper.

The current NSPPChance optimizer is a fixed-order linear timing optimizer backed by `scipy.optimize.milp`; it does not jointly optimize transmission order. A bounded order-search baseline is provided for N<=16 as a supplement-level boundary check.

### E. WOA/Bellhop/NS-3 Timing Replay and Platform Adapter

Fig. 6 and Fig. 7 report imported WOA/Bellhop/NS-3 timing replay. They support timing-replay claims under the available imported acoustic residual schema. They do not support full packet-delivery robustness claims.

The platform adapter now performs a real Bellhop run in the repository output directory using the external BellhopCXX executable. It also performs an NS-3 smoke replay through `ns3_factory_demo.exe` with outputs redirected into this repository. The NS-3 run produced packet events and a packet outcome summary with six packets delivered and no failed packets in the smoke case. This result verifies the pipeline only; it is not a comparative packet-delivery experiment.

### F. Ablation and Runtime

Fig. 8 reports guard and slot-structure ablations. It separates the contribution of residual-calibrated guards from the contribution of variable-slot reuse. Fig. 9 reports runtime scalability, showing that the scheduler remains suitable for bounded candidate sets used in the controlled study.

### G. Evidence Boundary

The following boundaries must remain explicit. ASSeq-like, ABVar-like, and NSPPChance are matched baselines, not original protocol reproductions. NSPPChance is fixed-order unless the small bounded order-search variant is explicitly named. WOA/Bellhop/NS-3 timing replay is not a complete packet-level robustness matrix. The smoke-test packet outcome verifies the adapter pipeline and should be placed in supplementary evidence until a full packet replay matrix is run.

## Suggested LaTeX Figure Blocks

```latex
\begin{figure}[t]
  \centering
  \includegraphics[width=\columnwidth]{figures/fig1_scenario_topologies.pdf}
  \caption{Representative peer-mobile topologies used for controlled residual evaluation.}
  \label{fig:scenario-topologies}
\end{figure}

\begin{figure}[t]
  \centering
  \includegraphics[width=\columnwidth]{figures/fig2_residual_characteristics.pdf}
  \caption{Residual distribution and differential compression characteristics.}
  \label{fig:residual-characteristics}
\end{figure}

\begin{figure}[t]
  \centering
  \includegraphics[width=\columnwidth]{figures/fig3_collision_delay_tradeoff.pdf}
  \caption{Controlled timing-collision and delay tradeoff.}
  \label{fig:controlled-tradeoff}
\end{figure}

\begin{figure}[t]
  \centering
  \includegraphics[width=\columnwidth]{figures/fig_baseline_unified_peer_mobile.pdf}
  \caption{Matched timing-baseline comparison under peer-mobile residual inputs.}
  \label{fig:matched-baselines}
\end{figure}

\begin{figure}[t]
  \centering
  \includegraphics[width=\columnwidth]{figures/fig_nspp_eta_collision_delay_tradeoff.pdf}
  \caption{NSPP-MAC-like chance baseline eta tradeoff with Monte Carlo collision validation.}
  \label{fig:nspp-eta-tradeoff}
\end{figure}

\begin{figure}[t]
  \centering
  \includegraphics[width=\columnwidth]{figures/fig_woa_matrix_timing_collision.pdf}
  \caption{Imported WOA/Bellhop/NS-3 timing-replay collision rate.}
  \label{fig:woa-timing-collision}
\end{figure}

\begin{figure}[t]
  \centering
  \includegraphics[width=\columnwidth]{figures/fig_woa_matrix_delay.pdf}
  \caption{Imported WOA/Bellhop/NS-3 timing-replay delay.}
  \label{fig:woa-delay}
\end{figure}

\begin{figure}[t]
  \centering
  \includegraphics[width=\columnwidth]{figures/fig5_guard_slot_ablation.pdf}
  \caption{Guard and slot-structure ablation.}
  \label{fig:ablation}
\end{figure}

\begin{figure}[t]
  \centering
  \includegraphics[width=\columnwidth]{figures/fig6_runtime_scalability.pdf}
  \caption{Runtime scalability of the scheduler.}
  \label{fig:runtime}
\end{figure}
```

## VII. Conclusion

This paper presented a residual-calibrated variable-slot MAC framework for peer-mobile UUV acoustic communication. The method uses recent propagation-delay residuals to construct receiver-side conflict guards, evaluates candidate reusable variable-slot frames through RC-FTM, and estimates packet delay through RC-PDM. The consolidated evaluation shows that residual-calibrated timing can reduce receiver-side timing violations while preserving variable-slot scheduling efficiency.

The comparison scope is deliberately bounded. ASSeq-like, ABVar-like, Gaussian, and NSPPChance baselines provide matched timing references rather than full reproductions of AS-MAC, AB-MAC, or NSPP-MAC. The revised NSPPChance study adds Monte Carlo perturbation validation and clarifies that its optimizer is fixed-order unless the small bounded order-search variant is used. The platform adapter now demonstrates real Bellhop execution and an NS-3 packet-event smoke replay without writing to the external NS3_Factory tree. Full packet-delivery claims require a larger packet-level WOA/Bellhop/NS-3 matrix and are left as future work.
