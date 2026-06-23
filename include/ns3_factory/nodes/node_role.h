#pragma once

#include <string>

#include "ns3_factory/config/scene_config.h"

namespace ns3_factory {

class NodeRole {
 public:
  virtual ~NodeRole() = default;

  virtual std::string name() const = 0;
  virtual NodeRoleType role_type() const = 0;
  virtual void Configure(const NodeConfig& config) = 0;
};

}  // namespace ns3_factory
