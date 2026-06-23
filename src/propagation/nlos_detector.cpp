#include "ns3_factory/propagation/nlos_detector.h"

#include <cmath>
#include <limits>

namespace ns3_factory {

NlosDetector::NlosDetector(const NlosDetectorConfig& config)
    : config_(config) {}

NlosInfo NlosDetector::Detect(
    const std::vector<MultipathComponent>& multipath,
    double horizontal_range_m,
    double source_depth_m,
    double receiver_depth_m,
    const BathymetryProfile& bathymetry) const {
  NlosInfo info;
  info.nlos_threshold_db = config_.threshold_db;

  // ── 准则 a：本征解中不存在反射次数=0 的射线 ────────────────
  // 查找直达射线：surface_bounces == 0 && bottom_bounces == 0
  const MultipathComponent* direct_ray = nullptr;
  for (const auto& comp : multipath) {
    if (comp.num_surface_bounces == 0 && comp.num_bottom_bounces == 0) {
      // 如果有多条直达（不应该，但取幅度最大的）
      if (direct_ray == nullptr || comp.amplitude_db > direct_ray->amplitude_db) {
        direct_ray = &comp;
      }
    }
  }

  if (direct_ray == nullptr) {
    info.no_direct_ray = true;
    info.direct_ray_amplitude_db = -std::numeric_limits<double>::infinity();
  } else {
    info.no_direct_ray = false;
    info.direct_ray_amplitude_db = direct_ray->amplitude_db;

    // ── 准则 b：直达射线幅度低于阈值 ────────────────────────
    if (direct_ray->amplitude_db < config_.threshold_db) {
      info.direct_below_threshold = true;
    }
  }

  // ── 准则 c：几何遮挡检测 ──────────────────────────────────
  if (config_.enable_geometric_check) {
    info.geometric_occlusion = bathymetry.IsGeometricallyBlocked(
        horizontal_range_m, source_depth_m, receiver_depth_m);
  }

  // ── 综合判定 ──────────────────────────────────────────────
  info.is_nlos = info.no_direct_ray
              || info.direct_below_threshold
              || info.geometric_occlusion;

  return info;
}

}  // namespace ns3_factory
