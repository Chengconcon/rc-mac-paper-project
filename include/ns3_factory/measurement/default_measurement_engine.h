#pragma once

#include <cstdint>
#include <random>
#include <string>

#include "ns3_factory/measurement/measurement_engine.h"

namespace ns3_factory {

// DefaultMeasurementEngine 是当前 Demo 阶段的默认量测实现。
// 它不重复做传播计算，而是把传播结果翻译成研究可用的观测量，
// 例如首达时延、接收强度、伪距和多径延迟序列。
// 支持可配置量测噪声注入（高斯噪声 N(0, σ²)）。
class DefaultMeasurementEngine : public MeasurementEngine {
 public:
  explicit DefaultMeasurementEngine(double sound_speed_mps = 1500.0,
                                    double noise_std = 0.0,
                                    std::uint32_t seed = 0,
                                    double nlos_bias_floor_m = 0.0,
                                    double nlos_bias_scale_m = 0.0);

  std::string name() const override;
  std::vector<MeasurementValue> Generate(
      const MeasurementRequest& request) const override;

 private:
  double FirstArrivalDelaySeconds(const PropagationResult& result) const;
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