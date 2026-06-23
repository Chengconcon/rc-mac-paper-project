#pragma once

#include <algorithm>
#include <string>
#include <vector>

namespace ns3_factory {

class FactoryRegistry {
 public:
  void RegisterNodeRole(const std::string& name) {
    RegisterUnique(name, &node_roles_);
  }

  void RegisterTopologyTemplate(const std::string& name) {
    RegisterUnique(name, &topology_templates_);
  }

  void RegisterTransmissionModel(const std::string& name) {
    RegisterUnique(name, &transmission_models_);
  }

  void RegisterMeasurementEngine(const std::string& name) {
    RegisterUnique(name, &measurement_engines_);
  }

  void RegisterNoiseModel(const std::string& name) {
    RegisterUnique(name, &noise_models_);
  }

  const std::vector<std::string>& node_roles() const { return node_roles_; }
  const std::vector<std::string>& topology_templates() const {
    return topology_templates_;
  }
  const std::vector<std::string>& transmission_models() const {
    return transmission_models_;
  }
  const std::vector<std::string>& measurement_engines() const {
    return measurement_engines_;
  }
  const std::vector<std::string>& noise_models() const { return noise_models_; }

 private:
  static void RegisterUnique(const std::string& name,
                             std::vector<std::string>* target) {
    if (std::find(target->begin(), target->end(), name) == target->end()) {
      target->push_back(name);
    }
  }

  std::vector<std::string> node_roles_;
  std::vector<std::string> topology_templates_;
  std::vector<std::string> transmission_models_;
  std::vector<std::string> measurement_engines_;
  std::vector<std::string> noise_models_;
};

}  // namespace ns3_factory
