#pragma once

#include <memory>
#include <string>
#include <vector>

#include "ns3_factory/config/scene_config.h"
#include "ns3_factory/propagation/arrivals_computer.h"
#include "ns3_factory/propagation/arrivals_database.h"
#include "ns3_factory/propagation/bathymetry_profile.h"
#include "ns3_factory/propagation/nlos_detector.h"
#include "ns3_factory/propagation/transmission_model.h"

namespace ns3_factory {

// BellhopTransmission 实现基于预计算网格数据的高保真声传播模型。
//
// 工作流程：
// 1. Python 预处理工具（tools/bellhop_preprocess.py）调用 Bellhop 或使用
//    解析模型，生成网格化的传播损失 / 时延数据，保存为 JSON 格式。
// 2. 本类在初始化时加载该 JSON 网格文件，构建二维查找表。
// 3. 运行时根据收发端距离和接收端深度执行双线性插值，返回传播结果。
// 4. ArrivalsComputer 使用镜像源法生成逐射线多径分量。
// 5. NlosDetector 基于多径分量和海底地形执行 NLOS 三准则判断。
//
// 配置参数（transmission.params 中的 key-value）：
//   grid_file              — 网格 JSON 文件路径（必需）
//   source_level_db        — 发射源级 (dB)，覆盖网格文件中的默认值
//   water_depth_m          — 水柱深度 (m)，用于镜像源法（默认 100）
//   max_bounces            — 最大反射次数（默认 3）
//   nlos_threshold_db      — NLOS 准则 b 幅度阈值 (dB，默认 -20)
//   bottom_reflection_loss_db — 每次海底反射损失 (dB，默认 3)
//   surface_reflection_loss_db — 每次海面反射损失 (dB，默认 0.5)
//   sound_speed_mps        — 声速 (m/s，默认 1500)
//   bathymetry_file        — 距离相关海底地形 JSON（可选）
//   arr_file               — Bellhop .arr 到达文件路径（可选）
//                            若指定，则使用真实射线追踪多径替代镜像源法，
//                            同时从到达数据派生 TL/delay，不再依赖网格插值。
//   arr_json_file          — JSON 格式到达数据库文件路径（可选，与 arr_file 二选一）
//   arrivals_query_mode    — arrivals_database 查询模式 nearest | interpolate
//                            默认 interpolate，用于运行态连续多径估计。
class BellhopTransmission : public TransmissionModel {
 public:
  explicit BellhopTransmission(const TransmissionConfig& config);

  std::string name() const override;
  PropagationResult Evaluate(const LinkContext& context) const override;

 private:
  void LoadGrid(const std::string& grid_file_path);
  void LoadBathymetry(const std::string& bathymetry_file_path);

  struct InterpolationResult {
    double transmission_loss_db;
    double delay_seconds;
  };
  InterpolationResult Interpolate(double range_m, double depth_m) const;
  static std::size_t FindInterval(const std::vector<double>& axis, double val);

  double source_level_db_ = 190.0;

  std::vector<double> range_axis_;
  std::vector<double> depth_axis_;
  std::vector<std::vector<double>> tl_grid_;
  std::vector<std::vector<double>> delay_grid_;

  // 多径到达与 NLOS 检测
  std::unique_ptr<ArrivalsComputer> arrivals_computer_;
  std::unique_ptr<ArrivalsDatabase> arrivals_database_;
  std::unique_ptr<NlosDetector> nlos_detector_;
  std::unique_ptr<BathymetryProfile> bathymetry_;

  // 当 arr_file / arr_json_file 存在时为 true，
  // Evaluate() 使用 ArrivalsDatabase 替代 ArrivalsComputer + Grid 插值
  bool use_arrivals_database_ = false;
  ArrivalsDatabase::QueryMode arrivals_query_mode_ =
      ArrivalsDatabase::QueryMode::kInterpolate;
};

}  // namespace ns3_factory
