#pragma once

#include <vector>

#include "ns3_factory/propagation/bathymetry_profile.h"
#include "ns3_factory/propagation/transmission_model.h"

namespace ns3_factory {

// NlosDetector 实现直达路径可达性三准则判断。
//
// 三个准则满足任一即判定为 NLOS：
//   a. 本征解中不存在反射次数=0 的射线（Bellhop 声影区）
//   b. 存在直达射线但幅度 < 阈值（遮挡衰减，默认 -20 dB）
//   c. 节点间水平遮挡角 > 地形仰角（几何遮挡检测）
//
// 输入：
//   - multipath: 由 ArrivalsComputer 或其他传播模型生成的多径分量列表
//   - bathymetry: 海底地形剖面（用于准则 c）
//   - 发射/接收端几何信息
//
// 输出：
//   NlosInfo 结构，标记 NLOS 状态及各准则触发情况
struct NlosDetectorConfig {
  double threshold_db = -20.0;          // 准则 b: 直达射线幅度阈值 (dB)
  bool enable_geometric_check = true;   // 是否启用准则 c
};

class NlosDetector {
 public:
  explicit NlosDetector(const NlosDetectorConfig& config);

  // 执行 NLOS 检测。
  // horizontal_range_m:  发射/接收端水平距离
  // source_depth_m:      发射端深度（正值）
  // receiver_depth_m:    接收端深度（正值）
  NlosInfo Detect(
      const std::vector<MultipathComponent>& multipath,
      double horizontal_range_m,
      double source_depth_m,
      double receiver_depth_m,
      const BathymetryProfile& bathymetry) const;

 private:
  NlosDetectorConfig config_;
};

}  // namespace ns3_factory
