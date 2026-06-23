#include "ns3_factory/noise/constant_noise_model.h"

namespace ns3_factory {

ConstantNoiseModel::ConstantNoiseModel(double level_db)
    : level_db_(level_db) {}

std::string ConstantNoiseModel::name() const {
  return "ambient_constant";
}

NoiseResult ConstantNoiseModel::Evaluate(
    const NoiseContext& /*context*/) const {
  NoiseResult result;
  result.aggregate_level_db = level_db_;
  result.contributions.push_back({"ambient_constant", level_db_});
  return result;
}

}  // namespace ns3_factory
