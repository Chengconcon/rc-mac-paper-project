#include "ns3_factory/measurement/measurement_factory.h"

#include <stdexcept>

#include "ns3_factory/measurement/adaptive_ranging_engine.h"
#include "ns3_factory/measurement/default_measurement_engine.h"

namespace ns3_factory {

bool IsSupportedMeasurementEngineName(const std::string& name) {
  return name == "default_measurement_engine" ||
         name == "adaptive_ranging_engine" || name.empty();
}

std::unique_ptr<MeasurementEngine> CreateMeasurementEngine(
    const MeasurementConfig& config,
    std::uint32_t seed,
    double sound_speed_mps) {
  const std::string engine_name = config.engine_name.empty()
                                      ? "default_measurement_engine"
                                      : config.engine_name;

  if (engine_name == "default_measurement_engine") {
    return std::make_unique<DefaultMeasurementEngine>(
        sound_speed_mps, config.noise_std, seed, config.nlos_bias_floor_m,
        config.nlos_bias_scale_m);
  }
  if (engine_name == "adaptive_ranging_engine") {
    return std::make_unique<AdaptiveRangingEngine>(
        sound_speed_mps, config.noise_std, seed, config.nlos_bias_floor_m,
        config.nlos_bias_scale_m);
  }

  throw std::runtime_error("Unsupported measurement engine: " + engine_name);
}

}  // namespace ns3_factory
