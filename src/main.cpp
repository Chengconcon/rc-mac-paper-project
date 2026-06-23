#include <algorithm>
#include <clocale>
#include <cmath>
#include <exception>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <memory>
#include <random>
#include <set>
#include <sstream>
#include <string>
#include <tuple>
#include <vector>

#ifdef _WIN32
#include <windows.h>
#endif

#include "ns3_factory/config/config_loader.h"
#include "ns3_factory/config/json_parser.h"
#include "ns3_factory/core/bootstrap_scenario_assembler.h"
#include "ns3_factory/core/console_simulation_manager.h"
#include "ns3_factory/hil/hil_container_bridge.h"
#include "ns3_factory/measurement/measurement_factory.h"
#include "ns3_factory/mobility/mobility_model.h"
#include "ns3_factory/noise/noise_factory.h"
#include "ns3_factory/propagation/bellhop_transmission.h"
#include "ns3_factory/protocol/mac_scheduler.h"
#include "ns3_factory/protocol/routing_table.h"
#include "ns3_factory/propagation/simple_transmission.h"
#include "ns3_factory/propagation/ssp_ray_transmission.h"

namespace {

const ns3_factory::NodeConfig* FindNodeById(
    const ns3_factory::SceneConfig& scene,
    std::uint32_t node_id) {
  for (const auto& node : scene.nodes) {
    if (node.id == node_id) {
      return &node;
    }
  }
  return nullptr;
}

ns3_factory::LinkContext BuildLinkContext(const ns3_factory::SceneConfig& scene,
                                          std::uint32_t transmitter_id,
                                          std::uint32_t receiver_id) {
  const auto* transmitter = FindNodeById(scene, transmitter_id);
  const auto* receiver = FindNodeById(scene, receiver_id);
  if (transmitter == nullptr || receiver == nullptr) {
    throw std::runtime_error("Unable to build link context for runtime edge.");
  }

  ns3_factory::LinkContext context;
  context.transmitter.node_id = transmitter->id;
  context.transmitter.position = transmitter->position;
  context.receiver.node_id = receiver->id;
  context.receiver.position = receiver->position;
  return context;
}

std::unique_ptr<ns3_factory::TransmissionModel> BuildTransmissionModel(
    const ns3_factory::SceneConfig& scene) {
  if (scene.transmission.type == ns3_factory::TransmissionType::kSspRay) {
    return std::make_unique<ns3_factory::SspRayTransmission>(scene.transmission);
  }
  if (scene.transmission.type == ns3_factory::TransmissionType::kBellhop) {
    return std::make_unique<ns3_factory::BellhopTransmission>(scene.transmission);
  }
  return std::make_unique<ns3_factory::SimpleTransmission>(scene.transmission);
}

std::map<ns3_factory::MeasurementType, ns3_factory::MeasurementValue>
IndexMeasurements(const std::vector<ns3_factory::MeasurementValue>& values) {
  std::map<ns3_factory::MeasurementType, ns3_factory::MeasurementValue> index;
  for (const auto& value : values) {
    index[value.type] = value;
  }
  return index;
}

std::string MeasurementTypeToLabel(ns3_factory::MeasurementType type) {
  switch (type) {
    case ns3_factory::MeasurementType::kFirstArrivalDelay:
      return "first_arrival_delay";
    case ns3_factory::MeasurementType::kMultipathProfile:
      return "multipath_profile";
    case ns3_factory::MeasurementType::kReceivedLevel:
      return "received_level";
    case ns3_factory::MeasurementType::kPseudoRange:
      return "pseudo_range";
  }
  return "unknown";
}

void InitializeConsoleEncoding() {
#ifdef _WIN32
  SetConsoleOutputCP(CP_UTF8);
  SetConsoleCP(CP_UTF8);
#endif
  std::setlocale(LC_ALL, ".UTF-8");
}

std::string MacProtocolName(ns3_factory::MacProtocolType type) {
  switch (type) {
    case ns3_factory::MacProtocolType::kAloha:   return "aloha";
    case ns3_factory::MacProtocolType::kCsma:    return "csma";
    case ns3_factory::MacProtocolType::kTdma:    return "tdma";
    case ns3_factory::MacProtocolType::kPolling: return "polling";
    case ns3_factory::MacProtocolType::kExternalSchedule:
      return "external_schedule";
    case ns3_factory::MacProtocolType::kNoMac:   return "no_mac";
  }
  return "unknown";
}

std::string RoutingProtocolName(ns3_factory::RoutingProtocolType type) {
  switch (type) {
    case ns3_factory::RoutingProtocolType::kStatic:   return "static";
    case ns3_factory::RoutingProtocolType::kFlooding: return "flooding";
    case ns3_factory::RoutingProtocolType::kAodv:     return "aodv";
    case ns3_factory::RoutingProtocolType::kOlsr:     return "olsr";
  }
  return "unknown";
}

struct TrafficSchedule {
  bool enabled = false;
  double interval_seconds = 0.0;
  std::size_t packet_size = 64;
  std::string app_type;
};

const ns3_factory::KeyValueParameter* FindParameter(
    const std::vector<ns3_factory::KeyValueParameter>& parameters,
    const std::string& key);

std::vector<std::uint32_t> ParseNodeIdList(const std::string& raw_value) {
  std::string normalized = raw_value;
  for (char& ch : normalized) {
    if (ch == ';' || ch == '|' || ch == '\t' || ch == '\n' || ch == '\r') {
      ch = ',';
    }
  }

  std::vector<std::uint32_t> node_ids;
  std::stringstream stream(normalized);
  std::string token;
  while (std::getline(stream, token, ',')) {
    const auto first = token.find_first_not_of(' ');
    if (first == std::string::npos) {
      continue;
    }
    const auto last = token.find_last_not_of(' ');
    const std::string trimmed = token.substr(first, last - first + 1);
    try {
      node_ids.push_back(static_cast<std::uint32_t>(std::stoul(trimmed)));
    } catch (...) {
      continue;
    }
  }

  std::sort(node_ids.begin(), node_ids.end());
  node_ids.erase(std::unique(node_ids.begin(), node_ids.end()), node_ids.end());
  return node_ids;
}

std::vector<std::uint32_t> ResolveTrafficTargets(
    const ns3_factory::SceneConfig& scene,
    const ns3_factory::NodeConfig& node,
    const std::vector<std::uint32_t>& fallback_targets) {
  if (!node.application.has_value()) {
    return fallback_targets;
  }

  const auto* destinations = FindParameter(
      node.application->parameters, "destination_ids");
  if (destinations == nullptr || destinations->value.empty()) {
    destinations = FindParameter(node.application->parameters, "destination_id");
  }
  if (destinations == nullptr || destinations->value.empty()) {
    return fallback_targets;
  }

  std::vector<std::uint32_t> explicit_targets;
  for (const auto node_id : ParseNodeIdList(destinations->value)) {
    if (node_id == node.id) {
      continue;
    }
    if (FindNodeById(scene, node_id) != nullptr) {
      explicit_targets.push_back(node_id);
    }
  }

  explicit_targets.erase(
      std::unique(explicit_targets.begin(), explicit_targets.end()),
      explicit_targets.end());
  return explicit_targets;
}

struct TraceEventRecord {
  double time_seconds = 0.0;
  double tx_time_seconds = 0.0;
  double rx_time_seconds = 0.0;
  std::uint32_t tx_id = 0;
  std::uint32_t rx_id = 0;
  std::string event_code;
  std::string reason;
  std::uint64_t sequence = 0;
  std::size_t packet_size = 0;
  double delay_seconds = 0.0;
  double received_level_db = 0.0;
  double pseudo_range_m = 0.0;
  double snr_db = 0.0;
  bool is_nlos = false;
  bool within_range = true;
  ns3_factory::Position3d tx_position;
  ns3_factory::Position3d rx_position;
  std::string event_layer = "phy";
  std::string scenario_id;
  std::string run_id;
  std::string scheduler_name;
  std::string schedule_id;
  std::string frame_id;
  std::string slot_id;
  std::string packet_id;
  std::string flow_id;
  std::string src;
  std::string dst;
  std::string tx_node_name;
  std::string rx_node_name;
  double scheduled_start_time_seconds = 0.0;
  double actual_arrival_time_seconds = 0.0;
  bool success = false;
  std::string failure_reason;
  double end_to_end_delay_seconds = 0.0;
  std::string channel_model;
  std::string bellhop_profile;
  double guard_used_seconds = 0.0;
  double risk_score = 0.0;
  std::string route_choice;
  std::string reuse_group;
};

struct PendingPacket {
  std::uint32_t origin_node_id = 0;
  std::uint32_t destination_id = 0;
  std::uint64_t sequence = 0;
  std::size_t packet_size = 0;
  double ready_time_seconds = 0.0;
  std::uint32_t remaining_hops = 1;
  std::vector<std::uint32_t> visited_nodes;
  std::string flow_reason;
  std::string packet_id;
  std::string flow_id;
  std::string src_name;
  std::string dst_name;
  std::string tx_node_name;
  std::string rx_node_name;
  std::string scheduler_name;
  std::string schedule_id;
  std::string frame_id;
  std::string slot_id;
  double scheduled_start_time_seconds = 0.0;
  double guard_used_seconds = 0.0;
  double risk_score = 0.0;
  std::string route_choice;
  std::string reuse_group;
};

using SeenPacketKey =
    std::tuple<std::uint32_t, std::uint64_t, std::uint32_t>;

std::string JsonEscape(const std::string& value) {
  std::ostringstream escaped;
  for (const char ch : value) {
    switch (ch) {
      case '\\': escaped << "\\\\"; break;
      case '"': escaped << "\\\""; break;
      case '\n': escaped << "\\n"; break;
      case '\r': escaped << "\\r"; break;
      case '\t': escaped << "\\t"; break;
      default: escaped << ch; break;
    }
  }
  return escaped.str();
}

const ns3_factory::KeyValueParameter* FindParameter(
    const std::vector<ns3_factory::KeyValueParameter>& parameters,
    const std::string& key) {
  for (const auto& parameter : parameters) {
    if (parameter.key == key) {
      return &parameter;
    }
  }
  return nullptr;
}

double ReadDoubleParameter(
    const std::vector<ns3_factory::KeyValueParameter>& parameters,
    const std::string& key,
    double fallback) {
  const auto* parameter = FindParameter(parameters, key);
  if (parameter == nullptr || parameter->value.empty()) {
    return fallback;
  }
  try {
    return std::stod(parameter->value);
  } catch (...) {
    return fallback;
  }
}

std::size_t ReadSizeParameter(
    const std::vector<ns3_factory::KeyValueParameter>& parameters,
    const std::string& key,
    std::size_t fallback) {
  const auto* parameter = FindParameter(parameters, key);
  if (parameter == nullptr || parameter->value.empty()) {
    return fallback;
  }
  try {
    return static_cast<std::size_t>(std::stoull(parameter->value));
  } catch (...) {
    return fallback;
  }
}

std::string ReadStringParameter(
    const std::vector<ns3_factory::KeyValueParameter>& parameters,
    const std::string& key,
    std::string fallback) {
  const auto* parameter = FindParameter(parameters, key);
  if (parameter == nullptr || parameter->value.empty()) {
    return fallback;
  }
  return parameter->value;
}

std::uint16_t ReadPortParameter(
    const std::vector<ns3_factory::KeyValueParameter>& parameters,
    const std::string& key,
    std::uint16_t fallback) {
  const std::size_t value = ReadSizeParameter(parameters, key, fallback);
  return static_cast<std::uint16_t>((std::min<std::size_t>)(value, 65535));
}

const std::vector<ns3_factory::KeyValueParameter>& EmptyParameters() {
  static const std::vector<ns3_factory::KeyValueParameter> parameters;
  return parameters;
}

std::string ResolveHilBridgeType(
    const ns3_factory::SceneConfig& scene,
    const std::vector<const ns3_factory::NodeConfig*>& hil_nodes) {
  const auto& scene_params = scene.hil_bridge.has_value()
      ? scene.hil_bridge->parameters
      : EmptyParameters();
  const std::string scene_mode = ReadStringParameter(scene_params, "mode", "");
  if (scene_mode == "udp_loopback" || scene_mode == "udp") {
    return "udp";
  }
  if (scene_mode == "serial") {
    return "serial";
  }
  if (scene_mode == "container") {
    return "container";
  }

  for (const auto* node : hil_nodes) {
    if (node != nullptr && node->bridge.has_value() && !node->bridge->type.empty()) {
      return node->bridge->type;
    }
  }
  return "container";
}

ns3_factory::HilContainerBridge::TransportConfig ResolveHilTransportConfig(
    const ns3_factory::SceneConfig& scene,
    const std::vector<const ns3_factory::NodeConfig*>& hil_nodes) {
  const auto& scene_params = scene.hil_bridge.has_value()
      ? scene.hil_bridge->parameters
      : EmptyParameters();
  const auto* primary_hil_node = hil_nodes.empty() ? nullptr : hil_nodes.front();
  const auto& node_params =
      (primary_hil_node != nullptr && primary_hil_node->bridge.has_value())
          ? primary_hil_node->bridge->parameters
          : EmptyParameters();

  ns3_factory::HilContainerBridge::TransportConfig config;
  config.type = ResolveHilBridgeType(scene, hil_nodes);
  config.remote_address = ReadStringParameter(
      node_params,
      "remote_addr",
      ReadStringParameter(scene_params, "remote_addr", "127.0.0.1"));
  config.remote_port = ReadPortParameter(
      node_params,
      "remote_port",
      ReadPortParameter(scene_params, "remote_port", 0));
  config.local_port = ReadPortParameter(
      node_params,
      "local_port",
      ReadPortParameter(scene_params, "local_port", 0));
  config.serial_port = ReadStringParameter(
      node_params,
      "serial_port",
      ReadStringParameter(
          node_params,
          "port",
          ReadStringParameter(
              scene_params,
              "serial_port",
              ReadStringParameter(scene_params, "port", ""))));
  config.serial_baud_rate = static_cast<std::uint32_t>(ReadSizeParameter(
      node_params,
      "baud_rate",
      ReadSizeParameter(scene_params, "baud_rate", 115200)));
  return config;
}

bool ContainsNodeId(
    const std::vector<std::uint32_t>& node_ids,
    std::uint32_t node_id) {
  return std::find(node_ids.begin(), node_ids.end(), node_id) != node_ids.end();
}

void AddUniqueNodeId(
    std::vector<std::uint32_t>& node_ids,
    std::uint32_t node_id) {
  if (ContainsNodeId(node_ids, node_id)) {
    return;
  }
  node_ids.push_back(node_id);
  std::sort(node_ids.begin(), node_ids.end());
}

std::uint32_t ResolveMaxHopCount(
    const ns3_factory::SceneConfig& scene,
    const ns3_factory::NodeConfig& node) {
  const std::size_t fallback = (std::max<std::size_t>)(scene.nodes.size(), 1);
  if (!node.routing.has_value()) {
    return static_cast<std::uint32_t>(fallback);
  }
  const std::size_t configured = ReadSizeParameter(
      node.routing->parameters, "max_hops", fallback);
  return static_cast<std::uint32_t>((std::max<std::size_t>)(configured, 1));
}

struct ExternalSchedulePacket {
  std::string schedule_id;
  std::string scheduler_name;
  std::string frame_id;
  std::string slot_id;
  double frame_start_time_seconds = 0.0;
  double frame_duration_seconds = 0.0;
  double slot_start_time_seconds = 0.0;
  double slot_duration_seconds = 0.0;
  double scheduled_start_time_seconds = 0.0;
  double guard_before_seconds = 0.0;
  double guard_after_seconds = 0.0;
  std::string reuse_group;
  std::string packet_id;
  std::string flow_id;
  std::uint32_t src_id = 0;
  std::uint32_t dst_id = 0;
  std::uint32_t tx_id = 0;
  std::uint32_t rx_id = 0;
  std::string src_name;
  std::string dst_name;
  std::string tx_node_name;
  std::string rx_node_name;
  std::size_t packet_size_bytes = 0;
  double risk_score = 0.0;
  double guard_used_seconds = 0.0;
  std::string route_choice;
};

struct ExternalScheduleFrame {
  std::string schedule_id;
  std::string scheduler_name;
  std::string frame_id;
  double frame_start_time_seconds = 0.0;
  double frame_duration_seconds = 0.0;
};

struct ExternalScheduleConfig {
  bool enabled = false;
  bool strict = true;
  bool emit_scheduler_events = true;
  std::string file_path;
};

struct ExternalSchedule {
  std::string schedule_id;
  std::string scheduler_name;
  std::vector<ExternalScheduleFrame> frames;
  std::vector<ExternalSchedulePacket> packets;
};

std::string ReadTextFile(const std::filesystem::path& path) {
  std::ifstream input(path);
  if (!input.is_open()) {
    throw std::runtime_error("Unable to open file: " + path.string());
  }
  std::ostringstream buffer;
  buffer << input.rdbuf();
  return buffer.str();
}

const ns3_factory::json::Value* FindJsonField(
    const ns3_factory::json::Value::Object& object,
    const std::string& key) {
  const auto iter = object.find(key);
  return iter == object.end() ? nullptr : &iter->second;
}

std::string RequireJsonString(
    const ns3_factory::json::Value::Object& object,
    const std::string& key,
    const std::string& context) {
  const auto* value = FindJsonField(object, key);
  if (value == nullptr || !value->is_string()) {
    throw std::runtime_error("Missing or invalid string field `" + key + "` in " + context);
  }
  return value->as_string();
}

double OptionalJsonNumber(
    const ns3_factory::json::Value::Object& object,
    const std::string& key,
    double fallback) {
  const auto* value = FindJsonField(object, key);
  if (value == nullptr) {
    return fallback;
  }
  if (value->is_number()) {
    return value->as_number();
  }
  if (value->is_string()) {
    try {
      return std::stod(value->as_string());
    } catch (...) {
      return fallback;
    }
  }
  return fallback;
}

std::size_t OptionalJsonSize(
    const ns3_factory::json::Value::Object& object,
    const std::string& key,
    std::size_t fallback) {
  const double value = OptionalJsonNumber(object, key, static_cast<double>(fallback));
  return value < 0.0 ? fallback : static_cast<std::size_t>(std::llround(value));
}

std::string OptionalJsonString(
    const ns3_factory::json::Value::Object& object,
    const std::string& key,
    const std::string& fallback) {
  const auto* value = FindJsonField(object, key);
  if (value == nullptr || !value->is_string()) {
    return fallback;
  }
  return value->as_string();
}

std::uint32_t ParseScheduleNodeId(const std::string& raw_value) {
  std::string text = raw_value;
  const std::string prefix = "node_";
  if (text.rfind(prefix, 0) == 0) {
    text = text.substr(prefix.size());
  }
  try {
    return static_cast<std::uint32_t>(std::stoul(text));
  } catch (...) {
    throw std::runtime_error("Invalid external schedule node id: " + raw_value);
  }
}

ExternalScheduleConfig ResolveExternalScheduleConfig(
    const ns3_factory::SceneConfig& scene) {
  ExternalScheduleConfig config;
  for (const auto& node : scene.nodes) {
    if (!node.mac.has_value() ||
        node.mac->protocol != ns3_factory::MacProtocolType::kExternalSchedule) {
      continue;
    }
    config.enabled = true;
    if (config.file_path.empty()) {
      config.file_path = ReadStringParameter(
          node.mac->parameters, "external_schedule_file", "");
      config.strict = ReadStringParameter(
          node.mac->parameters, "strict_schedule", "true") != "false";
      config.emit_scheduler_events = ReadStringParameter(
          node.mac->parameters, "emit_scheduler_events", "true") != "false";
    }
  }
  if (config.enabled && config.file_path.empty()) {
    throw std::runtime_error(
        "mac.protocol=external_schedule requires external_schedule_file.");
  }
  return config;
}

ExternalSchedule LoadExternalSchedule(
    const ns3_factory::SceneConfig& scene,
    const ExternalScheduleConfig& config) {
  ExternalSchedule schedule;
  if (!config.enabled) {
    return schedule;
  }

  const std::filesystem::path schedule_path(config.file_path);
  const auto root = ns3_factory::json::Parser(ReadTextFile(schedule_path)).Parse();
  if (!root.is_object()) {
    throw std::runtime_error("External schedule root must be a JSON object.");
  }
  const auto& root_object = root.as_object();
  schedule.schedule_id = RequireJsonString(root_object, "schedule_id", "external schedule");
  schedule.scheduler_name = OptionalJsonString(
      root_object, "scheduler_name", "external_schedule");

  const auto* frames_value = FindJsonField(root_object, "frames");
  if (frames_value == nullptr || !frames_value->is_array()) {
    throw std::runtime_error("External schedule requires frames array.");
  }

  for (const auto& frame_value : frames_value->as_array()) {
    if (!frame_value.is_object()) {
      throw std::runtime_error("External schedule frame must be an object.");
    }
    const auto& frame_object = frame_value.as_object();
    ExternalScheduleFrame frame;
    frame.schedule_id = schedule.schedule_id;
    frame.scheduler_name = schedule.scheduler_name;
    frame.frame_id = RequireJsonString(frame_object, "frame_id", "external schedule frame");
    frame.frame_start_time_seconds = OptionalJsonNumber(
        frame_object, "frame_start_time", 0.0);
    frame.frame_duration_seconds = OptionalJsonNumber(
        frame_object, "frame_duration", 0.0);
    schedule.frames.push_back(frame);

    const auto* slots_value = FindJsonField(frame_object, "slots");
    if (slots_value == nullptr || !slots_value->is_array()) {
      throw std::runtime_error("External schedule frame requires slots array.");
    }
    for (const auto& slot_value : slots_value->as_array()) {
      if (!slot_value.is_object()) {
        throw std::runtime_error("External schedule slot must be an object.");
      }
      const auto& slot_object = slot_value.as_object();
      const std::string slot_id = RequireJsonString(
          slot_object, "slot_id", "external schedule slot");
      const double slot_start = OptionalJsonNumber(slot_object, "start_time", 0.0);
      const double slot_duration = OptionalJsonNumber(slot_object, "duration", 0.0);
      const double guard_before = OptionalJsonNumber(slot_object, "guard_before", 0.0);
      const double guard_after = OptionalJsonNumber(slot_object, "guard_after", 0.0);
      const std::string reuse_group = OptionalJsonString(slot_object, "reuse_group", "");

      const auto* packets_value = FindJsonField(slot_object, "packets");
      if (packets_value == nullptr || !packets_value->is_array()) {
        throw std::runtime_error("External schedule slot requires packets array.");
      }
      for (const auto& packet_value : packets_value->as_array()) {
        if (!packet_value.is_object()) {
          throw std::runtime_error("External schedule packet must be an object.");
        }
        const auto& packet_object = packet_value.as_object();
        ExternalSchedulePacket packet;
        packet.schedule_id = schedule.schedule_id;
        packet.scheduler_name = schedule.scheduler_name;
        packet.frame_id = frame.frame_id;
        packet.slot_id = slot_id;
        packet.frame_start_time_seconds = frame.frame_start_time_seconds;
        packet.frame_duration_seconds = frame.frame_duration_seconds;
        packet.slot_start_time_seconds = slot_start;
        packet.slot_duration_seconds = slot_duration;
        packet.scheduled_start_time_seconds =
            frame.frame_start_time_seconds + slot_start + guard_before;
        packet.guard_before_seconds = guard_before;
        packet.guard_after_seconds = guard_after;
        packet.guard_used_seconds = guard_before + guard_after;
        packet.reuse_group = reuse_group;
        packet.packet_id = RequireJsonString(packet_object, "packet_id", "external schedule packet");
        packet.flow_id = OptionalJsonString(packet_object, "flow_id", "");
        packet.src_name = RequireJsonString(packet_object, "src", "external schedule packet");
        packet.dst_name = RequireJsonString(packet_object, "dst", "external schedule packet");
        packet.tx_node_name = RequireJsonString(packet_object, "tx_node", "external schedule packet");
        packet.rx_node_name = RequireJsonString(packet_object, "rx_node", "external schedule packet");
        packet.src_id = ParseScheduleNodeId(packet.src_name);
        packet.dst_id = ParseScheduleNodeId(packet.dst_name);
        packet.tx_id = ParseScheduleNodeId(packet.tx_node_name);
        packet.rx_id = ParseScheduleNodeId(packet.rx_node_name);
        packet.packet_size_bytes = OptionalJsonSize(
            packet_object, "packet_size_bytes", 128);
        const auto* metadata_value = FindJsonField(packet_object, "metadata");
        if (metadata_value != nullptr && metadata_value->is_object()) {
          const auto& metadata = metadata_value->as_object();
          packet.risk_score = OptionalJsonNumber(metadata, "risk_score", 0.0);
          packet.guard_used_seconds = OptionalJsonNumber(
              metadata, "guard_used", packet.guard_used_seconds);
          packet.route_choice = OptionalJsonString(metadata, "route_choice", "");
        }

        if (FindNodeById(scene, packet.tx_id) == nullptr) {
          throw std::runtime_error("External schedule tx_node not in scene: " + packet.tx_node_name);
        }
        if (FindNodeById(scene, packet.rx_id) == nullptr) {
          throw std::runtime_error("External schedule rx_node not in scene: " + packet.rx_node_name);
        }
        if (packet.scheduled_start_time_seconds > scene.simulation.duration_seconds + 1e-9) {
          const std::string message = "External schedule packet is outside simulation duration: " +
              packet.packet_id;
          if (config.strict) {
            throw std::runtime_error(message);
          }
          std::cout << "[warning] " << message << '\n';
        }
        schedule.packets.push_back(std::move(packet));
      }
    }
  }

  std::sort(schedule.packets.begin(), schedule.packets.end(),
            [](const ExternalSchedulePacket& lhs, const ExternalSchedulePacket& rhs) {
              if (lhs.scheduled_start_time_seconds != rhs.scheduled_start_time_seconds) {
                return lhs.scheduled_start_time_seconds < rhs.scheduled_start_time_seconds;
              }
              return lhs.packet_id < rhs.packet_id;
            });
  std::sort(schedule.frames.begin(), schedule.frames.end(),
            [](const ExternalScheduleFrame& lhs, const ExternalScheduleFrame& rhs) {
              return lhs.frame_start_time_seconds < rhs.frame_start_time_seconds;
            });
  return schedule;
}

void ApplyPacketMetadata(TraceEventRecord* event, const PendingPacket& packet) {
  if (event == nullptr) {
    return;
  }
  event->scheduler_name = packet.scheduler_name;
  event->schedule_id = packet.schedule_id;
  event->frame_id = packet.frame_id;
  event->slot_id = packet.slot_id;
  event->packet_id = packet.packet_id;
  event->flow_id = packet.flow_id;
  event->src = packet.src_name;
  event->dst = packet.dst_name;
  event->tx_node_name = packet.tx_node_name;
  event->rx_node_name = packet.rx_node_name;
  event->scheduled_start_time_seconds = packet.scheduled_start_time_seconds;
  event->guard_used_seconds = packet.guard_used_seconds;
  event->risk_score = packet.risk_score;
  event->route_choice = packet.route_choice;
  event->reuse_group = packet.reuse_group;
}

PendingPacket MakePendingPacket(const ExternalSchedulePacket& scheduled) {
  PendingPacket packet;
  packet.origin_node_id = scheduled.src_id;
  packet.destination_id = scheduled.rx_id;
  packet.sequence = 0;
  packet.packet_size = scheduled.packet_size_bytes;
  packet.ready_time_seconds = scheduled.scheduled_start_time_seconds;
  packet.remaining_hops = 1;
  packet.visited_nodes = {scheduled.tx_id};
  packet.flow_reason = "external_schedule";
  packet.packet_id = scheduled.packet_id;
  packet.flow_id = scheduled.flow_id;
  packet.src_name = scheduled.src_name;
  packet.dst_name = scheduled.dst_name;
  packet.tx_node_name = scheduled.tx_node_name;
  packet.rx_node_name = scheduled.rx_node_name;
  packet.scheduler_name = scheduled.scheduler_name;
  packet.schedule_id = scheduled.schedule_id;
  packet.frame_id = scheduled.frame_id;
  packet.slot_id = scheduled.slot_id;
  packet.scheduled_start_time_seconds = scheduled.scheduled_start_time_seconds;
  packet.guard_used_seconds = scheduled.guard_used_seconds;
  packet.risk_score = scheduled.risk_score;
  packet.route_choice = scheduled.route_choice;
  packet.reuse_group = scheduled.reuse_group;
  return packet;
}

TrafficSchedule ResolveTrafficSchedule(const ns3_factory::NodeConfig& node) {
  TrafficSchedule schedule;
  if (!node.application.has_value()) {
    return schedule;
  }

  schedule.app_type = node.application->type;
  if (schedule.app_type == "periodic_report" ||
      schedule.app_type == "event_driven" ||
      schedule.app_type == "cbr") {
    schedule.enabled = true;
    schedule.interval_seconds = ReadDoubleParameter(
        node.application->parameters, "period_seconds", 10.0);
    if (schedule.interval_seconds <= 0.0) {
      schedule.interval_seconds = ReadDoubleParameter(
          node.application->parameters, "interval_seconds", 10.0);
    }
    schedule.packet_size = ReadSizeParameter(
        node.application->parameters, "packet_size", 512);
    return schedule;
  }

  if (schedule.app_type == "beacon") {
    schedule.enabled = true;
    schedule.interval_seconds = ReadDoubleParameter(
        node.application->parameters, "beacon_interval_s", 3.0);
    schedule.packet_size = ReadSizeParameter(
        node.application->parameters, "packet_size", 64);
    return schedule;
  }

  if (schedule.app_type == "sink_aggregator") {
    schedule.enabled = true;
    if (node.mac.has_value()) {
      schedule.interval_seconds = ReadDoubleParameter(
          node.mac->parameters, "poll_interval_s", 2.0);
    }
    if (schedule.interval_seconds <= 0.0) {
      schedule.interval_seconds = ReadDoubleParameter(
          node.application->parameters, "poll_interval_s", 2.0);
    }
    schedule.packet_size = ReadSizeParameter(
        node.application->parameters, "packet_size", 128);
    return schedule;
  }

  return schedule;
}

double AdvanceEmitTime(double current_time, double interval_seconds) {
  return current_time + interval_seconds;
}

double ResolveRangeLimit(
    const ns3_factory::NodeConfig& tx_node,
    const ns3_factory::NodeConfig& rx_node) {
  const double tx_range = tx_node.communication_range_m > 0.0
      ? tx_node.communication_range_m
      : 1800.0;
  const double rx_range = rx_node.communication_range_m > 0.0
      ? rx_node.communication_range_m
      : 1800.0;
  return (std::min)(tx_range, rx_range);
}

bool UsesManualRangeLimit(ns3_factory::TransmissionType transmission_type) {
  return transmission_type != ns3_factory::TransmissionType::kBellhop;
}

std::string ResolveReceiveReason(bool delivered, bool within_range, bool is_nlos) {
  if (delivered) {
    return is_nlos ? "received_nlos" : "received";
  }
  if (!within_range) {
    return "out_of_range";
  }
  return "no_arrival";
}

double ResolvePacketDurationSeconds(std::size_t packet_size) {
  const double payload_bits = static_cast<double>(packet_size) * 8.0;
  const double acoustic_bit_rate_bps = 2000.0;
  return (std::max)(0.05, payload_bits / acoustic_bit_rate_bps);
}

std::vector<std::uint32_t> CollectReadyNodeIds(
    const std::map<std::uint32_t, TrafficSchedule>& traffic_schedules,
    const std::map<std::uint32_t, double>& next_emit_times,
    double sim_t) {
  std::vector<std::uint32_t> ready_nodes;
  for (const auto& [node_id, next_emit_time] : next_emit_times) {
    const auto schedule_iter = traffic_schedules.find(node_id);
    if (schedule_iter == traffic_schedules.end() || !schedule_iter->second.enabled) {
      continue;
    }
    if (next_emit_time <= sim_t + 1e-9) {
      ready_nodes.push_back(node_id);
    }
  }
  std::sort(ready_nodes.begin(), ready_nodes.end());
  return ready_nodes;
}

std::vector<std::uint32_t> CollectProtocolParticipants(
    const ns3_factory::SceneConfig& scene,
    ns3_factory::MacProtocolType protocol) {
  std::vector<std::uint32_t> participants;
  for (const auto& node : scene.nodes) {
    if (node.mac.has_value() && node.mac->protocol == protocol) {
      participants.push_back(node.id);
    }
  }
  std::sort(participants.begin(), participants.end());
  return participants;
}

std::size_t FindParticipantIndex(
    const std::vector<std::uint32_t>& participants,
    std::uint32_t node_id) {
  const auto iter = std::find(participants.begin(), participants.end(), node_id);
  if (iter == participants.end()) {
    return 0;
  }
  return static_cast<std::size_t>(std::distance(participants.begin(), iter));
}

std::string NodeName(std::uint32_t node_id) {
  return "node_" + std::to_string(node_id);
}

std::string TransmissionTypeName(ns3_factory::TransmissionType type) {
  switch (type) {
    case ns3_factory::TransmissionType::kSimple:
      return "simple";
    case ns3_factory::TransmissionType::kBellhop:
      return "bellhop";
    case ns3_factory::TransmissionType::kSspRay:
      return "ssp_ray";
  }
  return "unknown";
}

std::string NormalizeFailureReason(const TraceEventRecord& event) {
  if (!event.failure_reason.empty()) {
    return event.failure_reason;
  }
  if (event.event_code == "rx") {
    return "success";
  }
  if (event.event_code == "drop") {
    return event.within_range ? "channel_drop" : "channel_drop";
  }
  if (event.event_code == "route_drop") {
    if (event.reason == "no_route") {
      return "no_path";
    }
    return "route_drop";
  }
  if (event.event_code == "mac_backoff" ||
      event.event_code == "mac_wait_slot" ||
      event.event_code == "mac_wait_poll" ||
      event.event_code == "slot_defer") {
    return "not_observed";
  }
  if (event.event_code == "tx" ||
      event.event_code == "scheduler_plan" ||
      event.event_code == "slot_admit") {
    return "not_observed";
  }
  return "unknown_drop";
}

void WriteTraceEvent(std::ostream& output, const TraceEventRecord& event) {
  const std::string failure_reason = NormalizeFailureReason(event);
  output << "  {"
         << "\"time_s\":" << event.time_seconds
         << ",\"event_type\":\"" << JsonEscape(event.event_code) << "\""
         << ",\"tx_time_s\":" << event.tx_time_seconds
         << ",\"rx_time_s\":" << event.rx_time_seconds
         << ",\"tx_id\":" << event.tx_id
         << ",\"rx_id\":" << event.rx_id
         << ",\"eventCode\":\"" << JsonEscape(event.event_code) << "\""
         << ",\"layer\":\"" << JsonEscape(event.event_layer) << "\""
         << ",\"reason\":\"" << JsonEscape(event.reason) << "\""
         << ",\"sequence\":" << event.sequence
         << ",\"packet_size\":" << event.packet_size
         << ",\"delay_s\":" << event.delay_seconds
         << ",\"received_level_db\":" << event.received_level_db
         << ",\"pseudo_range_m\":" << event.pseudo_range_m
         << ",\"snr_db\":" << event.snr_db
         << ",\"is_nlos\":" << (event.is_nlos ? 1 : 0)
         << ",\"within_range\":" << (event.within_range ? 1 : 0)
         << ",\"tx_x\":" << event.tx_position.x
         << ",\"tx_y\":" << event.tx_position.y
         << ",\"tx_z\":" << event.tx_position.z
         << ",\"rx_x\":" << event.rx_position.x
         << ",\"rx_y\":" << event.rx_position.y
         << ",\"rx_z\":" << event.rx_position.z
         << ",\"scenario_id\":\"" << JsonEscape(event.scenario_id) << "\""
         << ",\"run_id\":\"" << JsonEscape(event.run_id) << "\""
         << ",\"scheduler_name\":\"" << JsonEscape(event.scheduler_name) << "\""
         << ",\"schedule_id\":\"" << JsonEscape(event.schedule_id) << "\""
         << ",\"frame_id\":\"" << JsonEscape(event.frame_id) << "\""
         << ",\"slot_id\":\"" << JsonEscape(event.slot_id) << "\""
         << ",\"packet_id\":\"" << JsonEscape(event.packet_id) << "\""
         << ",\"flow_id\":\"" << JsonEscape(event.flow_id) << "\""
         << ",\"src\":\"" << JsonEscape(event.src) << "\""
         << ",\"dst\":\"" << JsonEscape(event.dst) << "\""
         << ",\"tx_node\":\"" << JsonEscape(event.tx_node_name.empty() ? NodeName(event.tx_id) : event.tx_node_name) << "\""
         << ",\"rx_node\":\"" << JsonEscape(event.rx_node_name.empty() ? NodeName(event.rx_id) : event.rx_node_name) << "\""
         << ",\"scheduled_start_time\":" << event.scheduled_start_time_seconds
         << ",\"actual_arrival_time\":" << event.actual_arrival_time_seconds
         << ",\"success\":" << (event.success ? 1 : 0)
         << ",\"failure_reason\":\"" << JsonEscape(failure_reason) << "\""
         << ",\"end_to_end_delay\":" << event.end_to_end_delay_seconds
         << ",\"channel_model\":\"" << JsonEscape(event.channel_model) << "\""
         << ",\"bellhop_profile\":\"" << JsonEscape(event.bellhop_profile) << "\""
         << ",\"guard_used\":" << event.guard_used_seconds
         << ",\"risk_score\":" << event.risk_score
         << ",\"route_choice\":\"" << JsonEscape(event.route_choice) << "\""
         << ",\"reuse_group\":\"" << JsonEscape(event.reuse_group) << "\""
         << "}";
}

bool IsHilNode(const ns3_factory::SceneConfig& scene, std::uint32_t node_id) {
  const auto* node = FindNodeById(scene, node_id);
  if (node == nullptr) return false;
  return node->role == ns3_factory::NodeRoleType::kHil || node->bridge.has_value();
}

// 打印每个节点的协议栈摘要（应用层 / MAC 层 / 路由层）。
// 仅在至少一个节点带有 mac 或 routing 配置时才输出，避免干扰旧场景。
void PrintProtocolStackSummary(const ns3_factory::SceneConfig& scene) {
  bool has_protocol_stack = false;
  for (const auto& node : scene.nodes) {
    if (node.mac.has_value() || node.routing.has_value()) {
      has_protocol_stack = true;
      break;
    }
  }
  if (!has_protocol_stack) {
    return;
  }
  std::cout << "[protocol-stack] per-node configuration:\n";
  for (const auto& node : scene.nodes) {
    const std::string app_type =
        node.application.has_value() ? node.application->type : "null";
    const std::string mac_name =
        node.mac.has_value() ? MacProtocolName(node.mac->protocol) : "default";
    const std::string routing_name =
        node.routing.has_value()
            ? RoutingProtocolName(node.routing->protocol)
            : "default";
    std::cout << "  node " << node.id << "  app=" << app_type
              << "  mac=" << mac_name << "  routing=" << routing_name << '\n';
  }
}

void WriteDemoSummaryCsv(
    const ns3_factory::SceneConfig& scene,
    const ns3_factory::ScenarioRuntimePlan& plan,
    const ns3_factory::TransmissionModel& transmission_model,
    const ns3_factory::MeasurementEngine& measurement_engine,
    const ns3_factory::NoiseModel& noise_model,
    ns3_factory::HilContainerBridge* hil_bridge) {
  if (scene.output.stats_file_path.empty()) {
    return;
  }

  const std::filesystem::path output_path(scene.output.stats_file_path);
  const std::filesystem::path output_directory = output_path.parent_path();
  if (!output_directory.empty()) {
    std::error_code error;
    std::filesystem::create_directories(output_directory, error);
    if (error) {
      std::cout << "[warning] Unable to prepare demo summary directory: "
                << output_directory.string() << " (" << error.message()
                << ")\n";
      return;
    }
  }

  std::ofstream output(scene.output.stats_file_path);
  if (!output.is_open()) {
    std::cout << "[warning] Unable to write demo summary file: "
              << scene.output.stats_file_path << '\n';
    return;
  }

  output << "tx_id,rx_id,delay_s,receive_power_db,first_arrival_delay_s,"
            "received_level_db,pseudo_range_m,multipath_count,"
            "noise_level_db,snr_db,is_nlos,arc_length_m,nlos_bias_m\n";

  for (const auto& edge : plan.edges) {
    const auto context = BuildLinkContext(scene, edge.source_node_id,
                                          edge.target_node_id);
    const auto propagation_result = transmission_model.Evaluate(context);
    const auto measurements = measurement_engine.Generate(
        {context, propagation_result, scene.measurement.outputs});
    const auto indexed_measurements = IndexMeasurements(measurements);

    // 噪声评估：取接收端位置
    ns3_factory::NoiseContext noise_ctx;
    noise_ctx.simulation_time_seconds = 0.0;
    noise_ctx.observer_position = context.receiver.position;
    const auto noise_result = noise_model.Evaluate(noise_ctx);
    const double noise_db = noise_result.aggregate_level_db;
    const double snr_db = propagation_result.receive_power_db - noise_db;

    const auto first_arrival_iter =
        indexed_measurements.find(ns3_factory::MeasurementType::kFirstArrivalDelay);
    const auto received_level_iter =
        indexed_measurements.find(ns3_factory::MeasurementType::kReceivedLevel);
    const auto pseudo_range_iter =
        indexed_measurements.find(ns3_factory::MeasurementType::kPseudoRange);

    const double pr = (pseudo_range_iter != indexed_measurements.end())
        ? pseudo_range_iter->second.scalar_value : 0.0;

    // 真实弧长：首达路径的几何长度
    double arc_length_m = 0.0;
    if (!propagation_result.multipath.empty()) {
      double min_delay = propagation_result.multipath.front().delay_seconds;
      double min_path = propagation_result.multipath.front().path_length_m;
      for (const auto& comp : propagation_result.multipath) {
        if (comp.delay_seconds < min_delay) {
          min_delay = comp.delay_seconds;
          min_path = comp.path_length_m;
        }
      }
      arc_length_m = min_path;
    } else {
      arc_length_m = propagation_result.propagation_delay_seconds * 1500.0;
    }
    const double nlos_bias_m = pr - arc_length_m;

    output << edge.source_node_id << ',' << edge.target_node_id << ','
           << propagation_result.propagation_delay_seconds << ','
           << propagation_result.receive_power_db << ','
           << (first_arrival_iter != indexed_measurements.end()
                   ? first_arrival_iter->second.scalar_value
                   : 0.0)
           << ','
           << (received_level_iter != indexed_measurements.end()
                   ? received_level_iter->second.scalar_value
                   : 0.0)
           << ',' << pr
           << ',' << propagation_result.multipath.size()
           << ',' << noise_db << ',' << snr_db
           << ',' << (propagation_result.nlos_info.is_nlos ? 1 : 0)
           << ',' << arc_length_m
           << ',' << nlos_bias_m << '\n';

    // 为涉及 HIL 节点的链路记录容器桥接日志
    if (hil_bridge != nullptr &&
        (IsHilNode(scene, edge.source_node_id) ||
         IsHilNode(scene, edge.target_node_id))) {
      ns3_factory::HilContainerBridge::LogEntry hil_entry;
      hil_entry.time_seconds = 0.0;
      hil_entry.direction = IsHilNode(scene, edge.source_node_id) ? "TX" : "RX";
      hil_entry.node_id = IsHilNode(scene, edge.source_node_id)
                              ? edge.source_node_id : edge.target_node_id;
      hil_entry.peer_id = IsHilNode(scene, edge.source_node_id)
                              ? edge.target_node_id : edge.source_node_id;
      hil_entry.sequence = 0;
      hil_entry.payload_size = 64;
      hil_entry.delay_seconds = propagation_result.propagation_delay_seconds;
      hil_entry.receive_power_db = propagation_result.receive_power_db;
      hil_entry.noise_level_db = noise_db;
      hil_entry.snr_db = snr_db;
      hil_bridge->EmitEntry(hil_entry);
    }
  }
}

// 将完整多径声线信息写入 JSON 文件（与 CSV 同目录）。
// 前端可据此绘制每条射线的传播路径和反射轨迹。
void WriteRaysJson(
    const ns3_factory::SceneConfig& scene,
    const ns3_factory::ScenarioRuntimePlan& plan,
    const ns3_factory::TransmissionModel& transmission_model) {
  if (scene.output.stats_file_path.empty()) return;

  std::filesystem::path csv_path(scene.output.stats_file_path);
  std::filesystem::path rays_path = csv_path.parent_path()
      / (csv_path.stem().string() + "_rays.json");

  std::error_code ec;
  std::filesystem::create_directories(rays_path.parent_path(), ec);

  std::ofstream out(rays_path);
  if (!out.is_open()) {
    std::cout << "[warning] Unable to write rays JSON: " << rays_path.string() << '\n';
    return;
  }

  out << "[\n";
  bool first_link = true;
  for (const auto& edge : plan.edges) {
    const auto context = BuildLinkContext(scene, edge.source_node_id,
                                          edge.target_node_id);
    const auto prop = transmission_model.Evaluate(context);

    if (!first_link) out << ",\n";
    first_link = false;

    out << "  {\"tx_id\":" << edge.source_node_id
        << ",\"rx_id\":" << edge.target_node_id
        << ",\"tx_pos\":[" << context.transmitter.position.x
        << "," << context.transmitter.position.y
        << "," << context.transmitter.position.z << "]"
        << ",\"rx_pos\":[" << context.receiver.position.x
        << "," << context.receiver.position.y
        << "," << context.receiver.position.z << "]"
        << ",\"is_nlos\":" << (prop.nlos_info.is_nlos ? 1 : 0)
        << ",\"nlos_no_direct\":" << (prop.nlos_info.no_direct_ray ? 1 : 0)
        << ",\"nlos_below_threshold\":" << (prop.nlos_info.direct_below_threshold ? 1 : 0)
        << ",\"nlos_geometric\":" << (prop.nlos_info.geometric_occlusion ? 1 : 0)
        << ",\"direct_ray_amplitude_db\":" << prop.nlos_info.direct_ray_amplitude_db
        << ",\"rays\":[";

    bool first_ray = true;
    for (const auto& ray : prop.multipath) {
      if (!first_ray) out << ",";
      first_ray = false;
      out << "{\"delay_s\":" << ray.delay_seconds
          << ",\"amplitude_db\":" << ray.amplitude_db
          << ",\"surface_bounces\":" << ray.num_surface_bounces
          << ",\"bottom_bounces\":" << ray.num_bottom_bounces
          << ",\"launch_angle_deg\":" << ray.launch_angle_deg
          << ",\"arrival_angle_deg\":" << ray.arrival_angle_deg
          << ",\"path_length_m\":" << ray.path_length_m << "}";
    }
    out << "]}";
  }
  out << "\n]\n";

  std::cout << "[rays] JSON written: " << rays_path.string()
            << "  links=" << plan.edges.size() << '\n';
}

bool ShouldWriteTimestampedCsv(const ns3_factory::SceneConfig& scene) {
  if (scene.simulation.time_step_ms <= 0.0 ||
      scene.simulation.duration_seconds <= 0.0) {
    return false;
  }
  return true;
}

void WriteTimestampedCsv(
    const ns3_factory::SceneConfig& scene,
    const ns3_factory::ScenarioRuntimePlan& plan,
    const ns3_factory::TransmissionModel& transmission_model,
    const ns3_factory::MeasurementEngine& measurement_engine,
    const ns3_factory::NoiseModel& noise_model,
    ns3_factory::HilContainerBridge* hil_bridge) {
  if (scene.output.stats_file_path.empty()) {
    return;
  }

  const std::filesystem::path output_path(scene.output.stats_file_path);
  const std::filesystem::path output_directory = output_path.parent_path();
  if (!output_directory.empty()) {
    std::error_code error;
    std::filesystem::create_directories(output_directory, error);
    if (error) {
      std::cout << "[warning] Unable to prepare timestamped CSV directory: "
                << output_directory.string() << " (" << error.message() << ")\n";
      return;
    }
  }

  std::ofstream output(scene.output.stats_file_path);
  if (!output.is_open()) {
    std::cout << "[warning] Unable to write timestamped CSV: "
              << scene.output.stats_file_path << '\n';
    return;
  }

  const std::filesystem::path events_path = output_path.parent_path()
      / (output_path.stem().string() + "_events.json");
  std::ofstream event_output(events_path);
  const bool write_events = event_output.is_open();
  if (write_events) {
    event_output << "[\n";
  } else {
    std::cout << "[warning] Unable to write trace events JSON: "
              << events_path.string() << '\n';
  }
  int event_count = 0;
  auto append_event = [&](TraceEventRecord event) {
    if (!write_events) {
      return;
    }
    if (event.scenario_id.empty()) {
      event.scenario_id = scene.metadata.scenario_id;
    }
    if (event.run_id.empty()) {
      event.run_id = scene.metadata.scenario_id;
    }
    if (event.channel_model.empty()) {
      event.channel_model = TransmissionTypeName(scene.transmission.type);
    }
    if (event.tx_node_name.empty()) {
      event.tx_node_name = NodeName(event.tx_id);
    }
    if (event.rx_node_name.empty()) {
      event.rx_node_name = NodeName(event.rx_id);
    }
    if (event.actual_arrival_time_seconds == 0.0) {
      event.actual_arrival_time_seconds = event.rx_time_seconds;
    }
    if (event.event_code == "rx") {
      event.success = true;
    }
    if (event_count > 0) {
      event_output << ",\n";
    }
    WriteTraceEvent(event_output, event);
    ++event_count;
  };

  const bool emit_dr = scene.measurement.dr_noise_std > 0.0;

  output << "time_s,tx_id,rx_id,delay_s,receive_power_db,first_arrival_delay_s,"
            "received_level_db,pseudo_range_m,multipath_count,"
            "tx_x,tx_y,tx_z,rx_x,rx_y,rx_z,"
            "noise_level_db,snr_db,is_nlos,arc_length_m,nlos_bias_m";
  if (emit_dr) {
    output << ",tx_dr_x,tx_dr_y,tx_dr_z,rx_dr_x,rx_dr_y,rx_dr_z";
  }
  output << '\n';

  const double dt = scene.simulation.time_step_ms / 1000.0;
  const double duration = scene.simulation.duration_seconds;
  const auto seed = scene.simulation.seed;

  // 为每个节点构建移动模型（不同节点用不同 seed 偏移保证独立性）
  std::map<std::uint32_t, std::unique_ptr<ns3_factory::IMobilityModel>> models;
  for (const auto& node : scene.nodes) {
    models[node.id] = ns3_factory::MakeMobilityModel(
        node.mobility, node.position, seed ^ node.id);
  }

  std::map<std::uint32_t, TrafficSchedule> traffic_schedules;
  for (const auto& node : scene.nodes) {
    traffic_schedules[node.id] = ResolveTrafficSchedule(node);
  }

  std::map<std::uint32_t, std::vector<std::uint32_t>> neighbor_targets;
  for (const auto& edge : plan.edges) {
    neighbor_targets[edge.source_node_id].push_back(edge.target_node_id);
    neighbor_targets[edge.target_node_id].push_back(edge.source_node_id);
  }
  for (auto& [node_id, targets] : neighbor_targets) {
    std::sort(targets.begin(), targets.end());
    targets.erase(std::unique(targets.begin(), targets.end()), targets.end());
  }

  std::map<std::uint32_t, std::vector<std::uint32_t>> traffic_targets;
  for (const auto& node : scene.nodes) {
    const auto neighbor_iter = neighbor_targets.find(node.id);
    const std::vector<std::uint32_t> fallback_targets =
        neighbor_iter == neighbor_targets.end()
            ? std::vector<std::uint32_t>{}
            : neighbor_iter->second;
    traffic_targets[node.id] = ResolveTrafficTargets(scene, node, fallback_targets);
  }

  const auto tdma_participants = CollectProtocolParticipants(
      scene, ns3_factory::MacProtocolType::kTdma);
  const auto polling_participants = CollectProtocolParticipants(
      scene, ns3_factory::MacProtocolType::kPolling);

  std::map<std::uint32_t, std::unique_ptr<ns3_factory::MacScheduler>> mac_schedulers;
  std::map<std::uint32_t, std::unique_ptr<ns3_factory::RoutingTable>> routing_tables;
  for (const auto& node : scene.nodes) {
    const auto targets_iter = neighbor_targets.find(node.id);
    const std::vector<std::uint32_t> peers = targets_iter == neighbor_targets.end()
        ? std::vector<std::uint32_t>{}
        : targets_iter->second;

    std::vector<std::uint32_t> participants;
    std::size_t participant_index = 0;
    if (node.mac.has_value()) {
      switch (node.mac->protocol) {
        case ns3_factory::MacProtocolType::kTdma:
          participants = tdma_participants;
          participant_index = FindParticipantIndex(participants, node.id);
          break;
        case ns3_factory::MacProtocolType::kPolling:
          participants = polling_participants;
          participant_index = FindParticipantIndex(participants, node.id);
          break;
        default:
          break;
      }
    }

    ns3_factory::MacSchedulerBuildContext mac_context;
    mac_context.node = &node;
    mac_context.peers = peers;
    mac_context.participants = participants;
    mac_context.participant_index = participant_index;
    mac_schedulers[node.id] = ns3_factory::BuildMacScheduler(mac_context);

    ns3_factory::RoutingTableBuildContext routing_context;
    routing_context.node = &node;
    routing_context.neighbors = peers;
    routing_context.topology_neighbors = &neighbor_targets;
    routing_tables[node.id] = ns3_factory::BuildRoutingTable(routing_context);
  }

  // DR (Dead-Reckoning) 位置：真实位移 + 每步累积过程噪声
  // dr_pos(t) = dr_pos(t-1) + (true(t) - true(t-1)) + N(0, σ²_dr * dt) per axis
  std::map<std::uint32_t, ns3_factory::Position3d> dr_pos;
  std::map<std::uint32_t, ns3_factory::Position3d> prev_true_pos;
  std::mt19937 dr_rng(seed + 9999);
  const double dr_sigma = scene.measurement.dr_noise_std;
  if (emit_dr) {
    for (const auto& node : scene.nodes) {
      dr_pos[node.id] = node.position;
      prev_true_pos[node.id] = node.position;
    }
  }

  const int total_steps = (dt > 0.0)
      ? static_cast<int>(std::ceil(duration / dt))
      : 0;
  const int log_interval = (std::max)(1, total_steps / 10);
  std::map<std::uint32_t, double> next_emit_times;
  std::map<std::uint32_t, std::uint64_t> next_emit_sequences;
  for (const auto& [node_id, schedule] : traffic_schedules) {
    if (!schedule.enabled || schedule.interval_seconds <= 0.0) {
      continue;
    }
    next_emit_times[node_id] = 0.0;
    next_emit_sequences[node_id] = 0;
  }

  std::map<std::uint32_t, std::vector<PendingPacket>> relay_queues;
  std::map<std::uint32_t, std::set<SeenPacketKey>> seen_packets;
  std::map<std::uint32_t, std::uint32_t> max_hops_by_node;
  std::vector<std::uint32_t> step_ready_nodes;
  for (const auto& node : scene.nodes) {
    relay_queues[node.id] = {};
    seen_packets[node.id] = {};
    max_hops_by_node[node.id] = ResolveMaxHopCount(scene, node);
  }

  const ExternalScheduleConfig external_schedule_config =
      ResolveExternalScheduleConfig(scene);
  const ExternalSchedule external_schedule =
      LoadExternalSchedule(scene, external_schedule_config);
  std::size_t next_external_frame_index = 0;
  std::size_t next_external_packet_index = 0;
  if (external_schedule_config.enabled) {
    std::cout << "[external-schedule] loaded schedule_id="
              << external_schedule.schedule_id
              << " frames=" << external_schedule.frames.size()
              << " packets=" << external_schedule.packets.size() << '\n';
  }

  auto enqueue_packet = [&](std::uint32_t node_id, PendingPacket packet) {
    auto& queue = relay_queues[node_id];
    queue.push_back(std::move(packet));
    std::stable_sort(
        queue.begin(), queue.end(),
        [](const PendingPacket& lhs, const PendingPacket& rhs) {
          if (lhs.ready_time_seconds != rhs.ready_time_seconds) {
            return lhs.ready_time_seconds < rhs.ready_time_seconds;
          }
          if (lhs.origin_node_id != rhs.origin_node_id) {
            return lhs.origin_node_id < rhs.origin_node_id;
          }
          if (lhs.sequence != rhs.sequence) {
            return lhs.sequence < rhs.sequence;
          }
          return lhs.destination_id < rhs.destination_id;
        });
  };

  auto collect_ready_sender_ids = [&](double current_time_seconds) {
    auto ready_nodes = step_ready_nodes;
    for (const auto& [node_id, queue] : relay_queues) {
      if (!queue.empty() &&
          queue.front().ready_time_seconds <= current_time_seconds + 1e-9 &&
          !ContainsNodeId(ready_nodes, node_id)) {
        ready_nodes.push_back(node_id);
      }
    }
    std::sort(ready_nodes.begin(), ready_nodes.end());
    return ready_nodes;
  };

  struct PacketAttemptOutcome {
    bool deferred = false;
    double next_attempt_time_seconds = 0.0;
  };

  auto attempt_transmit_packets = [&](const ns3_factory::NodeConfig& tx_node,
                                      double current_time_seconds,
                                      double event_time_seconds,
                                      const std::vector<PendingPacket>& packets)
      -> PacketAttemptOutcome {
    if (packets.empty()) {
      return {};
    }

    const auto tx_pos = models.at(tx_node.id)->position();
    const auto& first_packet = packets.front();
    const double tx_duration_seconds =
        ResolvePacketDurationSeconds(first_packet.packet_size);
    std::vector<std::uint32_t> resolved_peers;
    std::map<std::uint32_t, std::vector<PendingPacket>> packets_by_peer;

    for (const auto& packet : packets) {
      const auto* destination = FindNodeById(scene, packet.destination_id);
      const auto destination_pos = destination != nullptr
          ? models.at(packet.destination_id)->position()
          : tx_pos;

      if (packet.remaining_hops == 0) {
        TraceEventRecord hop_limit_event;
        hop_limit_event.time_seconds = event_time_seconds;
        hop_limit_event.tx_time_seconds = event_time_seconds;
        hop_limit_event.rx_time_seconds = event_time_seconds;
        hop_limit_event.tx_id = tx_node.id;
        hop_limit_event.rx_id = packet.destination_id;
        hop_limit_event.event_code = "route_drop";
        hop_limit_event.reason = "hop_limit_exceeded";
        hop_limit_event.sequence = packet.sequence;
        hop_limit_event.packet_size = packet.packet_size;
        hop_limit_event.tx_position = tx_pos;
        hop_limit_event.rx_position = destination_pos;
        hop_limit_event.event_layer = "routing";
        ApplyPacketMetadata(&hop_limit_event, packet);
        append_event(hop_limit_event);
        continue;
      }

      const auto route = routing_tables.at(tx_node.id)->Resolve(
          ns3_factory::RouteQuery{
            tx_node.id,
            packet.destination_id,
            event_time_seconds,
            tx_node.id == packet.origin_node_id ? 0u : 1u,
          });
      if (!route.reachable || route.next_hops.empty()) {
        TraceEventRecord route_drop_event;
        route_drop_event.time_seconds = event_time_seconds;
        route_drop_event.tx_time_seconds = event_time_seconds;
        route_drop_event.rx_time_seconds = event_time_seconds;
        route_drop_event.tx_id = tx_node.id;
        route_drop_event.rx_id = packet.destination_id;
        route_drop_event.event_code = "route_drop";
        route_drop_event.reason = route.reason.empty() ? "no_route" : route.reason;
        route_drop_event.sequence = packet.sequence;
        route_drop_event.packet_size = packet.packet_size;
        route_drop_event.tx_position = tx_pos;
        route_drop_event.rx_position = destination_pos;
        route_drop_event.event_layer = "routing";
        ApplyPacketMetadata(&route_drop_event, packet);
        append_event(route_drop_event);
        continue;
      }

      std::vector<std::uint32_t> filtered_next_hops;
      for (const auto next_hop_id : route.next_hops) {
        if (next_hop_id == tx_node.id ||
            ContainsNodeId(packet.visited_nodes, next_hop_id) ||
            FindNodeById(scene, next_hop_id) == nullptr) {
          continue;
        }
        if (!ContainsNodeId(filtered_next_hops, next_hop_id)) {
          filtered_next_hops.push_back(next_hop_id);
        }
      }

      if (filtered_next_hops.empty()) {
        TraceEventRecord route_drop_event;
        route_drop_event.time_seconds = event_time_seconds;
        route_drop_event.tx_time_seconds = event_time_seconds;
        route_drop_event.rx_time_seconds = event_time_seconds;
        route_drop_event.tx_id = tx_node.id;
        route_drop_event.rx_id = packet.destination_id;
        route_drop_event.event_code = "route_drop";
        route_drop_event.reason = "loop_prevented";
        route_drop_event.sequence = packet.sequence;
        route_drop_event.packet_size = packet.packet_size;
        route_drop_event.tx_position = tx_pos;
        route_drop_event.rx_position = destination_pos;
        route_drop_event.event_layer = "routing";
        ApplyPacketMetadata(&route_drop_event, packet);
        append_event(route_drop_event);
        continue;
      }

      for (const auto next_hop_id : filtered_next_hops) {
        if (!route.event_code.empty()) {
          TraceEventRecord route_event;
          route_event.time_seconds = event_time_seconds;
          route_event.tx_time_seconds = event_time_seconds;
          route_event.rx_time_seconds = event_time_seconds;
          route_event.tx_id = tx_node.id;
          route_event.rx_id = next_hop_id;
          route_event.event_code = route.event_code;
          route_event.reason = route.reason;
          route_event.sequence = packet.sequence;
          route_event.packet_size = packet.packet_size;
          route_event.tx_position = tx_pos;
          route_event.rx_position = models.at(next_hop_id)->position();
          route_event.event_layer = "routing";
          ApplyPacketMetadata(&route_event, packet);
          append_event(route_event);
        }

        packets_by_peer[next_hop_id].push_back(packet);
        if (!ContainsNodeId(resolved_peers, next_hop_id)) {
          resolved_peers.push_back(next_hop_id);
        }
      }
    }

    if (resolved_peers.empty()) {
      return {};
    }

    const auto ready_nodes = collect_ready_sender_ids(current_time_seconds);
    const auto mac_request = ns3_factory::MacTransmitRequest{
        current_time_seconds,
        event_time_seconds,
        tx_duration_seconds,
        tx_node.id,
        first_packet.sequence,
        ready_nodes,
        resolved_peers,
    };
    const auto mac_decision = mac_schedulers.at(tx_node.id)->Evaluate(mac_request);
    if (!mac_decision.allow_transmit) {
      TraceEventRecord mac_event;
      mac_event.time_seconds = event_time_seconds;
      mac_event.tx_time_seconds = event_time_seconds;
      mac_event.rx_time_seconds = event_time_seconds;
      mac_event.tx_id = tx_node.id;
      mac_event.rx_id = 0;
      mac_event.event_code = mac_decision.event_code.empty()
          ? "mac_backoff"
          : mac_decision.event_code;
      mac_event.reason = mac_decision.reason.empty()
          ? "mac_deferred"
          : mac_decision.reason;
      mac_event.sequence = first_packet.sequence;
      mac_event.packet_size = first_packet.packet_size;
      mac_event.tx_position = tx_pos;
      mac_event.rx_position = tx_pos;
      mac_event.event_layer = "mac";
      ApplyPacketMetadata(&mac_event, first_packet);
      append_event(mac_event);
      return PacketAttemptOutcome{true, mac_decision.next_attempt_time_seconds};
    }

    mac_schedulers.at(tx_node.id)->OnTransmit(mac_request);

    for (const auto peer_id : resolved_peers) {
      const auto* peer = FindNodeById(scene, peer_id);
      if (peer == nullptr) {
        continue;
      }

      const auto rx_pos = models.at(peer_id)->position();
      ns3_factory::LinkContext event_context;
      event_context.simulation_time_seconds = event_time_seconds;
      event_context.transmitter.node_id = tx_node.id;
      event_context.transmitter.position = tx_pos;
      event_context.receiver.node_id = peer_id;
      event_context.receiver.position = rx_pos;

      const auto prop = transmission_model.Evaluate(event_context);
      const auto measurements = measurement_engine.Generate(
          {event_context, prop, scene.measurement.outputs});
      const auto indexed = IndexMeasurements(measurements);

      ns3_factory::NoiseContext noise_ctx;
      noise_ctx.simulation_time_seconds = event_time_seconds;
      noise_ctx.observer_position = rx_pos;
      const auto noise_result = noise_model.Evaluate(noise_ctx);
      const double noise_db = noise_result.aggregate_level_db;
      const double snr_db = prop.receive_power_db - noise_db;

      const double rl = indexed.count(ns3_factory::MeasurementType::kReceivedLevel)
          ? indexed.at(ns3_factory::MeasurementType::kReceivedLevel).scalar_value
          : prop.receive_power_db;
      const double pr = indexed.count(ns3_factory::MeasurementType::kPseudoRange)
          ? indexed.at(ns3_factory::MeasurementType::kPseudoRange).scalar_value
          : prop.propagation_delay_seconds * 1500.0;
      const bool within_range = UsesManualRangeLimit(scene.transmission.type)
          ? (pr <= ResolveRangeLimit(tx_node, *peer))
          : true;
      const bool delivered = within_range && !prop.multipath.empty();
      const double rx_time = event_time_seconds + prop.propagation_delay_seconds;

      TraceEventRecord tx_event{
          event_time_seconds,
          event_time_seconds,
          rx_time,
          tx_node.id,
          peer_id,
          "tx",
          first_packet.flow_reason.empty() ? "scheduled" : first_packet.flow_reason,
          first_packet.sequence,
          first_packet.packet_size,
          prop.propagation_delay_seconds,
          rl,
          pr,
          snr_db,
          prop.nlos_info.is_nlos,
          within_range,
          tx_pos,
          rx_pos,
      };
      tx_event.actual_arrival_time_seconds = rx_time;
      tx_event.end_to_end_delay_seconds =
          rx_time - first_packet.scheduled_start_time_seconds;
      tx_event.failure_reason = "not_observed";
      ApplyPacketMetadata(&tx_event, first_packet);
      append_event(tx_event);

      TraceEventRecord rx_event{
          delivered ? rx_time : (within_range ? rx_time : event_time_seconds),
          event_time_seconds,
          rx_time,
          tx_node.id,
          peer_id,
          delivered ? "rx" : "drop",
          ResolveReceiveReason(delivered, within_range, prop.nlos_info.is_nlos),
          first_packet.sequence,
          first_packet.packet_size,
          prop.propagation_delay_seconds,
          rl,
          pr,
          snr_db,
          prop.nlos_info.is_nlos,
          within_range,
          tx_pos,
          rx_pos,
      };
      rx_event.actual_arrival_time_seconds = rx_time;
      rx_event.success = delivered;
      rx_event.end_to_end_delay_seconds =
          rx_time - first_packet.scheduled_start_time_seconds;
      rx_event.failure_reason = delivered ? "success" : "channel_drop";
      ApplyPacketMetadata(&rx_event, first_packet);
      append_event(rx_event);

      if (!delivered) {
        continue;
      }

      for (const auto& packet : packets_by_peer[peer_id]) {
        const auto seen_key = SeenPacketKey{
            packet.origin_node_id,
            packet.sequence,
            packet.destination_id,
        };
        auto& peer_seen_packets = seen_packets[peer_id];
        const auto inserted = peer_seen_packets.insert(seen_key).second;
        const auto* destination = FindNodeById(scene, packet.destination_id);
        const auto destination_pos = destination != nullptr
            ? models.at(packet.destination_id)->position()
            : rx_pos;

        if (!inserted) {
          TraceEventRecord duplicate_event;
          duplicate_event.time_seconds = rx_time;
          duplicate_event.tx_time_seconds = event_time_seconds;
          duplicate_event.rx_time_seconds = rx_time;
          duplicate_event.tx_id = peer_id;
          duplicate_event.rx_id = packet.destination_id;
          duplicate_event.event_code = "route_drop";
          duplicate_event.reason = "duplicate_packet";
          duplicate_event.sequence = packet.sequence;
          duplicate_event.packet_size = packet.packet_size;
          duplicate_event.tx_position = rx_pos;
          duplicate_event.rx_position = destination_pos;
          duplicate_event.event_layer = "routing";
          ApplyPacketMetadata(&duplicate_event, packet);
          append_event(duplicate_event);
          continue;
        }

        if (peer_id == packet.destination_id) {
          continue;
        }

        if (packet.remaining_hops <= 1) {
          TraceEventRecord hop_limit_event;
          hop_limit_event.time_seconds = rx_time;
          hop_limit_event.tx_time_seconds = event_time_seconds;
          hop_limit_event.rx_time_seconds = rx_time;
          hop_limit_event.tx_id = peer_id;
          hop_limit_event.rx_id = packet.destination_id;
          hop_limit_event.event_code = "route_drop";
          hop_limit_event.reason = "hop_limit_exceeded";
          hop_limit_event.sequence = packet.sequence;
          hop_limit_event.packet_size = packet.packet_size;
          hop_limit_event.tx_position = rx_pos;
          hop_limit_event.rx_position = destination_pos;
          hop_limit_event.event_layer = "routing";
          ApplyPacketMetadata(&hop_limit_event, packet);
          append_event(hop_limit_event);
          continue;
        }

        PendingPacket next_packet = packet;
        next_packet.ready_time_seconds = rx_time;
        next_packet.remaining_hops -= 1;
        AddUniqueNodeId(next_packet.visited_nodes, peer_id);
        enqueue_packet(peer_id, std::move(next_packet));
      }
    }

    return {};
  };

  for (int step = 0; step <= total_steps; ++step) {
    const double sim_t = (std::min)(step * dt, duration);

    // step > 0 才推进位置，step == 0 使用初始坐标
    if (step > 0) {
      for (auto& [node_id, model] : models) {
        model->Step(dt);
      }
    }

    // 更新 DR 位置
    if (emit_dr && step > 0) {
      std::normal_distribution<double> dr_dist(0.0, dr_sigma * std::sqrt(dt));
      for (auto& [node_id, model] : models) {
        const auto cur = model->position();
        auto& prev = prev_true_pos[node_id];
        auto& dr = dr_pos[node_id];
        dr.x += (cur.x - prev.x) + dr_dist(dr_rng);
        dr.y += (cur.y - prev.y) + dr_dist(dr_rng);
        dr.z += (cur.z - prev.z) + dr_dist(dr_rng);
        prev = cur;
      }
    }

    step_ready_nodes = CollectReadyNodeIds(
        traffic_schedules, next_emit_times, sim_t);

    if (external_schedule_config.enabled &&
        external_schedule_config.emit_scheduler_events) {
      while (next_external_frame_index < external_schedule.frames.size() &&
             external_schedule.frames[next_external_frame_index].frame_start_time_seconds <=
                 sim_t + 1e-9) {
        const auto& frame = external_schedule.frames[next_external_frame_index];
        TraceEventRecord frame_event;
        frame_event.time_seconds = frame.frame_start_time_seconds;
        frame_event.tx_time_seconds = frame.frame_start_time_seconds;
        frame_event.rx_time_seconds = frame.frame_start_time_seconds;
        frame_event.event_code = "scheduler_plan";
        frame_event.event_layer = "mac";
        frame_event.reason = "external_schedule_frame";
        frame_event.scheduler_name = frame.scheduler_name;
        frame_event.schedule_id = frame.schedule_id;
        frame_event.frame_id = frame.frame_id;
        frame_event.scheduled_start_time_seconds = frame.frame_start_time_seconds;
        frame_event.actual_arrival_time_seconds = frame.frame_start_time_seconds;
        frame_event.failure_reason = "not_observed";
        append_event(frame_event);
        ++next_external_frame_index;
      }
    }

    if (external_schedule_config.enabled) {
      while (next_external_packet_index < external_schedule.packets.size() &&
             external_schedule.packets[next_external_packet_index].scheduled_start_time_seconds <=
                 sim_t + 1e-9) {
        const auto& scheduled_packet =
            external_schedule.packets[next_external_packet_index];
        const auto* tx_node = FindNodeById(scene, scheduled_packet.tx_id);
        if (tx_node == nullptr) {
          if (external_schedule_config.strict) {
            throw std::runtime_error(
                "External schedule tx_node disappeared from scene: " +
                scheduled_packet.tx_node_name);
          }
          ++next_external_packet_index;
          continue;
        }

        PendingPacket pending_packet = MakePendingPacket(scheduled_packet);
        pending_packet.sequence = static_cast<std::uint64_t>(next_external_packet_index);

        if (external_schedule_config.emit_scheduler_events) {
          TraceEventRecord admit_event;
          admit_event.time_seconds = scheduled_packet.scheduled_start_time_seconds;
          admit_event.tx_time_seconds = scheduled_packet.scheduled_start_time_seconds;
          admit_event.rx_time_seconds = scheduled_packet.scheduled_start_time_seconds;
          admit_event.tx_id = scheduled_packet.tx_id;
          admit_event.rx_id = scheduled_packet.rx_id;
          admit_event.event_code = "slot_admit";
          admit_event.reason = "external_schedule_packet";
          admit_event.event_layer = "mac";
          admit_event.sequence = pending_packet.sequence;
          admit_event.packet_size = scheduled_packet.packet_size_bytes;
          admit_event.failure_reason = "not_observed";
          ApplyPacketMetadata(&admit_event, pending_packet);
          append_event(admit_event);
        }

        const auto outcome = attempt_transmit_packets(
            *tx_node,
            sim_t,
            scheduled_packet.scheduled_start_time_seconds,
            {pending_packet});
        if (outcome.deferred && external_schedule_config.emit_scheduler_events) {
          TraceEventRecord defer_event;
          defer_event.time_seconds = scheduled_packet.scheduled_start_time_seconds;
          defer_event.tx_time_seconds = scheduled_packet.scheduled_start_time_seconds;
          defer_event.rx_time_seconds = outcome.next_attempt_time_seconds;
          defer_event.tx_id = scheduled_packet.tx_id;
          defer_event.rx_id = scheduled_packet.rx_id;
          defer_event.event_code = "slot_defer";
          defer_event.reason = "mac_deferred";
          defer_event.event_layer = "mac";
          defer_event.sequence = pending_packet.sequence;
          defer_event.packet_size = scheduled_packet.packet_size_bytes;
          defer_event.failure_reason = "not_observed";
          ApplyPacketMetadata(&defer_event, pending_packet);
          append_event(defer_event);
        }
        ++next_external_packet_index;
      }
    }

    for (const auto& edge : plan.edges) {
      const auto tx_pos = models.at(edge.source_node_id)->position();
      const auto rx_pos = models.at(edge.target_node_id)->position();

      ns3_factory::LinkContext context;
      context.simulation_time_seconds = sim_t;
      context.transmitter.node_id = edge.source_node_id;
      context.transmitter.position = tx_pos;
      context.receiver.node_id = edge.target_node_id;
      context.receiver.position = rx_pos;

      const auto prop = transmission_model.Evaluate(context);
      const auto measurements = measurement_engine.Generate(
          {context, prop, scene.measurement.outputs});
      const auto indexed = IndexMeasurements(measurements);

      // 噪声评估
      ns3_factory::NoiseContext noise_ctx;
      noise_ctx.simulation_time_seconds = sim_t;
      noise_ctx.observer_position = rx_pos;
      const auto noise_result = noise_model.Evaluate(noise_ctx);
      const double noise_db = noise_result.aggregate_level_db;
      const double snr_db = prop.receive_power_db - noise_db;

      const double fad = indexed.count(ns3_factory::MeasurementType::kFirstArrivalDelay)
          ? indexed.at(ns3_factory::MeasurementType::kFirstArrivalDelay).scalar_value : 0.0;
      const double rl = indexed.count(ns3_factory::MeasurementType::kReceivedLevel)
          ? indexed.at(ns3_factory::MeasurementType::kReceivedLevel).scalar_value : 0.0;
      const double pr = indexed.count(ns3_factory::MeasurementType::kPseudoRange)
          ? indexed.at(ns3_factory::MeasurementType::kPseudoRange).scalar_value : 0.0;

      // 真实弧长(无噪声无偏差)：首达路径长度
      double arc_length_m = 0.0;
      if (!prop.multipath.empty()) {
        double min_delay = prop.multipath.front().delay_seconds;
        double min_path = prop.multipath.front().path_length_m;
        for (const auto& comp : prop.multipath) {
          if (comp.delay_seconds < min_delay) {
            min_delay = comp.delay_seconds;
            min_path = comp.path_length_m;
          }
        }
        arc_length_m = min_path;
      } else {
        // 无多径时退回传播时延 × 声速
        arc_length_m = prop.propagation_delay_seconds * 1500.0;
      }
      // NLOS 偏置 = 伪距 - 弧长（包含噪声和注入的 NLOS 偏差）
      const double nlos_bias_m = pr - arc_length_m;

      output << sim_t << ','
             << edge.source_node_id << ',' << edge.target_node_id << ','
             << prop.propagation_delay_seconds << ',' << prop.receive_power_db << ','
             << fad << ',' << rl << ',' << pr << ',' << prop.multipath.size() << ','
             << tx_pos.x << ',' << tx_pos.y << ',' << tx_pos.z << ','
             << rx_pos.x << ',' << rx_pos.y << ',' << rx_pos.z << ','
             << noise_db << ',' << snr_db
             << ',' << (prop.nlos_info.is_nlos ? 1 : 0)
             << ',' << arc_length_m
             << ',' << nlos_bias_m;
      if (emit_dr) {
        const auto& tx_dr = dr_pos.at(edge.source_node_id);
        const auto& rx_dr = dr_pos.at(edge.target_node_id);
        output << ',' << tx_dr.x << ',' << tx_dr.y << ',' << tx_dr.z
               << ',' << rx_dr.x << ',' << rx_dr.y << ',' << rx_dr.z;
      }
      output << '\n';

      // 为涉及 HIL 节点的链路记录容器桥接日志
      if (hil_bridge != nullptr &&
          (IsHilNode(scene, edge.source_node_id) ||
           IsHilNode(scene, edge.target_node_id))) {
        ns3_factory::HilContainerBridge::LogEntry hil_entry;
        hil_entry.time_seconds = sim_t;
        hil_entry.direction = IsHilNode(scene, edge.source_node_id) ? "TX" : "RX";
        hil_entry.node_id = IsHilNode(scene, edge.source_node_id)
                                ? edge.source_node_id : edge.target_node_id;
        hil_entry.peer_id = IsHilNode(scene, edge.source_node_id)
                                ? edge.target_node_id : edge.source_node_id;
        hil_entry.sequence = static_cast<std::uint64_t>(step);
        hil_entry.payload_size = 64;
        hil_entry.delay_seconds = prop.propagation_delay_seconds;
        hil_entry.receive_power_db = prop.receive_power_db;
        hil_entry.noise_level_db = noise_db;
        hil_entry.snr_db = snr_db;
        hil_bridge->EmitEntry(hil_entry);
      }
    }

    if (!external_schedule_config.enabled) {
    for (const auto& node : scene.nodes) {
      const auto schedule_iter = traffic_schedules.find(node.id);
      if (schedule_iter == traffic_schedules.end()) {
        continue;
      }
      const auto& schedule = schedule_iter->second;
      const auto emit_time_iter = next_emit_times.find(node.id);
      const auto targets_iter = traffic_targets.find(node.id);
      auto& relay_queue = relay_queues[node.id];
      while (true) {
        const bool app_due =
            schedule.enabled &&
            schedule.interval_seconds > 0.0 &&
            emit_time_iter != next_emit_times.end() &&
            emit_time_iter->second <= sim_t + 1e-9 &&
            emit_time_iter->second <= duration + 1e-9;
        const bool relay_due =
            !relay_queue.empty() &&
            relay_queue.front().ready_time_seconds <= sim_t + 1e-9 &&
            relay_queue.front().ready_time_seconds <= duration + 1e-9;

        if (!app_due && !relay_due) {
          break;
        }

        const bool process_relay = relay_due &&
            (!app_due || relay_queue.front().ready_time_seconds + 1e-9 <
                emit_time_iter->second);
        if (process_relay) {
          PendingPacket relay_packet = relay_queue.front();
          relay_queue.erase(relay_queue.begin());

          const auto relay_outcome = attempt_transmit_packets(
              node, sim_t, relay_packet.ready_time_seconds, {relay_packet});
          if (relay_outcome.deferred) {
            relay_packet.ready_time_seconds = (std::max)(
                relay_outcome.next_attempt_time_seconds,
                sim_t + (std::max)(dt, 1e-3));
            enqueue_packet(node.id, std::move(relay_packet));
            break;
          }
          continue;
        }

        const double event_time = emit_time_iter->second;
        const std::uint64_t sequence = next_emit_sequences[node.id];
        if (targets_iter == traffic_targets.end() || targets_iter->second.empty()) {
          next_emit_sequences[node.id] += 1;
          emit_time_iter->second = AdvanceEmitTime(event_time, schedule.interval_seconds);
          continue;
        }

        std::vector<PendingPacket> application_packets;
        application_packets.reserve(targets_iter->second.size());
        const std::string flow_reason = schedule.app_type.empty()
            ? "scheduled"
            : schedule.app_type;
        for (const auto destination_id : targets_iter->second) {
          PendingPacket packet;
          packet.origin_node_id = node.id;
          packet.destination_id = destination_id;
          packet.sequence = sequence;
          packet.packet_size = schedule.packet_size;
          packet.ready_time_seconds = event_time;
          packet.remaining_hops = max_hops_by_node[node.id];
          packet.visited_nodes = {node.id};
          packet.flow_reason = flow_reason;
          application_packets.push_back(std::move(packet));
        }

        const auto app_outcome = attempt_transmit_packets(
            node, sim_t, event_time, application_packets);
        if (app_outcome.deferred) {
          emit_time_iter->second = (std::max)(
              app_outcome.next_attempt_time_seconds,
              sim_t + (std::max)(dt, 1e-3));
          break;
        }

        next_emit_sequences[node.id] += 1;
        emit_time_iter->second = AdvanceEmitTime(event_time, schedule.interval_seconds);
      }
    }
    }

    if (step % log_interval == 0 || step == total_steps) {
      std::cout << "[step] t=" << sim_t << "s  edges=" << plan.edges.size() << '\n';
    }
  }

  if (write_events) {
    event_output << "\n]\n";
  }

  std::cout << "[step] timestamped CSV written: " << scene.output.stats_file_path
            << "  rows=" << (total_steps + 1) * static_cast<int>(plan.edges.size()) << '\n';
  if (write_events) {
    std::cout << "[trace] events JSON written: " << events_path.string()
              << "  events=" << event_count << '\n';
  }
}

}  // namespace

