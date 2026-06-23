#pragma once

#include <cstddef>
#include <cstdint>
#include <memory>
#include <string>
#include <vector>

#include "ns3_factory/config/scene_config.h"

namespace ns3_factory {

// MacTransmitRequest 描述“一条已经由应用层准备好的待发数据”。
// 当前阶段它只承接节点级调度，不引入完整队列模型，
// 目的是先把主循环中的“直接发包”改造成“协议判定后发包”。
struct MacTransmitRequest {
  double now_seconds = 0.0;
  double scheduled_time_seconds = 0.0;
  double tx_duration_seconds = 0.0;
  std::uint32_t node_id = 0;
  std::uint64_t sequence = 0;
  std::vector<std::uint32_t> ready_node_ids;
  std::vector<std::uint32_t> peer_ids;
};

struct MacTransmitDecision {
  bool allow_transmit = true;
  double next_attempt_time_seconds = 0.0;
  std::string event_code;
  std::string reason;
};

class MacScheduler {
 public:
  virtual ~MacScheduler() = default;

  virtual std::string name() const = 0;
  virtual MacTransmitDecision Evaluate(const MacTransmitRequest& request) = 0;
  virtual void OnTransmit(const MacTransmitRequest& request) = 0;
};

struct MacSchedulerBuildContext {
  const NodeConfig* node = nullptr;
  std::vector<std::uint32_t> peers;
  std::vector<std::uint32_t> participants;
  std::size_t participant_index = 0;
};

std::unique_ptr<MacScheduler> BuildMacScheduler(
    const MacSchedulerBuildContext& context);

}  // namespace ns3_factory