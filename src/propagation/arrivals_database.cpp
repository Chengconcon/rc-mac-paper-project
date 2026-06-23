#include "ns3_factory/propagation/arrivals_database.h"
#include "ns3_factory/config/json_parser.h"

#include <algorithm>
#include <cmath>
#include <fstream>
#include <limits>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <tuple>

namespace ns3_factory {

// ═══════════════════════════════════════════════════════════════════════
// 1. Bellhop ASCII .arr 文件解析
// ═══════════════════════════════════════════════════════════════════════
//
// Bellhop .arr 文件 ASCII 格式约定（BELLHOP 官方格式）：
//   Line 1:  'TITLE'
//   Line 2:  FREQ
//   Line 3:  NSD  NRD  NRR        (number of source/receiver depths, ranges)
//   Line 4:  SD(1:NSD)            (source depths, metres)
//   Line 5:  RD(1:NRD)            (receiver depths, metres)
//   Line 6:  RR(1:NRR)            (ranges, metres)
//   Then for each source depth:
//     For each receiver depth:
//       For each range:
//         Line:  NARR              (number of arrivals at this point)
//         NARR lines of:
//           A_real  A_imag  Delay_s  SrcAngle  RcvAngle  NumTopBnc  NumBotBnc
//
// 注意：实际 Bellhop 输出中，距离可能以 km 为单位；角度可能以度或弧度
//       表示，取决于 Bellhop 版本和配置。此处假设距离为 m，角度为度。

namespace {

// 跳过以 '\'' 开头的标题行
std::string ReadLine(std::istream& in) {
  std::string line;
  std::getline(in, line);
  return line;
}

// 从流中读取 n 个 double
std::vector<double> ReadDoubles(std::istream& in, int n) {
  std::vector<double> values;
  values.reserve(static_cast<std::size_t>(n));
  for (int i = 0; i < n; ++i) {
    double v;
    if (!(in >> v)) {
      throw std::runtime_error("ArrivalsDatabase: unexpected end of .arr file");
    }
    values.push_back(v);
  }
  // 消耗行尾
  std::string rest;
  std::getline(in, rest);
  return values;
}

double complex_magnitude_db(double re, double im, double source_level_db) {
  double mag2 = re * re + im * im;
  if (mag2 <= 0.0) return -999.0;
  // Bellhop 振幅是 pressure 量纲，转换为 dB: 20*log10(|p|) + SL
  return 20.0 * std::log10(std::sqrt(mag2)) + source_level_db;
}

std::size_t FindNearestIndex(const std::vector<double>& axis, double value) {
  if (axis.empty()) return 0;
  auto it = std::lower_bound(axis.begin(), axis.end(), value);
  if (it == axis.end()) {
    return axis.size() - 1;
  }
  if (it == axis.begin()) {
    return 0;
  }
  auto prev = it - 1;
  return (value - *prev <= *it - value)
      ? static_cast<std::size_t>(std::distance(axis.begin(), prev))
      : static_cast<std::size_t>(std::distance(axis.begin(), it));
}

struct AxisInterval {
  std::size_t lower_index = 0;
  std::size_t upper_index = 0;
  std::size_t nearest_index = 0;
  double lower_value = 0.0;
  double upper_value = 0.0;
  double ratio = 0.0;
};

AxisInterval ResolveAxisInterval(const std::vector<double>& axis, double value) {
  AxisInterval result;
  if (axis.empty()) {
    return result;
  }

  result.nearest_index = FindNearestIndex(axis, value);
  result.lower_value = axis.front();
  result.upper_value = axis.front();

  if (axis.size() == 1) {
    return result;
  }

  auto it = std::lower_bound(axis.begin(), axis.end(), value);
  if (it == axis.begin()) {
    result.lower_index = 0;
    result.upper_index = 0;
  } else if (it == axis.end()) {
    result.lower_index = axis.size() - 1;
    result.upper_index = axis.size() - 1;
  } else {
    result.lower_index = static_cast<std::size_t>(std::distance(axis.begin(), it - 1));
    result.upper_index = static_cast<std::size_t>(std::distance(axis.begin(), it));
  }

  result.lower_value = axis[result.lower_index];
  result.upper_value = axis[result.upper_index];
  if (result.upper_index != result.lower_index &&
      result.upper_value > result.lower_value) {
    result.ratio = std::clamp(
        (value - result.lower_value) / (result.upper_value - result.lower_value),
        0.0,
        1.0);
  }
  return result;
}

std::vector<std::pair<std::size_t, double>> BuildAxisWeights(
    const AxisInterval& interval) {
  if (interval.lower_index == interval.upper_index) {
    return {{interval.lower_index, 1.0}};
  }
  std::vector<std::pair<std::size_t, double>> weights;
  const double lower_weight = std::max(0.0, 1.0 - interval.ratio);
  const double upper_weight = std::max(0.0, interval.ratio);
  if (lower_weight > 0.0) {
    weights.push_back({interval.lower_index, lower_weight});
  }
  if (upper_weight > 0.0) {
    weights.push_back({interval.upper_index, upper_weight});
  }
  if (weights.empty()) {
    weights.push_back({interval.lower_index, 1.0});
  }
  return weights;
}

double AmplitudeDbToLinear(double amplitude_db) {
  if (!std::isfinite(amplitude_db) || amplitude_db <= -900.0) {
    return 0.0;
  }
  return std::pow(10.0, amplitude_db / 20.0);
}

double AmplitudeLinearToDb(double amplitude_linear) {
  if (amplitude_linear <= 1e-12) {
    return -999.0;
  }
  return 20.0 * std::log10(amplitude_linear);
}

using SignatureKey = std::tuple<int, int, int>;
using SignatureMap = std::map<SignatureKey, MultipathComponent>;

SignatureMap BuildSignatureMap(const std::vector<MultipathComponent>& components) {
  std::map<std::pair<int, int>, std::vector<MultipathComponent>> grouped;
  for (const auto& component : components) {
    grouped[{component.num_surface_bounces, component.num_bottom_bounces}]
        .push_back(component);
  }

  SignatureMap signature_map;
  for (auto& item : grouped) {
    auto& bucket = item.second;
    std::sort(bucket.begin(), bucket.end(),
              [](const MultipathComponent& left,
                 const MultipathComponent& right) {
                return left.delay_seconds < right.delay_seconds;
              });
    for (std::size_t index = 0; index < bucket.size(); ++index) {
      signature_map[{item.first.first, item.first.second,
                     static_cast<int>(index)}] = bucket[index];
    }
  }
  return signature_map;
}

std::vector<MultipathComponent> InterpolateComponents(
    const std::vector<std::pair<double, const std::vector<MultipathComponent>*>>&
        weighted_components) {
  std::vector<std::pair<double, SignatureMap>> prepared;
  prepared.reserve(weighted_components.size());
  for (const auto& item : weighted_components) {
    if (item.first <= 0.0 || item.second == nullptr) {
      continue;
    }
    prepared.push_back({item.first, BuildSignatureMap(*item.second)});
  }
  if (prepared.empty()) {
    return {};
  }

  double total_reference_weight = 0.0;
  for (const auto& item : prepared) {
    total_reference_weight += item.first;
  }

  const auto anchor_it = std::max_element(
      prepared.begin(), prepared.end(),
      [](const auto& left, const auto& right) { return left.first < right.first; });
  const double anchor_weight = anchor_it->first;
  const auto& anchor_map = anchor_it->second;

  std::map<SignatureKey, double> support_by_signature;
  for (const auto& item : prepared) {
    for (const auto& signature_item : item.second) {
      support_by_signature[signature_item.first] += item.first;
    }
  }

  const double inclusion_threshold = std::max(0.15, anchor_weight * 0.75);
  std::vector<SignatureKey> signatures;
  signatures.reserve(support_by_signature.size());
  for (const auto& signature_item : anchor_map) {
    signatures.push_back(signature_item.first);
  }
  for (const auto& support_item : support_by_signature) {
    if (support_item.second >= inclusion_threshold &&
        anchor_map.find(support_item.first) == anchor_map.end()) {
      signatures.push_back(support_item.first);
    }
  }

  std::vector<MultipathComponent> interpolated;
  interpolated.reserve(signatures.size());
  for (const auto& signature : signatures) {
    double total_weight = 0.0;
    double amplitude_linear_sum = 0.0;
    double delay_sum = 0.0;
    double launch_sum = 0.0;
    double arrival_sum = 0.0;
    double path_length_sum = 0.0;

    for (const auto& item : prepared) {
      const auto component_it = item.second.find(signature);
      if (component_it == item.second.end()) {
        continue;
      }
      const auto& component = component_it->second;
      total_weight += item.first;
      amplitude_linear_sum +=
          item.first * AmplitudeDbToLinear(component.amplitude_db);
      delay_sum += item.first * component.delay_seconds;
      launch_sum += item.first * component.launch_angle_deg;
      arrival_sum += item.first * component.arrival_angle_deg;
      path_length_sum += item.first * component.path_length_m;
    }

    if (total_weight <= 0.0) {
      continue;
    }

    if (anchor_map.find(signature) == anchor_map.end() &&
        total_weight < std::max(0.1, total_reference_weight * 0.12)) {
      continue;
    }

    MultipathComponent component;
    component.amplitude_db =
        AmplitudeLinearToDb(amplitude_linear_sum / total_weight);
    component.delay_seconds = delay_sum / total_weight;
    component.launch_angle_deg = launch_sum / total_weight;
    component.arrival_angle_deg = arrival_sum / total_weight;
    component.num_surface_bounces = std::get<0>(signature);
    component.num_bottom_bounces = std::get<1>(signature);
    component.path_length_m = path_length_sum / total_weight;
    interpolated.push_back(component);
  }

  std::sort(interpolated.begin(), interpolated.end(),
            [](const MultipathComponent& left,
               const MultipathComponent& right) {
              if (left.delay_seconds != right.delay_seconds) {
                return left.delay_seconds < right.delay_seconds;
              }
              return left.amplitude_db > right.amplitude_db;
            });
  return interpolated;
}

}  // namespace

void ArrivalsDatabase::LoadArrFile(const std::string& arr_file_path,
                                    double source_level_db) {
  std::ifstream file(arr_file_path);
  if (!file.is_open()) {
    throw std::runtime_error(
        "ArrivalsDatabase: unable to open .arr file: " + arr_file_path);
  }

  source_level_db_ = source_level_db;

  // Line 1: Title (skip)
  ReadLine(file);

  // Line 2: Frequency
  file >> frequency_hz_;
  ReadLine(file);  // consume rest of line

  // Line 3: NSD NRD NRR
  int nsd, nrd, nrr;
  file >> nsd >> nrd >> nrr;
  ReadLine(file);

  if (nsd <= 0 || nrd <= 0 || nrr <= 0) {
    throw std::runtime_error(
        "ArrivalsDatabase: invalid dimensions in .arr file: "
        "NSD=" + std::to_string(nsd) + " NRD=" + std::to_string(nrd) +
        " NRR=" + std::to_string(nrr));
  }

  // Line 4~6: source depths, receiver depths, ranges
  source_depths_ = ReadDoubles(file, nsd);
  receiver_depths_ = ReadDoubles(file, nrd);
  ranges_ = ReadDoubles(file, nrr);

  // 分配三维数组
  arrivals_.resize(static_cast<std::size_t>(nsd));
  for (int si = 0; si < nsd; ++si) {
    arrivals_[si].resize(static_cast<std::size_t>(nrd));
    for (int ri = 0; ri < nrd; ++ri) {
      arrivals_[si][ri].resize(static_cast<std::size_t>(nrr));
    }
  }

  // 读取到达数据
  for (int si = 0; si < nsd; ++si) {
    for (int ri = 0; ri < nrd; ++ri) {
      for (int rri = 0; rri < nrr; ++rri) {
        int narr;
        file >> narr;
        ReadLine(file);

        auto& components = arrivals_[si][ri][rri];
        components.reserve(static_cast<std::size_t>(narr));

        for (int a = 0; a < narr; ++a) {
          double a_real, a_imag, delay_s, src_angle, rcv_angle;
          int top_bnc, bot_bnc;
          file >> a_real >> a_imag >> delay_s
               >> src_angle >> rcv_angle >> top_bnc >> bot_bnc;
          ReadLine(file);

          MultipathComponent comp;
          comp.delay_seconds = delay_s;
          comp.amplitude_db =
              complex_magnitude_db(a_real, a_imag, source_level_db);
          comp.num_surface_bounces = top_bnc;
          comp.num_bottom_bounces = bot_bnc;
          comp.launch_angle_deg = src_angle;
          comp.arrival_angle_deg = rcv_angle;
          // path_length 从声速和时延估算
          comp.path_length_m = delay_s * 1500.0;  // 近似
          components.push_back(comp);
        }

        // 按时延排序
        std::sort(components.begin(), components.end(),
                  [](const MultipathComponent& a, const MultipathComponent& b) {
                    return a.delay_seconds < b.delay_seconds;
                  });
      }
    }
  }
}

// ═══════════════════════════════════════════════════════════════════════
// 2. JSON 到达数据库加载
// ═══════════════════════════════════════════════════════════════════════
//
// 格式：
// {
//   "format": "arrivals_database_v1",
//   "frequency_hz": 12000.0,
//   "source_level_db": 190.0,
//   "source_depths_m": [30],
//   "receiver_depths_m": [10, 30, 50, 70, 90],
//   "ranges_m": [100, 500, 1000, ...],
//   "arrivals": [          // [sd_idx][rd_idx][rr_idx] = array of components
//     [                    // sd_idx = 0
//       [                  // rd_idx = 0
//         [                // rr_idx = 0: array of arrivals
//           {"amp_db": -40, "delay_s": 0.067, "launch_deg": -15,
//            "arrival_deg": 12, "sb": 0, "bb": 0, "path_m": 100}
//         ],
//         ...
//       ]
//     ]
//   ]
// }

void ArrivalsDatabase::LoadJsonFile(const std::string& json_file_path) {
  std::ifstream file(json_file_path);
  if (!file.is_open()) {
    throw std::runtime_error(
        "ArrivalsDatabase: unable to open JSON file: " + json_file_path);
  }

  std::ostringstream buffer;
  buffer << file.rdbuf();
  const auto root = json::ParseJson(buffer.str());
  if (!root.is_object()) {
    throw std::runtime_error(
        "ArrivalsDatabase: JSON root must be an object");
  }
  const auto& obj = root.as_object();

  // 元数据
  {
    auto it = obj.find("frequency_hz");
    if (it != obj.end() && it->second.is_number()) {
      frequency_hz_ = it->second.as_number();
    }
  }
  {
    auto it = obj.find("source_level_db");
    if (it != obj.end() && it->second.is_number()) {
      source_level_db_ = it->second.as_number();
    }
  }

  // 轴
  auto parse_axis = [&](const std::string& key) -> std::vector<double> {
    auto it = obj.find(key);
    if (it == obj.end() || !it->second.is_array()) {
      throw std::runtime_error("ArrivalsDatabase: missing '" + key + "' array");
    }
    const auto& arr = it->second.as_array();
    std::vector<double> result;
    result.reserve(arr.size());
    for (const auto& v : arr) {
      result.push_back(v.as_number());
    }
    return result;
  };

  source_depths_ = parse_axis("source_depths_m");
  receiver_depths_ = parse_axis("receiver_depths_m");
  ranges_ = parse_axis("ranges_m");

  const auto nsd = source_depths_.size();
  const auto nrd = receiver_depths_.size();
  const auto nrr = ranges_.size();

  // 到达数组
  auto arr_it = obj.find("arrivals");
  if (arr_it == obj.end() || !arr_it->second.is_array()) {
    throw std::runtime_error("ArrivalsDatabase: missing 'arrivals' array");
  }
  const auto& sd_arr = arr_it->second.as_array();
  if (sd_arr.size() != nsd) {
    throw std::runtime_error("ArrivalsDatabase: arrivals outer size != NSD");
  }

  arrivals_.resize(nsd);
  for (std::size_t si = 0; si < nsd; ++si) {
    const auto& rd_arr = sd_arr[si].as_array();
    if (rd_arr.size() != nrd) {
      throw std::runtime_error("ArrivalsDatabase: arrivals[sd] size != NRD");
    }
    arrivals_[si].resize(nrd);
    for (std::size_t ri = 0; ri < nrd; ++ri) {
      const auto& rr_arr = rd_arr[ri].as_array();
      if (rr_arr.size() != nrr) {
        throw std::runtime_error("ArrivalsDatabase: arrivals[sd][rd] size != NRR");
      }
      arrivals_[si][ri].resize(nrr);
      for (std::size_t rri = 0; rri < nrr; ++rri) {
        const auto& comps = rr_arr[rri].as_array();
        auto& target = arrivals_[si][ri][rri];
        target.reserve(comps.size());
        for (const auto& c : comps) {
          const auto& co = c.as_object();
          MultipathComponent comp;
          comp.amplitude_db = co.at("amp_db").as_number();
          comp.delay_seconds = co.at("delay_s").as_number();
          comp.launch_angle_deg = co.at("launch_deg").as_number();
          comp.arrival_angle_deg = co.at("arrival_deg").as_number();
          comp.num_surface_bounces = static_cast<int>(co.at("sb").as_number());
          comp.num_bottom_bounces = static_cast<int>(co.at("bb").as_number());
          comp.path_length_m = co.at("path_m").as_number();
          target.push_back(comp);
        }
        // 确保按时延排序
        std::sort(target.begin(), target.end(),
                  [](const MultipathComponent& a, const MultipathComponent& b) {
                    return a.delay_seconds < b.delay_seconds;
                  });
      }
    }
  }
}

// ═══════════════════════════════════════════════════════════════════════
// 3. 查询接口
// ═══════════════════════════════════════════════════════════════════════

std::size_t ArrivalsDatabase::FindNearest(const std::vector<double>& axis,
                                           double val) {
  if (axis.empty()) return 0;
  auto it = std::lower_bound(axis.begin(), axis.end(), val);
  if (it == axis.end()) {
    return axis.size() - 1;
  }
  if (it == axis.begin()) {
    return 0;
  }
  auto prev = it - 1;
  return (val - *prev <= *it - val)
      ? static_cast<std::size_t>(std::distance(axis.begin(), prev))
      : static_cast<std::size_t>(std::distance(axis.begin(), it));
}

std::vector<MultipathComponent> ArrivalsDatabase::Query(
    double range_m,
    double source_depth_m,
    double receiver_depth_m,
    QueryMode mode) const {
  if (arrivals_.empty()) return {};

  if (mode == QueryMode::kNearest) {
    const auto si = FindNearest(source_depths_, source_depth_m);
    const auto ri = FindNearest(receiver_depths_, receiver_depth_m);
    const auto rri = FindNearest(ranges_, range_m);
    return arrivals_[si][ri][rri];
  }

  const auto source_interval = ResolveAxisInterval(source_depths_, source_depth_m);
  const auto receiver_interval = ResolveAxisInterval(receiver_depths_, receiver_depth_m);
  const auto range_interval = ResolveAxisInterval(ranges_, range_m);

  std::vector<std::pair<double, const std::vector<MultipathComponent>*>>
      weighted_components;
  for (const auto& source_weight : BuildAxisWeights(source_interval)) {
    for (const auto& receiver_weight : BuildAxisWeights(receiver_interval)) {
      for (const auto& range_weight : BuildAxisWeights(range_interval)) {
        const double weight =
            source_weight.second * receiver_weight.second * range_weight.second;
        if (weight <= 0.0) {
          continue;
        }
        weighted_components.push_back(
            {weight,
             &arrivals_[source_weight.first][receiver_weight.first]
                       [range_weight.first]});
      }
    }
  }

  return InterpolateComponents(weighted_components);
}

ArrivalsDatabase::AggregateResult ArrivalsDatabase::QueryAggregate(
    double range_m,
    double source_depth_m,
    double receiver_depth_m,
    QueryMode mode) const {
  AggregateResult result;
  const auto components = Query(range_m, source_depth_m, receiver_depth_m, mode);
  if (components.empty()) {
    return result;
  }
  result.valid = true;
  result.first_arrival_delay_s = components.front().delay_seconds;

  // 接收功率：取所有射线的非相干叠加（功率求和）
  double power_sum = 0.0;
  for (const auto& c : components) {
    power_sum += std::pow(10.0, c.amplitude_db / 10.0);
  }
  result.receive_power_db = 10.0 * std::log10(power_sum);
  return result;
}

}  // namespace ns3_factory
