#pragma once

#include <optional>

#include "ns3_factory/core/simulation_manager.h"

namespace ns3_factory {

class ConsoleSimulationManager : public SimulationManager {
 public:
  void Initialize(const SceneConfig& scene) override;
  void Run() override;
  void Stop() override;

 private:
  std::optional<SceneConfig> scene_;
};

}  // namespace ns3_factory
