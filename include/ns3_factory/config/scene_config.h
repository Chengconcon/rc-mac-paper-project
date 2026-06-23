#pragma once

#include <cstdint>
#include <optional>
#include <string>
#include <utility>
#include <vector>

namespace ns3_factory {

// 这组枚举是平台的“稳定词汇表”。
// schema、UI、场景仓库、仿真装配层最终都会映射到这些类型，
// 因此它们应尽量保持稳定，避免频繁改名。

enum class SchedulerType {
  kVirtual,
  kRealtime,
};

enum class NodeRoleType {
  kSink,
  kSensor,
  kHil,
  kRelay,
  kAnchor,
};

enum class TransmissionType {
  kSimple,
  kBellhop,
  kSspRay,
};

enum class MeasurementType {
  kFirstArrivalDelay,
  kMultipathProfile,
  kReceivedLevel,
  kPseudoRange,
};

// Position3d 是平台内部统一使用的三维坐标表示。
// 当前阶段它服务于节点部署、传播计算和噪声采样，
// 后续接入 ns-3 MobilityModel 时仍然建议保留这一层，
// 用它作为“外部配置对象”和“仿真内部对象”之间的中间表示。
struct Position3d {
  double x = 0.0;
  double y = 0.0;
  double z = 0.0;
};

// KeyValueParameter 用于承接早期仍未完全类型化的配置项。
// 用途：
// 1. 先把配置边界冻结下来。
// 2. 后续再逐步把高频字段升级为强类型结构。
// 这能避免在项目早期因过度设计导致频繁返工。
struct KeyValueParameter {
  std::string key;
  std::string value;
};

// SimulationSettings 对应 schema 中的 simulation 模块。
// 相关文件：
// - schemas/scene.schema.json
// - src/config/config_loader.cpp
struct SimulationSettings {
  double duration_seconds = 0.0;
  SchedulerType scheduler = SchedulerType::kVirtual;
  std::uint32_t seed = 0;
  double time_step_ms = 0.0;
};

// ScenarioMetadata 既服务于场景启动，也服务于后续仓库管理和试验归档。
// 这意味着它不是“可有可无”的展示信息，而是长期资产管理的关键主键。
struct ScenarioMetadata {
  std::string scenario_id;
  std::string name;
  std::string version;
  std::vector<std::string> project_tags;
  std::string description;
};

struct MobilityConfig {
  std::string model;
  std::vector<KeyValueParameter> parameters;
};

struct ApplicationConfig {
  std::string type;
  std::vector<KeyValueParameter> parameters;
};

enum class MacProtocolType {
  kAloha,
  kCsma,
  kTdma,
  kPolling,
  kExternalSchedule,
  kNoMac,
};

enum class RoutingProtocolType {
  kStatic,
  kFlooding,
  kAodv,
  kOlsr,
};

struct MacConfig {
  MacProtocolType protocol = MacProtocolType::kAloha;
  std::vector<KeyValueParameter> parameters;
};

struct RoutingConfig {
  RoutingProtocolType protocol = RoutingProtocolType::kStatic;
  std::vector<KeyValueParameter> parameters;
};

struct BridgeConfig {
  std::string type;
  std::vector<KeyValueParameter> parameters;
};

// NodeConfig 是节点层最核心的配置对象。
// 它描述“一个节点是什么”，但不描述“节点如何被真实装配成 ns-3 对象”。
// 这部分工作由 ScenarioAssembler 和后续具体工厂负责。
struct NodeConfig {
  std::uint32_t id = 0;
  NodeRoleType role = NodeRoleType::kSensor;
  Position3d position;
  double communication_range_m = 1800.0;
  MobilityConfig mobility;
  std::optional<ApplicationConfig> application;
  std::optional<MacConfig> mac;
  std::optional<RoutingConfig> routing;
  std::optional<BridgeConfig> bridge;
};

struct TopologyConfig {
  std::string deployment_type;
  std::string logical_type;
  std::optional<std::uint32_t> center;
  std::vector<std::pair<std::uint32_t, std::uint32_t>> pairs;
};

struct BoundaryConfig {
  std::string surface;
  std::string bottom;
};

struct EnvironmentConfig {
  std::string sound_speed_profile_path;
  BoundaryConfig boundary;
};

struct NoiseComponentConfig {
  std::string type;
  std::vector<KeyValueParameter> parameters;
};

struct NoiseConfig {
  std::vector<NoiseComponentConfig> components;
};

// TransmissionConfig 决定传播层挂接哪种模型。
// 相关文件：
// - include/ns3_factory/propagation/transmission_model.h
// - include/ns3_factory/measurement/measurement_engine.h
struct TransmissionConfig {
  TransmissionType type = TransmissionType::kSimple;
  std::vector<KeyValueParameter> parameters;
};

// MeasurementConfig 决定量测引擎输出哪些观测量。
// 这是本项目区别于普通网络仿真平台的重要结构，因为它直接服务定位研究。
struct MeasurementConfig {
  std::string engine_name = "default_measurement_engine";
  std::vector<MeasurementType> outputs;
  // 量测噪声标准差 σ (单位与量测类型一致：伪距 → m，时延 → s)。
  // 若 ≤ 0 则不注入噪声。由场景 JSON measurement.noise_std 指定。
  double noise_std = 0.0;
  // 航位推算 (DR) 过程噪声标准差 (m/√s)。
  // 每步累计漂移 ~ N(0, dr_noise_std² * dt) per axis。
  // 若 ≤ 0 则不输出 DR 列。由场景 JSON measurement.dr_noise_std 指定。
  double dr_noise_std = 0.0;

  // NLOS 正偏置注入参数（用于论文仿真验证）。
  // 当链路被检测为 NLOS 时，在伪距上叠加 bias ~ U[nlos_bias_floor_m, nlos_bias_floor_m + nlos_bias_scale_m]。
  // 若 nlos_bias_scale_m <= 0 则不注入偏置。
  double nlos_bias_floor_m = 0.0;
  double nlos_bias_scale_m = 0.0;
};

struct HilBridgeConfig {
  std::vector<KeyValueParameter> parameters;
};

struct OutputConfig {
  std::string trace_format;
  std::string stats_file_path;
  bool archive_experiment = false;
};

struct UiConfig {
  std::string theme;
  bool enable_3d_view = false;
  std::string default_dashboard;
};

// SceneConfig 是整个平台最重要的聚合配置对象。
// 理解这个结构，基本就理解了平台的外部边界。
// 推荐学习顺序：
// 1. 先对照 schemas/scene.schema.json 看字段来源。
// 2. 再对照 scenarios/*.json 看真实场景实例。
// 3. 然后看 core/scenario_assembler.h 理解它如何被装配成运行计划。
struct SceneConfig {
  SimulationSettings simulation;
  ScenarioMetadata metadata;
  std::vector<NodeConfig> nodes;
  TopologyConfig topology;
  EnvironmentConfig environment;
  NoiseConfig noise;
  TransmissionConfig transmission;
  MeasurementConfig measurement;
  std::optional<HilBridgeConfig> hil_bridge;
  OutputConfig output;
  UiConfig ui;
};

}  // namespace ns3_factory
