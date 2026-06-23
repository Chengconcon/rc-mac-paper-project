#include "ns3_factory/propagation/bellhop_transmission.h"
#include "ns3_factory/config/json_parser.h"

#include <algorithm>
#include <cmath>
#include <fstream>
#include <memory>
#include <sstream>
#include <stdexcept>
#include <string>
#include <unordered_map>

namespace ns3_factory {

namespace {

std::unordered_map<std::string, std::string> BuildParameterMap(
    const std::vector<KeyValueParameter>& parameters) {
  std::unordered_map<std::string, std::string> values;
  for (const auto& p : parameters) {
    values[p.key] = p.value;
  }
  return values;
}

// 从 JSON 数组解析 double 向量
std::vector<double> ParseDoubleArray(const json::Value::Array& arr,
                                     const std::string& label) {
  std::vector<double> result;
  result.reserve(arr.size());
  for (const auto& v : arr) {
    if (v.is_number()) {
      result.push_back(v.as_number());
    } else {
      throw std::runtime_error(
          "BellhopTransmission: non-numeric value in " + label);
    }
  }
  return result;
}

// 从 JSON 二维数组解析 double 矩阵
std::vector<std::vector<double>> ParseDoubleMatrix(
    const json::Value::Array& arr,
    const std::string& label,
    std::size_t expected_cols) {
  std::vector<std::vector<double>> result;
  result.reserve(arr.size());
  for (std::size_t i = 0; i < arr.size(); ++i) {
    if (!arr[i].is_array()) {
      throw std::runtime_error(
          "BellhopTransmission: row " + std::to_string(i) +
          " in " + label + " is not an array");
    }
    auto row = ParseDoubleArray(arr[i].as_array(),
                                label + "[" + std::to_string(i) + "]");
    if (row.size() != expected_cols) {
      throw std::runtime_error(
          "BellhopTransmission: row " + std::to_string(i) +
          " in " + label + " has " + std::to_string(row.size()) +
          " columns, expected " + std::to_string(expected_cols));
    }
    result.push_back(std::move(row));
  }
  return result;
}

ArrivalsDatabase::QueryMode ParseArrivalsQueryMode(
    const std::unordered_map<std::string, std::string>& params) {
  const auto mode_it = params.find("arrivals_query_mode");
  if (mode_it == params.end() || mode_it->second.empty()) {
    return ArrivalsDatabase::QueryMode::kInterpolate;
  }

  std::string value = mode_it->second;
  std::transform(value.begin(), value.end(), value.begin(),
                 [](unsigned char ch) {
                   return static_cast<char>(std::tolower(ch));
                 });
  if (value == "nearest") {
    return ArrivalsDatabase::QueryMode::kNearest;
  }
  if (value == "interpolate") {
    return ArrivalsDatabase::QueryMode::kInterpolate;
  }
  throw std::runtime_error(
      "BellhopTransmission: arrivals_query_mode must be 'nearest' or 'interpolate'");
}

}  // namespace

BellhopTransmission::BellhopTransmission(const TransmissionConfig& config) {
  const auto params = BuildParameterMap(config.parameters);
  arrivals_query_mode_ = ParseArrivalsQueryMode(params);

  // grid_file 是必需参数
  const auto grid_it = params.find("grid_file");
  if (grid_it == params.end() || grid_it->second.empty()) {
    throw std::runtime_error(
        "BellhopTransmission requires 'grid_file' parameter in "
        "transmission.params");
  }

  // 可选覆盖 source_level_db
  const auto sl_it = params.find("source_level_db");
  if (sl_it != params.end()) {
    source_level_db_ = std::stod(sl_it->second);
  }

  LoadGrid(grid_it->second);

  // ── 多径到达与 NLOS 检测参数 ─────────────────────────────
  ArrivalsConfig arr_cfg;
  arr_cfg.source_level_db = source_level_db_;

  const auto wd_it = params.find("water_depth_m");
  if (wd_it != params.end()) {
    arr_cfg.water_depth_m = std::stod(wd_it->second);
  }
  const auto mb_it = params.find("max_bounces");
  if (mb_it != params.end()) {
    arr_cfg.max_bounces = std::stoi(mb_it->second);
  }
  const auto sp_it = params.find("sound_speed_mps");
  if (sp_it != params.end()) {
    arr_cfg.sound_speed_mps = std::stod(sp_it->second);
  }
  const auto sf_it = params.find("spreading_factor");
  if (sf_it != params.end()) {
    arr_cfg.spreading_factor = std::stod(sf_it->second);
  }
  const auto ab_it = params.find("absorption_db_per_km");
  if (ab_it != params.end()) {
    arr_cfg.absorption_db_per_km = std::stod(ab_it->second);
  }
  const auto brl_it = params.find("bottom_reflection_loss_db");
  if (brl_it != params.end()) {
    arr_cfg.bottom_reflection_loss_db = std::stod(brl_it->second);
  }
  const auto srl_it = params.find("surface_reflection_loss_db");
  if (srl_it != params.end()) {
    arr_cfg.surface_reflection_loss_db = std::stod(srl_it->second);
  }

  arrivals_computer_ = std::make_unique<ArrivalsComputer>(arr_cfg);

  // NLOS 检测器
  NlosDetectorConfig nlos_cfg;
  const auto nt_it = params.find("nlos_threshold_db");
  if (nt_it != params.end()) {
    nlos_cfg.threshold_db = std::stod(nt_it->second);
  }
  // 如果有 arr 文件，几何遮挡由射线追踪自然处理，但仍保留作为辅助
  nlos_cfg.enable_geometric_check = true;
  nlos_detector_ = std::make_unique<NlosDetector>(nlos_cfg);

  // 海底地形
  const auto bath_it = params.find("bathymetry_file");
  if (bath_it != params.end() && !bath_it->second.empty()) {
    LoadBathymetry(bath_it->second);
  } else {
    bathymetry_ = std::make_unique<BathymetryProfile>(arr_cfg.water_depth_m);
  }

  // ── Bellhop .arr 到达数据库（可选） ─────────────────────────
  // 若指定 arr_file（Bellhop ASCII .arr）或 arr_json_file（JSON 转换后），
  // 则使用真实射线追踪数据替代镜像源法和网格插值。
  const auto arr_it = params.find("arr_file");
  const auto arr_json_it = params.find("arr_json_file");
  if (arr_it != params.end() && !arr_it->second.empty()) {
    arrivals_database_ = std::make_unique<ArrivalsDatabase>();
    arrivals_database_->LoadArrFile(arr_it->second, source_level_db_);
    use_arrivals_database_ = true;
  } else if (arr_json_it != params.end() && !arr_json_it->second.empty()) {
    arrivals_database_ = std::make_unique<ArrivalsDatabase>();
    arrivals_database_->LoadJsonFile(arr_json_it->second);
    use_arrivals_database_ = true;
  }
}

std::string BellhopTransmission::name() const { return "bellhop"; }

void BellhopTransmission::LoadGrid(const std::string& grid_file_path) {
  std::ifstream file(grid_file_path);
  if (!file.is_open()) {
    throw std::runtime_error(
        "BellhopTransmission: unable to open grid file: " + grid_file_path);
  }

  std::ostringstream buffer;
  buffer << file.rdbuf();
  const std::string content = buffer.str();

  const auto root = json::ParseJson(content);
  if (!root.is_object()) {
    throw std::runtime_error(
        "BellhopTransmission: grid file root must be a JSON object");
  }
  const auto& obj = root.as_object();

  // 可选 source_level_db（网格文件中的默认值，构造参数可覆盖）
  {
    auto it = obj.find("source_level_db");
    if (it != obj.end() && it->second.is_number()) {
      source_level_db_ = it->second.as_number();
    }
  }

  // 解析轴
  {
    auto it = obj.find("range_m");
    if (it == obj.end() || !it->second.is_array()) {
      throw std::runtime_error(
          "BellhopTransmission: grid file missing 'range_m' array");
    }
    range_axis_ = ParseDoubleArray(it->second.as_array(), "range_m");
  }
  {
    auto it = obj.find("depth_m");
    if (it == obj.end() || !it->second.is_array()) {
      throw std::runtime_error(
          "BellhopTransmission: grid file missing 'depth_m' array");
    }
    depth_axis_ = ParseDoubleArray(it->second.as_array(), "depth_m");
  }

  if (range_axis_.size() < 2 || depth_axis_.size() < 2) {
    throw std::runtime_error(
        "BellhopTransmission: grid axes must have at least 2 points each");
  }

  const std::size_t nr = range_axis_.size();
  const std::size_t nd = depth_axis_.size();

  // 解析二维网格
  {
    auto it = obj.find("transmission_loss_db");
    if (it == obj.end() || !it->second.is_array()) {
      throw std::runtime_error(
          "BellhopTransmission: grid file missing 'transmission_loss_db' matrix");
    }
    tl_grid_ = ParseDoubleMatrix(
        it->second.as_array(), "transmission_loss_db", nd);
    if (tl_grid_.size() != nr) {
      throw std::runtime_error(
          "BellhopTransmission: transmission_loss_db has " +
          std::to_string(tl_grid_.size()) + " rows, expected " +
          std::to_string(nr));
    }
  }
  {
    auto it = obj.find("delay_s");
    if (it == obj.end() || !it->second.is_array()) {
      throw std::runtime_error(
          "BellhopTransmission: grid file missing 'delay_s' matrix");
    }
    delay_grid_ = ParseDoubleMatrix(
        it->second.as_array(), "delay_s", nd);
    if (delay_grid_.size() != nr) {
      throw std::runtime_error(
          "BellhopTransmission: delay_s has " +
          std::to_string(delay_grid_.size()) + " rows, expected " +
          std::to_string(nr));
    }
  }
}

void BellhopTransmission::LoadBathymetry(const std::string& file_path) {
  std::ifstream file(file_path);
  if (!file.is_open()) {
    throw std::runtime_error(
        "BellhopTransmission: unable to open bathymetry file: " + file_path);
  }

  std::ostringstream buffer;
  buffer << file.rdbuf();
  const auto root = json::ParseJson(buffer.str());
  if (!root.is_object()) {
    throw std::runtime_error(
        "BellhopTransmission: bathymetry file root must be a JSON object");
  }
  const auto& obj = root.as_object();

  auto r_it = obj.find("range_m");
  auto d_it = obj.find("depth_m");
  if (r_it == obj.end() || !r_it->second.is_array() ||
      d_it == obj.end() || !d_it->second.is_array()) {
    throw std::runtime_error(
        "BellhopTransmission: bathymetry file must contain "
        "'range_m' and 'depth_m' arrays");
  }
  auto range_vec = ParseDoubleArray(r_it->second.as_array(), "bathymetry range_m");
  auto depth_vec = ParseDoubleArray(d_it->second.as_array(), "bathymetry depth_m");
  if (range_vec.size() != depth_vec.size() || range_vec.size() < 2) {
    throw std::runtime_error(
        "BellhopTransmission: bathymetry range_m and depth_m must "
        "have same length >= 2");
  }
  bathymetry_ = std::make_unique<BathymetryProfile>(
      std::move(range_vec), std::move(depth_vec));
}

std::size_t BellhopTransmission::FindInterval(
    const std::vector<double>& axis, double val) {
  // 二分查找 upper_bound，然后回退一格
  auto it = std::upper_bound(axis.begin(), axis.end(), val);
  if (it == axis.begin()) {
    return 0;
  }
  if (it == axis.end()) {
    return axis.size() - 2;
  }
  return static_cast<std::size_t>(std::distance(axis.begin(), it)) - 1;
}

BellhopTransmission::InterpolationResult BellhopTransmission::Interpolate(
    double range_m, double depth_m) const {
  // 箝位到网格范围
  range_m = std::clamp(range_m, range_axis_.front(), range_axis_.back());
  depth_m = std::clamp(depth_m, depth_axis_.front(), depth_axis_.back());

  const std::size_t ri = FindInterval(range_axis_, range_m);
  const std::size_t di = FindInterval(depth_axis_, depth_m);

  // 安全上界索引
  const std::size_t ri1 = std::min(ri + 1, range_axis_.size() - 1);
  const std::size_t di1 = std::min(di + 1, depth_axis_.size() - 1);

  // 插值系数
  const double r_span = range_axis_[ri1] - range_axis_[ri];
  const double d_span = depth_axis_[di1] - depth_axis_[di];
  const double tr = (r_span > 1e-12)
      ? (range_m - range_axis_[ri]) / r_span : 0.0;
  const double td = (d_span > 1e-12)
      ? (depth_m - depth_axis_[di]) / d_span : 0.0;

  // 双线性插值
  auto bilinear = [&](const std::vector<std::vector<double>>& grid) {
    const double v00 = grid[ri][di];
    const double v10 = grid[ri1][di];
    const double v01 = grid[ri][di1];
    const double v11 = grid[ri1][di1];
    return v00 * (1 - tr) * (1 - td)
         + v10 * tr * (1 - td)
         + v01 * (1 - tr) * td
         + v11 * tr * td;
  };

  InterpolationResult result;
  result.transmission_loss_db = bilinear(tl_grid_);
  result.delay_seconds = bilinear(delay_grid_);
  return result;
}

PropagationResult BellhopTransmission::Evaluate(
    const LinkContext& context) const {
  const auto& tx = context.transmitter.position;
  const auto& rx = context.receiver.position;

  // 水平距离
  const double dx = rx.x - tx.x;
  const double dy = rx.y - tx.y;
  const double horizontal_range = std::sqrt(dx * dx + dy * dy);

  // 接收端深度（取正值，场景中深度通常为负数）
  const double receiver_depth = std::abs(rx.z);
  const double source_depth = std::abs(tx.z);

  PropagationResult result;

  if (use_arrivals_database_ && arrivals_database_) {
    // ── 模式 A：真实 Bellhop 到达数据 ───────────────────────
    // 多径分量直接来自射线追踪，TL/delay 从到达数据派生
    result.multipath = arrivals_database_->Query(
      horizontal_range, source_depth, receiver_depth, arrivals_query_mode_);

    const auto agg = arrivals_database_->QueryAggregate(
      horizontal_range, source_depth, receiver_depth, arrivals_query_mode_);
    if (agg.valid) {
      result.receive_power_db = agg.receive_power_db;
      result.propagation_delay_seconds = agg.first_arrival_delay_s;
    } else {
      // 到达数据库无覆盖时，回退到网格插值
      const auto interp = Interpolate(horizontal_range, receiver_depth);
      result.receive_power_db = source_level_db_ - interp.transmission_loss_db;
      result.propagation_delay_seconds = interp.delay_seconds;
    }
  } else {
    // ── 模式 B：解析网格 + 镜像源法（原有路径） ────────────────
    const auto interp = Interpolate(horizontal_range, receiver_depth);
    result.receive_power_db = source_level_db_ - interp.transmission_loss_db;
    result.propagation_delay_seconds = interp.delay_seconds;

    // 多径到达：镜像源法生成逐射线分量
    result.multipath = arrivals_computer_->ComputeArrivals(
        horizontal_range, source_depth, receiver_depth);
  }

  // 如果多径为空，兜底单径
  if (result.multipath.empty()) {
    MultipathComponent direct;
    direct.delay_seconds = result.propagation_delay_seconds;
    direct.amplitude_db = result.receive_power_db;
    direct.num_surface_bounces = 0;
    direct.num_bottom_bounces = 0;
    direct.path_length_m = horizontal_range;
    result.multipath.push_back(direct);
  }

  // NLOS 检测
  result.nlos_info = nlos_detector_->Detect(
      result.multipath,
      horizontal_range,
      source_depth,
      receiver_depth,
      *bathymetry_);

  return result;
}

}  // namespace ns3_factory
