#pragma once

#include <cstdint>
#include <memory>
#include <random>
#include <string>
#include <vector>

#include "ns3_factory/config/scene_config.h"

namespace ns3_factory {

// MobilityState 保存节点在某一仿真时刻的运动状态。
// 仅记录当前位置，velocity_* 供 random_waypoint 内部使用。
struct MobilityState {
  double x = 0.0;
  double y = 0.0;
  double z = 0.0;
  double vx = 0.0;  // m/s，当前速度分量
  double vy = 0.0;
  double vz = 0.0;
};

// IMobilityModel 定义移动模型的统一接口。
// Step() 按 dt 秒推进一步，返回更新后的位置。
class IMobilityModel {
 public:
  virtual ~IMobilityModel() = default;
  // 推进 dt 秒，返回新位置（x, y, z）
  virtual Position3d Step(double dt_seconds) = 0;
  // 当前位置
  virtual Position3d position() const = 0;
};

// StaticModel：节点永远不动，直接返回初始坐标。
class StaticModel final : public IMobilityModel {
 public:
  explicit StaticModel(const Position3d& pos) : pos_(pos) {}
  Position3d Step(double /*dt*/) override { return pos_; }
  Position3d position() const override { return pos_; }

 private:
  Position3d pos_;
};

// RandomWaypointModel：节点在矩形区域内随机选择目标点并匀速移动，
// 到达后随机暂停一段时间再选择下一个目标点。
class RandomWaypointModel final : public IMobilityModel {
 public:
  // 从 MobilityConfig 参数中解析并构造
  static std::unique_ptr<RandomWaypointModel> FromConfig(
      const MobilityConfig& config,
      const Position3d& initial_pos,
      std::uint32_t seed);

  RandomWaypointModel(const Position3d& initial_pos,
                      double speed_min, double speed_max,
                      double pause_s, double area_x, double area_y,
                      std::uint32_t seed);

  Position3d Step(double dt_seconds) override;
  Position3d position() const override;

 private:
  void PickNewWaypoint();

  MobilityState state_{};
  double speed_min_ = 0.5;
  double speed_max_ = 2.0;
  double pause_s_ = 5.0;
  double area_x_ = 2000.0;
  double area_y_ = 2000.0;
  double z_ = 0.0;

  // 目标航点
  double target_x_ = 0.0;
  double target_y_ = 0.0;
  double remaining_pause_ = 0.0;

  std::mt19937 rng_;
  std::uniform_real_distribution<double> speed_dist_;
  std::uniform_real_distribution<double> x_dist_;
  std::uniform_real_distribution<double> y_dist_;
  std::uniform_real_distribution<double> pause_dist_;
};

// ConstantVelocityModel：节点按固定速度矢量做三维匀速运动。
// 适合最小可验证移动场景，也可作为后续轨迹回放的退化模型。
class ConstantVelocityModel final : public IMobilityModel {
 public:
  static std::unique_ptr<ConstantVelocityModel> FromConfig(
      const MobilityConfig& config,
      const Position3d& initial_pos);

  ConstantVelocityModel(const Position3d& initial_pos,
                        double vx, double vy, double vz);

  Position3d Step(double dt_seconds) override;
  Position3d position() const override;

 private:
  MobilityState state_{};
};

// 工厂函数：根据 MobilityConfig 构造对应的移动模型实例。
std::unique_ptr<IMobilityModel> MakeMobilityModel(
    const MobilityConfig& config,
    const Position3d& initial_pos,
    std::uint32_t seed);

}  // namespace ns3_factory
