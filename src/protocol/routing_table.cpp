#include "ns3_factory/protocol/routing_table.h"

#include <algorithm>
#include <cctype>
#include <queue>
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

bool ParseBoolParameter(
    const std::unordered_map<std::string, std::string>& parameters,
    const std::string& key,
    bool fallback) {
  const auto iter = parameters.find(key);
  if (iter == parameters.end()) {
    return fallback;
  }

  std::string normalized = iter->second;
  std::transform(
      normalized.begin(), normalized.end(), normalized.begin(),
      [](unsigned char value) {
        return static_cast<char>(std::tolower(value));
      });
  if (normalized == "1" || normalized == "true" || normalized == "yes" ||
      normalized == "on") {
    return true;
  }
  if (normalized == "0" || normalized == "false" || normalized == "no" ||
      normalized == "off") {
    return false;
  }
  return fallback;
}

bool ContainsNode(
    const std::vector<std::uint32_t>& nodes,
    std::uint32_t node_id) {
  return std::find(nodes.begin(), nodes.end(), node_id) != nodes.end();
}

std::uint32_t FindTopologyNextHop(
    const std::map<std::uint32_t, std::vector<std::uint32_t>>& topology_neighbors,
    std::uint32_t source_node_id,
    std::uint32_t destination_node_id) {
  if (source_node_id == destination_node_id) {
    return 0;
  }

  const auto source_iter = topology_neighbors.find(source_node_id);
  if (source_iter == topology_neighbors.end()) {
    return 0;
  }

  std::queue<std::uint32_t> pending;
  std::unordered_map<std::uint32_t, std::uint32_t> parent_by_node;
  std::unordered_map<std::uint32_t, bool> visited;
  pending.push(source_node_id);
  visited[source_node_id] = true;

  while (!pending.empty()) {
    const std::uint32_t current_node_id = pending.front();
    pending.pop();

    const auto iter = topology_neighbors.find(current_node_id);
    if (iter == topology_neighbors.end()) {
      continue;
    }

    for (const auto neighbor_id : iter->second) {
      if (visited[neighbor_id]) {
        continue;
      }
      visited[neighbor_id] = true;
      parent_by_node[neighbor_id] = current_node_id;
      if (neighbor_id == destination_node_id) {
        std::uint32_t step_node_id = destination_node_id;
        while (true) {
          const auto parent_iter = parent_by_node.find(step_node_id);
          if (parent_iter == parent_by_node.end()) {
            return 0;
          }
          if (parent_iter->second == source_node_id) {
            return step_node_id;
          }
          step_node_id = parent_iter->second;
        }
      }
      pending.push(neighbor_id);
    }
  }

  return 0;
}

std::uint32_t ParseNextHop(
    const std::unordered_map<std::string, std::string>& parameters,
    std::uint32_t destination_node_id) {
  const std::string keyed_name = "next_hop_" + std::to_string(destination_node_id);
  const auto keyed_iter = parameters.find(keyed_name);
  if (keyed_iter != parameters.end() && !keyed_iter->second.empty()) {
    try {
      return static_cast<std::uint32_t>(std::stoul(keyed_iter->second));
    } catch (...) {
      return 0;
    }
  }

  const auto shared_iter = parameters.find("next_hop");
  if (shared_iter == parameters.end() || shared_iter->second.empty()) {
    return 0;
  }
  try {
    return static_cast<std::uint32_t>(std::stoul(shared_iter->second));
  } catch (...) {
    return 0;
  }
}

class DirectRoutingTableBase : public RoutingTable {
 public:
  DirectRoutingTableBase(
      std::string table_name,
      const NodeConfig& node,
      std::vector<std::uint32_t> neighbors,
      const std::map<std::uint32_t, std::vector<std::uint32_t>>* topology_neighbors)
      : name_(std::move(table_name)),
        node_id_(node.id),
        parameters_(BuildParameterMap(node.routing.has_value()
            ? node.routing->parameters
            : std::vector<KeyValueParameter>{})),
        neighbors_(std::move(neighbors)),
        topology_neighbors_(topology_neighbors) {
    std::sort(neighbors_.begin(), neighbors_.end());
    neighbors_.erase(std::unique(neighbors_.begin(), neighbors_.end()), neighbors_.end());
  }

