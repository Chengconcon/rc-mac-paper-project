#include "ns3_factory/protocol/mac_scheduler.h"

#include <algorithm>
#include <cmath>
#include <random>
#include <string>
#include <unordered_map>

namespace ns3_factory {

namespace {

std::unordered_map<std::string, std::string> BuildParameterMap(
    const std::vector<KeyValueParameter>& parameters) {
  std::unordered_map<std::string, std::string> values;
  for (const auto& parameter : parameters) {
    values[parameter.key] = parameter.value;
  }
  return values;
}

double ParseDoubleParameter(
    const std::unordered_map<std::string, std::string>& parameters,
    const std::string& key,
    double fallback) {
  const auto iter = parameters.find(key);
  if (iter == parameters.end() || iter->second.empty()) {
    return fallback;
  }
  try {
    return std::stod(iter->second);
  } catch (...) {
    return fallback;
  }
}

double ParseDurationSeconds(
    const std::unordered_map<std::string, std::string>& parameters,
    const std::string& seconds_key,
    const std::string& milliseconds_key,
    double fallback_seconds) {
  const auto seconds_iter = parameters.find(seconds_key);
  if (seconds_iter != parameters.end()) {
    return ParseDoubleParameter(parameters, seconds_key, fallback_seconds);
  }
  const auto milliseconds_iter = parameters.find(milliseconds_key);
  if (milliseconds_iter != parameters.end()) {
    return ParseDoubleParameter(parameters, milliseconds_key, fallback_seconds * 1000.0) /
           1000.0;
  }
  return fallback_seconds;
}

double EnsureFutureTime(double candidate, double fallback) {
  return candidate > fallback ? candidate : fallback;
}

double global_channel_busy_until_seconds = 0.0;

void UpdateSharedChannelBusyUntil(double busy_until_seconds) {
  global_channel_busy_until_seconds =
      (std::max)(global_channel_busy_until_seconds, busy_until_seconds);
}

class PassiveMacScheduler : public MacScheduler {
 public:
  explicit PassiveMacScheduler(std::string name) : name_(std::move(name)) {}

  std::string name() const override { return name_; }

  MacTransmitDecision Evaluate(const MacTransmitRequest& request) override {
    return MacTransmitDecision{true, request.now_seconds, "", ""};
  }

  void OnTransmit(const MacTransmitRequest& request) override {
    last_tx_end_seconds_ = request.now_seconds + request.tx_duration_seconds;
    UpdateSharedChannelBusyUntil(last_tx_end_seconds_);
  }

 private:
  std::string name_;
  double last_tx_end_seconds_ = 0.0;
};

class AlohaScheduler : public MacScheduler {
 public:
  explicit AlohaScheduler(const NodeConfig& node)
      : rng_(node.id * 1103515245u + 12345u) {
    const auto parameters = BuildParameterMap(node.mac->parameters);
    min_backoff_seconds_ = ParseDurationSeconds(
        parameters, "backoff_min_s", "backoff_min_ms", 0.25);
    max_backoff_seconds_ = ParseDurationSeconds(
        parameters, "backoff_max_s", "backoff_max_ms", 1.0);
    max_backoff_seconds_ = (std::max)(min_backoff_seconds_, max_backoff_seconds_);
  }

  std::string name() const override { return "aloha"; }

  MacTransmitDecision Evaluate(const MacTransmitRequest& request) override {
    if (request.now_seconds + 1e-9 < next_allowed_tx_seconds_) {
      return MacTransmitDecision{
          false, next_allowed_tx_seconds_, "mac_backoff", "aloha_wait"};
    }

    if (request.ready_node_ids.size() > 1) {
      const auto winner_iter = std::min_element(
          request.ready_node_ids.begin(), request.ready_node_ids.end());
      if (winner_iter != request.ready_node_ids.end() &&
          *winner_iter != request.node_id) {
        next_allowed_tx_seconds_ = request.now_seconds + SampleBackoffSeconds();
        return MacTransmitDecision{
            false,
            next_allowed_tx_seconds_,
            "mac_backoff",
            "aloha_contention",
        };
      }
    }

    return MacTransmitDecision{true, request.now_seconds, "", ""};
  }

  void OnTransmit(const MacTransmitRequest& request) override {
    next_allowed_tx_seconds_ = request.now_seconds + request.tx_duration_seconds;
    UpdateSharedChannelBusyUntil(next_allowed_tx_seconds_);
  }

 private:
  double SampleBackoffSeconds() {
    std::uniform_real_distribution<double> distribution(
        min_backoff_seconds_, max_backoff_seconds_);
    return distribution(rng_);
  }

