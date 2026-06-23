#pragma once

#include <cstdint>
#include <random>
#include <string>

#include "ns3_factory/measurement/measurement_engine.h"

namespace ns3_factory {

// AdaptiveRangingEngine 面向定位研究场景，强调在多径/NLOS 条件下的稳健测距。
// 与默认量测引擎相比：
// 1. 参考时延不再固定取最早到达，而是优先选择稳健参考路径。
// 2. 伪距会叠加与多径扩展相关的额外偏移，以模拟复杂环境下的估计偏差。
// 3. 接收电平会引入与多径复杂度相关的观测退化，避免理想化地直接等于传播层输出。
class AdaptiveRangingEngine : public MeasurementEngine {
 public:
  explicit AdaptiveRangingEngine(double sound_speed_mps = 1500.0,
                                 double noise_std = 0.0,
                                 std::uint32_t seed = 0,
                                 double nlos_bias_floor_m = 0.0,
                                 double nlos_bias_scale_m = 0.0);

  std::string name() const override;
  std::vector<MeasurementValue> Generate(
      const MeasurementRequest& request) const override;

 private:
  double SelectReferenceDelaySeconds(const PropagationResult& result) const;
  double ComputeMultipathSpreadSeconds(const PropagationResult& result) const;
  double SampleNoise() const;
  double SampleNlosBias() const;

  double sound_speed_mps_ = 1500.0;
  double noise_std_ = 0.0;
  double nlos_bias_floor_m_ = 0.0;
  double nlos_bias_scale_m_ = 0.0;
  mutable std::mt19937 rng_;
  mutable std::normal_distribution<double> noise_dist_;
  mutable std::uniform_real_distribution<double> bias_dist_;
};

}  // namespace ns3_factory
