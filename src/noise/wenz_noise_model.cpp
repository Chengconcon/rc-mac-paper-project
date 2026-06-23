#include "ns3_factory/noise/wenz_noise_model.h"

#include <algorithm>
#include <cmath>

namespace ns3_factory {

WenzNoiseModel::WenzNoiseModel(double shipping_factor, double wind_speed_mps,
                               double default_frequency_hz)
    : shipping_factor_(std::clamp(shipping_factor, 0.0, 7.0)),
      wind_speed_mps_(std::max(0.0, wind_speed_mps)),
      default_frequency_hz_(std::max(1.0, default_frequency_hz)) {}

std::string WenzNoiseModel::name() const { return "wenz"; }

// Wenz 航运噪声谱级估计（100 Hz – 10 kHz 区间主导）:
//   NL_ship(f) = 76 − 20 * (log10(f) − log10(f0)) + 5 * s
// 其中 f0=100 Hz, s 为航运因子 0–7。
double WenzNoiseModel::ShippingNoiseLevel(double frequency_hz) const {
  if (frequency_hz < 10.0 || frequency_hz > 50000.0) {
    return -999.0;
  }
  const double f0 = 100.0;
  return 76.0 - 20.0 * (std::log10(frequency_hz) - std::log10(f0)) +
         5.0 * shipping_factor_;
}

// Wenz 风生噪声谱级估计（1 kHz – 100 kHz 区间主导）:
//   NL_wind(f) = 50 + 7.5 * sqrt(w) + 20 * log10(f/1000) * (-0.8)
// 简化为:
//   NL_wind(f) ≈ 50 + 7.5 * sqrt(w) - 17 * log10(f/1000)
double WenzNoiseModel::WindNoiseLevel(double frequency_hz) const {
  if (frequency_hz < 100.0 || frequency_hz > 200000.0) {
    return -999.0;
  }
  return 50.0 + 7.5 * std::sqrt(wind_speed_mps_) -
         17.0 * std::log10(frequency_hz / 1000.0);
}

// 热噪声（> 50 kHz 才有意义）:
//   NL_thermal(f) = −15 + 20 * log10(f)
double WenzNoiseModel::ThermalNoiseLevel(double frequency_hz) const {
  if (frequency_hz < 1000.0) {
    return -999.0;
  }
  return -15.0 + 20.0 * std::log10(frequency_hz);
}

NoiseResult WenzNoiseModel::Evaluate(const NoiseContext& context) const {
  const double freq = (context.center_frequency_hz > 0.0)
                          ? context.center_frequency_hz
                          : default_frequency_hz_;

  const double nl_ship = ShippingNoiseLevel(freq);
  const double nl_wind = WindNoiseLevel(freq);
  const double nl_thermal = ThermalNoiseLevel(freq);

  // 功率域叠加: N_total = 10*log10( Σ 10^(N_i/10) )
  double sum_linear = 0.0;
  NoiseResult result;

  auto add_if_valid = [&](const char* name, double level_db) {
    if (level_db > -100.0) {
      sum_linear += std::pow(10.0, level_db / 10.0);
      result.contributions.push_back({name, level_db});
    }
  };

  add_if_valid("shipping", nl_ship);
  add_if_valid("wind", nl_wind);
  add_if_valid("thermal", nl_thermal);

  result.aggregate_level_db =
      (sum_linear > 0.0) ? 10.0 * std::log10(sum_linear) : 0.0;

  return result;
}

}  // namespace ns3_factory
