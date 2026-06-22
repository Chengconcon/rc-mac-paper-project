# No-Leakage Packet Evaluation Report

- Planner inputs: prior residual history window, topology/link set, guard policy, and scheduler configuration.
- Current residual excluded: yes. The builder calls history windows ending before the evaluated cycle.
- Packet outcome only post-evaluation: yes. Current residual values are used only to determine realized timing conflicts and delay after planning.
- Oracle excluded from main comparison: yes. No oracle scheduler is included in `packet_outcome_matrix.csv`.
- Native NS-3 packet event trace scope: audit only. Native events are stored separately and are not used to inflate the scheduler matrix.
