#include "ns3_factory/noise/noise_factory.h"

#include <stdexcept>

#include "ns3_factory/noise/composite_noise_model.h"
#include "ns3_factory/noise/constant_noise_model.h"
#include "ns3_factory/noise/wenz_noise_model.h"

namespace ns3_factory {

namespace {

double FindParameterDouble(const std::vector<KeyValueParameter>& params,
                           const std::string& key,
                           double default_value) {
  for (const auto& p : params) {
    if (p.key == key) {
      try {
        return std::stod(p.value);
      } catch (...) {
        return default_value;
      }
    }
  }
  return default_value;
}

std::unique_ptr<NoiseModel> BuildSingleNoiseModel(
    const NoiseComponentConfig& component) {
  if (component.type == "ambient_constant") {
    const double level_db =
        FindParameterDouble(component.parameters, "value_db", 50.0);
    return std::make_unique<ConstantNoiseModel>(level_db);
  }
  if (component.type == "wenz") {
    double shipping =
        FindParameterDouble(component.parameters, "shipping_factor", -1.0);
    if (shipping < 0.0) {
      shipping = FindParameterDouble(component.parameters, "shipping_activity", 4.0);
    }
    const double wind =
        FindParameterDouble(component.parameters, "wind_speed_mps", 5.0);
    double freq =
        FindParameterDouble(component.parameters, "center_frequency_hz", -1.0);
    if (freq < 0.0) {
      freq = FindParameterDouble(component.parameters, "frequency_hz", 12000.0);
    }
    return std::make_unique<WenzNoiseModel>(shipping, wind, freq);
  }
  if (component.type == "white") {
    // 白噪声：以常值模型近似处理
    const double level_db =
        FindParameterDouble(component.parameters, "value_db", 45.0);
    return std::make_unique<ConstantNoiseModel>(level_db);
  }

  // 未知类型兜底为 50 dB 常值
  return std::make_unique<ConstantNoiseModel>(50.0);
}

}  // namespace

std::unique_ptr<NoiseModel> BuildNoiseModel(const NoiseConfig& config) {
  if (config.components.empty()) {
    return std::make_unique<ConstantNoiseModel>(0.0);
  }
  if (config.components.size() == 1) {
    return BuildSingleNoiseModel(config.components[0]);
  }
  auto composite = std::make_unique<CompositeNoiseModel>();
  for (const auto& component : config.components) {
    composite->Add(BuildSingleNoiseModel(component));
  }
  return composite;
}

}  // namespace ns3_factory
