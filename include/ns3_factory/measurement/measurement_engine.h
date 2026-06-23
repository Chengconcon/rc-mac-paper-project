#pragma once

#include <string>
#include <vector>

#include "ns3_factory/config/scene_config.h"
#include "ns3_factory/propagation/transmission_model.h"

namespace ns3_factory {

// 量测层是本项目和普通网络仿真骨架的关键差异点。
// 传播层回答“信号怎么传播”，量测层回答“研究人员最终拿到什么观测量”。
// 相关文件：
// - include/ns3_factory/propagation/transmission_model.h
// - include/ns3_factory/config/scene_config.h
// - scenarios/*.json 中的 measurement 字段

// MeasurementValue 是量测引擎的统一输出结构。
// scalar_value 用于单值量测，如首达时延、接收强度；
// series_values 用于多径序列等向量型输出。
// 这样设计的目的，是先用统一结构稳定接口，再视需要细化为更强类型的结果对象。
struct MeasurementValue {
  MeasurementType type = MeasurementType::kFirstArrivalDelay;
  double scalar_value = 0.0;
  std::vector<double> series_values;
  std::string unit;
};

// MeasurementRequest 是量测引擎的输入。
// 这里显式携带传播结果而不是在量测层内部重复调用传播模型，
// 目的是避免重复计算，并保持“传播”和“量测”职责解耦。
struct MeasurementRequest {
  LinkContext link_context;
  PropagationResult propagation_result;
  std::vector<MeasurementType> enabled_outputs;
};

// MeasurementEngine 是量测引擎的统一抽象接口。
// 典型用途：
// 1. 根据传播结果生成首达时延。
// 2. 生成多径序列或接收强度。
// 3. 后续扩展为定位伪距、相对时延、协同观测量等研究输出。
// 建议阅读顺序：
// 1. 先读 propagation/transmission_model.h。
// 2. 再读本文件。
// 3. 最后结合 scenarios/*.json 里的 measurement 配置理解实际用法。
class MeasurementEngine {
 public:
  virtual ~MeasurementEngine() = default;

  virtual std::string name() const = 0;
  virtual std::vector<MeasurementValue> Generate(
      const MeasurementRequest& request) const = 0;
};

}  // namespace ns3_factory
