#pragma once

#include "ns3_factory/config/scene_config.h"

namespace ns3_factory {

class SimulationManager {
 public:
  virtual ~SimulationManager() = default;

  virtual void Initialize(const SceneConfig& scene) = 0;
  virtual void Run() = 0;
  virtual void Stop() = 0;
};

}  // namespace ns3_factory
