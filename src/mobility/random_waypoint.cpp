#include "ns3_factory/mobility/mobility_model.h"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace ns3_factory {

namespace {

// 从 MobilityConfig.parameters 中按 key 查找数值，若不存在则返回默认值
double GetParam(const MobilityConfig& config, const std::string& key,
                double default_value) {
  for (const auto& kv : config.parameters) {
    if (kv.key == key) {
      try {
        return std::stod(kv.value);
      } catch (...) {
        return default_value;
      }
    }
  }
  return default_value;
}

}  // namespace

// ── RandomWaypointModel ───────────────────────────────────────────────────────

std::unique_ptr<RandomWaypointModel> RandomWaypointModel::FromConfig(
    const MobilityConfig& config,
    const Position3d& initial_pos,
    std::uint32_t seed) {
  const double speed_min = GetParam(config, "speed_min", 0.5);
  const double speed_max = GetParam(config, "speed_max", 2.0);
  const double pause_s   = GetParam(config, "pause_s", 5.0);
  const double area_x    = GetParam(config, "area_x", 2000.0);
  const double area_y    = GetParam(config, "area_y", 2000.0);
  return std::make_unique<RandomWaypointModel>(
      initial_pos, speed_min, speed_max, pause_s, area_x, area_y, seed);
}

RandomWaypointModel::RandomWaypointModel(const Position3d& initial_pos,
                                         double speed_min, double speed_max,
                                         double pause_s,
                                         double area_x, double area_y,
                                         std::uint32_t seed)
    : speed_min_(speed_min),
      speed_max_(speed_max),
      pause_s_(pause_s),
      area_x_(area_x),
      area_y_(area_y),
      z_(initial_pos.z),
      rng_(seed),
      speed_dist_(speed_min, speed_max),
      x_dist_(-area_x / 2.0, area_x / 2.0),
      y_dist_(-area_y / 2.0, area_y / 2.0),
      pause_dist_(0.0, pause_s) {
  state_.x = initial_pos.x;
  state_.y = initial_pos.y;
  state_.z = initial_pos.z;
  remaining_pause_ = pause_dist_(rng_);
  PickNewWaypoint();
}

void RandomWaypointModel::PickNewWaypoint() {
  target_x_ = x_dist_(rng_);
  target_y_ = y_dist_(rng_);
  const double dx = target_x_ - state_.x;
  const double dy = target_y_ - state_.y;
  const double dist = std::sqrt(dx * dx + dy * dy);
  if (dist < 1e-6) {
    state_.vx = 0.0;
    state_.vy = 0.0;
    remaining_pause_ = pause_dist_(rng_);
    return;
  }
  const double speed = speed_dist_(rng_);
  state_.vx = speed * dx / dist;
  state_.vy = speed * dy / dist;
}

Position3d RandomWaypointModel::Step(double dt_seconds) {
  if (remaining_pause_ > 0.0) {
    remaining_pause_ -= dt_seconds;
    if (remaining_pause_ < 0.0) {
      remaining_pause_ = 0.0;
    }
    return position();
  }

  const double dx = target_x_ - state_.x;
  const double dy = target_y_ - state_.y;
  const double dist_to_target = std::sqrt(dx * dx + dy * dy);
  const double step_dist = std::sqrt(state_.vx * state_.vx + state_.vy * state_.vy) * dt_seconds;

  if (step_dist >= dist_to_target) {
    // 到达目标点，开始暂停
    state_.x = target_x_;
    state_.y = target_y_;
    state_.vx = 0.0;
    state_.vy = 0.0;
    remaining_pause_ = pause_dist_(rng_);
  } else {
    state_.x += state_.vx * dt_seconds;
    state_.y += state_.vy * dt_seconds;
  }

  return position();
}

Position3d RandomWaypointModel::position() const {
  return {state_.x, state_.y, z_};
}

// ── ConstantVelocityModel ────────────────────────────────────────────────────

std::unique_ptr<ConstantVelocityModel> ConstantVelocityModel::FromConfig(
    const MobilityConfig& config,
    const Position3d& initial_pos) {
  const double vx = GetParam(config, "vx", 0.0);
  const double vy = GetParam(config, "vy", 0.0);
  const double vz = GetParam(config, "vz", 0.0);
  return std::make_unique<ConstantVelocityModel>(initial_pos, vx, vy, vz);
}

ConstantVelocityModel::ConstantVelocityModel(const Position3d& initial_pos,
                                             double vx,
                                             double vy,
                                             double vz) {
  state_.x = initial_pos.x;
  state_.y = initial_pos.y;
  state_.z = initial_pos.z;
  state_.vx = vx;
  state_.vy = vy;
  state_.vz = vz;
}

Position3d ConstantVelocityModel::Step(double dt_seconds) {
  state_.x += state_.vx * dt_seconds;
  state_.y += state_.vy * dt_seconds;
  state_.z += state_.vz * dt_seconds;
  return position();
}

Position3d ConstantVelocityModel::position() const {
  return {state_.x, state_.y, state_.z};
}

// ── 工厂函数 ──────────────────────────────────────────────────────────────────

std::unique_ptr<IMobilityModel> MakeMobilityModel(
    const MobilityConfig& config,
    const Position3d& initial_pos,
    std::uint32_t seed) {
  if (config.model == "static" || config.model.empty()) {
    return std::make_unique<StaticModel>(initial_pos);
  }
  if (config.model == "random_waypoint") {
    return RandomWaypointModel::FromConfig(config, initial_pos, seed);
  }
  if (config.model == "constant_velocity") {
    return ConstantVelocityModel::FromConfig(config, initial_pos);
  }
  // 未知模型降级为静态
  return std::make_unique<StaticModel>(initial_pos);
}

}  // namespace ns3_factory