int main(int argc, char* argv[]) {
  InitializeConsoleEncoding();

  const std::string scene_path =
      argc > 1 ? argv[1] : "scenarios/star_monitoring_demo_simple.json";

  try {
    ns3_factory::ConfigLoader loader("schemas/scene.schema.json");
    const ns3_factory::SceneConfig scene = loader.LoadFromFile(scene_path);

    ns3_factory::BootstrapScenarioAssembler assembler;
    const ns3_factory::ScenarioRuntimePlan plan = assembler.Assemble(scene);

    const auto transmission_model = BuildTransmissionModel(scene);
    const auto measurement_engine = ns3_factory::CreateMeasurementEngine(
      scene.measurement, scene.simulation.seed, 1500.0);
    const auto noise_model = ns3_factory::BuildNoiseModel(scene.noise);

    ns3_factory::ConsoleSimulationManager manager;
    manager.Initialize(scene);

    std::cout << "NS3 Factory bootstrap run" << '\n';
    std::cout << "[loader] scene file: " << scene_path << '\n';
    std::cout << "[loader] scenario id: " << scene.metadata.scenario_id << '\n';
    std::cout << "[loader] node count: " << scene.nodes.size() << '\n';
    std::cout << "[assembler] edge count: " << plan.edges.size() << '\n';
    std::cout << "[assembler] transmission model: "
              << plan.selections.transmission_model_name << '\n';
    std::cout << "[assembler] measurement engine: "
              << measurement_engine->name() << '\n';
    std::cout << "[assembler] noise model: " << noise_model->name() << '\n';

    PrintProtocolStackSummary(scene);

    for (const auto& edge : plan.edges) {
      const auto context = BuildLinkContext(scene, edge.source_node_id,
                                            edge.target_node_id);
      const auto propagation_result = transmission_model->Evaluate(context);
        const auto measurements = measurement_engine->Generate(
          {context, propagation_result, scene.measurement.outputs});

      std::cout << "[link] " << edge.source_node_id << " -> "
                << edge.target_node_id << '\n';
      std::cout << "  delay_s = " << propagation_result.propagation_delay_seconds
                << '\n';
      std::cout << "  receive_power_db = " << propagation_result.receive_power_db
                << '\n';
      std::cout << "  multipath_count = " << propagation_result.multipath.size()
                << '\n';

      for (const auto& measurement : measurements) {
        std::cout << "  measurement[" << MeasurementTypeToLabel(measurement.type)
                  << "]";
        if (!measurement.series_values.empty()) {
          std::cout << " size=" << measurement.series_values.size();
        } else {
          std::cout << " = " << measurement.scalar_value;
        }
        if (!measurement.unit.empty()) {
          std::cout << ' ' << measurement.unit;
        }
        std::cout << '\n';
      }
    }

    // 检测 HIL 节点，创建桥接实例
    std::unique_ptr<ns3_factory::HilContainerBridge> hil_bridge;
    {
      std::vector<const ns3_factory::NodeConfig*> hil_nodes;
      for (const auto& node : scene.nodes) {
        if (node.role == ns3_factory::NodeRoleType::kHil ||
            node.bridge.has_value()) {
          hil_nodes.push_back(&node);
        }
      }
      if (!hil_nodes.empty()) {
        const std::filesystem::path stats_path(scene.output.stats_file_path);
        const std::string out_dir = stats_path.parent_path().empty()
                                        ? "results"
                                        : stats_path.parent_path().string();
        const auto transport_config = ResolveHilTransportConfig(scene, hil_nodes);
        hil_bridge = std::make_unique<ns3_factory::HilContainerBridge>(
            out_dir, scene.metadata.scenario_id, transport_config);
        for (const auto* node : hil_nodes) {
          const std::string bridge_type =
              node->bridge.has_value() ? node->bridge->type : "container";
          hil_bridge->RegisterHilNode(node->id, node->position, bridge_type);
        }
        hil_bridge->Start();
        std::cout << "[hil] " << hil_bridge->name() << " bridge started, "
                  << hil_nodes.size()
                  << " HIL node(s) registered\n";
      }
    }

    if (ShouldWriteTimestampedCsv(scene)) {
      WriteTimestampedCsv(scene, plan, *transmission_model, *measurement_engine, *noise_model, hil_bridge.get());
    } else {
      WriteDemoSummaryCsv(scene, plan, *transmission_model, *measurement_engine, *noise_model, hil_bridge.get());
    }

    // 输出逐条声线的 JSON（含反射次数、角度、路径长度）
    WriteRaysJson(scene, plan, *transmission_model);

    // 输出 HIL 日志和报告
    if (hil_bridge) {
      hil_bridge->Stop();
      std::cout << "[hil] " << hil_bridge->name() << " bridge flushed and stopped\n";
    }

    manager.Run();
    return 0;
  } catch (const std::exception& error) {
    std::cerr << "NS3 Factory bootstrap failed: " << error.what() << '\n';
    return 1;
  }
}
