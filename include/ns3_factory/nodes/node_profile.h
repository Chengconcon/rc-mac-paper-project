#pragma once

#include "ns3_factory/config/scene_config.h"

namespace ns3_factory {

struct NodeComponentSelection {
  bool enable_measurement_component = false;
  bool enable_noise_component = false;
  bool enable_mobility_component = false;
  bool enable_application_component = false;
  bool enable_hil_bridge_component = false;
};

struct NodeProfile {
  NodeConfig config;
  NodeComponentSelection components;
};

}  // namespace ns3_factory
