#include "ns3_factory/hil/hil_container_bridge.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <sstream>

#ifdef _WIN32
#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#endif

namespace ns3_factory {

namespace {

constexpr std::intptr_t kInvalidSocketHandle = -1;
constexpr std::intptr_t kInvalidSerialHandle = -1;

std::string NormalizeSerialPortPath(const std::string& port_name) {
  if (port_name.empty()) {
    return port_name;
  }
  if (port_name.rfind("\\\\.\\", 0) == 0) {
    return port_name;
  }
  if (port_name.size() >= 3 &&
      (port_name[0] == 'C' || port_name[0] == 'c') &&
      (port_name[1] == 'O' || port_name[1] == 'o') &&
      (port_name[2] == 'M' || port_name[2] == 'm')) {
    return "\\\\.\\" + port_name;
  }
  return port_name;
}

}  // namespace

HilContainerBridge::HilContainerBridge(const std::string& output_directory,
                                       const std::string& scenario_id,
                                       TransportConfig transport_config)
    : output_directory_(output_directory),
      scenario_id_(scenario_id),
      transport_config_(std::move(transport_config)) {}

std::string HilContainerBridge::name() const {
  return transport_config_.type.empty() ? "container" : transport_config_.type;
}

void HilContainerBridge::Start() {
  log_entries_.clear();
  send_count_ = 0;
  transport_started_ = false;

  if (name() == "udp") {
    StartUdpTransport();
  } else if (name() == "serial") {
    StartSerialTransport();
  }

  std::cout << "[hil-" << name() << "] bridge started for scenario: "
            << scenario_id_ << '\n';
}

void HilContainerBridge::Stop() {
  Flush();
  if (name() == "udp") {
    StopUdpTransport();
  } else if (name() == "serial") {
    StopSerialTransport();
  }
  std::cout << "[hil-" << name() << "] bridge stopped, entries: "
            << log_entries_.size() << '\n';
}

void HilContainerBridge::Send(const HilMessage& message) {
  ++send_count_;
  if (!transport_started_) {
    return;
  }
  if (name() == "udp") {
    SendUdpMessage(message);
    return;
  }
  if (name() == "serial") {
    SendSerialMessage(message);
    return;
  }
}

void HilContainerBridge::EmitEntry(const LogEntry& entry) {
  RecordEntry(entry);
  Send(BuildMessage(entry));
}

void HilContainerBridge::RecordEntry(const LogEntry& entry) {
  log_entries_.push_back(entry);
}

void HilContainerBridge::RegisterHilNode(std::uint32_t node_id,
                                          const Position3d& position,
                                          const std::string& bridge_type) {
  hil_nodes_.push_back({node_id, position, bridge_type});
}

void HilContainerBridge::Flush() {
  if (log_entries_.empty()) {
    return;
  }

  if (!output_directory_.empty()) {
    std::error_code ec;
    std::filesystem::create_directories(output_directory_, ec);
  }

  WriteCsvLog();
  WriteMarkdownReport();
}

HilMessage HilContainerBridge::BuildMessage(const LogEntry& entry) const {
  std::ostringstream payload_stream;
  payload_stream << std::fixed << std::setprecision(3)
                 << entry.time_seconds << ',' << entry.direction << ','
                 << entry.node_id << ',' << entry.peer_id << ','
                 << entry.sequence << ',' << entry.payload_size << ','
                 << entry.delay_seconds << ',' << entry.receive_power_db << ','
                 << entry.noise_level_db << ',' << entry.snr_db;

  HilMessage message;
  const std::string payload = payload_stream.str();
  message.payload.assign(payload.begin(), payload.end());
  message.sequence_number = entry.sequence;
  message.timestamp_seconds = entry.time_seconds;
  return message;
}

void HilContainerBridge::StartUdpTransport() {
#ifdef _WIN32
  if (transport_config_.remote_port == 0) {
    std::cout << "[hil-udp] WARNING: remote_port is not configured; UDP send disabled\n";
    return;
  }

  WSADATA wsa_data;
  if (WSAStartup(MAKEWORD(2, 2), &wsa_data) != 0) {
    std::cout << "[hil-udp] WARNING: WSAStartup failed\n";
    return;
  }
  udp_wsa_started_ = true;

  SOCKET socket_handle = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
  if (socket_handle == INVALID_SOCKET) {
    std::cout << "[hil-udp] WARNING: socket() failed\n";
    StopUdpTransport();
    return;
  }

  if (transport_config_.local_port != 0) {
    sockaddr_in local_address{};
    local_address.sin_family = AF_INET;
    local_address.sin_addr.s_addr = htonl(INADDR_ANY);
    local_address.sin_port = htons(transport_config_.local_port);
    if (bind(socket_handle,
             reinterpret_cast<const sockaddr*>(&local_address),
             sizeof(local_address)) == SOCKET_ERROR) {
      std::cout << "[hil-udp] WARNING: bind() failed on local port "
                << transport_config_.local_port << '\n';
      closesocket(socket_handle);
      StopUdpTransport();
      return;
    }
  }

  udp_socket_handle_ = static_cast<std::intptr_t>(socket_handle);
  transport_started_ = true;
  std::cout << "[hil-udp] remote=" << transport_config_.remote_address
            << ':' << transport_config_.remote_port;
  if (transport_config_.local_port != 0) {
    std::cout << " local=" << transport_config_.local_port;
  }
  std::cout << '\n';
#else
  std::cout << "[hil-udp] WARNING: UDP bridge is only available on Windows in this build\n";
#endif
}

void HilContainerBridge::StopUdpTransport() {
#ifdef _WIN32
  if (udp_socket_handle_ != kInvalidSocketHandle) {
    closesocket(static_cast<SOCKET>(udp_socket_handle_));
    udp_socket_handle_ = kInvalidSocketHandle;
  }
  if (udp_wsa_started_) {
    WSACleanup();
    udp_wsa_started_ = false;
  }
#endif
  transport_started_ = false;
}

void HilContainerBridge::StartSerialTransport() {
#ifdef _WIN32
  if (transport_config_.serial_port.empty()) {
    std::cout << "[hil-serial] WARNING: serial_port is not configured; serial send disabled\n";
    return;
  }

  const std::string serial_path = NormalizeSerialPortPath(transport_config_.serial_port);
  HANDLE serial_handle = CreateFileA(
      serial_path.c_str(),
      GENERIC_READ | GENERIC_WRITE,
      0,
      nullptr,
      OPEN_EXISTING,
      0,
      nullptr);
  if (serial_handle == INVALID_HANDLE_VALUE) {
    std::cout << "[hil-serial] WARNING: unable to open "
              << transport_config_.serial_port << '\n';
    return;
  }

  DCB dcb{};
  dcb.DCBlength = sizeof(DCB);
  if (!GetCommState(serial_handle, &dcb)) {
    std::cout << "[hil-serial] WARNING: GetCommState failed\n";
    CloseHandle(serial_handle);
    return;
  }

  dcb.BaudRate = transport_config_.serial_baud_rate;
  dcb.ByteSize = 8;
  dcb.Parity = NOPARITY;
  dcb.StopBits = ONESTOPBIT;
  if (!SetCommState(serial_handle, &dcb)) {
    std::cout << "[hil-serial] WARNING: SetCommState failed\n";
    CloseHandle(serial_handle);
    return;
  }

  COMMTIMEOUTS timeouts{};
  timeouts.ReadIntervalTimeout = 50;
  timeouts.ReadTotalTimeoutConstant = 50;
  timeouts.ReadTotalTimeoutMultiplier = 10;
  timeouts.WriteTotalTimeoutConstant = 50;
  timeouts.WriteTotalTimeoutMultiplier = 10;
  SetCommTimeouts(serial_handle, &timeouts);

  serial_handle_ = reinterpret_cast<std::intptr_t>(serial_handle);
  transport_started_ = true;
  std::cout << "[hil-serial] port=" << transport_config_.serial_port
            << " baud=" << transport_config_.serial_baud_rate << '\n';
#else
  std::cout << "[hil-serial] WARNING: serial bridge is only available on Windows in this build\n";
#endif
}

void HilContainerBridge::StopSerialTransport() {
#ifdef _WIN32
  if (serial_handle_ != kInvalidSerialHandle) {
    CloseHandle(reinterpret_cast<HANDLE>(serial_handle_));
    serial_handle_ = kInvalidSerialHandle;
  }
#endif
  transport_started_ = false;
}

void HilContainerBridge::SendUdpMessage(const HilMessage& message) {
#ifdef _WIN32
  if (udp_socket_handle_ == kInvalidSocketHandle || message.payload.empty()) {
    return;
  }

  sockaddr_in remote_address{};
  remote_address.sin_family = AF_INET;
  remote_address.sin_port = htons(transport_config_.remote_port);
  if (InetPtonA(AF_INET, transport_config_.remote_address.c_str(), &remote_address.sin_addr) != 1) {
    std::cout << "[hil-udp] WARNING: invalid remote address "
              << transport_config_.remote_address << '\n';
    return;
  }

  sendto(
      static_cast<SOCKET>(udp_socket_handle_),
      reinterpret_cast<const char*>(message.payload.data()),
      static_cast<int>(message.payload.size()),
      0,
      reinterpret_cast<const sockaddr*>(&remote_address),
      sizeof(remote_address));
#else
  (void)message;
#endif
}

void HilContainerBridge::SendSerialMessage(const HilMessage& message) {
#ifdef _WIN32
  if (serial_handle_ == kInvalidSerialHandle || message.payload.empty()) {
    return;
  }

  DWORD bytes_written = 0;
  WriteFile(
      reinterpret_cast<HANDLE>(serial_handle_),
      message.payload.data(),
      static_cast<DWORD>(message.payload.size()),
      &bytes_written,
      nullptr);
  static_cast<void>(bytes_written);
#else
  (void)message;
#endif
}

void HilContainerBridge::WriteCsvLog() const {
  const std::string csv_path =
      output_directory_ + "/" + scenario_id_ + "_hil_log.csv";

  std::ofstream out(csv_path);
  if (!out.is_open()) {
    std::cout << "[hil-" << name() << "] WARNING: cannot write " << csv_path << '\n';
    return;
  }

  out << "time_s,direction,node_id,peer_id,sequence,payload_size,"
         "delay_s,receive_power_db,noise_level_db,snr_db\n";

  for (const auto& e : log_entries_) {
    out << e.time_seconds << ',' << e.direction << ',' << e.node_id << ','
        << e.peer_id << ',' << e.sequence << ',' << e.payload_size << ','
        << e.delay_seconds << ',' << e.receive_power_db << ','
        << e.noise_level_db << ',' << e.snr_db << '\n';
  }

  std::cout << "[hil-" << name() << "] CSV log written: " << csv_path
            << " (" << log_entries_.size() << " entries)\n";
}

void HilContainerBridge::WriteMarkdownReport() const {
  const std::string md_path =
      output_directory_ + "/" + scenario_id_ + "_hil_report.md";

  std::ofstream out(md_path);
  if (!out.is_open()) {
    std::cout << "[hil-" << name() << "] WARNING: cannot write " << md_path << '\n';
    return;
  }

  out << "# 半实物桥接报告\n\n";
  out << "**场景 ID**: " << scenario_id_ << "\n\n";
  out << "**桥接类型**: " << name() << "\n\n";

  // HIL 节点列表
  out << "## HIL 节点\n\n";
  out << "| 节点 ID | 桥接类型 | 位置 (x, y, z) |\n";
  out << "| ------- | -------- | --------------- |\n";
  for (const auto& n : hil_nodes_) {
    out << "| " << n.node_id << " | " << n.bridge_type << " | ("
        << n.position.x << ", " << n.position.y << ", " << n.position.z
        << ") |\n";
  }
  out << '\n';

  // 统计
  if (log_entries_.empty()) {
    out << "## 统计\n\n无交互记录。\n";
    return;
  }

  std::size_t tx_count = 0, rx_count = 0;
  double total_delay = 0.0, total_snr = 0.0, total_power = 0.0;
  double min_snr = 1e9, max_snr = -1e9;
  double min_delay = 1e9, max_delay = 0.0;

  for (const auto& e : log_entries_) {
    if (e.direction == "TX") {
      ++tx_count;
    } else {
      ++rx_count;
    }
    total_delay += e.delay_seconds;
    total_snr += e.snr_db;
    total_power += e.receive_power_db;
    min_snr = (std::min)(min_snr, e.snr_db);
    max_snr = (std::max)(max_snr, e.snr_db);
    min_delay = (std::min)(min_delay, e.delay_seconds);
    max_delay = (std::max)(max_delay, e.delay_seconds);
  }

  const double n = static_cast<double>(log_entries_.size());
  const double avg_delay = total_delay / n;
  const double avg_snr = total_snr / n;
  const double avg_power = total_power / n;

  out << "## 通信统计\n\n";
  out << "| 指标 | 值 |\n";
  out << "| ---- | -- |\n";
  out << "| 总交互次数 | " << log_entries_.size() << " |\n";
  out << "| TX 次数 | " << tx_count << " |\n";
  out << "| RX 次数 | " << rx_count << " |\n";
  out << std::fixed << std::setprecision(4);
  out << "| 平均传播延迟 | " << avg_delay << " s |\n";
  out << "| 最小/最大延迟 | " << min_delay << " / " << max_delay << " s |\n";
  out << std::setprecision(2);
  out << "| 平均接收功率 | " << avg_power << " dB |\n";
  out << "| 平均 SNR | " << avg_snr << " dB |\n";
  out << "| 最小/最大 SNR | " << min_snr << " / " << max_snr << " dB |\n";

  // 通信质量评估
  out << "\n## 通信质量评估\n\n";
  if (avg_snr >= 20.0) {
    out << "- **信噪比**: 良好 (平均 " << avg_snr << " dB ≥ 20 dB)\n";
  } else if (avg_snr >= 10.0) {
    out << "- **信噪比**: 一般 (平均 " << avg_snr << " dB，10–20 dB)\n";
  } else {
    out << "- **信噪比**: 较差 (平均 " << avg_snr << " dB < 10 dB)\n";
  }

  if (max_delay - min_delay < 0.01) {
    out << "- **延迟稳定性**: 优秀 (波动 < 10 ms)\n";
  } else if (max_delay - min_delay < 0.1) {
    out << "- **延迟稳定性**: 良好 (波动 < 100 ms)\n";
  } else {
    out << "- **延迟稳定性**: 波动较大 (跨度 "
        << (max_delay - min_delay) * 1000.0 << " ms)\n";
  }

  // HIL 节点明细
  out << "\n## 各 HIL 节点明细\n\n";
  for (const auto& node : hil_nodes_) {
    std::size_t node_entries = 0;
    double node_snr_sum = 0.0;
    for (const auto& e : log_entries_) {
      if (e.node_id == node.node_id) {
        ++node_entries;
        node_snr_sum += e.snr_db;
      }
    }
    out << "### 节点 " << node.node_id << " (" << node.bridge_type << ")\n\n";
    out << "- 交互次数: " << node_entries << "\n";
    if (node_entries > 0) {
      out << "- 平均 SNR: " << (node_snr_sum / node_entries) << " dB\n";
    }
    out << '\n';
  }

  // 时间线（前 20 行样本）
  out << "## 交互时间线（前 20 条）\n\n";
  out << "| 时间 (s) | 方向 | 节点 | 对端 | 延迟 (s) | SNR (dB) |\n";
  out << "| -------- | ---- | ---- | ---- | -------- | -------- |\n";
  const std::size_t sample_count = (std::min<std::size_t>)(20, log_entries_.size());
  for (std::size_t i = 0; i < sample_count; ++i) {
    const auto& e = log_entries_[i];
    out << "| " << e.time_seconds << " | " << e.direction << " | "
        << e.node_id << " | " << e.peer_id << " | " << e.delay_seconds
        << " | " << e.snr_db << " |\n";
  }

  std::cout << "[hil-" << name() << "] Markdown report written: " << md_path << '\n';
}

}  // namespace ns3_factory