  std::string name() const override { return name_; }

 protected:
  RouteDecision ResolveDirectOrConfigured(
      const RouteQuery& query,
      const std::string& configured_reason) const {
    if (ContainsNode(neighbors_, query.destination_node_id)) {
      return RouteDecision{
          true,
          {query.destination_node_id},
          query.hop_index > 0 ? "route_forward" : "",
          "direct_neighbor",
      };
    }

    const std::uint32_t next_hop = ParseNextHop(parameters_, query.destination_node_id);
    if (next_hop != 0) {
      return RouteDecision{
          true,
          {next_hop},
          "route_forward",
          configured_reason,
      };
    }

    return RouteDecision{};
  }

  const std::vector<std::uint32_t>& neighbors() const { return neighbors_; }
  const std::unordered_map<std::string, std::string>& parameters() const {
    return parameters_;
  }
  std::uint32_t ResolveTopologyNextHop(std::uint32_t destination_node_id) const {
    if (topology_neighbors_ == nullptr) {
      return 0;
    }
    return FindTopologyNextHop(*topology_neighbors_, node_id_, destination_node_id);
  }

 private:
  std::string name_;
  std::uint32_t node_id_ = 0;
  std::unordered_map<std::string, std::string> parameters_;
  std::vector<std::uint32_t> neighbors_;
  const std::map<std::uint32_t, std::vector<std::uint32_t>>* topology_neighbors_ = nullptr;
};

class StaticRoutingTable : public DirectRoutingTableBase {
 public:
  StaticRoutingTable(
      const NodeConfig& node,
      std::vector<std::uint32_t> neighbors,
      const std::map<std::uint32_t, std::vector<std::uint32_t>>* topology_neighbors)
      : DirectRoutingTableBase("static", node, std::move(neighbors), topology_neighbors) {}

  RouteDecision Resolve(const RouteQuery& query) override {
    auto decision = ResolveDirectOrConfigured(query, "static_next_hop");
    if (decision.reachable) {
      return decision;
    }
    decision.reason = "no_route";
    return decision;
  }
};

class FloodingRoutingTable : public DirectRoutingTableBase {
 public:
  FloodingRoutingTable(
      const NodeConfig& node,
      std::vector<std::uint32_t> neighbors,
      const std::map<std::uint32_t, std::vector<std::uint32_t>>* topology_neighbors)
      : DirectRoutingTableBase("flooding", node, std::move(neighbors), topology_neighbors) {}

  RouteDecision Resolve(const RouteQuery& query) override {
    auto decision = ResolveDirectOrConfigured(query, "flooding_direct");
    if (decision.reachable) {
      return decision;
    }
    if (neighbors().empty()) {
      decision.reason = "no_neighbor";
      return decision;
    }
    decision.reachable = true;
    decision.next_hops = neighbors();
    decision.event_code = "route_expand";
    decision.reason = "flooding_broadcast";
    return decision;
  }
};

class AodvRoutingTable : public DirectRoutingTableBase {
 public:
  AodvRoutingTable(
      const NodeConfig& node,
      std::vector<std::uint32_t> neighbors,
      const std::map<std::uint32_t, std::vector<std::uint32_t>>* topology_neighbors)
      : DirectRoutingTableBase("aodv", node, std::move(neighbors), topology_neighbors) {
    discovery_delay_seconds_ = ParseDoubleParameter(
        parameters(), "discovery_delay_s", 0.5);
    route_timeout_seconds_ = ParseDoubleParameter(
        parameters(), "route_timeout_s", 5.0);
    auto_learn_route_ = ParseBoolParameter(
        parameters(), "discovery_auto_learn", false);
  }

