#include "ns3_factory/noise/composite_noise_model.h"

#include <cmath>
#include <sstream>

namespace ns3_factory {

void CompositeNoiseModel::Add(std::unique_ptr<NoiseModel> model) {
  models_.push_back(std::move(model));
}

std::string CompositeNoiseModel::name() const {
  std::ostringstream oss;
  oss << "composite[";
  for (std::size_t i = 0; i < models_.size(); ++i) {
    if (i > 0) oss << '+';
    oss << models_[i]->name();
  }
  oss << ']';
  return oss.str();
}

NoiseResult CompositeNoiseModel::Evaluate(const NoiseContext& context) const {
  NoiseResult result;
  double sum_linear = 0.0;

  for (const auto& model : models_) {
    const auto sub = model->Evaluate(context);
    sum_linear += std::pow(10.0, sub.aggregate_level_db / 10.0);
    for (const auto& c : sub.contributions) {
      result.contributions.push_back(c);
    }
  }

  result.aggregate_level_db =
      (sum_linear > 0.0) ? 10.0 * std::log10(sum_linear) : 0.0;

  return result;
}

}  // namespace ns3_factory
