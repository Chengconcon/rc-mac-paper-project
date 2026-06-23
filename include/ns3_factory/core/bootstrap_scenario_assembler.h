#pragma once

#include "ns3_factory/core/scenario_assembler.h"

namespace ns3_factory {

class BootstrapScenarioAssembler : public ScenarioAssembler {
 public:
  ScenarioRuntimePlan Assemble(const SceneConfig& scene) const override;
};

}  // namespace ns3_factory