  RouteDecision Resolve(const RouteQuery& query) override {
    auto decision = ResolveDirectOrConfigured(query, "aodv_cached_route");
    if (decision.reachable) {
      return decision;
    }

    const auto cached_iter = cached_routes_.find(query.destination_node_id);
    if (cached_iter != cached_routes_.end()) {
      if (query.simulation_time_seconds <=
          cached_iter->second.expires_at_seconds + 1e-9) {
        return RouteDecision{
            true,
            {cached_iter->second.next_hop_id},
            "route_forward",
            "aodv_cached_route",
        };
      }
      cached_routes_.erase(cached_iter);
    }

    if (!auto_learn_route_) {
      decision.reason = "route_discovery_required";
      return decision;
    }

    const std::uint32_t next_hop_id = ResolveTopologyNextHop(query.destination_node_id);
    if (next_hop_id == 0) {
      decision.reason = neighbors().empty() ? "no_neighbor" : "route_discovery_required";
      return decision;
    }

    const auto pending_iter = pending_discoveries_.find(query.destination_node_id);
    if (pending_iter == pending_discoveries_.end()) {
      pending_discoveries_[query.destination_node_id] =
          query.simulation_time_seconds + discovery_delay_seconds_;
      decision.reason = "route_discovery_required";
      return decision;
    }

    if (query.simulation_time_seconds + 1e-9 < pending_iter->second) {
      decision.reason = "route_discovery_required";
      return decision;
    }

    cached_routes_[query.destination_node_id] = CachedRoute{
        next_hop_id,
        query.simulation_time_seconds + (std::max)(route_timeout_seconds_, 0.5),
    };
    pending_discoveries_.erase(query.destination_node_id);
    return RouteDecision{
        true,
        {next_hop_id},
        "route_forward",
        "aodv_cached_route",
    };
  }

 private:
  struct CachedRoute {
    std::uint32_t next_hop_id = 0;
    double expires_at_seconds = 0.0;
  };

  double discovery_delay_seconds_ = 0.5;
  double route_timeout_seconds_ = 5.0;
  bool auto_learn_route_ = false;
  std::unordered_map<std::uint32_t, double> pending_discoveries_;
  std::unordered_map<std::uint32_t, CachedRoute> cached_routes_;
};

class OlsrRoutingTable : public DirectRoutingTableBase {
 public:
  OlsrRoutingTable(
      const NodeConfig& node,
      std::vector<std::uint32_t> neighbors,
      const std::map<std::uint32_t, std::vector<std::uint32_t>>* topology_neighbors)
      : DirectRoutingTableBase("olsr", node, std::move(neighbors), topology_neighbors) {}

  RouteDecision Resolve(const RouteQuery& query) override {
    auto decision = ResolveDirectOrConfigured(query, "olsr_topology_route");
    if (decision.reachable) {
      return decision;
    }
    const std::uint32_t next_hop_id = ResolveTopologyNextHop(query.destination_node_id);
    if (next_hop_id != 0) {
      return RouteDecision{
          true,
          {next_hop_id},
          "route_forward",
          "olsr_topology_route",
      };
    }
    if (neighbors().empty()) {
      decision.reason = "olsr_no_neighbor";
      return decision;
    }
    decision.reachable = true;
    decision.next_hops = {neighbors().front()};
    decision.event_code = "route_forward";
    decision.reason = "olsr_best_effort";
    return decision;
  }
};

}  // namespace

std::unique_ptr<RoutingTable> BuildRoutingTable(
    const RoutingTableBuildContext& context) {
  if (context.node == nullptr || !context.node->routing.has_value()) {
    return std::make_unique<StaticRoutingTable>(
        *context.node, context.neighbors, context.topology_neighbors);
  }

  switch (context.node->routing->protocol) {
    case RoutingProtocolType::kStatic:
      return std::make_unique<StaticRoutingTable>(
          *context.node, context.neighbors, context.topology_neighbors);
    case RoutingProtocolType::kFlooding:
      return std::make_unique<FloodingRoutingTable>(
          *context.node, context.neighbors, context.topology_neighbors);
    case RoutingProtocolType::kAodv:
      return std::make_unique<AodvRoutingTable>(
          *context.node, context.neighbors, context.topology_neighbors);
    case RoutingProtocolType::kOlsr:
      return std::make_unique<OlsrRoutingTable>(
          *context.node, context.neighbors, context.topology_neighbors);
  }

  return std::make_unique<StaticRoutingTable>(
      *context.node, context.neighbors, context.topology_neighbors);
}

}  // namespace ns3_factory