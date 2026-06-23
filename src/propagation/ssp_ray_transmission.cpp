#include "ns3_factory/propagation/ssp_ray_transmission.h"

#include <cmath>
#include <stdexcept>
#include <string>
#include <unordered_map>

namespace ns3_factory {

namespace {

std::unordered_map<std::string, std::string> BuildParameterMap(
    const std::vector<KeyValueParameter>& parameters) {
  std::unordered_map<std::string, std::string> values;
  for (const auto& p : parameters) {
    values[p.key] = p.value;
  }
  return values;
}

double ParseParam(const std::unordered_map<std::string, std::string>& params,
                  const std::string& key, double default_value) {
  const auto it = params.find(key);
  return (it != params.end()) ? std::stod(it->second) : default_value;
}

}  // namespace

SspRayTransmission::SspRayTransmission(const TransmissionConfig& config) {
  const auto params = BuildParameterMap(config.parameters);
  c0_ = ParseParam(params, "c0", 1500.0);
  tau_ = ParseParam(params, "tau", 0.10);
  source_level_db_ = ParseParam(params, "source_level_db", 190.0);
  spreading_factor_ = ParseParam(params, "spreading_factor", 20.0);
  absorption_db_per_km_ = ParseParam(params, "absorption_db_per_km", 0.5);

  if (c0_ <= 0.0) {
    throw std::runtime_error("SspRayTransmission requires c0 > 0.");
  }
}

std::string SspRayTransmission::name() const { return "ssp_ray"; }

// -------------------------------------------------------------------
// 等梯度 SSP 射线弧长闭式解
// 参考论文 III-B 节，式 (4)-(8)，附录 A
//
// 声速剖面：c(z) = c0 + τ·z
//
// 当 |τ| < ε 退化为直线传播：ℓ = sqrt(r² + Δz²)
//
// 当 τ ≠ 0 时：
//   β = arctan(Δz / r)
//   K = τ / (2·c0 + τ·(z_i + z_j))
//   α = arctan(K·r)
//   θ_i = β - α,  θ_j = β + α
//   ℓ = |(c0 + τ·z_j)·(θ_j - θ_i) / (τ·cos(θ_j))|
// -------------------------------------------------------------------
double SspRayTransmission::ComputeRayLength(const Position3d& tx,
                                             const Position3d& rx) const {
  const double r = ComputeHorizontalDistance(tx, rx);
  const double dz = rx.z - tx.z;

  // 退化条件：梯度极小或水平距离极小（同位置）
  constexpr double kTauEps = 1e-9;
  constexpr double kDistEps = 1e-12;
  const double euclidean = std::sqrt(r * r + dz * dz);

  if (euclidean < kDistEps) {
    return 0.0;
  }

  if (std::abs(tau_) < kTauEps) {
    // 等声速直线传播
    return euclidean;
  }

  const double zi = tx.z;
  const double zj = rx.z;

  // 式 (8)
  const double beta = std::atan2(dz, r);
  const double K = tau_ / (2.0 * c0_ + tau_ * (zi + zj));
  const double alpha = std::atan(K * r);

  // 式 (7)
  const double theta_i = beta - alpha;
  const double theta_j = beta + alpha;

  const double cos_theta_j = std::cos(theta_j);

  // 避免 cos(θ_j) ≈ 0 的退化情况
  if (std::abs(cos_theta_j) < 1e-15) {
    return euclidean;
  }

  // 式 (5)
  const double cj = c0_ + tau_ * zj;
  const double ray_length =
      std::abs(cj * (theta_j - theta_i) / (tau_ * cos_theta_j));

  return ray_length;
}

PropagationResult SspRayTransmission::Evaluate(const LinkContext& context) const {
  const double ray_length =
      ComputeRayLength(context.transmitter.position, context.receiver.position);
  const double delay_seconds = ray_length / c0_;
  const double path_loss_db = ComputePathLossDb(ray_length);
  const double receive_power_db = source_level_db_ - path_loss_db;

  PropagationResult result;
  result.propagation_delay_seconds = delay_seconds;
  result.receive_power_db = receive_power_db;
  {
    MultipathComponent direct;
    direct.delay_seconds = delay_seconds;
    direct.amplitude_db = receive_power_db;
    direct.num_surface_bounces = 0;
    direct.num_bottom_bounces = 0;
    direct.path_length_m = ray_length;
    result.multipath.push_back(direct);
  }
  return result;
}

double SspRayTransmission::ComputeHorizontalDistance(const Position3d& tx,
                                                      const Position3d& rx) const {
  const double dx = tx.x - rx.x;
  const double dy = tx.y - rx.y;
  return std::sqrt(dx * dx + dy * dy);
}

double SspRayTransmission::ComputePathLossDb(double ray_length_meters) const {
  if (ray_length_meters < 1e-6) {
    return 0.0;
  }
  const double spreading =
      spreading_factor_ * std::log10(ray_length_meters);
  const double absorption =
      absorption_db_per_km_ * (ray_length_meters / 1000.0);
  return spreading + absorption;
}

}  // namespace ns3_factory