  double next_allowed_tx_seconds_ = 0.0;
  double min_backoff_seconds_ = 0.25;
  double max_backoff_seconds_ = 1.0;
  std::mt19937 rng_;
};

class CsmaScheduler : public MacScheduler {
 public:
  explicit CsmaScheduler(const NodeConfig& node)
      : rng_(node.id * 1664525u + 1013904223u) {
    const auto parameters = BuildParameterMap(node.mac->parameters);
    sense_window_seconds_ = ParseDurationSeconds(
        parameters, "sense_duration_s", "sense_duration_ms", 0.2);
    min_backoff_seconds_ = ParseDurationSeconds(
        parameters, "backoff_min_s", "backoff_min_ms", 0.15);
    max_backoff_seconds_ = ParseDurationSeconds(
        parameters, "backoff_max_s", "backoff_max_ms", 0.6);
    max_backoff_seconds_ = (std::max)(min_backoff_seconds_, max_backoff_seconds_);
  }

  std::string name() const override { return "csma"; }

  MacTransmitDecision Evaluate(const MacTransmitRequest& request) override {
    if (request.now_seconds + 1e-9 < next_allowed_tx_seconds_) {
      return MacTransmitDecision{
          false, next_allowed_tx_seconds_, "mac_backoff", "csma_wait"};
    }

    if (request.now_seconds + 1e-9 < global_channel_busy_until_seconds) {
      next_allowed_tx_seconds_ =
        global_channel_busy_until_seconds + SampleBackoffSeconds();
      return MacTransmitDecision{
          false,
          next_allowed_tx_seconds_,
          "mac_backoff",
          "csma_channel_busy",
      };
    }

    return MacTransmitDecision{true, request.now_seconds, "", ""};
  }

  void OnTransmit(const MacTransmitRequest& request) override {
    const double hold_seconds =
        (std::max)(request.tx_duration_seconds, sense_window_seconds_);
    UpdateSharedChannelBusyUntil(request.now_seconds + hold_seconds);
    next_allowed_tx_seconds_ = request.now_seconds + request.tx_duration_seconds;
  }

 private:
  double SampleBackoffSeconds() {
    std::uniform_real_distribution<double> distribution(
        min_backoff_seconds_, max_backoff_seconds_);
    return distribution(rng_);
  }

  double next_allowed_tx_seconds_ = 0.0;
  double sense_window_seconds_ = 0.2;
  double min_backoff_seconds_ = 0.15;
  double max_backoff_seconds_ = 0.6;
  std::mt19937 rng_;
};

class TdmaScheduler : public MacScheduler {
 public:
  explicit TdmaScheduler(const MacSchedulerBuildContext& context)
      : participant_count_(context.participants.empty()
                               ? 1
                               : context.participants.size()),
        participant_index_(context.participant_index) {
    const auto parameters = BuildParameterMap(context.node->mac->parameters);
    slot_duration_seconds_ = ParseDurationSeconds(
        parameters, "slot_duration_s", "slot_duration_ms", 0.8);
    guard_seconds_ = ParseDurationSeconds(
        parameters, "guard_s", "guard_ms", 0.05);
  }

  std::string name() const override { return "tdma"; }

  MacTransmitDecision Evaluate(const MacTransmitRequest& request) override {
    if (participant_count_ <= 1 || slot_duration_seconds_ <= 0.0) {
      return MacTransmitDecision{true, request.now_seconds, "", ""};
    }

    const double frame_duration = slot_duration_seconds_ * participant_count_;
    const double current_frame_index = std::floor(request.now_seconds / frame_duration);
    const double current_frame_start = current_frame_index * frame_duration;
    const double slot_start = current_frame_start +
        participant_index_ * slot_duration_seconds_ + guard_seconds_;
    const double slot_end = current_frame_start +
        (participant_index_ + 1) * slot_duration_seconds_ - guard_seconds_;

    if (request.now_seconds + 1e-9 < slot_start) {
      return MacTransmitDecision{
          false,
          slot_start,
          "mac_wait_slot",
          "tdma_wait_slot",
      };
    }

    if (request.now_seconds + request.tx_duration_seconds <= slot_end + 1e-9) {
      return MacTransmitDecision{true, request.now_seconds, "", ""};
    }

    const double next_slot_start = current_frame_start + frame_duration +
        participant_index_ * slot_duration_seconds_ + guard_seconds_;
    return MacTransmitDecision{
        false,
        next_slot_start,
        "mac_wait_slot",
        "tdma_next_frame",
    };
  }

  void OnTransmit(const MacTransmitRequest& request) override {
    last_tx_end_seconds_ = request.now_seconds + request.tx_duration_seconds;
    UpdateSharedChannelBusyUntil(last_tx_end_seconds_);
  }

