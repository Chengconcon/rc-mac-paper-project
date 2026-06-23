#include "ns3_factory/core/bootstrap_scenario_assembler.h"

#include <stdexcept>

namespace ns3_factory {

namespace {

// 这里先保留一个最小映射函数，用来把配置中的传播类型翻译为运行计划里的名字。
// 当前写法比较直接，目的是让你先看懂“配置 -> 运行计划”的转换过程。
// 后续如果模型数量增多，可再替换为注册表或工厂查找。
std::string ToTransmissionName(TransmissionType type) {
  switch (type) {
    case TransmissionType::kSimple:
      return "simple";
    case TransmissionType::kBellhop:
      return "bellhop";
    case TransmissionType::kSspRay:
      return "ssp_ray";
  }
  return "unknown";
}

}  // namespace

ScenarioRuntimePlan BootstrapScenarioAssembler::Assemble(
    const SceneConfig& scene) const {
  // 这里的 Assemble 故意只做“翻译”，不做真正的 ns-3 对象创建。
  // 这样你可以先把场景描述和运行计划理解清楚，
  // 后续再在更底层模块里接入真实的 Node、NetDevice 和 Channel。
  ScenarioRuntimePlan plan;
  plan.metadata = scene.metadata;
  plan.selections.topology_name = scene.topology.deployment_type;
  plan.selections.transmission_model_name =
      ToTransmissionName(scene.transmission.type);
  plan.selections.measurement_engine_name = scene.measurement.engine_name;

  for (const auto& component : scene.noise.components) {
    plan.selections.noise_model_names.push_back(component.type);
  }

  for (const auto& node : scene.nodes) {
    plan.node_ids.push_back(node.id);
  }

  if (scene.topology.deployment_type == "star") {
    // star 模式下，运行计划会把中心节点与其余节点展开成一组边。
    // 这一步很适合你练习理解：
    // “一个高级场景概念如何被翻译成底层的关系集合”。
    if (!scene.topology.center.has_value()) {
      throw std::logic_error("Star topology requires a center node id.");
    }

    const auto center_node_id = scene.topology.center.value();
    for (const auto& node : scene.nodes) {
      if (node.id == center_node_id) {
        continue;
      }
      plan.edges.push_back({center_node_id, node.id});
    }
    return plan;
  }

  if (scene.topology.deployment_type == "p2p") {
    // p2p 模式更直接：场景里给出的 pair 基本就是运行计划里的边集合。
    for (const auto& pair : scene.topology.pairs) {
      plan.edges.push_back({pair.first, pair.second});
    }
    return plan;
  }

  throw std::logic_error("Unsupported topology in bootstrap assembler: " +
                         scene.topology.deployment_type);
}

}  // namespace ns3_factory
