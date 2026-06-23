#pragma once

// json_parser.h — 轻量级 JSON 解析器（header-only）
// 从 config_loader.cpp 提取而来，供多个模块复用。

#include <cstddef>
#include <cstdint>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace ns3_factory {
namespace json {

class Value {
 public:
  using Array = std::vector<Value>;
  using Object = std::map<std::string, Value>;

  enum class Type {
    kNull,
    kBool,
    kNumber,
    kString,
    kArray,
    kObject,
  };

  Value() : type_(Type::kNull), bool_value_(false), number_value_(0.0) {}
  explicit Value(bool value)
      : type_(Type::kBool), bool_value_(value), number_value_(0.0) {}
  explicit Value(double value)
      : type_(Type::kNumber), bool_value_(false), number_value_(value) {}
  explicit Value(std::string value)
      : type_(Type::kString),
        bool_value_(false),
        number_value_(0.0),
        string_value_(std::move(value)) {}
  explicit Value(Array value)
      : type_(Type::kArray),
        bool_value_(false),
        number_value_(0.0),
        array_value_(std::move(value)) {}
  explicit Value(Object value)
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
    if (!is_bool()) throw std::runtime_error("JSON value is not a boolean.");
    return bool_value_;
  }
  double as_number() const {
    if (!is_number()) throw std::runtime_error("JSON value is not a number.");
    return number_value_;
  }
  const std::string& as_string() const {
    if (!is_string()) throw std::runtime_error("JSON value is not a string.");
    return string_value_;
  }
  const Array& as_array() const {
    if (!is_array()) throw std::runtime_error("JSON value is not an array.");
    return array_value_;
  }
  const Object& as_object() const {
    if (!is_object()) throw std::runtime_error("JSON value is not an object.");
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

class Parser {
 public:
  explicit Parser(std::string_view source) : source_(source), position_(0) {}

  Value Parse() {
    SkipWhitespace();
    Value root = ParseValue();
    SkipWhitespace();
    if (!IsAtEnd()) {
      throw BuildError("Unexpected trailing characters.");
    }
    return root;
  }

 private:
  Value ParseValue() {
    if (IsAtEnd()) throw BuildError("Unexpected end of JSON input.");
    const char current = source_[position_];
    if (current == '{') return ParseObject();
    if (current == '[') return ParseArray();
    if (current == '"') return Value(ParseString());
    if (current == 't') { ExpectLiteral("true");  return Value(true); }
    if (current == 'f') { ExpectLiteral("false"); return Value(false); }
    if (current == 'n') { ExpectLiteral("null");  return Value(); }
    if (current == '-' || IsDigit(current)) return Value(ParseNumber());
    throw BuildError("Unsupported JSON token.");
  }

  Value ParseObject() {
    Consume('{');
    Value::Object object;
    SkipWhitespace();
    if (TryConsume('}')) return Value(std::move(object));
    while (true) {
      SkipWhitespace();
      if (Peek() != '"') throw BuildError("Object key must be a string.");
      std::string key = ParseString();
      SkipWhitespace();
      Consume(':');
      SkipWhitespace();
      object[key] = ParseValue();
      SkipWhitespace();
      if (TryConsume('}')) break;
      Consume(',');
    }
    return Value(std::move(object));
  }

  Value ParseArray() {
    Consume('[');
    Value::Array array;
    SkipWhitespace();
    if (TryConsume(']')) return Value(std::move(array));
    while (true) {
      SkipWhitespace();
      array.push_back(ParseValue());
      SkipWhitespace();
      if (TryConsume(']')) break;
      Consume(',');
    }
    return Value(std::move(array));
  }

  std::string ParseString() {
    Consume('"');
    std::string result;
    while (!IsAtEnd()) {
      const char current = source_[position_++];
      if (current == '"') return result;
      if (current == '\\') {
        if (IsAtEnd()) throw BuildError("Incomplete escape sequence.");
        const char escaped = source_[position_++];
        switch (escaped) {
          case '"':  result.push_back('"');  break;
          case '\\': result.push_back('\\'); break;
          case '/':  result.push_back('/');  break;
          case 'b':  result.push_back('\b'); break;
          case 'f':  result.push_back('\f'); break;
          case 'n':  result.push_back('\n'); break;
          case 'r':  result.push_back('\r'); break;
          case 't':  result.push_back('\t'); break;
          case 'u':  AppendUtf8(ParseUnicodeCodePoint(), &result); break;
          default:   throw BuildError("Unsupported escape sequence.");
        }
        continue;
      }
      result.push_back(current);
    }
    throw BuildError("Unterminated string.");
  }

  double ParseNumber() {
    const std::size_t start = position_;
    if (Peek() == '-') ++position_;
    if (IsAtEnd()) throw BuildError("Incomplete number.");
    if (Peek() == '0') { ++position_; } else { ConsumeDigits(); }
    if (!IsAtEnd() && Peek() == '.') { ++position_; ConsumeDigits(); }
    if (!IsAtEnd() && (Peek() == 'e' || Peek() == 'E')) {
      ++position_;
      if (!IsAtEnd() && (Peek() == '+' || Peek() == '-')) ++position_;
      ConsumeDigits();
    }
    return std::stod(std::string(source_.substr(start, position_ - start)));
  }

  void ConsumeDigits() {
    if (IsAtEnd() || !IsDigit(Peek())) throw BuildError("Expected a digit.");
    while (!IsAtEnd() && IsDigit(Peek())) ++position_;
  }
  void ExpectLiteral(std::string_view literal) {
    if (source_.substr(position_, literal.size()) != literal)
      throw BuildError("Unexpected literal token.");
    position_ += literal.size();
  }
  void Consume(char expected) {
    if (IsAtEnd() || source_[position_] != expected)
      throw BuildError(std::string("Expected '") + expected + "'.");
    ++position_;
  }
  bool TryConsume(char expected) {
    if (!IsAtEnd() && source_[position_] == expected) { ++position_; return true; }
    return false;
  }
  void SkipWhitespace() {
    while (!IsAtEnd()) {
      char c = source_[position_];
      if (c != ' ' && c != '\n' && c != '\r' && c != '\t') break;
      ++position_;
    }
  }
  char Peek() const { return source_[position_]; }
  bool IsAtEnd() const { return position_ >= source_.size(); }
  static bool IsDigit(char v) { return v >= '0' && v <= '9'; }

  std::uint32_t ParseUnicodeCodePoint() {
    if (position_ + 4 > source_.size())
      throw BuildError("Incomplete unicode escape sequence.");
    std::uint32_t cp = 0;
    for (int i = 0; i < 4; ++i) {
      cp <<= 4;
      cp += HexToInt(source_[position_ + i]);
    }
    position_ += 4;
    return cp;
  }
  static std::uint32_t HexToInt(char v) {
    if (v >= '0' && v <= '9') return static_cast<std::uint32_t>(v - '0');
    if (v >= 'a' && v <= 'f') return static_cast<std::uint32_t>(10 + v - 'a');
    if (v >= 'A' && v <= 'F') return static_cast<std::uint32_t>(10 + v - 'A');
    throw std::runtime_error("Invalid hex digit in unicode escape.");
  }
  static void AppendUtf8(std::uint32_t cp, std::string* out) {
    if (cp <= 0x7F) { out->push_back(static_cast<char>(cp)); return; }
    if (cp <= 0x7FF) {
      out->push_back(static_cast<char>(0xC0 | ((cp >> 6) & 0x1F)));
      out->push_back(static_cast<char>(0x80 | (cp & 0x3F)));
      return;
    }
    if (cp <= 0xFFFF) {
      out->push_back(static_cast<char>(0xE0 | ((cp >> 12) & 0x0F)));
      out->push_back(static_cast<char>(0x80 | ((cp >> 6) & 0x3F)));
      out->push_back(static_cast<char>(0x80 | (cp & 0x3F)));
      return;
    }
    out->push_back(static_cast<char>(0xF0 | ((cp >> 18) & 0x07)));
    out->push_back(static_cast<char>(0x80 | ((cp >> 12) & 0x3F)));
    out->push_back(static_cast<char>(0x80 | ((cp >> 6) & 0x3F)));
    out->push_back(static_cast<char>(0x80 | (cp & 0x3F)));
  }
  std::runtime_error BuildError(const std::string& msg) const {
    std::ostringstream s;
    s << msg << " (offset " << position_ << ")";
    return std::runtime_error(s.str());
  }

  std::string_view source_;
  std::size_t position_;
};

// 便利函数：解析 JSON 字符串
inline Value ParseJson(std::string_view source) {
  return Parser(source).Parse();
}

}  // namespace json
}  // namespace ns3_factory
