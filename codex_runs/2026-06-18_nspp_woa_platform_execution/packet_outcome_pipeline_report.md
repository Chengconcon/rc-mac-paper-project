# Packet Outcome Pipeline Report

Packet mapping output: `experiments/rc_mac_closed_loop/results/ns3_factory_adapted/packet_outcome_summary.csv`.

Current result:

- packet_outcome_available: False
- mapping_mode: no_events
- blocker: No packet event JSON/CSV files found in input directory.

The mapper supports `tx`, `rx`, `drop`, `route_drop`, `mac_backoff`, `collision`, and `timeout`. If packet IDs are missing, it downgrades to event-count outcome. Traffic smoke is treated only as schema test material and is not used as main evidence.
