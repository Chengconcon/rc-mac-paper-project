#include "ns3_factory/config/config_loader.h"
#include "ns3_factory/config/json_parser.h"

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string_view>
#include <utility>

namespace ns3_factory {

namespace detail {

// 使用共享 JSON 解析器（json_parser.h），通过别名保持已有代码不变
using JsonValue = json::Value;
using JsonParser = json::Parser;

// --- 以下旧的 JsonValue / JsonParser 已移至 json_parser.h ---
#if 0
class JsonValue {
 public:
  using Array = std::vector<JsonValue>;
  using Object = std::map<std::string, JsonValue>;

  enum class Type {
    kNull,
    kBool,
    kNumber,
    kString,
    kArray,
    kObject,
  };

  JsonValue() : type_(Type::kNull), bool_value_(false), number_value_(0.0) {}
  explicit JsonValue(bool value)
      : type_(Type::kBool), bool_value_(value), number_value_(0.0) {}
  explicit JsonValue(double value)
      : type_(Type::kNumber), bool_value_(false), number_value_(value) {}
  explicit JsonValue(std::string value)
      : type_(Type::kString),
        bool_value_(false),
        number_value_(0.0),
        string_value_(std::move(value)) {}
  explicit JsonValue(Array value)
      : type_(Type::kArray),
        bool_value_(false),
        number_value_(0.0),
        array_value_(std::move(value)) {}
  explicit JsonValue(Object value)
      : type_(Type::kObject),
        bool_value_(false),
        number_value_(0.0),
        object_value_(std::move(value)) {}

  bool is_null() const { return type_ == Type::kNull; }
  bool is_bool() const { return type_ == Type::kBool; }
  bool is_number() const { return type_ == Type::kNumber; }
  bool is_string() const { return type_ == Type::kString; }
  bool is_array() const { return type_ == Type::kArray; }
  bool is_object() const { return type_ == Type::kObject; }

  bool as_bool() const {
    if (!is_bool()) {
      throw std::runtime_error("JSON value is not a boolean.");
    }
    return bool_value_;
  }

  double as_number() const {
    if (!is_number()) {
      throw std::runtime_error("JSON value is not a number.");
    }
    return number_value_;
  }

  const std::string& as_string() const {
    if (!is_string()) {
      throw std::runtime_error("JSON value is not a string.");
    }
    return string_value_;
  }

  const Array& as_array() const {
    if (!is_array()) {
      throw std::runtime_error("JSON value is not an array.");
    }
    return array_value_;
  }

  const Object& as_object() const {
    if (!is_object()) {
      throw std::runtime_error("JSON value is not an object.");
    }
    return object_value_;
  }

 private:
  Type type_;
  bool bool_value_;
  double number_value_;
  std::string string_value_;
  Array array_value_;
  Object object_value_;
};

class JsonParser {
 public:
  explicit JsonParser(std::string_view source) : source_(source), position_(0) {}

  JsonValue Parse() {
    SkipWhitespace();
    JsonValue root = ParseValue();
    SkipWhitespace();
    if (!IsAtEnd()) {
      throw BuildError("Unexpected trailing characters.");
    }
    return root;
  }

 private:
  JsonValue ParseValue() {
    if (IsAtEnd()) {
      throw BuildError("Unexpected end of JSON input.");
    }

    const char current = source_[position_];
    if (current == '{') {
      return ParseObject();
    }
    if (current == '[') {
      return ParseArray();
    }
    if (current == '"') {
      return JsonValue(ParseString());
    }
    if (current == 't') {
      ExpectLiteral("true");
      return JsonValue(true);
    }
    if (current == 'f') {
      ExpectLiteral("false");
      return JsonValue(false);
    }
    if (current == 'n') {
      ExpectLiteral("null");
      return JsonValue();
    }
    if (current == '-' || IsDigit(current)) {
      return JsonValue(ParseNumber());
    }

    throw BuildError("Unsupported JSON token.");
  }

