#pragma once

#include <cstdint>
#include <map>
#include <memory>
#include <string>
#include <vector>

#include "ns3_factory/config/scene_config.h"

namespace ns3_factory {

// RouteQuery 描述从源节点到业务目标节点的一次路由解析请求。
// 当前阶段仍以“单次解析下一跳”为主，不引入完整转发表学习过程，
// 先把路由语义和事件通道打通。
struct RouteQuery {
  std::uint32_t source_node_id = 0;
  std::uint32_t destination_node_id = 0;
  double simulation_time_seconds = 0.0;
  std::uint32_t hop_index = 0;
};

struct RouteDecision {
  bool reachable = false;
  std::vector<std::uint32_t> next_hops;
  std::string event_code;
  std::string reason;
};

class RoutingTable {
 public:
  virtual ~RoutingTable() = default;

  virtual std::string name() const = 0;
  virtual RouteDecision Resolve(const RouteQuery& query) = 0;
};

struct RoutingTableBuildContext {
  const NodeConfig* node = nullptr;
  std::vector<std::uint32_t> neighbors;
  const std::map<std::uint32_t, std::vector<std::uint32_t>>* topology_neighbors = nullptr;
};

std::unique_ptr<RoutingTable> BuildRoutingTable(
    const RoutingTableBuildContext& context);

}  // namespace ns3_factory