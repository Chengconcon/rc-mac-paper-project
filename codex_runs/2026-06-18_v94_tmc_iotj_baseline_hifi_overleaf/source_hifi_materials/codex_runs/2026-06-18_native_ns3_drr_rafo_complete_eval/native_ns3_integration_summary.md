# Native NS3 integration summary

Executed native NS3Factory runs: 18

Unsupported native scheduler rows: 36

Failed native runs: 0

The native event path is active for `nominal` and `fixed_guard` through the
existing NS3Factory `no_mac` and `tdma` schedulers. DRR-RAFO is not integrated
into the C++ packet event loop because the current NS3Factory scheduler factory
does not register a `drr_rafo`, `link_level`, `tail_only`, or `covariance_only`
MAC protocol.

Evidence scope labels:

- `native_ns3_scheduler_execution`: real NS3Factory packet event loop for
  built-in native MAC schedulers.
- `native_ns3_scheduler_unavailable`: required scheduler absent from native
  NS3Factory binary; no packet outcomes claimed.