  JsonValue ParseObject() {
    Consume('{');
    JsonValue::Object object;

    SkipWhitespace();
    if (TryConsume('}')) {
      return JsonValue(std::move(object));
    }

    while (true) {
      SkipWhitespace();
      if (Peek() != '"') {
        throw BuildError("Object key must be a string.");
      }
      std::string key = ParseString();
      SkipWhitespace();
      Consume(':');
      SkipWhitespace();
      object[key] = ParseValue();
      SkipWhitespace();
      if (TryConsume('}')) {
        break;
      }
      Consume(',');
    }

    return JsonValue(std::move(object));
  }

  JsonValue ParseArray() {
    Consume('[');
    JsonValue::Array array;

    SkipWhitespace();
    if (TryConsume(']')) {
      return JsonValue(std::move(array));
    }

    while (true) {
      SkipWhitespace();
      array.push_back(ParseValue());
      SkipWhitespace();
      if (TryConsume(']')) {
        break;
      }
      Consume(',');
    }

    return JsonValue(std::move(array));
  }

  std::string ParseString() {
    Consume('"');
    std::string result;

    while (!IsAtEnd()) {
      const char current = source_[position_++];
      if (current == '"') {
        return result;
      }
      if (current == '\\') {
        if (IsAtEnd()) {
          throw BuildError("Incomplete escape sequence in string.");
        }

        const char escaped = source_[position_++];
        switch (escaped) {
          case '"':
            result.push_back('"');
            break;
          case '\\':
            result.push_back('\\');
            break;
          case '/':
            result.push_back('/');
            break;
          case 'b':
            result.push_back('\b');
            break;
          case 'f':
            result.push_back('\f');
            break;
          case 'n':
            result.push_back('\n');
            break;
          case 'r':
            result.push_back('\r');
            break;
          case 't':
            result.push_back('\t');
            break;
          case 'u':
            AppendUtf8(ParseUnicodeCodePoint(), &result);
            break;
          default:
            throw BuildError("Unsupported escape sequence in string.");
        }
        continue;
      }

      result.push_back(current);
    }

    throw BuildError("Unterminated string.");
  }

  double ParseNumber() {
    const std::size_t start = position_;

    if (Peek() == '-') {
      ++position_;
    }

    if (IsAtEnd()) {
      throw BuildError("Incomplete number.");
    }

    if (Peek() == '0') {
      ++position_;
    } else {
      ConsumeDigits();
    }

    if (!IsAtEnd() && Peek() == '.') {
      ++position_;
      ConsumeDigits();
    }

    if (!IsAtEnd() && (Peek() == 'e' || Peek() == 'E')) {
      ++position_;
      if (!IsAtEnd() && (Peek() == '+' || Peek() == '-')) {
        ++position_;
      }
      ConsumeDigits();
    }

    return std::stod(std::string(source_.substr(start, position_ - start)));
  }

  void ConsumeDigits() {
    if (IsAtEnd() || !IsDigit(Peek())) {
      throw BuildError("Expected a digit.");
    }
    while (!IsAtEnd() && IsDigit(Peek())) {
      ++position_;
    }
  }

  void ExpectLiteral(std::string_view literal) {
    if (source_.substr(position_, literal.size()) != literal) {
      throw BuildError("Unexpected literal token.");
    }
    position_ += literal.size();
  }

  void Consume(char expected) {
    if (IsAtEnd() || source_[position_] != expected) {
      throw BuildError(std::string("Expected '") + expected + "'.");
    }
    ++position_;
  }

  bool TryConsume(char expected) {
    if (!IsAtEnd() && source_[position_] == expected) {
      ++position_;
      return true;
    }
    return false;
  }

  void SkipWhitespace() {
    while (!IsAtEnd()) {
      const char current = source_[position_];
      if (current != ' ' && current != '\n' && current != '\r' && current != '\t') {
        break;
      }
      ++position_;
    }
  }

  char Peek() const { return source_[position_]; }

  bool IsAtEnd() const { return position_ >= source_.size(); }

  static bool IsDigit(char value) { return value >= '0' && value <= '9'; }

  std::uint32_t ParseUnicodeCodePoint() {
    if (position_ + 4 > source_.size()) {
      throw BuildError("Incomplete unicode escape sequence.");
    }

    std::uint32_t code_point = 0;
    for (int index = 0; index < 4; ++index) {
      code_point <<= 4;
      code_point += HexToInt(source_[position_ + index]);
    }
    position_ += 4;
    return code_point;
  }

