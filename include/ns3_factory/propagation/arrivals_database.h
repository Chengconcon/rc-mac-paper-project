#pragma once

#include <string>
#include <vector>

#include "ns3_factory/propagation/transmission_model.h"

namespace ns3_factory {

// ArrivalsDatabase 从 Bellhop 输出的 .arr 文件（ASCII 格式）或由
// Python 工具转换后的 JSON 到达数据库中加载**真实射线追踪**的多径分量。
//
// 数据库按三轴网格组织：
//   source_depths_m[Nsd] × receiver_depths_m[Nrd] × ranges_m[Nrr]
// 每个网格点存储 0~N 条 MultipathComponent。
//
// 查询时支持最近邻或三维插值匹配，默认返回与
// (range, src_depth, rcv_depth) 对应的插值多径结果。
//
// 支持两种加载格式：
//   1. Bellhop ASCII .arr 文件（直接读取 bellhop.exe 输出）
//   2. JSON 到达数据库文件（Python tools/bellhop_runner.py 转换后的格式）
class ArrivalsDatabase {
 public:
    enum class QueryMode {
        kNearest,
        kInterpolate,
    };

  ArrivalsDatabase() = default;

  // 从 Bellhop ASCII .arr 文件加载
  void LoadArrFile(const std::string& arr_file_path, double source_level_db);

  // 从 JSON 到达数据库文件加载
  void LoadJsonFile(const std::string& json_file_path);

  // 查询到达分量。
  // nearest: 返回与给定 (range, src_depth, rcv_depth) 最接近的网格点结果。
  // interpolate: 在 source/receiver/range 三轴上做局部插值，返回连续多径结果。
  // 如果数据库为空，返回空向量。
  std::vector<MultipathComponent> Query(
      double range_m,
      double source_depth_m,
      double receiver_depth_m,
      QueryMode mode = QueryMode::kInterpolate) const;

  // 查询首达时延和接收功率（从多径分量派生）
  struct AggregateResult {
    double receive_power_db = -999.0;
    double first_arrival_delay_s = 0.0;
    bool valid = false;
  };
  AggregateResult QueryAggregate(
      double range_m,
      double source_depth_m,
      double receiver_depth_m,
      QueryMode mode = QueryMode::kInterpolate) const;

  bool IsLoaded() const { return !arrivals_.empty(); }
  double frequency_hz() const { return frequency_hz_; }

 private:
  // 在轴上找最近邻索引
  static std::size_t FindNearest(const std::vector<double>& axis, double val);

  double frequency_hz_ = 0.0;
  double source_level_db_ = 190.0;

  std::vector<double> source_depths_;    // [Nsd]
  std::vector<double> receiver_depths_;  // [Nrd]
  std::vector<double> ranges_;           // [Nrr]

  // 三维数组: arrivals_[sd_idx][rd_idx][rr_idx] = vector<MultipathComponent>
  std::vector<std::vector<std::vector<std::vector<MultipathComponent>>>>
      arrivals_;
};

}  // namespace ns3_factory
