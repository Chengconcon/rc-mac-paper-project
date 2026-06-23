#pragma once

#include <string>

#include "ns3_factory/config/scene_config.h"
#include "ns3_factory/propagation/transmission_model.h"

namespace ns3_factory {

// SspRayTransmission 实现等梯度声速剖面 (SSP) 下的非线性射线弧长传播模型。
// 物理基础：海水温度与盐度梯度导致声速随深度线性变化 c(z) = c0 + τz，
// 声波沿圆弧路径传播，基于 TOA 的量测值对应弧长而非欧氏距离。
//
// 配置参数（在 transmission.params 中以 key-value 方式提供）：
//   c0            — 参考深度处声速 (m/s)，默认 1500.0
//   tau           — 声速梯度 (1/s)，默认 0.10
//   source_level_db — 发射声源级 (dB)，默认 190.0
//   spreading_factor — 扩展损耗系数，默认 20.0
//   absorption_db_per_km — 吸收损耗 (dB/km)，默认 0.5
//   measurement_noise_std — 量测噪声标准差 σ (m)，默认 0.0（无噪声）
//
// 输出：
//   propagation_delay_seconds — 弧长 / c0（等效延迟）
//   receive_power_db — 基于弧长距离的简化路径损耗
//   multipath[0] — 直达路径（弧长延迟）
// 
// 参考论文：式 (4)-(8)，附录 A
class SspRayTransmission : public TransmissionModel {
 public:
  explicit SspRayTransmission(const TransmissionConfig& config);

  std::string name() const override;
  PropagationResult Evaluate(const LinkContext& context) const override;

  // 公开弧长计算接口，便于外部调用（如量测引擎直接获取弧长值）
  double ComputeRayLength(const Position3d& tx, const Position3d& rx) const;

 private:
  double ComputeHorizontalDistance(const Position3d& tx, const Position3d& rx) const;
  double ComputePathLossDb(double ray_length_meters) const;

  double c0_ = 1500.0;             // 参考声速 (m/s)
  double tau_ = 0.10;              // 声速梯度 (1/s)
  double source_level_db_ = 190.0;
  double spreading_factor_ = 20.0;
  double absorption_db_per_km_ = 0.5;
};

}  // namespace ns3_factory
