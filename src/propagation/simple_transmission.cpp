#include "ns3_factory/propagation/simple_transmission.h"

#include <cmath>
#include <stdexcept>
#include <string>
#include <unordered_map>

namespace ns3_factory {

namespace {

std::unordered_map<std::string, std::string> BuildParameterMap(
    const std::vector<KeyValueParameter>& parameters) {
  std::unordered_map<std::string, std::string> values;
  for (const auto& parameter : parameters) {
    values[parameter.key] = parameter.value;
  }
  return values;
}

double ParseDoubleParameter(
    const std::unordered_map<std::string, std::string>& parameters,
    const std::string& key,
    double default_value,
    bool* has_value = nullptr) {
  const auto iter = parameters.find(key);
  if (iter == parameters.end()) {
    if (has_value != nullptr) {
      *has_value = false;
    }
    return default_value;
  }

  if (has_value != nullptr) {
    *has_value = true;
  }
  return std::stod(iter->second);
}

int ParseIntParameter(const std::unordered_map<std::string, std::string>& parameters,
                      const std::string& key,
                      int default_value) {
  const auto iter = parameters.find(key);
  if (iter == parameters.end()) {
    return default_value;
  }
  return std::stoi(iter->second);
}

}  // namespace

SimpleTransmission::SimpleTransmission(const TransmissionConfig& config) {
  const auto parameters = BuildParameterMap(config.parameters);

  fixed_delay_seconds_ =
      ParseDoubleParameter(parameters, "fixed_delay_ms", 0.0,
                           &has_fixed_delay_seconds_) /
      1000.0;
  fixed_path_loss_db_ = ParseDoubleParameter(
      parameters, "path_loss_db", 0.0, &has_fixed_path_loss_db_);

  sound_speed_mps_ = ParseDoubleParameter(parameters, "sound_speed_mps", 1500.0);
  source_level_db_ = ParseDoubleParameter(parameters, "source_level_db", 190.0);
  spreading_factor_ = ParseDoubleParameter(parameters, "spreading_factor", 20.0);
  absorption_db_per_km_ =
      ParseDoubleParameter(parameters, "absorption_db_per_km", 0.5);

  echo_count_ = ParseIntParameter(parameters, "echo_count", 1);
  echo_delay_step_seconds_ =
      ParseDoubleParameter(parameters, "echo_delay_step_ms", 20.0) / 1000.0;
  echo_attenuation_step_db_ =
      ParseDoubleParameter(parameters, "echo_attenuation_step_db", 6.0);

  if (sound_speed_mps_ <= 0.0) {
    throw std::runtime_error("SimpleTransmission requires sound_speed_mps > 0.");
  }
  if (echo_count_ < 0) {
    throw std::runtime_error("SimpleTransmission requires echo_count >= 0.");
  }
}

std::string SimpleTransmission::name() const { return "simple"; }

PropagationResult SimpleTransmission::Evaluate(const LinkContext& context) const {
  const double distance_meters = ComputeDistanceMeters(context);
  const double main_delay_seconds = ComputeDelaySeconds(distance_meters);
  const double path_loss_db = ComputePathLossDb(distance_meters);
  const double receive_power_db = source_level_db_ - path_loss_db;

  PropagationResult result;
  result.receive_power_db = receive_power_db;
  result.propagation_delay_seconds = main_delay_seconds;
  {
    MultipathComponent direct;
    direct.delay_seconds = main_delay_seconds;
    direct.amplitude_db = receive_power_db;
    direct.num_surface_bounces = 0;
    direct.num_bottom_bounces = 0;
    direct.path_length_m = distance_meters;
    result.multipath.push_back(direct);
  }

  for (int echo_index = 1; echo_index <= echo_count_; ++echo_index) {
    MultipathComponent echo;
    echo.delay_seconds =
        main_delay_seconds + static_cast<double>(echo_index) * echo_delay_step_seconds_;
    echo.amplitude_db =
        receive_power_db - static_cast<double>(echo_index) * echo_attenuation_step_db_;
    // 奇数回波标记为海面反射，偶数标记为海底反射（合成近似）
    echo.num_surface_bounces = (echo_index % 2 == 1) ? 1 : 0;
    echo.num_bottom_bounces = (echo_index % 2 == 0) ? 1 : 1;
    result.multipath.push_back(echo);
  }

  return result;
}

double SimpleTransmission::ComputeDistanceMeters(const LinkContext& context) const {
  const double delta_x =
      context.transmitter.position.x - context.receiver.position.x;
  const double delta_y =
      context.transmitter.position.y - context.receiver.position.y;
  const double delta_z =
      context.transmitter.position.z - context.receiver.position.z;
  return std::sqrt(delta_x * delta_x + delta_y * delta_y + delta_z * delta_z);
}

double SimpleTransmission::ComputeDelaySeconds(double distance_meters) const {
  if (has_fixed_delay_seconds_) {
    return fixed_delay_seconds_;
  }
  return distance_meters / sound_speed_mps_;
}

double SimpleTransmission::ComputePathLossDb(double distance_meters) const {
  if (has_fixed_path_loss_db_) {
    return fixed_path_loss_db_;
  }

  const double safe_distance_meters = std::max(distance_meters, 1.0);
  const double distance_km = safe_distance_meters / 1000.0;
  return spreading_factor_ * std::log10(safe_distance_meters) +
         absorption_db_per_km_ * distance_km;
}

}  // namespace ns3_factory