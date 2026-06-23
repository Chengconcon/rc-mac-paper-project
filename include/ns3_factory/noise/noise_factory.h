#pragma once

#include <memory>

#include "ns3_factory/config/scene_config.h"
#include "ns3_factory/noise/noise_model.h"

namespace ns3_factory {

// 根据场景 JSON 的 noise.composition 配置构建噪声模型。
// 若只有一个噪声源，直接返回对应模型；
// 若有多个，返回 CompositeNoiseModel 组合体。
// 若 composition 为空，返回一个 0 dB 常值模型作为默认兜底。
std::unique_ptr<NoiseModel> BuildNoiseModel(const NoiseConfig& config);

}  // namespace ns3_factory
