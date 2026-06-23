# Native no-leakage report

The native subset executed here uses NS3Factory scene files, the NS3Factory
packet event loop, and event JSON emitted by the binary. The adapter does not
inject replay packet outcomes or future residual labels into the event log.

The unsupported DRR-RAFO variants are marked as `native_ns3_scheduler_unavailable`
instead of being substituted by replay-only outcomes. Therefore the generated
native matrix is a native built-in MAC subset, not a complete native DRR-RAFO
evaluation.

Remaining leakage risk for the future C++ backport is the residual history
boundary. The native adapter must restrict pair residual estimates to samples
available before `frame_start_s`.
