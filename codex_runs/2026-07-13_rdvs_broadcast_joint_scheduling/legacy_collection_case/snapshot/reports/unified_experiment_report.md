# RC-CFM Unified Experiment Report

- selected epsilon: 0.050
- scenario: one-hop periodic state collection with one temporary coordinator
- methods: ALOHA, Fixed-TDMA, Det-VS, NSPP-MAC, RDVS-MAC
- scheduler interface: one fresh member-state packet per one-hop collection frame
- Det-VS baseline: deterministic propagation-aware variable-slot scheduling with nominal delays only
- packet settlement: Bellhop arrivals, receiver windows, EESM-SINR, capture, length-scaled PER, and half duplex
- maximum small-network heuristic optimality gap: 0.802%

## Environment Conclusions

- E1 throughput order: RDVS-MAC > Det-VS > NSPP-MAC > Fixed-TDMA > ALOHA
- E2 throughput order: RDVS-MAC > NSPP-MAC > Det-VS > Fixed-TDMA > ALOHA
- E3 throughput order: RDVS-MAC > NSPP-MAC > Det-VS > Fixed-TDMA > ALOHA
- E4 throughput order: RDVS-MAC > NSPP-MAC > Fixed-TDMA > Det-VS > ALOHA
- E5 throughput order: RDVS-MAC > NSPP-MAC > Det-VS > Fixed-TDMA > ALOHA
- E6 throughput order: RDVS-MAC > NSPP-MAC > Fixed-TDMA > Det-VS > ALOHA

## Ablation Means

- no differential residual: overlap x0.118, interval +1.95%, throughput -0.66%
- no variable slot: overlap x0.000, interval +18.13%, throughput -13.71%
- no residual-aware order: overlap x0.938, interval +0.26%, throughput +0.12%
- no receive-window extension: overlap x8.617, interval -1.29%, throughput -8.00%
