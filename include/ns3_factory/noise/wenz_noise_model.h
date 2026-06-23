#pragma once

#include "ns3_factory/noise/noise_model.h"

namespace ns3_factory {

// Wenz 经验谱噪声模型。
// 根据 Wenz (1962) 曲线估算海洋环境噪声谱级（dB re 1 μPa²/Hz），
// 考虑航运噪声、海面风生噪声和热噪声三个主要分量。
// 场景 JSON 中 noise.composition[] 的 type 为 "wenz" 时使用。
//
// 主要参数：
//   shipping_factor    : 航运密度因子 0–7 (0=低,7=极高)
//   wind_speed_mps     : 海面风速 (m/s)
//   center_frequency_hz: 评估频率 (Hz)，可由 NoiseContext 提供覆盖
//
// 参考文献：
//   Wenz, G. M. "Acoustic ambient noise in the ocean: spectra and sources."
//   JASA, 34(12), 1962.
class WenzNoiseModel : public NoiseModel {
 public:
  WenzNoiseModel(double shipping_factor, double wind_speed_mps,
                 double default_frequency_hz = 12000.0);

  std::string name() const override;
  NoiseResult Evaluate(const NoiseContext& context) const override;

 private:
  double ShippingNoiseLevel(double frequency_hz) const;
  double WindNoiseLevel(double frequency_hz) const;
  double ThermalNoiseLevel(double frequency_hz) const;

  double shipping_factor_ = 4.0;
  double wind_speed_mps_ = 5.0;
  double default_frequency_hz_ = 12000.0;
};

}  // namespace ns3_factory
