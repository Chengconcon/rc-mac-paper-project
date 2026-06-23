#pragma once

#include <string>
#include <vector>

#include "ns3_factory/config/scene_config.h"

namespace ns3_factory {

struct NoiseContext {
  double simulation_time_seconds = 0.0;
  Position3d observer_position;
  double center_frequency_hz = 0.0;
};

struct NoiseContribution {
  std::string source_name;
  double level_db = 0.0;
};

struct NoiseResult {
  double aggregate_level_db = 0.0;
  std::vector<NoiseContribution> contributions;
};

class NoiseModel {
 public:
  virtual ~NoiseModel() = default;

  virtual std::string name() const = 0;
  virtual NoiseResult Evaluate(const NoiseContext& context) const = 0;
};

}  // namespace ns3_factory
