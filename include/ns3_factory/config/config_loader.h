#pragma once

#include <string>

#include "ns3_factory/config/scene_config.h"

namespace ns3_factory {

// ConfigLoader 是“场景文件世界”和“程序对象世界”之间的入口。
// 它后续将承担两层职责：
// 1. 校验输入 JSON 是否满足 schema。
// 2. 把 JSON 映射为 SceneConfig。
// 建议你学习时先把这两个职责分开理解，不要混在一起实现。
// 相关文件：
// - schemas/scene.schema.json
// - include/ns3_factory/config/scene_config.h
// - src/config/config_loader.cpp

class ConfigLoader {
 public:
  explicit ConfigLoader(std::string schema_path);

  const std::string& schema_path() const;

  // 用法：读取一个场景文件并返回统一的 SceneConfig 对象。
  // 典型调用方：场景仓库、启动入口、后续图形界面。
  SceneConfig LoadFromFile(const std::string& scene_path) const;

  // 用法：在真正映射对象前，先给出输入文档的基础合法性判断。
  // 这一步完成后，后续可以在 UI 中优先给出更友好的配置报错信息。
  bool ValidateDocument(const std::string& raw_json,
                        std::string* error_message = nullptr) const;

 private:
  std::string schema_path_;
};

}  // namespace ns3_factory
