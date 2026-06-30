# NSPP-MAC Metric Alignment Report

nspp_mac_metric_alignment_status = complete

collision probability -> receiver_side_overlap_rate
average delay -> mean_packet_delay
throughput -> goodput
maximum arrival time / schedule span -> frame_completion_time
average guard interval -> guard_overhead
p95 delay -> computed from packet-level arrival samples in the common residual-window interface
original delivery -> reported as timing-success-adjusted delivery because uploaded NSPP-MAC code models timing collision rather than route-level original delivery