  static std::uint32_t HexToInt(char value) {
    if (value >= '0' && value <= '9') {
      return static_cast<std::uint32_t>(value - '0');
    }
    if (value >= 'a' && value <= 'f') {
      return static_cast<std::uint32_t>(10 + value - 'a');
    }
    if (value >= 'A' && value <= 'F') {
      return static_cast<std::uint32_t>(10 + value - 'A');
    }
    throw std::runtime_error("Invalid hex digit in unicode escape.");
  }

  static void AppendUtf8(std::uint32_t code_point, std::string* output) {
    if (code_point <= 0x7F) {
      output->push_back(static_cast<char>(code_point));
      return;
    }
    if (code_point <= 0x7FF) {
      output->push_back(static_cast<char>(0xC0 | ((code_point >> 6) & 0x1F)));
      output->push_back(static_cast<char>(0x80 | (code_point & 0x3F)));
      return;
    }
    if (code_point <= 0xFFFF) {
      output->push_back(static_cast<char>(0xE0 | ((code_point >> 12) & 0x0F)));
      output->push_back(static_cast<char>(0x80 | ((code_point >> 6) & 0x3F)));
      output->push_back(static_cast<char>(0x80 | (code_point & 0x3F)));
      return;
    }
    output->push_back(static_cast<char>(0xF0 | ((code_point >> 18) & 0x07)));
    output->push_back(static_cast<char>(0x80 | ((code_point >> 12) & 0x3F)));
    output->push_back(static_cast<char>(0x80 | ((code_point >> 6) & 0x3F)));
    output->push_back(static_cast<char>(0x80 | (code_point & 0x3F)));
  }

  std::runtime_error BuildError(const std::string& message) const {
    std::ostringstream stream;
    stream << message << " (offset " << position_ << ")";
    return std::runtime_error(stream.str());
  }

