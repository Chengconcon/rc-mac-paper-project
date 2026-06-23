#pragma once

#include <algorithm>
#include <cmath>
#include <stdexcept>
#include <vector>

namespace ns3_factory {

// BathymetryProfile 描述海底地形剖面。
// 支持两种模式：
// 1. 平坦海底：全局恒定水深（构造时指定 water_depth_m）
// 2. 距离相关剖面：由 (range_m[], depth_m[]) 描述的分段线性地形
//
// 用途：
// - ArrivalsComputer 使用水深计算镜像源位置
// - NlosDetector 准则 c 使用地形剖面判断几何遮挡
class BathymetryProfile {
 public:
  // 构造平坦海底
  explicit BathymetryProfile(double water_depth_m)
      : nominal_depth_m_(water_depth_m),
        range_axis_{0.0, 1e6},
        depth_axis_{water_depth_m, water_depth_m} {
    if (water_depth_m <= 0.0) {
      throw std::runtime_error("BathymetryProfile: water_depth_m must be > 0");
    }
  }

  // 构造距离相关剖面
  BathymetryProfile(std::vector<double> range_m, std::vector<double> depth_m)
      : range_axis_(std::move(range_m)), depth_axis_(std::move(depth_m)) {
    if (range_axis_.size() < 2 || range_axis_.size() != depth_axis_.size()) {
      throw std::runtime_error(
          "BathymetryProfile: need at least 2 points, "
          "range and depth arrays must match");
    }
    nominal_depth_m_ = 0.0;
    for (double d : depth_axis_) {
      nominal_depth_m_ += d;
    }
    nominal_depth_m_ /= static_cast<double>(depth_axis_.size());
  }

  // 查询给定水平距离处的海底深度（线性插值）
  double DepthAt(double range_m) const {
    range_m = std::clamp(range_m, range_axis_.front(), range_axis_.back());

    // 二分查找区间
    auto it = std::upper_bound(range_axis_.begin(), range_axis_.end(), range_m);
    if (it == range_axis_.begin()) {
      return depth_axis_.front();
    }
    if (it == range_axis_.end()) {
      return depth_axis_.back();
    }
    const auto idx = static_cast<std::size_t>(
        std::distance(range_axis_.begin(), it)) - 1;
    const auto idx1 = idx + 1;

    const double span = range_axis_[idx1] - range_axis_[idx];
    if (span < 1e-12) {
      return depth_axis_[idx];
    }
    const double t = (range_m - range_axis_[idx]) / span;
    return depth_axis_[idx] * (1.0 - t) + depth_axis_[idx1] * t;
  }

  // 标称水深（平坦海底即实际水深，剖面海底为平均水深）
  double nominal_depth_m() const { return nominal_depth_m_; }

  // 判断从 (0, source_depth) 到 (range, receiver_depth) 的直线是否被海底遮挡。
  // 沿路径等间距采样 N 个点，任一点线高 > 海底深度即视为遮挡。
  bool IsGeometricallyBlocked(double range_m,
                              double source_depth_m,
                              double receiver_depth_m,
                              int num_samples = 50) const {
    if (range_m < 1e-6) {
      return false;
    }
    for (int i = 1; i < num_samples; ++i) {
      const double t = static_cast<double>(i) / static_cast<double>(num_samples);
      const double r = range_m * t;
      // 直线上该点的深度（线性插值 source → receiver）
      const double los_depth = source_depth_m * (1.0 - t) + receiver_depth_m * t;
      // 该距离处的海底深度
      const double bottom_depth = DepthAt(r);
      // 如果直线深度超过海底深度，说明直射线穿过海底 → 被遮挡
      if (los_depth > bottom_depth) {
        return true;
      }
    }
    return false;
  }

 private:
  double nominal_depth_m_ = 100.0;
  std::vector<double> range_axis_;
  std::vector<double> depth_axis_;
};

}  // namespace ns3_factory
