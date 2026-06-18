# NSPP Baseline Upgrade Report

Implemented file: `experiments/rc_mac_closed_loop/baselines/nspp_mac_like_chance_scheduler.py`.

What changed relative to `nspp_like_gaussian_guard.py`:

- The old baseline applies a sigma guard to residual traces.
- The new baseline models star-topology non-fixed transmission moments.
- Position perturbation is mapped to propagation-delay uncertainty through sound speed.
- Arrival interval uncertainty is protected by a one-sided Gaussian quantile guard.
- `scipy.optimize.milp` is used for native NSPPChance schedules when available.
- Greedy fallback is implemented and explicitly reported.

Supported native schemes:

- Modified-TDMA
- Polling
- FixedSlot-TDMA
- MaxGuard-TDMA
- Nominal-NonFixed
- NSPPChance-eta092 / eta093 / eta099
- NSPPChance-Greedy-eta093
- Full RC-MAC restricted

Unified peer-mobile adaptation:

- `star_restricted`: projects peer-mobile timing into a sink-reception star-style use.
- `pairwise_conflict_adapted`: applies chance guards to conflict-pair arrival separation.

These are NSPP-inspired matched baselines, not original NSPP-MAC reproduction.
