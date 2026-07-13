# RC-CFM/RDVS-MAC Finalization Report

## Frozen Design

- scenario: one temporary coordinator collects one fresh packet from every formation member in one hop
- model: RC-CFM
- proposed protocol: RDVS-MAC
- deterministic external baseline: Det-VS, an AB-MAC-style nominal-delay variable-slot adaptation
- calibrated risk budget: epsilon = 0.05
- main matrix: current-frame physical packet loss with fresh next-frame residual state
- dynamic matrix: causal packet-loss-to-state feedback across E1-E6

## Complete-Algorithm Results

- E1: RDVS-MAC 1245.1 b/s; best comparator Det-VS 1179.7 b/s; gain 5.54%
- E2: RDVS-MAC 1240.2 b/s; best comparator NSPP-MAC 1156.5 b/s; gain 7.23%
- E3: RDVS-MAC 1198.7 b/s; best comparator NSPP-MAC 1159.4 b/s; gain 3.39%
- E4: RDVS-MAC 1061.0 b/s; best comparator NSPP-MAC 1045.9 b/s; gain 1.44%
- E5: RDVS-MAC 1213.2 b/s; best comparator NSPP-MAC 1146.2 b/s; gain 5.85%
- E6: RDVS-MAC 742.5 b/s; best comparator NSPP-MAC 728.7 b/s; gain 1.89%

## Ablation Results

- no differential residual: overlap x0.118, interval +1.95%, throughput -0.66%
- no variable slot: overlap x0.000, interval +18.13%, throughput -13.71%
- no residual-aware order: overlap x0.938, interval +0.26%, throughput +0.12%
- no receive-window extension: overlap x8.617, interval -1.29%, throughput -8.00%

## Sequence Validation

- maximum exact-enumeration optimality gap: 0.802%
- heuristic mean runtime at N=50: 149.94 ms

## Scope Audit

- obsolete method terms remaining in manuscript: none
- synchronized PDF count: 14
- E7 control-state blackout: supporting boundary only; no stable main-effect claim
- LaTeX compile: not attempted because no TeX engine is installed locally
- Python verification: four RC-CFM unit tests passed
