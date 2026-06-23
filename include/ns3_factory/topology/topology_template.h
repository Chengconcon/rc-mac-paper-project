#pragma once

#include <cstdint>
#include <string>
#include <vector>

#include "ns3_factory/config/scene_config.h"

namespace ns3_factory {

struct TopologyEdge {
  std::uint32_t source_node_id = 0;
  std::uint32_t target_node_id = 0;
};

struct TopologyBuildRequest {
  const SceneConfig* scene = nullptr;
};

class TopologyTemplate {
 public:
  virtual ~TopologyTemplate() = default;

  virtual std::string name() const = 0;
  virtual std::vector<TopologyEdge> Build(
      const TopologyBuildRequest& request) const = 0;
};

}  // namespace ns3_factory
