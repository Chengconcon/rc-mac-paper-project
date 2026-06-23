# Event logging extension report

The JSON event writer keeps existing fields and adds schedule-aware fields:

- `event_type`
- `scenario_id`, `run_id`
- `scheduler_name`, `schedule_id`
- `frame_id`, `slot_id`, `packet_id`, `flow_id`
- `src`, `dst`, `tx_node`, `rx_node`
- `scheduled_start_time`, `actual_arrival_time`
- `success`, `failure_reason`
- `end_to_end_delay`
- `channel_model`, `bellhop_profile`
- `guard_used`, `risk_score`, `route_choice`, `reuse_group`

Supported external schedule event types in the demo:

- `scheduler_plan`
- `slot_admit`
- `tx`
- `rx`

Failure reason normalization uses the requested vocabulary where applicable:

- `success`
- `route_drop`
- `no_path`
- `channel_drop`
- `not_observed`
- `unknown_drop`

The old fields such as `eventCode`, `reason`, `tx_id`, `rx_id`, `delay_s`, and `snr_db` remain present for backward compatibility.
