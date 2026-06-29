| Context | Method | receiver_side_overlap_rate | guard_overhead | frame_completion_time | mean_packet_delay | p95_packet_delay | original_delivery | route_failed_originals | update_interval | goodput | runtime |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fixed-route controlled | RAFO-PropOnly | 0.096918 | 0.00000 | 1.08182 | 0.74771 | 1.07857 | 0.85249 | 0.200 | 1.20182 | 10224.53 | 2.400 |
| fixed-route controlled | RAFO-FixedGuard | 0.001523 | 0.43954 | 1.44141 | 0.89755 | 1.43813 | 0.98128 | 0.200 | 1.56141 | 7869.84 | 2.800 |
| fixed-route controlled | RAFO-GaussGuard | 0.006011 | 0.21419 | 1.28323 | 0.83355 | 1.27995 | 0.97522 | 0.200 | 1.40323 | 8756.93 | 3.100 |
| fixed-route controlled | RAFO-LinkGuard | 0.000611 | 0.52715 | 1.54269 | 0.94220 | 1.53941 | 0.98251 | 0.200 | 1.66269 | 7390.44 | 3.400 |
| fixed-route controlled | DRR-RAFO / RAFO-DiffGuard | 0.006856 | 0.19506 | 1.26677 | 0.82645 | 1.26349 | 0.97408 | 0.200 | 1.38677 | 8860.91 | 3.700 |
| route-slot decomposition | RAFO-PropOnly | 0.096918 | 0.00000 | 1.08182 | 0.74771 | 1.07857 | 0.86083 | 0.100 | 1.20182 | 10224.53 | 2.400 |
| route-slot decomposition | RAFO-FixedGuard | 0.001523 | 0.43954 | 1.44141 | 0.89755 | 1.43813 | 0.98961 | 0.100 | 1.56141 | 7869.84 | 2.800 |
| route-slot decomposition | RAFO-GaussGuard | 0.006011 | 0.21419 | 1.28323 | 0.83355 | 1.27995 | 0.98355 | 0.100 | 1.40323 | 8756.93 | 3.100 |
| route-slot decomposition | RAFO-LinkGuard | 0.000611 | 0.52715 | 1.54269 | 0.94220 | 1.53941 | 0.99084 | 0.100 | 1.66269 | 7390.44 | 3.400 |
| route-slot decomposition | DRR-RAFO / RAFO-DiffGuard | 0.006856 | 0.19506 | 1.26677 | 0.82645 | 1.26349 | 0.98241 | 0.100 | 1.38677 | 8860.91 | 3.700 |
| physical perturbation sweep | RAFO-PropOnly | 0.092439 | 0.00000 | 1.08457 | 0.75659 | 1.08020 | 0.86687 | 0.100 | 1.20457 | 10201.14 | 2.400 |
| physical perturbation sweep | RAFO-FixedGuard | 0.001531 | 0.53110 | 1.56735 | 0.97788 | 1.56280 | 0.98960 | 0.100 | 1.68735 | 7282.43 | 2.800 |
| physical perturbation sweep | RAFO-GaussGuard | 0.007333 | 0.28114 | 1.36565 | 0.88644 | 1.36112 | 0.98177 | 0.100 | 1.48565 | 8271.13 | 3.100 |
| physical perturbation sweep | RAFO-LinkGuard | 0.000307 | 0.73541 | 1.78060 | 1.07697 | 1.77605 | 0.99125 | 0.100 | 1.90060 | 6465.35 | 3.400 |
| physical perturbation sweep | DRR-RAFO / RAFO-DiffGuard | 0.007597 | 0.27649 | 1.36103 | 0.88416 | 1.35650 | 0.98141 | 0.100 | 1.48103 | 8296.92 | 3.700 |
| rotating local receiver | RAFO-PropOnly | 0.101023 | 0.00000 | 1.08145 | 0.74228 | 1.07853 | 0.84945 | 0.170 | 1.20145 | 10227.68 | 2.400 |
| rotating local receiver | RAFO-FixedGuard | 0.001626 | 0.40094 | 1.42059 | 0.88915 | 1.41765 | 0.98364 | 0.170 | 1.54059 | 7976.24 | 2.800 |
| rotating local receiver | RAFO-GaussGuard | 0.005610 | 0.19030 | 1.26651 | 0.82062 | 1.26358 | 0.97826 | 0.170 | 1.38651 | 8862.56 | 3.100 |
| rotating local receiver | RAFO-LinkGuard | 0.000769 | 0.47273 | 1.50021 | 0.91877 | 1.49727 | 0.98479 | 0.170 | 1.62021 | 7584.21 | 3.400 |
| rotating local receiver | DRR-RAFO / RAFO-DiffGuard | 0.006913 | 0.15733 | 1.23874 | 0.80868 | 1.23581 | 0.97650 | 0.170 | 1.35874 | 9043.70 | 3.700 |
| high-fidelity replay | RAFO-FixedGuard | 0.000000 | 0.80000 | 15.04260 | 8.27343 | 10.98110 | timing-only |  | 16.04260 | 47.93 | 1.055 |
| high-fidelity replay | RAFO-GaussGuard | 0.000179 | 0.22279 | 14.31230 | 7.87212 | 10.44887 | timing-only |  | 15.31230 | 50.38 | 2.361 |
| high-fidelity replay | RAFO-LinkGuard | 0.000089 | 0.23186 | 14.81108 | 8.14627 | 10.81253 | timing-only |  | 15.81108 | 48.68 | 3.499 |
| high-fidelity replay | DRR-RAFO / RAFO-DiffGuard | 0.000179 | 0.18720 | 13.99973 | 7.70021 | 10.22070 | timing-only |  | 14.99973 | 51.50 | 3.657 |
