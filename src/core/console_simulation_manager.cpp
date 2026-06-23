#include "ns3_factory/core/console_simulation_manager.h"

#include <iostream>
#include <stdexcept>

namespace ns3_factory {

void ConsoleSimulationManager::Initialize(const SceneConfig& scene) {
  scene_ = scene;
}

void ConsoleSimulationManager::Run() {
  if (!scene_.has_value()) {
    throw std::logic_error(
        "ConsoleSimulationManager::Run called before Initialize.");
  }

  std::cout << "[bootstrap] scenario: " << scene_->metadata.name << '\n';
  std::cout << "[bootstrap] node count: " << scene_->nodes.size() << '\n';
  std::cout << "[bootstrap] topology: " << scene_->topology.deployment_type
            << '\n';
  const char* transmission_name = "simple";
  if (scene_->transmission.type == TransmissionType::kBellhop) {
    transmission_name = "bellhop";
  } else if (scene_->transmission.type == TransmissionType::kSspRay) {
    transmission_name = "ssp_ray";
  }
  std::cout << "[bootstrap] transmission: " << transmission_name << '\n';
}

void ConsoleSimulationManager::Stop() {
  std::cout << "[bootstrap] simulation stopped" << '\n';
}

}  // namespace ns3_factory