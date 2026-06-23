#pragma once

#include <cstdint>
#include <string>
#include <vector>

#include "ns3_factory/config/scene_config.h"
#include "ns3_factory/topology/topology_template.h"

namespace ns3_factory {

// ScenarioAssembler 位于“配置对象”和“真实运行对象”之间。
// 它的职责不是执行仿真，而是把一个场景翻译成可执行的运行计划。
// 这样做的价值是：
// 1. 让配置校验和运行执行解耦。
// 2. 让后续切换 ns-3 装配方式时，不影响场景描述层。
// 3. 让你在学习时先看懂数据流，再进入具体仿真细节。
// 相关文件：
// - include/ns3_factory/config/scene_config.h
// - include/ns3_factory/core/bootstrap_scenario_assembler.h
// - src/core/bootstrap_scenario_assembler.cpp

struct RuntimeSelection {
  std::string topology_name;
  std::string transmission_model_name;
  std::string measurement_engine_name;
  std::vector<std::string> noise_model_names;
};

struct ScenarioRuntimePlan {
  ScenarioMetadata metadata;
  std::vector<std::uint32_t> node_ids;
  std::vector<TopologyEdge> edges;
  RuntimeSelection selections;
};

// 用法说明：
// - 输入：SceneConfig
// - 输出：ScenarioRuntimePlan
// - 不负责：真正创建 ns-3 Node、NetDevice 或 Channel
class ScenarioAssembler {
 public:
  virtual ~ScenarioAssembler() = default;

  virtual ScenarioRuntimePlan Assemble(const SceneConfig& scene) const = 0;
};

}  // namespace ns3_factory
