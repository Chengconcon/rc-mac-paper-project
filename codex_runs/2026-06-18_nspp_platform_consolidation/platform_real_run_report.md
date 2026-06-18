# Platform Real-Run Report

## Bellhop

Bellhop real run completed: True.

- Executable: `D:\Desktop\NS3_Factory\third_party\bellhopcuda\bin\Release\bellhopcxx.exe`
- Env file: `bellhop_real_run/aligned_real.env`
- ARR file generated: `D:\Desktop\12.16下载论文\MAC\experiments\rc_mac_closed_loop\results\woa_bellhop_ns3_case_matrix\bellhop_real_run\aligned_real.arr`
- Arrival components: 588
- Ray delay spread proxy: 1.60305831
- NS3_Factory no-touch snapshot: True

## NS-3 Packet Replay Smoke Test

NS-3 smoke replay executed: True.

- Runner: `D:\Desktop\NS3_Factory\build-vs\bin\Release\ns3_factory_demo.exe`
- Return code: 0
- Packet outcome available: True
- Packet count: 6
- Delivered packets: 6
- Failed packets: 0
- Delivery ratio: 1.0
- Failure ratio: 0.0
- NS3_Factory no-touch snapshot: True

Boundary: the NS-3 run is a smoke-test packet replay used to prove that the output pipeline can produce tx/rx/drop-style packet events and packet outcome summaries. It is not a full WOA robustness matrix and must not be used to claim packet-delivery improvement for RC-MAC.
