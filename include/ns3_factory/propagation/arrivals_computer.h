#pragma once

#include <vector>

#include "ns3_factory/propagation/bathymetry_profile.h"
#include "ns3_factory/propagation/transmission_model.h"

namespace ns3_factory {

// ArrivalsComputer 使用镜像源法（Image Source Method）计算等声速波导中的
// 多径到达结构。
//
// 物理模型：
// - 海面（z=0）为压力释放面（反射系数 -1）
// - 海底（z=H）为刚性面或使用反射损失
// - 声速 c 在水柱内为常值
//
// 镜像源位置：
//   Type A: z_img = 2nH + z_s    （偶次总反射）
//   Type B: z_img = 2nH - z_s    （奇次总反射）
// 其中 n = 0, ±1, ±2, ... , |n| <= max_bounces
//
// 每条镜像源路径对应一组 (surface_bounces, bottom_bounces)，
// 其反射次数由 n 值和 Type A/B 推导。
//
// 用途：
// - 为 BellhopTransmission 提供逐射线多径分量
// - 为 NlosDetector 提供反射次数信息用于 NLOS 判断
struct ArrivalsConfig {
  double water_depth_m = 100.0;
  double sound_speed_mps = 1500.0;
  double source_level_db = 190.0;
  double spreading_factor = 20.0;
  double absorption_db_per_km = 0.5;
  int max_bounces = 3;                 // 海面+海底总反射次数上限
  double bottom_reflection_loss_db = 3.0; // 每次海底反射损失 (dB)
  double surface_reflection_loss_db = 0.5; // 每次海面反射损失 (dB)
};

class ArrivalsComputer {
 public:
  explicit ArrivalsComputer(const ArrivalsConfig& config);

  // 计算从 tx 到 rx 的全部多径到达。
  // horizontal_range_m: 水平距离
  // source_depth_m:     发射端深度（正值，从海面向下）
  // receiver_depth_m:   接收端深度（正值，从海面向下）
  std::vector<MultipathComponent> ComputeArrivals(
      double horizontal_range_m,
      double source_depth_m,
      double receiver_depth_m) const;

 private:
  ArrivalsConfig config_;
};

}  // namespace ns3_factory
