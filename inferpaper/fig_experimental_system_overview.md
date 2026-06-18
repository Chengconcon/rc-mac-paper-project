# Fig. X. High-Fidelity Evaluation Workflow for Residual-Calibrated Variable-Slot MAC

## Caption

Fig. X. High-fidelity evaluation workflow for residual-calibrated variable-slot MAC. WOA-driven environmental inputs are converted into sound-speed profiles, Bellhop computes acoustic arrivals and transmission loss, and NS-3 replays packet-level transmissions. The replayed packet-arrival timing observation is compared with the scheduler-side nominal delay to form residual observations, which update the residual window used by the next communication cycle.

## Module Description

- **Experimental Inputs:** peer graph and traffic, candidate reusable variable-slot frames, WOA temperature/salinity fields, and the scheduler-side nominal delay model.
- **Cascaded Acoustic-Network Replay:** SSP construction, Bellhop propagation, NS-3 packet replay, and packet-arrival timing observation / packet outcome generation.
- **RC-MAC Scheduling Layer:** residual extraction, residual window update, guard construction, RC-FTM timing, RC-PDM delay evaluation, and frame selection.
- **Evaluation Outputs:** collision rate, frame length, update interval, packet delay, guard overhead, utilization, and sensitivity analysis.

## Main Flow

The main flow is:

`WOA / topology / traffic -> Bellhop / NS-3 replay -> timing observations and residual trace -> RC-MAC scheduling -> schedule execution -> metric collection -> result analysis`

The feedback relation is:

`observed residuals in cycle k -> residual window for cycle k+1 -> next-cycle guard construction`

## Recommended Insertion Point

Insert the figure at the beginning of Section VI-A, immediately after the first paragraph that introduces the experimental system overview.

## Recommended In-Text Reference

Fig. X summarizes the evaluation workflow. The environmental and network inputs are first converted into acoustic packet-level replay traces. The replay layer produces packet-arrival timing observations and packet outcomes, while the MAC layer uses nominal delays and residual windows to construct timing guards. The selected frame is then evaluated by RC-FTM and RC-PDM, and the observed residuals are fed back to the next communication cycle.