  std::string_view source_;
  std::size_t position_;
};
#endif  // #if 0 — old JsonValue/JsonParser

std::string FormatNumber(double value) {
  std::ostringstream stream;
  stream << std::setprecision(15) << value;
  return stream.str();
}

std::string CompactJson(const JsonValue& value) {
  if (value.is_null()) {
    return "null";
  }
  if (value.is_bool()) {
    return value.as_bool() ? "true" : "false";
  }
  if (value.is_number()) {
    return FormatNumber(value.as_number());
  }
  if (value.is_string()) {
    return value.as_string();
  }
  if (value.is_array()) {
    std::ostringstream stream;
    stream << '[';
    bool first = true;
    for (const auto& item : value.as_array()) {
      if (!first) {
        stream << ',';
      }
      first = false;
      stream << CompactJson(item);
    }
    stream << ']';
    return stream.str();
  }

  std::ostringstream stream;
  stream << '{';
  bool first = true;
  for (const auto& entry : value.as_object()) {
    if (!first) {
      stream << ',';
    }
    first = false;
    stream << entry.first << ':' << CompactJson(entry.second);
  }
  stream << '}';
  return stream.str();
}

const JsonValue& RequireObject(const JsonValue& value, const std::string& context) {
  if (!value.is_object()) {
    throw std::runtime_error(context + " must be a JSON object.");
  }
  return value;
}

const JsonValue& RequireArray(const JsonValue& value, const std::string& context) {
  if (!value.is_array()) {
    throw std::runtime_error(context + " must be a JSON array.");
  }
  return value;
}

const JsonValue& RequireField(const JsonValue::Object& object,
                              const std::string& key,
                              const std::string& context) {
  JsonValue::Object::const_iterator iter = object.find(key);
  if (iter == object.end()) {
    throw std::runtime_error(context + " is missing required field '" + key + "'.");
  }
  return iter->second;
}

const JsonValue* FindField(const JsonValue::Object& object, const std::string& key) {
  JsonValue::Object::const_iterator iter = object.find(key);
  if (iter == object.end()) {
    return nullptr;
  }
  return &iter->second;
}

std::string RequireString(const JsonValue& value, const std::string& context) {
  if (!value.is_string()) {
    throw std::runtime_error(context + " must be a string.");
  }
  return value.as_string();
}

double RequireNumber(const JsonValue& value, const std::string& context) {
  if (!value.is_number()) {
    throw std::runtime_error(context + " must be a number.");
  }
  return value.as_number();
}

bool RequireBool(const JsonValue& value, const std::string& context) {
  if (!value.is_bool()) {
    throw std::runtime_error(context + " must be a boolean.");
  }
  return value.as_bool();
}

std::uint32_t RequireUInt32(const JsonValue& value, const std::string& context) {
  double number = RequireNumber(value, context);
  if (number < 0.0 || std::fabs(number - std::round(number)) > 1e-9) {
    throw std::runtime_error(context + " must be a non-negative integer.");
  }
  return static_cast<std::uint32_t>(std::llround(number));
}

Position3d ParsePosition(const JsonValue& value, const std::string& context) {
  const JsonValue::Array& array = RequireArray(value, context).as_array();
  if (array.size() != 3) {
    throw std::runtime_error(context + " must contain exactly 3 coordinates.");
  }

  Position3d position;
  position.x = RequireNumber(array[0], context + "[0]");
  position.y = RequireNumber(array[1], context + "[1]");
  position.z = RequireNumber(array[2], context + "[2]");
  return position;
}

std::string ParameterValueFromJson(const JsonValue& value) {
  if (value.is_string()) {
    return value.as_string();
  }
  if (value.is_number()) {
    return FormatNumber(value.as_number());
  }
  if (value.is_bool()) {
    return value.as_bool() ? "true" : "false";
  }
  if (value.is_null()) {
    return "null";
  }
  return CompactJson(value);
}

std::vector<KeyValueParameter> CollectParameters(const JsonValue::Object& object,
                                                 const std::vector<std::string>& excluded_keys) {
  std::vector<KeyValueParameter> parameters;
  for (const auto& entry : object) {
    bool skip = false;
    for (const auto& excluded_key : excluded_keys) {
      if (entry.first == excluded_key) {
        skip = true;
        break;
      }
    }
    if (skip) {
      continue;
    }
    parameters.push_back({entry.first, ParameterValueFromJson(entry.second)});
  }
  return parameters;
}

SchedulerType ParseSchedulerType(const std::string& value) {
  if (value == "virtual") {
    return SchedulerType::kVirtual;
  }
  if (value == "realtime") {
    return SchedulerType::kRealtime;
  }
  throw std::runtime_error("Unsupported scheduler type: " + value);
}

NodeRoleType ParseNodeRoleType(const std::string& value) {
  if (value == "sink") {
    return NodeRoleType::kSink;
  }
  if (value == "sensor") {
    return NodeRoleType::kSensor;
  }
  if (value == "hil") {
    return NodeRoleType::kHil;
  }
  if (value == "relay") {
    return NodeRoleType::kRelay;
  }
  if (value == "anchor") {
    return NodeRoleType::kAnchor;
  }
  throw std::runtime_error("Unsupported node role type: " + value);
}

TransmissionType ParseTransmissionType(const std::string& value) {
  if (value == "simple") {
    return TransmissionType::kSimple;
  }
  if (value == "bellhop") {
    return TransmissionType::kBellhop;
  }
  if (value == "ssp_ray") {
    return TransmissionType::kSspRay;
  }
  throw std::runtime_error("Unsupported transmission type: " + value);
}

MeasurementType ParseMeasurementType(const std::string& value) {
  if (value == "first_arrival_delay") {
    return MeasurementType::kFirstArrivalDelay;
  }
  if (value == "multipath_profile") {
    return MeasurementType::kMultipathProfile;
  }
  if (value == "received_level") {
    return MeasurementType::kReceivedLevel;
  }
  if (value == "pseudo_range") {
    return MeasurementType::kPseudoRange;
  }
  throw std::runtime_error("Unsupported measurement output type: " + value);
}

SimulationSettings ParseSimulationSettings(const JsonValue& value) {
  const JsonValue::Object& object = RequireObject(value, "simulation").as_object();
  SimulationSettings settings;
  settings.duration_seconds = RequireNumber(RequireField(object, "duration", "simulation"),
                                            "simulation.duration");
  settings.scheduler = ParseSchedulerType(RequireString(RequireField(object, "scheduler", "simulation"),
                                                        "simulation.scheduler"));
  settings.seed = RequireUInt32(RequireField(object, "seed", "simulation"),
                                "simulation.seed");

  const JsonValue* time_step = FindField(object, "time_step_ms");
  if (time_step != nullptr) {
    settings.time_step_ms = RequireNumber(*time_step, "simulation.time_step_ms");
  }
  return settings;
}

ScenarioMetadata ParseScenarioMetadata(const JsonValue& value) {
  const JsonValue::Object& object = RequireObject(value, "scenario_metadata").as_object();
  ScenarioMetadata metadata;
  metadata.scenario_id = RequireString(RequireField(object, "scenario_id", "scenario_metadata"),
                                       "scenario_metadata.scenario_id");
  metadata.name = RequireString(RequireField(object, "name", "scenario_metadata"),
                                "scenario_metadata.name");
  metadata.version = RequireString(RequireField(object, "version", "scenario_metadata"),
                                   "scenario_metadata.version");

  const JsonValue* project_tags = FindField(object, "project_tags");
  if (project_tags != nullptr) {
    for (const auto& item : RequireArray(*project_tags, "scenario_metadata.project_tags").as_array()) {
      metadata.project_tags.push_back(RequireString(item, "scenario_metadata.project_tags[]"));
    }
  }

  const JsonValue* description = FindField(object, "description");
  if (description != nullptr) {
    metadata.description = RequireString(*description, "scenario_metadata.description");
  }
  return metadata;
}

MobilityConfig ParseMobilityConfig(const JsonValue& value) {
  const JsonValue::Object& object = RequireObject(value, "nodes[].mobility").as_object();
  MobilityConfig config;
  config.model = RequireString(RequireField(object, "model", "nodes[].mobility"),
                               "nodes[].mobility.model");
  config.parameters = CollectParameters(object, {"model"});
  return config;
}

ApplicationConfig ParseApplicationConfig(const JsonValue& value) {
  const JsonValue::Object& object = RequireObject(value, "nodes[].application").as_object();
  ApplicationConfig config;
  config.type = RequireString(RequireField(object, "type", "nodes[].application"),
                              "nodes[].application.type");
  config.parameters = CollectParameters(object, {"type"});
  return config;
}

MacProtocolType ParseMacProtocolType(const std::string& value) {
  if (value == "aloha") return MacProtocolType::kAloha;
  if (value == "csma") return MacProtocolType::kCsma;
  if (value == "tdma") return MacProtocolType::kTdma;
  if (value == "polling") return MacProtocolType::kPolling;
  if (value == "external_schedule" || value == "frame_schedule") {
    return MacProtocolType::kExternalSchedule;
  }
  if (value == "no_mac") return MacProtocolType::kNoMac;
  throw std::runtime_error("Unsupported MAC protocol type: " + value);
}

RoutingProtocolType ParseRoutingProtocolType(const std::string& value) {
  if (value == "static") return RoutingProtocolType::kStatic;
  if (value == "flooding") return RoutingProtocolType::kFlooding;
  if (value == "aodv") return RoutingProtocolType::kAodv;
  if (value == "olsr") return RoutingProtocolType::kOlsr;
  return RoutingProtocolType::kStatic;  // 默认静态路由
}

MacConfig ParseMacConfig(const JsonValue& value) {
  const JsonValue::Object& object = RequireObject(value, "nodes[].mac").as_object();
  MacConfig config;
  config.protocol = ParseMacProtocolType(
      RequireString(RequireField(object, "protocol", "nodes[].mac"),
                    "nodes[].mac.protocol"));
  config.parameters = CollectParameters(object, {"protocol"});
  return config;
}

RoutingConfig ParseRoutingConfig(const JsonValue& value) {
  const JsonValue::Object& object = RequireObject(value, "nodes[].routing").as_object();
  RoutingConfig config;
  config.protocol = ParseRoutingProtocolType(
      RequireString(RequireField(object, "protocol", "nodes[].routing"),
                    "nodes[].routing.protocol"));
  config.parameters = CollectParameters(object, {"protocol"});
  return config;
}

BridgeConfig ParseBridgeConfig(const JsonValue& value) {
  const JsonValue::Object& object = RequireObject(value, "nodes[].bridge").as_object();
  BridgeConfig config;
  config.type = RequireString(RequireField(object, "type", "nodes[].bridge"),
                              "nodes[].bridge.type");
  config.parameters = CollectParameters(object, {"type"});
  return config;
}

NodeConfig ParseNodeConfig(const JsonValue& value) {
  const JsonValue::Object& object = RequireObject(value, "nodes[]").as_object();
  NodeConfig config;
  config.id = RequireUInt32(RequireField(object, "id", "nodes[]"), "nodes[].id");
  config.role = ParseNodeRoleType(RequireString(RequireField(object, "role", "nodes[]"), "nodes[].role"));
  config.position = ParsePosition(RequireField(object, "position", "nodes[]"), "nodes[].position");
  const JsonValue* communication_range = FindField(object, "communication_range_m");
  if (communication_range != nullptr) {
    config.communication_range_m = RequireNumber(*communication_range, "nodes[].communication_range_m");
  }
  config.mobility = ParseMobilityConfig(RequireField(object, "mobility", "nodes[]"));

  const JsonValue* application = FindField(object, "application");
  if (application != nullptr) {
    config.application = ParseApplicationConfig(*application);
  }
  const JsonValue* mac = FindField(object, "mac");
  if (mac != nullptr) {
    config.mac = ParseMacConfig(*mac);
  }
  const JsonValue* routing = FindField(object, "routing");
  if (routing != nullptr) {
    config.routing = ParseRoutingConfig(*routing);
  }
  const JsonValue* bridge = FindField(object, "bridge");
  if (bridge != nullptr) {
    config.bridge = ParseBridgeConfig(*bridge);
  }
  return config;
}

TopologyConfig ParseTopologyConfig(const JsonValue& value) {
  const JsonValue::Object& object = RequireObject(value, "topology").as_object();
  TopologyConfig config;
  config.deployment_type = RequireString(RequireField(object, "deployment_type", "topology"),
                                         "topology.deployment_type");
  config.logical_type = RequireString(RequireField(object, "logical_type", "topology"),
                                      "topology.logical_type");

  const JsonValue* center = FindField(object, "center");
  if (center != nullptr) {
    config.center = RequireUInt32(*center, "topology.center");
  }

  const JsonValue* pairs = FindField(object, "pairs");
  if (pairs != nullptr) {
    for (const auto& pair_value : RequireArray(*pairs, "topology.pairs").as_array()) {
      const JsonValue::Array& pair_array = RequireArray(pair_value, "topology.pairs[]").as_array();
      if (pair_array.size() != 2) {
        throw std::runtime_error("topology.pairs[] must contain exactly two node ids.");
      }
      config.pairs.push_back({RequireUInt32(pair_array[0], "topology.pairs[][0]"),
                              RequireUInt32(pair_array[1], "topology.pairs[][1]")});
    }
  }
  return config;
}

EnvironmentConfig ParseEnvironmentConfig(const JsonValue& value) {
  const JsonValue::Object& object = RequireObject(value, "environment").as_object();
  EnvironmentConfig config;

  const JsonValue* sound_speed_profile = FindField(object, "sound_speed_profile");
  if (sound_speed_profile != nullptr) {
    config.sound_speed_profile_path =
        RequireString(*sound_speed_profile, "environment.sound_speed_profile");
  }

  const JsonValue* boundary = FindField(object, "boundary");
  if (boundary != nullptr) {
    const JsonValue::Object& boundary_object =
        RequireObject(*boundary, "environment.boundary").as_object();
    const JsonValue* surface = FindField(boundary_object, "surface");
    if (surface != nullptr) {
      config.boundary.surface = RequireString(*surface, "environment.boundary.surface");
    }
    const JsonValue* bottom = FindField(boundary_object, "bottom");
    if (bottom != nullptr) {
      config.boundary.bottom = RequireString(*bottom, "environment.boundary.bottom");
    }
  }

  return config;
}

NoiseConfig ParseNoiseConfig(const JsonValue& value) {
  const JsonValue::Object& object = RequireObject(value, "noise").as_object();
  const JsonValue::Array& composition =
      RequireArray(RequireField(object, "composition", "noise"), "noise.composition").as_array();

  NoiseConfig config;
  for (const auto& component_value : composition) {
    const JsonValue::Object& component_object =
        RequireObject(component_value, "noise.composition[]").as_object();
    NoiseComponentConfig component;
    component.type = RequireString(RequireField(component_object, "type", "noise.composition[]"),
                                   "noise.composition[].type");
    component.parameters = CollectParameters(component_object, {"type"});
    config.components.push_back(std::move(component));
  }
  return config;
}

TransmissionConfig ParseTransmissionConfig(const JsonValue& value) {
  const JsonValue::Object& object = RequireObject(value, "transmission").as_object();
  TransmissionConfig config;
  config.type = ParseTransmissionType(RequireString(RequireField(object, "type", "transmission"),
                                                    "transmission.type"));
  const JsonValue* params = FindField(object, "params");
  if (params != nullptr) {
    const JsonValue::Object& parameter_object =
        RequireObject(*params, "transmission.params").as_object();
    config.parameters = CollectParameters(parameter_object, {});
  }
  return config;
}

std::string ParseMeasurementEngineName(const JsonValue& value) {
  const std::string engine_name = RequireString(value, "measurement.engine_name");
  if (engine_name != "default_measurement_engine" &&
      engine_name != "adaptive_ranging_engine") {
    throw std::runtime_error(
        "measurement.engine_name must be one of: default_measurement_engine, "
        "adaptive_ranging_engine.");
  }
  return engine_name;
}

MeasurementConfig ParseMeasurementConfig(const JsonValue& value) {
  const JsonValue::Object& object = RequireObject(value, "measurement").as_object();
  const JsonValue::Array& outputs =
      RequireArray(RequireField(object, "outputs", "measurement"), "measurement.outputs").as_array();

  MeasurementConfig config;
  const JsonValue* engine_name = FindField(object, "engine_name");
  if (engine_name != nullptr) {
    config.engine_name = ParseMeasurementEngineName(*engine_name);
  }
  for (const auto& output : outputs) {
    config.outputs.push_back(ParseMeasurementType(RequireString(output, "measurement.outputs[]")));
  }

  const JsonValue* noise_std = FindField(object, "noise_std");
  if (noise_std != nullptr) {
    config.noise_std = RequireNumber(*noise_std, "measurement.noise_std");
  }

  const JsonValue* dr_noise_std = FindField(object, "dr_noise_std");
  if (dr_noise_std != nullptr) {
    config.dr_noise_std = RequireNumber(*dr_noise_std, "measurement.dr_noise_std");
  }

  const JsonValue* nlos_bias_floor = FindField(object, "nlos_bias_floor_m");
  if (nlos_bias_floor != nullptr) {
    config.nlos_bias_floor_m = RequireNumber(*nlos_bias_floor, "measurement.nlos_bias_floor_m");
  }

  const JsonValue* nlos_bias_scale = FindField(object, "nlos_bias_scale_m");
  if (nlos_bias_scale != nullptr) {
    config.nlos_bias_scale_m = RequireNumber(*nlos_bias_scale, "measurement.nlos_bias_scale_m");
  }

  return config;
}

HilBridgeConfig ParseHilBridgeConfig(const JsonValue& value) {
  const JsonValue::Object& object = RequireObject(value, "hil_bridge").as_object();
  HilBridgeConfig config;
  config.parameters = CollectParameters(object, {});
  return config;
}

OutputConfig ParseOutputConfig(const JsonValue& value) {
  const JsonValue::Object& object = RequireObject(value, "output").as_object();
  OutputConfig config;

  const JsonValue* trace = FindField(object, "trace");
  if (trace != nullptr) {
    config.trace_format = RequireString(*trace, "output.trace");
  }
  const JsonValue* stats_file = FindField(object, "stats_file");
  if (stats_file != nullptr) {
    config.stats_file_path = RequireString(*stats_file, "output.stats_file");
  }
  const JsonValue* archive_experiment = FindField(object, "archive_experiment");
  if (archive_experiment != nullptr) {
    config.archive_experiment = RequireBool(*archive_experiment, "output.archive_experiment");
  }
  return config;
}

UiConfig ParseUiConfig(const JsonValue& value) {
  const JsonValue::Object& object = RequireObject(value, "ui").as_object();
  UiConfig config;

  const JsonValue* theme = FindField(object, "theme");
  if (theme != nullptr) {
    config.theme = RequireString(*theme, "ui.theme");
  }
  const JsonValue* enable_3d_view = FindField(object, "enable_3d_view");
  if (enable_3d_view != nullptr) {
    config.enable_3d_view = RequireBool(*enable_3d_view, "ui.enable_3d_view");
  }
  const JsonValue* default_dashboard = FindField(object, "default_dashboard");
  if (default_dashboard != nullptr) {
    config.default_dashboard = RequireString(*default_dashboard, "ui.default_dashboard");
  }
  return config;
}

SceneConfig ParseSceneConfigDocument(const std::string& raw_json) {
  JsonValue root = JsonParser(raw_json).Parse();
  const JsonValue::Object& root_object = RequireObject(root, "root").as_object();

  SceneConfig config;
  config.simulation = ParseSimulationSettings(RequireField(root_object, "simulation", "root"));
  config.metadata = ParseScenarioMetadata(RequireField(root_object, "scenario_metadata", "root"));

  const JsonValue::Array& node_values =
      RequireArray(RequireField(root_object, "nodes", "root"), "nodes").as_array();
  if (node_values.empty()) {
    throw std::runtime_error("nodes must contain at least one node.");
  }
  for (const auto& node_value : node_values) {
    config.nodes.push_back(ParseNodeConfig(node_value));
  }

  config.topology = ParseTopologyConfig(RequireField(root_object, "topology", "root"));
  config.environment = ParseEnvironmentConfig(RequireField(root_object, "environment", "root"));
  config.noise = ParseNoiseConfig(RequireField(root_object, "noise", "root"));
  config.transmission = ParseTransmissionConfig(RequireField(root_object, "transmission", "root"));
  config.measurement = ParseMeasurementConfig(RequireField(root_object, "measurement", "root"));

  const JsonValue* hil_bridge = FindField(root_object, "hil_bridge");
  if (hil_bridge != nullptr) {
    config.hil_bridge = ParseHilBridgeConfig(*hil_bridge);
  }

  config.output = ParseOutputConfig(RequireField(root_object, "output", "root"));
  config.ui = ParseUiConfig(RequireField(root_object, "ui", "root"));
  return config;
}

std::string ReadTextFile(const std::string& path) {
  std::ifstream input(path);
  if (!input.is_open()) {
    throw std::runtime_error("Unable to open scene file: " + path);
  }
  std::ostringstream buffer;
  buffer << input.rdbuf();
  return buffer.str();
}

}  // namespace detail

ConfigLoader::ConfigLoader(std::string schema_path)
    : schema_path_(std::move(schema_path)) {}

const std::string& ConfigLoader::schema_path() const { return schema_path_; }

SceneConfig ConfigLoader::LoadFromFile(const std::string& scene_path) const {
  const std::string raw_json = detail::ReadTextFile(scene_path);

  std::string error_message;
  if (!ValidateDocument(raw_json, &error_message)) {
    throw std::runtime_error("ConfigLoader validation failed for " + scene_path +
                             ": " + error_message);
  }

  return detail::ParseSceneConfigDocument(raw_json);
}

bool ConfigLoader::ValidateDocument(const std::string& raw_json,
                                    std::string* error_message) const {
  if (raw_json.empty()) {
    if (error_message != nullptr) {
      *error_message = "Input JSON document is empty.";
    }
    return false;
  }

  try {
    static_cast<void>(detail::ParseSceneConfigDocument(raw_json));
  } catch (const std::exception& error) {
    if (error_message != nullptr) {
      *error_message =
          "Scene document does not satisfy the current structural subset of " +
          schema_path_ + ": " + error.what();
    }
    return false;
  }

  if (error_message != nullptr) {
    error_message->clear();
  }
  return true;
}

}  // namespace ns3_factory
