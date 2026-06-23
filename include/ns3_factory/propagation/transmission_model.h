#pragma once

#include <cstdint>
#include <string>
#include <vector>

#include "ns3_factory/config/scene_config.h"

namespace ns3_factory {

// 传播层的职责是回答一个问题：
// “在某个时刻、某个发送端和接收端之间，信号经过声学传播后会变成什么样？”
// 本文件只定义传播层的输入输出，不关心具体实现来自简化模型还是 Bellhop。
// 相关文件：
// - include/ns3_factory/measurement/measurement_engine.h
// - include/ns3_factory/noise/noise_model.h
// - include/ns3_factory/config/scene_config.h

struct LinkEndpoint {
  std::uint32_t node_id = 0;
  Position3d position;
};

// LinkContext 是传播查询的最小上下文。
// 当前阶段只保留时间与收发端位置；
// 后续若需要加入频率、环境切片或设备状态，可优先扩展这里。
struct LinkContext {
  double simulation_time_seconds = 0.0;
  LinkEndpoint transmitter;
  LinkEndpoint receiver;
};

// MultipathComponent 描述一条多径分量（本征射线）。
// 用途：
// 1. 为通信链路提供多径传播信息。
// 2. 为量测引擎生成首达时延、多径序列等观测量。
// 3. 为 NLOS 判断提供逐射线的反射次数与角度信息。
struct MultipathComponent {
  double delay_seconds = 0.0;
  double amplitude_db = 0.0;
  int num_surface_bounces = 0;   // 海面反射次数
  int num_bottom_bounces = 0;    // 海底反射次数
  double launch_angle_deg = 0.0; // 出射掠射角 (度，正值向下)
  double arrival_angle_deg = 0.0;// 到达掠射角 (度，正值向下)
  double path_length_m = 0.0;    // 几何路径长度 (米)
};

// NlosInfo 记录直达路径可达性判断结果。
// 三个准则满足任一即判定为 NLOS：
//   a. 本征解中不存在反射次数=0 的射线（声影区）
//   b. 存在直达射线但幅度 < 阈值（遮挡衰减）
//   c. 节点间水平遮挡角 > 地形仰角（几何遮挡）
struct NlosInfo {
  bool is_nlos = false;
  bool no_direct_ray = false;              // 准则 a
  bool direct_below_threshold = false;     // 准则 b
  bool geometric_occlusion = false;        // 准则 c
  double direct_ray_amplitude_db = 0.0;    // 直达射线幅度 (dB)，无直达时为极小值
  double nlos_threshold_db = -20.0;        // 准则 b 所用阈值
};

// PropagationResult 是传播层的统一输出。
// 后续无论是 SimpleTransmission 还是 BellhopTransmission，
// 都应尽量对齐到这个结果结构，保证上层量测和分析模块不必感知底层实现差异。
struct PropagationResult {
  double receive_power_db = 0.0;
  double propagation_delay_seconds = 0.0;
  std::vector<MultipathComponent> multipath;
  NlosInfo nlos_info;
};

// TransmissionModel 是传播模型的统一抽象基类。
// 典型用法：
// 1. ScenarioAssembler 根据场景选择传播模型。
// 2. SimulationManager 或 NetDevice 在发包时调用 Evaluate。
// 3. MeasurementEngine 复用传播结果生成量测。
class TransmissionModel {
 public:
  virtual ~TransmissionModel() = default;

  virtual std::string name() const = 0;
  virtual PropagationResult Evaluate(const LinkContext& context) const = 0;
};

}  // namespace ns3_factory
