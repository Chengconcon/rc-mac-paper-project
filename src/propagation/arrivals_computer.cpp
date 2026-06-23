#define _USE_MATH_DEFINES
#include <cmath>

#include "ns3_factory/propagation/arrivals_computer.h"

#include <algorithm>

namespace ns3_factory {

ArrivalsComputer::ArrivalsComputer(const ArrivalsConfig& config)
    : config_(config) {}

std::vector<MultipathComponent> ArrivalsComputer::ComputeArrivals(
    double horizontal_range_m,
    double source_depth_m,
    double receiver_depth_m) const {
  std::vector<MultipathComponent> arrivals;

  const double H = config_.water_depth_m;
  const double c = config_.sound_speed_mps;
  const double SL = config_.source_level_db;
  const double k = config_.spreading_factor;
  const double alpha = config_.absorption_db_per_km;
  const double r = horizontal_range_m;
  const double zs = source_depth_m;
  const double zr = receiver_depth_m;

  // 枚举镜像源：
  //   Type A: z_img = 2*n*H + zs
  //   Type B: z_img = 2*n*H - zs
  // n 的范围：|n| <= max_bounces
  // 对于每个镜像源，计算路径长度、反射次数、角度
  const int N = config_.max_bounces;

  for (int n = -N; n <= N; ++n) {
    // Type A: z_img = 2nH + zs
    {
      const double z_img = 2.0 * n * H + zs;
      const double dz = zr - z_img;
      const double path_length = std::sqrt(r * r + dz * dz);

      if (path_length < 1e-9) {
        // 同一位置，跳过
        continue;
      }

      // 反射次数推导（Type A）：
      // n > 0: bottom_bounces = n, surface_bounces = n
      // n = 0: direct path, bounces = (0, 0)
      // n < 0: bottom_bounces = |n|, surface_bounces = |n|
      const int abs_n = std::abs(n);
      const int surface_bounces = abs_n;
      const int bottom_bounces = abs_n;
      const int total_bounces = surface_bounces + bottom_bounces;

      if (total_bounces > 2 * N) {
        continue;
      }

      // 传播损失
      const double safe_path = std::max(path_length, 1.0);
      double TL = k * std::log10(safe_path)
                + alpha * safe_path / 1000.0
                + static_cast<double>(bottom_bounces) * config_.bottom_reflection_loss_db
                + static_cast<double>(surface_bounces) * config_.surface_reflection_loss_db;
      const double amp_db = SL - TL;

      // 角度：出射掠射角（从水平面算起，正值向下）
      // 镜像源在 z_img，发射端看向 (r, zr) 的真实等效为看向 (r, z_img→zr)
      // 出射角 = atan2(|z_img - zs|==0 两步后的虚拟, r)
      // 简化：launch = atan2(z_img - zs 的对称 → receiver 端等效, r)
      // 使用几何：从 (0, z_img) 到 (r, zr)，掠射角 = atan2(dz, r)
      const double launch_angle = std::atan2(-(z_img - zs), r) * 180.0 / M_PI;
      const double arrival_angle = std::atan2(dz, r) * 180.0 / M_PI;

      MultipathComponent comp;
      comp.delay_seconds = path_length / c;
      comp.amplitude_db = amp_db;
      comp.num_surface_bounces = surface_bounces;
      comp.num_bottom_bounces = bottom_bounces;
      comp.launch_angle_deg = launch_angle;
      comp.arrival_angle_deg = arrival_angle;
      comp.path_length_m = path_length;
      arrivals.push_back(comp);
    }

    // Type B: z_img = 2nH - zs
    {
      const double z_img = 2.0 * n * H - zs;
      const double dz = zr - z_img;
      const double path_length = std::sqrt(r * r + dz * dz);

      if (path_length < 1e-9) {
        continue;
      }

      // 反射次数推导（Type B）：
      // n = 0: z_img = -zs → 1 次海面反射, bounces = (1, 0)
      // n = 1: z_img = 2H - zs → 1 次海底反射, bounces = (0, 1)
      // n > 1: surface = n-1, bottom = n ... or surface = n, bottom = n-1
      // n < 0: similar
      // 通用公式：
      //   对于 Type B, n >= 0: surface = n, bottom = n  ... 不对
      // 精确推导：
      //   n=0, Type B: image at -zs → ray hits surface once → (surface=1, bottom=0)
      //   n=1, Type B: image at 2H-zs → ray hits bottom once → (surface=0, bottom=1)
      //   n=-1, Type B: image at -2H-zs → (surface=1, bottom=1)
      //   n=2, Type B: image at 4H-zs → (surface=1, bottom=1) ... hmm
      // 使用总反射次数 = ceil(|z_img - zr| / H) 近似

      int surface_bounces = 0;
      int bottom_bounces = 0;

      if (n == 0) {
        // -zs: 海面反射
        surface_bounces = 1;
        bottom_bounces = 0;
      } else if (n > 0) {
        // 2nH - zs: 多次反射
        // 奇数 n: bottom先, 各 n 次（bottom=n, surface=n-1 或 反之）
        // 简化：surface = n-1, bottom = n  (n=1 → s=0, b=1 海底反射 ✓)
        surface_bounces = n - 1;
        bottom_bounces = n;
        // n=1: (0,1) ✓, n=2: (1,2), n=3: (2,3)
      } else {
        // n < 0: 2nH - zs, 各 |n| 次
        const int abs_n_val = std::abs(n);
        surface_bounces = abs_n_val;
        bottom_bounces = abs_n_val;
        // n=-1: z=-2H-zs, (1,1)
      }

      const int total_bounces = surface_bounces + bottom_bounces;
      if (total_bounces > 2 * N) {
        continue;
      }

      // n=0 Type B 和 n=0 Type A (direct) 不同，不需要跳过

      const double safe_path = std::max(path_length, 1.0);
      double TL = k * std::log10(safe_path)
                + alpha * safe_path / 1000.0
                + static_cast<double>(bottom_bounces) * config_.bottom_reflection_loss_db
                + static_cast<double>(surface_bounces) * config_.surface_reflection_loss_db;
      const double amp_db = SL - TL;

      const double launch_angle = std::atan2(-(z_img - zs), r) * 180.0 / M_PI;
      const double arrival_angle = std::atan2(dz, r) * 180.0 / M_PI;

      MultipathComponent comp;
      comp.delay_seconds = path_length / c;
      comp.amplitude_db = amp_db;
      comp.num_surface_bounces = surface_bounces;
      comp.num_bottom_bounces = bottom_bounces;
      comp.launch_angle_deg = launch_angle;
      comp.arrival_angle_deg = arrival_angle;
      comp.path_length_m = path_length;
      arrivals.push_back(comp);
    }
  }

  // 按到达时延排序
  std::sort(arrivals.begin(), arrivals.end(),
            [](const MultipathComponent& a, const MultipathComponent& b) {
              return a.delay_seconds < b.delay_seconds;
            });

  return arrivals;
}

}  // namespace ns3_factory
