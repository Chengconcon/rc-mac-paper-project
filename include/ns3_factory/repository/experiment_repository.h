#pragma once

#include <cstdint>
#include <string>
#include <vector>

#include "ns3_factory/config/scene_config.h"

namespace ns3_factory {

struct ExperimentArtifact {
  std::string name;
  std::string path;
};

struct ExperimentSnapshot {
  std::string experiment_id;
  ScenarioMetadata scenario_metadata;
  std::uint32_t seed = 0;
  std::string code_version;
  std::vector<ExperimentArtifact> artifacts;
  std::string summary;
};

class ExperimentRepository {
 public:
  virtual ~ExperimentRepository() = default;

  virtual void Save(const ExperimentSnapshot& snapshot) = 0;
  virtual ExperimentSnapshot Load(const std::string& experiment_id) const = 0;
  virtual std::vector<ExperimentSnapshot> List() const = 0;
};

}  // namespace ns3_factory
