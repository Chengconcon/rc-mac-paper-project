#include "ns3_factory/measurement/adaptive_ranging_engine.h"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace ns3_factory {

AdaptiveRangingEngine::AdaptiveRangingEngine(double sound_speed_mps,
                                             double noise_std,
                                             std::uint32_t seed,
                                             double nlos_bias_floor_m,
                                             double nlos_bias_scale_m)
    : sound_speed_mps_(sound_speed_mps),
      noise_std_(noise_std),
      nlos_bias_floor_m_(nlos_bias_floor_m),
      nlos_bias_scale_m_(nlos_bias_scale_m),
      rng_(seed ^ 0x9E3779B9u),
      noise_dist_(0.0, (noise_std > 0.0) ? noise_std : 1.0),
      bias_dist_(0.0, (nlos_bias_scale_m > 0.0) ? nlos_bias_scale_m : 1.0) {
  if (sound_speed_mps_ <= 0.0) {
    throw std::runtime_error(
        "AdaptiveRangingEngine requires sound_speed_mps > 0.");
  }
}

std::string AdaptiveRangingEngine::name() const {
  return "adaptive_ranging_engine";
}

double AdaptiveRangingEngine::SampleNoise() const {
  if (noise_std_ <= 0.0) {
    return 0.0;
  }
  return noise_dist_(rng_);
}

double AdaptiveRangingEngine::SampleNlosBias() const {
  if (nlos_bias_scale_m_ <= 0.0) {
    return 0.0;
  }
  return nlos_bias_floor_m_ + bias_dist_(rng_);
}

double AdaptiveRangingEngine::ComputeMultipathSpreadSeconds(
    const PropagationResult& result) const {
  if (result.multipath.size() < 2) {
    return 0.0;
  }
  double min_delay = result.multipath.front().delay_seconds;
  double max_delay = result.multipath.front().delay_seconds;
  for (const auto& component : result.multipath) {
    min_delay = std::min(min_delay, component.delay_seconds);
    max_delay = std::max(max_delay, component.delay_seconds);
  }
  return std::max(0.0, max_delay - min_delay);
}

double AdaptiveRangingEngine::SelectReferenceDelaySeconds(
    const PropagationResult& result) const {
  if (result.multipath.empty()) {
    return result.propagation_delay_seconds;
  }

  const auto strongest_iter = std::max_element(
      result.multipath.begin(), result.multipath.end(),
      [](const MultipathComponent& left, const MultipathComponent& right) {
        return left.amplitude_db < right.amplitude_db;
      });

  const double earliest_delay = std::min_element(
      result.multipath.begin(), result.multipath.end(),
      [](const MultipathComponent& left, const MultipathComponent& right) {
        return left.delay_seconds < right.delay_seconds;
      })->delay_seconds;

  if (result.nlos_info.no_direct_ray || result.nlos_info.geometric_occlusion) {
    return strongest_iter->delay_seconds;
  }

  // LOS 条件下保持对首达敏感，但在多径显著时向强径适度回拉。
  return earliest_delay * 0.65 + strongest_iter->delay_seconds * 0.35;
}

std::vector<MeasurementValue> AdaptiveRangingEngine::Generate(
    const MeasurementRequest& request) const {
  std::vector<MeasurementValue> values;
  const double reference_delay_seconds =
      SelectReferenceDelaySeconds(request.propagation_result);
  const double spread_seconds =
      ComputeMultipathSpreadSeconds(request.propagation_result);
  const double spread_range_m = spread_seconds * sound_speed_mps_;

  for (const MeasurementType output_type : request.enabled_outputs) {
    MeasurementValue value;
    value.type = output_type;

    switch (output_type) {
      case MeasurementType::kFirstArrivalDelay: {
        const double spread_penalty = request.propagation_result.nlos_info.is_nlos
                                          ? spread_seconds * 0.2
                                          : spread_seconds * 0.05;
        value.scalar_value = reference_delay_seconds + spread_penalty +
                             (SampleNoise() / sound_speed_mps_);
        value.unit = "s";
        break;
      }
      case MeasurementType::kReceivedLevel: {
        const double complexity_penalty_db =
            std::min(6.0, spread_range_m * 0.002) +
            (request.propagation_result.nlos_info.is_nlos ? 1.5 : 0.0);
        value.scalar_value =
            request.propagation_result.receive_power_db - complexity_penalty_db;
        value.unit = "dB";
        break;
      }
      case MeasurementType::kPseudoRange: {
        const double baseline_range = reference_delay_seconds * sound_speed_mps_;
        const double nlos_bias = request.propagation_result.nlos_info.is_nlos
                                     ? (SampleNlosBias() + spread_range_m * 0.35)
                                     : 0.0;
        value.scalar_value = baseline_range + SampleNoise() + nlos_bias;
        value.unit = "m";
        break;
      }
      case MeasurementType::kMultipathProfile: {
        for (const auto& component : request.propagation_result.multipath) {
          value.series_values.push_back(component.delay_seconds -
                                        reference_delay_seconds);
        }
        if (value.series_values.empty()) {
          value.series_values.push_back(0.0);
        }
        value.unit = "s";
        break;
      }
    }

    values.push_back(std::move(value));
  }

  return values;
}

}  // namespace ns3_factory
