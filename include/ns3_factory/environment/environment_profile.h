#pragma once

#include <string>

namespace ns3_factory {

struct BoundaryProfile {
  std::string surface_type;
  std::string bottom_type;
};

struct EnvironmentState {
  std::string sound_speed_profile_path;
  BoundaryProfile boundary;
  double timestamp_seconds = 0.0;
};

class EnvironmentProfile {
 public:
  virtual ~EnvironmentProfile() = default;

  virtual std::string name() const = 0;
  virtual EnvironmentState Sample(double time_seconds) const = 0;
};

}  // namespace ns3_factory
