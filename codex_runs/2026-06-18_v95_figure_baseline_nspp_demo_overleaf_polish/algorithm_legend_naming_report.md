# Algorithm Legend Naming Report

| method_name_in_paper | method_name_in_figures | scope | allowed_figures | notes |
| --- | --- | --- | --- | --- |
| PropOnly | PropOnly | nominal propagation without residual guard | Fig. 4; Fig. 7; Fig. 8; Fig. 9 | baseline lower-delay/high-risk reference |
| FixedGuard | FixedGuard | fixed conservative receiver guard | Fig. 4; Fig. 7; Fig. 8; Fig. 9; Fig. 10 | guard-level reference |
| GaussGuard | GaussGuard | Gaussian residual-differential guard | Fig. 4; Fig. 7; Fig. 8; Fig. 9; Fig. 10 | parametric residual reference |
| LinkGuard | LinkGuard | single-link marginal residual guard under same RAFO workflow | Fig. 4; Fig. 5; Fig. 7; Fig. 8; Fig. 9; Fig. 10 | isolates marginal-vs-differential guard |
| NSPP-MAC | NSPP-MAC | uploaded position-perturbation scheduled MAC code adapted to common timing interface | Fig. 4; Fig. 7; Fig. 8; Fig. 9 | external baseline integrated from uploaded test7.py |
| DiffGuard | DiffGuard | proposed ordered residual-differential guard used by DRR-RAFO | Fig. 4; Fig. 5; Fig. 7; Fig. 8; Fig. 9; Fig. 10 | proposed guard configuration |
