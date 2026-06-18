# Gap and Blockers

- Formal NS-3 packet delivery/failure outcomes are still missing from the imported schema.
- WOA annual and seasonal field categories were not discovered by the availability scan, although WOA monthly NetCDF examples were found.
- The current timing replay does not execute Bellhop/NS-3 end to end during this run; it consumes imported residual traces.
- Fig. 4 same-frame/full-scheduler collision equality is a metric-boundary issue: scheduler frame changes are not fed back into collision checks.
- Traffic-smoke event summaries must not be used as packet-outcome evidence.
