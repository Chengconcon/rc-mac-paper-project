#pragma once

#include <cstdint>
#include <memory>
#include <string>

#include "ns3_factory/config/scene_config.h"
#include "ns3_factory/measurement/measurement_engine.h"

namespace ns3_factory {

std::unique_ptr<MeasurementEngine> CreateMeasurementEngine(
    const MeasurementConfig& config,
    std::uint32_t seed,
    double sound_speed_mps = 1500.0);

bool IsSupportedMeasurementEngineName(const std::string& name);

}  // namespace ns3_factory
