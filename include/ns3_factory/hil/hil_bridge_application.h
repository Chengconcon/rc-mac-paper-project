#pragma once

#include <cstdint>
#include <string>
#include <vector>

namespace ns3_factory {

struct HilMessage {
  std::vector<std::uint8_t> payload;
  std::uint64_t sequence_number = 0;
  double timestamp_seconds = 0.0;
};

class HilBridgeApplication {
 public:
  virtual ~HilBridgeApplication() = default;

  virtual std::string name() const = 0;
  virtual void Start() = 0;
  virtual void Stop() = 0;
  virtual void Send(const HilMessage& message) = 0;
};

}  // namespace ns3_factory
