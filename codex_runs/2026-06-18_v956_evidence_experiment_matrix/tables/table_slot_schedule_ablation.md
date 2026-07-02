| version | sample_count | receiver_side_overlap_rate | receiver_side_overlap_rate_se | update_interval | update_interval_se | original_delivery | original_delivery_se | route_failed_originals | route_failed_originals_se | goodput | goodput_se | p95_packet_delay | p95_packet_delay_se | slot_optimization | schedule_optimization |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| V0 Baseline | 9 | 0.0666700 | 0.0006638 | 2.2175650 | 0.0005153 | 0.8933288 | 0.0008962 | 0.2000000 | 0.0000000 | 58009.4044838 | 70.8367359 | 2.1297244 | 0.0001029 | off | off |
| V1 Slot-only | 9 | 0.0152936 | 0.0005767 | 2.4462870 | 0.0186169 | 0.9643537 | 0.0007785 | 0.1800000 | 0.0000000 | 56794.8305475 | 467.9622702 | 2.3584469 | 0.0181539 | on | off |
| V2 Schedule-only | 9 | 0.0990845 | 0.0013342 | 2.4377201 | 0.0109380 | 0.8604026 | 0.0018011 | 0.0700000 | 0.0000000 | 50829.7250560 | 122.6545668 | 2.3504062 | 0.0105352 | off | on |
| V3 Full DRR-RAFO | 9 | 0.0125510 | 0.0003539 | 2.4653701 | 0.0225667 | 0.9772228 | 0.0004778 | 0.0700000 | 0.0000000 | 57118.4083533 | 543.0451366 | 2.3775302 | 0.0221002 | on | on |
