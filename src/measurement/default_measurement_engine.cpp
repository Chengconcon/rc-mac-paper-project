#include "ns3_factory/measurement/default_measurement_engine.h"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace ns3_factory {

DefaultMeasurementEngine::DefaultMeasurementEngine(double sound_speed_mps,
                                                   double noise_std,
                                                   std::uint32_t seed,
                                                   double nlos_bias_floor_m,
                                                   double nlos_bias_scale_m)
    : sound_speed_mps_(sound_speed_mps),
      noise_std_(noise_std),
      nlos_bias_floor_m_(nlos_bias_floor_m),
      nlos_bias_scale_m_(nlos_bias_scale_m),
      rng_(seed),
      noise_dist_(0.0, (noise_std > 0.0) ? noise_std : 1.0),
      bias_dist_(0.0, (nlos_bias_scale_m > 0.0) ? nlos_bias_scale_m : 1.0) {
  if (sound_speed_mps_ <= 0.0) {
    throw std::runtime_error(
        "DefaultMeasurementEngine requires sound_speed_mps > 0.");
  }
}

std::string DefaultMeasurementEngine::name() const {
  return "default_measurement_engine";
}

double DefaultMeasurementEngine::SampleNoise() const {
  if (noise_std_ <= 0.0) {
    return 0.0;
  }
  return noise_dist_(rng_);
}

double DefaultMeasurementEngine::SampleNlosBias() const {
  if (nlos_bias_scale_m_ <= 0.0) {
    return 0.0;
  }
  return nlos_bias_floor_m_ + bias_dist_(rng_);
}

std::vector<MeasurementValue> DefaultMeasurementEngine::Generate(
    const MeasurementRequest& request) const {
  std::vector<MeasurementValue> values;
  const double first_arrival_delay_seconds =
      FirstArrivalDelaySeconds(request.propagation_result);

  for (const MeasurementType output_type : request.enabled_outputs) {
    MeasurementValue value;
    value.type = output_type;

    switch (output_type) {
      case MeasurementType::kFirstArrivalDelay: {
        // 噪声注入：将伪距域噪声转为时延域 σ_t = σ_r / c
        const double noise_delay = SampleNoise() / sound_speed_mps_;
        value.scalar_value = first_arrival_delay_seconds + noise_delay;
        value.unit = "s";
        break;
      }
      case MeasurementType::kReceivedLevel:
        value.scalar_value = request.propagation_result.receive_power_db;
        value.unit = "dB";
        break;
      case MeasurementType::kPseudoRange: {
        // 伪距 = 时延 × 声速 + 噪声 + NLOS 正偏置（单位：m）
        const double clean_range = first_arrival_delay_seconds * sound_speed_mps_;
        double bias = 0.0;
        if (request.propagation_result.nlos_info.is_nlos) {
          bias = SampleNlosBias();
        }
        value.scalar_value = clean_range + SampleNoise() + bias;
        value.unit = "m";
        break;
      }
      case MeasurementType::kMultipathProfile:
        for (const auto& component : request.propagation_result.multipath) {
          value.series_values.push_back(component.delay_seconds);
        }
        if (value.series_values.empty()) {
          value.series_values.push_back(first_arrival_delay_seconds);
        }
        value.unit = "s";
        break;
    }

    values.push_back(std::move(value));
  }

  return values;
}

double DefaultMeasurementEngine::FirstArrivalDelaySeconds(
    const PropagationResult& result) const {
  if (result.multipath.empty()) {
    return result.propagation_delay_seconds;
  }

  double first_delay = result.multipath.front().delay_seconds;
  for (const auto& component : result.multipath) {
    first_delay = std::min(first_delay, component.delay_seconds);
  }
  return first_delay;
}

}  // namespace ns3_factory