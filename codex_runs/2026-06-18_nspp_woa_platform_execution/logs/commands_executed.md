# Commands Executed

```powershell
git checkout -b codex/round-nspp-woa-platform-execution
python -m pip install pypdf
python experiments\rc_mac_closed_loop\run_nspp_native_comparison.py --config experiments\rc_mac_closed_loop\configs\nspp_native_comparison.yaml
python experiments\rc_mac_closed_loop\run_matched_baseline_comparison.py --config experiments\rc_mac_closed_loop\configs\matched_baseline_comparison.yaml
python experiments\rc_mac_closed_loop\make_nspp_baseline_figures.py
python experiments\rc_mac_closed_loop\prepare_woa_case_matrix.py --config experiments\rc_mac_closed_loop\configs\woa_bellhop_ns3_case_matrix.yaml
python experiments\rc_mac_closed_loop\run_bellhop_case_matrix.py --config experiments\rc_mac_closed_loop\configs\woa_bellhop_ns3_case_matrix.yaml
python experiments\rc_mac_closed_loop\run_ns3_packet_replay_adapter.py --config experiments\rc_mac_closed_loop\configs\woa_bellhop_ns3_case_matrix.yaml
python experiments\rc_mac_closed_loop\map_ns3_packet_events.py --input-dir experiments\rc_mac_closed_loop\results\ns3_factory_adapted\ns3_packet_event_raw --output-dir experiments\rc_mac_closed_loop\results\ns3_factory_adapted
python experiments\rc_mac_closed_loop\run_woa_robustness_matrix.py --mode platform-adapter --platform-config experiments\rc_mac_closed_loop\configs\woa_bellhop_ns3_case_matrix.yaml
```
