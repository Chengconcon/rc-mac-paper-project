#pragma once

#include "ns3_factory/noise/noise_model.h"

namespace ns3_factory {

// 常值背景噪声模型。
// 场景 JSON 中 noise.composition[] 的 type 为 "ambient_constant" 时使用。
// 适用于海洋环境的固定背景噪声估计。
class ConstantNoiseModel : public NoiseModel {
 public:
  explicit ConstantNoiseModel(double level_db);

  std::string name() const override;
  NoiseResult Evaluate(const NoiseContext& context) const override;

 private:
  double level_db_ = 50.0;
};

}  // namespace ns3_factory
