#pragma once

#include <memory>
#include <vector>

#include "ns3_factory/noise/noise_model.h"

namespace ns3_factory {

// 组合噪声模型：将多个噪声源以功率相加方式合成。
// 场景 JSON noise.composition 中若包含多个条目，则自动构建组合模型。
// 合成公式：N_total = 10*log10( Σ 10^(N_i/10) )
class CompositeNoiseModel : public NoiseModel {
 public:
  void Add(std::unique_ptr<NoiseModel> model);

  std::string name() const override;
  NoiseResult Evaluate(const NoiseContext& context) const override;

 private:
  std::vector<std::unique_ptr<NoiseModel>> models_;
};

}  // namespace ns3_factory
