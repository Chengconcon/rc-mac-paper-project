# WOA Bellhop NS3 Adapter Report

Adapter mode completed through `run_woa_robustness_matrix.py --mode platform-adapter`.

Outputs:

- WOA case matrix: `experiments/rc_mac_closed_loop/results/woa_bellhop_ns3_case_matrix/woa_case_manifest.json`
- Bellhop metadata matrix: `experiments/rc_mac_closed_loop/results/woa_bellhop_ns3_case_matrix/bellhop_case_manifest.json`
- NS-3 adapter scaffold: `experiments/rc_mac_closed_loop/results/ns3_factory_adapted/ns3_adapter_manifest.json`
- Packet mapper manifest: `experiments/rc_mac_closed_loop/results/ns3_factory_adapted/packet_outcome_mapping_manifest.json`

Status:

- WOA case matrix: completed as metadata/proxy scaffold in this repository.
- Bellhop case matrix: completed as read-only metadata scaffold; Bellhop engine was not executed.
- NS-3 packet replay: blocked because no safe runner invocation was selected automatically.
- Packet outcome: not available.

This is a platform adapter scaffold, not a completed high-fidelity packet-level robustness experiment.
