#pragma once

#include <string>
#include <vector>

#include "ns3_factory/config/scene_config.h"

namespace ns3_factory {

struct SceneRecord {
  ScenarioMetadata metadata;
  std::string source_path;
};

class SceneRepository {
 public:
  virtual ~SceneRepository() = default;

  virtual void Save(const SceneConfig& scene,
                    const std::string& target_path) = 0;
  virtual SceneConfig Load(const std::string& scene_id) const = 0;
  virtual std::vector<SceneRecord> List() const = 0;
};

}  // namespace ns3_factory
