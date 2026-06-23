#pragma once

#include <cstdint>
#include <string>
#include <vector>

#include "ns3_factory/config/scene_config.h"
#include "ns3_factory/hil/hil_bridge_application.h"

namespace ns3_factory {

// HilContainerBridge 是半实物桥接的"容器模拟"实现。
//
// 设计背景：
// 真实半实物环境需要 UDP/串口接入物理设备，实现和调试成本高。
// 本实现用一个仿真容器替代物理设备，将 HIL 节点在仿真过程中的
// 收发数据全部记录到 CSV 文件，并在结束时生成 Markdown 总结报告。
//
// 这使得：
// 1. 无需真实硬件即可验证 HIL 通路的数据格式和时序。
// 2. CSV 日志可供后续半实物回放、数据校验使用。
// 3. Markdown 报告可直接嵌入实验文档或论文附录。
//
// CSV 格式（hil_log.csv）：
//   time_s, direction, node_id, peer_id, sequence, payload_size,
//   delay_s, receive_power_db, noise_level_db, snr_db
//
// Markdown 报告（hil_report.md）：
//   场景概要、HIL 节点列表、统计摘要、通信质量评估
class HilContainerBridge : public HilBridgeApplication {
 public:
  struct TransportConfig {
    std::string type = "container";
    std::string remote_address = "127.0.0.1";
    std::uint16_t remote_port = 0;
    std::uint16_t local_port = 0;
    std::string serial_port;
    std::uint32_t serial_baud_rate = 115200;
  };

  struct LogEntry {
    double time_seconds = 0.0;
    std::string direction;  // "TX" or "RX"
    std::uint32_t node_id = 0;
    std::uint32_t peer_id = 0;
    std::uint64_t sequence = 0;
    std::size_t payload_size = 0;
    double delay_seconds = 0.0;
    double receive_power_db = 0.0;
    double noise_level_db = 0.0;
    double snr_db = 0.0;
  };

  explicit HilContainerBridge(const std::string& output_directory,
                              const std::string& scenario_id,
                              TransportConfig transport_config = {});

  std::string name() const override;
  void Start() override;
  void Stop() override;
  void Send(const HilMessage& message) override;
  void EmitEntry(const LogEntry& entry);

  // 记录一条 HIL 交互日志（由仿真主循环调用）
  void RecordEntry(const LogEntry& entry);

  // 注册 HIL 节点信息（用于报告生成）
  void RegisterHilNode(std::uint32_t node_id, const Position3d& position,
                       const std::string& bridge_type);

  // 写入 CSV 日志和 Markdown 报告
  void Flush();

 private:
  HilMessage BuildMessage(const LogEntry& entry) const;
  void StartUdpTransport();
  void StopUdpTransport();
  void StartSerialTransport();
  void StopSerialTransport();
  void SendUdpMessage(const HilMessage& message);
  void SendSerialMessage(const HilMessage& message);
  void WriteCsvLog() const;
  void WriteMarkdownReport() const;

  struct HilNodeInfo {
    std::uint32_t node_id;
    Position3d position;
    std::string bridge_type;
  };

  std::string output_directory_;
  std::string scenario_id_;
  TransportConfig transport_config_;
  std::vector<LogEntry> log_entries_;
  std::vector<HilNodeInfo> hil_nodes_;
  std::uint64_t send_count_ = 0;
  bool transport_started_ = false;
  std::intptr_t udp_socket_handle_ = -1;
  bool udp_wsa_started_ = false;
  std::intptr_t serial_handle_ = -1;
};

}  // namespace ns3_factory