 private:
  std::size_t participant_count_ = 1;
  std::size_t participant_index_ = 0;
  double slot_duration_seconds_ = 0.8;
  double guard_seconds_ = 0.05;
  double last_tx_end_seconds_ = 0.0;
};

class PollingScheduler : public MacScheduler {
 public:
  explicit PollingScheduler(const MacSchedulerBuildContext& context)
      : participant_count_(context.participants.empty()
                               ? 1
                               : context.participants.size()),
        participant_index_(context.participant_index) {
    const auto parameters = BuildParameterMap(context.node->mac->parameters);
    poll_cycle_seconds_ = ParseDurationSeconds(
        parameters, "poll_cycle_s", "poll_cycle_ms", 0.0);
    if (poll_cycle_seconds_ <= 0.0) {
      poll_cycle_seconds_ = ParseDurationSeconds(
          parameters, "poll_interval_s", "poll_interval_ms", 2.0);
    }
    guard_seconds_ = ParseDurationSeconds(
        parameters, "guard_s", "guard_ms", 0.05);
  }

  std::string name() const override { return "polling"; }

  MacTransmitDecision Evaluate(const MacTransmitRequest& request) override {
    if (participant_count_ <= 1 || poll_cycle_seconds_ <= 0.0) {
      return MacTransmitDecision{true, request.now_seconds, "", ""};
    }

    const double turn_duration = poll_cycle_seconds_ / participant_count_;
    const double cycle_index = std::floor(request.now_seconds / poll_cycle_seconds_);
    const double cycle_start = cycle_index * poll_cycle_seconds_;
    const double turn_start = cycle_start + participant_index_ * turn_duration + guard_seconds_;
    const double turn_end = cycle_start + (participant_index_ + 1) * turn_duration - guard_seconds_;

    if (request.now_seconds + 1e-9 < turn_start) {
      return MacTransmitDecision{
          false,
          turn_start,
          "mac_wait_poll",
          "polling_wait_turn",
      };
    }

    if (request.now_seconds + request.tx_duration_seconds <= turn_end + 1e-9) {
      return MacTransmitDecision{true, request.now_seconds, "", ""};
    }

    const double next_turn_start = cycle_start + poll_cycle_seconds_ +
        participant_index_ * turn_duration + guard_seconds_;
    return MacTransmitDecision{
        false,
        next_turn_start,
        "mac_wait_poll",
        "polling_next_cycle",
    };
  }

  void OnTransmit(const MacTransmitRequest& request) override {
    last_tx_end_seconds_ = request.now_seconds + request.tx_duration_seconds;
    UpdateSharedChannelBusyUntil(last_tx_end_seconds_);
  }

 private:
  std::size_t participant_count_ = 1;
  std::size_t participant_index_ = 0;
  double poll_cycle_seconds_ = 2.0;
  double guard_seconds_ = 0.05;
  double last_tx_end_seconds_ = 0.0;
};

class ExternalScheduleScheduler : public MacScheduler {
 public:
  std::string name() const override { return "external_schedule"; }

  MacTransmitDecision Evaluate(const MacTransmitRequest& request) override {
    return MacTransmitDecision{true, request.now_seconds, "", ""};
  }

  void OnTransmit(const MacTransmitRequest& request) override {
    last_tx_end_seconds_ = request.now_seconds + request.tx_duration_seconds;
    UpdateSharedChannelBusyUntil(last_tx_end_seconds_);
  }

 private:
  double last_tx_end_seconds_ = 0.0;
};

}  // namespace

std::unique_ptr<MacScheduler> BuildMacScheduler(
    const MacSchedulerBuildContext& context) {
  if (context.node == nullptr || !context.node->mac.has_value()) {
    return std::make_unique<PassiveMacScheduler>("no_mac");
  }

  switch (context.node->mac->protocol) {
    case MacProtocolType::kAloha:
      return std::make_unique<AlohaScheduler>(*context.node);
    case MacProtocolType::kCsma:
      return std::make_unique<CsmaScheduler>(*context.node);
    case MacProtocolType::kTdma:
      return std::make_unique<TdmaScheduler>(context);
    case MacProtocolType::kPolling:
      return std::make_unique<PollingScheduler>(context);
    case MacProtocolType::kExternalSchedule:
      return std::make_unique<ExternalScheduleScheduler>();
    case MacProtocolType::kNoMac:
      return std::make_unique<PassiveMacScheduler>("no_mac");
  }

  return std::make_unique<PassiveMacScheduler>("no_mac");
}

}  // namespace ns3_factory
