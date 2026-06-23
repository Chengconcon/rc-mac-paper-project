#pragma once

#include <string>

#include "ns3_factory/config/scene_config.h"
#include "ns3_factory/propagation/transmission_model.h"

namespace ns3_factory {

// SimpleTransmission 是当前 Demo 阶段的最小传播模型。
// 它不追求高保真，而是优先提供“可解释、可调参、可演示”的传播结果，
// 用于把场景配置真正接到传播与量测闭环上。
class SimpleTransmission : public TransmissionModel {
 public:
  explicit SimpleTransmission(const TransmissionConfig& config);

  std::string name() const override;
  PropagationResult Evaluate(const LinkContext& context) const override;

 private:
  double ComputeDistanceMeters(const LinkContext& context) const;
  double ComputeDelaySeconds(double distance_meters) const;
  double ComputePathLossDb(double distance_meters) const;

  bool has_fixed_delay_seconds_ = false;
  double fixed_delay_seconds_ = 0.0;

  bool has_fixed_path_loss_db_ = false;
  double fixed_path_loss_db_ = 0.0;

  double sound_speed_mps_ = 1500.0;
  double source_level_db_ = 190.0;
  double spreading_factor_ = 20.0;
  double absorption_db_per_km_ = 0.5;

  int echo_count_ = 1;
  double echo_delay_step_seconds_ = 0.02;
  double echo_attenuation_step_db_ = 6.0;
};

}  // namespace ns3_factory