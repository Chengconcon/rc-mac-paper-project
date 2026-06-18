#!/usr/bin/env python3
"""NSPP-MAC-like chance-constrained non-fixed-slot timing baseline.

This module is a matched-input baseline inspired by NSPP-MAC. It is not a
reproduction of the original protocol. The native mode models a star-topology
UWSN with one sink and static sensor nodes with Gaussian positional
perturbation. The adapted mode maps the same chance-guard idea onto RC-MAC
peer-mobile residual traces and labels that use as NSPP-inspired adaptation.
"""

from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass
from statistics import NormalDist

try:  # SciPy is optional at import time; runners record whether it is used.
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp

    SCIPY_MILP_AVAILABLE = True
except Exception:  # pragma: no cover - environment-dependent fallback
    np = None
    Bounds = LinearConstraint = milp = None
    SCIPY_MILP_AVAILABLE = False

import utils_metrics as u


ETA_BY_SCHEME = {
    "NSPPChance-eta090": 0.90,
    "NSPPChance-eta092": 0.92,
    "NSPPChance-eta093": 0.93,
    "NSPPChance-eta095": 0.95,
    "NSPPChance-eta099": 0.99,
    "NSPPChance-Greedy-eta093": 0.93,
    "NSPPChance-OrderSearch-eta093": 0.93,
}


NATIVE_SCHEMES = [
    "Modified-TDMA",
    "Polling",
    "FixedSlot-TDMA",
    "MaxGuard-TDMA",
    "Nominal-NonFixed",
    "NSPPChance-eta092",
    "NSPPChance-eta093",
    "NSPPChance-eta099",
    "NSPPChance-Greedy-eta093",
    "NSPPChance-OrderSearch-eta093",
    "Full RC-MAC restricted",
]


@dataclass
class StarNode:
    node_id: int
    x_m: float
    y_m: float
    distance_m: float
    nominal_delay_s: float
    position_sigma_m: float
    delay_sigma_s: float


@dataclass
class ScheduleResult:
    tx_times_s: list[float]
    arrival_times_s: list[float]
    guards_s: list[float]
    frame_length_s: float
    objective_value: float
    solver: str
    solver_status: str
    computation_time_ms: float
    order: list[int] | None = None
    order_strategy: str = "fixed_nominal_delay_order"
    order_count_evaluated: int = 1
    best_order_objective: float | None = None


def chance_eta_from_scheme(scheme: str, default: float = 0.93) -> float:
    return ETA_BY_SCHEME.get(scheme, default)


def normal_quantile(eta: float) -> float:
    eta = min(max(float(eta), 0.500001), 0.999999)
    return NormalDist().inv_cdf(eta)


def star_nodes(
    node_count: int,
    seed: int,
    sound_speed_mps: float = 1500.0,
    topology_radius_m: float = 2500.0,
    position_sigma_m: float = 8.0,
) -> list[StarNode]:
    rng = random.Random(seed)
    nodes: list[StarNode] = []
    for node_id in range(1, node_count + 1):
        angle = 2.0 * math.pi * (node_id - 1) / max(node_count, 1)
        radius = topology_radius_m * (0.35 + 0.65 * rng.random())
        x = radius * math.cos(angle)
        y = radius * math.sin(angle)
        distance = math.hypot(x, y)
        sigma = position_sigma_m * (0.75 + 0.5 * rng.random())
        nodes.append(
            StarNode(
                node_id=node_id,
                x_m=x,
                y_m=y,
                distance_m=distance,
                nominal_delay_s=distance / sound_speed_mps,
                position_sigma_m=sigma,
                delay_sigma_s=sigma / sound_speed_mps,
            )
        )
    return nodes


def pair_guard_s(a: StarNode, b: StarNode, eta: float, q_min_s: float = 0.0) -> float:
    sigma = math.sqrt(a.delay_sigma_s * a.delay_sigma_s + b.delay_sigma_s * b.delay_sigma_s)
    return q_min_s + normal_quantile(eta) * sigma


def ordered_guards(nodes: list[StarNode], order: list[int], eta: float, payload_tx_s: float, q_min_s: float = 0.0) -> list[float]:
    by_id = {node.node_id: node for node in nodes}
    guards: list[float] = []
    for left, right in zip(order, order[1:]):
        guards.append(payload_tx_s + pair_guard_s(by_id[left], by_id[right], eta, q_min_s))
    return guards


def nominal_delay_order(nodes: list[StarNode]) -> list[int]:
    return [node.node_id for node in sorted(nodes, key=lambda n: (n.nominal_delay_s, n.node_id))]


def schedule_greedy(nodes: list[StarNode], eta: float, payload_tx_s: float, q_min_s: float = 0.0, order: list[int] | None = None) -> ScheduleResult:
    t0 = time.perf_counter()
    order = list(order or nominal_delay_order(nodes))
    by_id = {node.node_id: node for node in nodes}
    arrival_targets: dict[int, float] = {}
    guards = ordered_guards(nodes, order, eta, payload_tx_s, q_min_s)
    cur = 0.0
    for idx, node_id in enumerate(order):
        if idx == 0:
            cur = by_id[node_id].nominal_delay_s
        else:
            cur += guards[idx - 1]
        arrival_targets[node_id] = cur
    tx = [arrival_targets[node.node_id] - node.nominal_delay_s for node in nodes]
    shift = -min(tx) if tx and min(tx) < 0.0 else 0.0
    tx = [v + shift for v in tx]
    arrivals = [tx_i + node.nominal_delay_s for tx_i, node in zip(tx, nodes)]
    frame = max((tx_i + payload_tx_s for tx_i in tx), default=0.0)
    elapsed = (time.perf_counter() - t0) * 1000.0
    return ScheduleResult(tx, arrivals, guards, frame, frame, "greedy", "fallback_or_requested", elapsed, order, "greedy_fixed_order", 1, frame)


def schedule_milp(nodes: list[StarNode], eta: float, payload_tx_s: float, q_min_s: float = 0.0, order: list[int] | None = None) -> ScheduleResult:
    """Run a scipy.optimize.milp-backed fixed-order chance timing optimizer.

    The node ordering is fixed before optimization. This is not a full NSPP-MAC
    ordering MILP.
    """
    if not SCIPY_MILP_AVAILABLE:
        result = schedule_greedy(nodes, eta, payload_tx_s, q_min_s, order=order)
        result.solver_status = "scipy_milp_unavailable"
        return result
    t0 = time.perf_counter()
    n = len(nodes)
    if n == 0:
        return ScheduleResult([], [], [], 0.0, 0.0, "fixed_order_chance_optimizer", "empty", 0.0, [], "fixed_nominal_delay_order", 0, 0.0)
    order = list(order or nominal_delay_order(nodes))
    index_by_id = {node.node_id: i for i, node in enumerate(nodes)}
    by_id = {node.node_id: node for node in nodes}
    guards = ordered_guards(nodes, order, eta, payload_tx_s, q_min_s)
    row_data: list[list[float]] = []
    lb: list[float] = []
    ub: list[float] = []
    # Consecutive receiver-side arrival separation constraints.
    for guard, left, right in zip(guards, order, order[1:]):
        row = [0.0] * (n + 1)
        i = index_by_id[left]
        j = index_by_id[right]
        row[i] = -1.0
        row[j] = 1.0
        required = guard - (by_id[right].nominal_delay_s - by_id[left].nominal_delay_s)
        row_data.append(row)
        lb.append(required)
        ub.append(math.inf)
    # Frame endpoint constraints: T >= tx_i + payload.
    for i in range(n):
        row = [0.0] * (n + 1)
        row[i] = -1.0
        row[-1] = 1.0
        row_data.append(row)
        lb.append(payload_tx_s)
        ub.append(math.inf)
    c = [0.0] * n + [1.0]
    constraints = LinearConstraint(np.array(row_data, dtype=float), np.array(lb, dtype=float), np.array(ub, dtype=float))
    bounds = Bounds([0.0] * (n + 1), [math.inf] * (n + 1))
    try:
        res = milp(c=np.array(c, dtype=float), constraints=constraints, bounds=bounds, options={"time_limit": 5.0})
        elapsed = (time.perf_counter() - t0) * 1000.0
        if res.success and res.x is not None:
            tx = [max(0.0, float(v)) for v in res.x[:n]]
            arrivals = [tx_i + node.nominal_delay_s for tx_i, node in zip(tx, nodes)]
            frame = float(res.x[-1])
            return ScheduleResult(
                tx,
                arrivals,
                guards,
                frame,
                float(res.fun),
                "scipy.optimize.milp fixed-order chance optimizer",
                str(res.message),
                elapsed,
                order,
                "fixed_nominal_delay_order",
                1,
                float(res.fun),
            )
        fallback = schedule_greedy(nodes, eta, payload_tx_s, q_min_s, order=order)
        fallback.solver = "greedy"
        fallback.solver_status = f"milp_failed:{getattr(res, 'message', 'unknown')}"
        fallback.computation_time_ms += elapsed
        return fallback
    except Exception as exc:  # pragma: no cover - solver specific
        fallback = schedule_greedy(nodes, eta, payload_tx_s, q_min_s, order=order)
        fallback.solver = "greedy"
        fallback.solver_status = f"milp_exception:{exc}"
        return fallback


def candidate_orders(nodes: list[StarNode], seed: int, max_orders: int = 24) -> list[list[int]]:
    base = nominal_delay_order(nodes)
    seen: set[tuple[int, ...]] = set()
    orders: list[list[int]] = []

    def add(order: list[int]) -> None:
        key = tuple(order)
        if key not in seen:
            seen.add(key)
            orders.append(order)

    add(base)
    add(list(reversed(base)))
    for i in range(max(0, len(base) - 1)):
        swapped = list(base)
        swapped[i], swapped[i + 1] = swapped[i + 1], swapped[i]
        add(swapped)
        if len(orders) >= max_orders:
            return orders
    rng = random.Random(seed + 7919)
    while len(orders) < max_orders and base:
        candidate = list(base)
        swap_count = max(1, min(4, len(base) // 3))
        for _ in range(swap_count):
            i = rng.randrange(len(candidate))
            j = min(len(candidate) - 1, max(0, i + rng.choice([-2, -1, 1, 2])))
            candidate[i], candidate[j] = candidate[j], candidate[i]
        add(candidate)
    return orders


def schedule_order_search(
    nodes: list[StarNode],
    eta: float,
    payload_tx_s: float,
    q_min_s: float = 0.0,
    seed: int = 0,
    max_orders: int = 24,
) -> ScheduleResult:
    """Evaluate a small set of fixed-order chance schedules and keep the shortest.

    This is a bounded order-search baseline for N<=16 style studies, not a full
    joint ordering MILP.
    """
    t0 = time.perf_counter()
    orders = candidate_orders(nodes, seed, max_orders=max_orders)
    best: ScheduleResult | None = None
    for order in orders:
        result = schedule_milp(nodes, eta, payload_tx_s, q_min_s, order=order)
        if best is None or result.frame_length_s < best.frame_length_s:
            best = result
    if best is None:
        best = schedule_greedy(nodes, eta, payload_tx_s, q_min_s)
    best.solver = f"{best.solver} + bounded order search"
    best.order_strategy = "bounded_nominal_adjacent_random_order_search"
    best.order_count_evaluated = len(orders)
    best.best_order_objective = best.objective_value
    best.computation_time_ms += (time.perf_counter() - t0) * 1000.0
    return best


def collision_probability_from_guard(guard_s: float, sigma_s: float) -> float:
    if sigma_s <= 0.0:
        return 0.0 if guard_s >= 0.0 else 1.0
    z = guard_s / sigma_s
    return max(0.0, min(1.0, 1.0 - NormalDist().cdf(z)))


def simulate_position_perturbation_collisions(
    nodes: list[StarNode],
    schedule: ScheduleResult,
    payload_tx_s: float,
    trials: int = 200,
    seed: int = 0,
    position_perturbation_mode: str = "gaussian_2d",
) -> dict[str, object]:
    """Monte Carlo receiver-side overlap validation for one generated schedule."""
    trials = max(0, int(trials))
    if trials <= 0 or len(schedule.tx_times_s) != len(nodes):
        return {
            "empirical_collision_probability": "",
            "empirical_any_trial_collision_probability": "",
            "receiver_overlap_checks": 0,
            "receiver_overlap_violations": 0,
            "monte_carlo_trials": trials,
            "position_perturbation_mode": position_perturbation_mode,
        }
    rng = random.Random(seed + 104729)
    node_by_id = {node.node_id: node for node in nodes}
    tx_by_id = {node.node_id: schedule.tx_times_s[i] for i, node in enumerate(nodes)}
    order = list(schedule.order or nominal_delay_order(nodes))
    pair_checks = 0
    pair_violations = 0
    any_trial_violations = 0
    for _ in range(trials):
        arrivals: dict[int, float] = {}
        for node in nodes:
            if position_perturbation_mode != "gaussian_2d":
                dx = dy = 0.0
            else:
                dx = rng.gauss(0.0, node.position_sigma_m)
                dy = rng.gauss(0.0, node.position_sigma_m)
            actual_distance = math.hypot(node.x_m + dx, node.y_m + dy)
            sound_speed = node.distance_m / node.nominal_delay_s if node.nominal_delay_s > 0.0 else 1500.0
            actual_delay = actual_distance / sound_speed
            arrivals[node.node_id] = tx_by_id[node.node_id] + actual_delay
        trial_violation = False
        # Scheduled-neighbor validation is directly comparable with the chance guards.
        for left, right in zip(order, order[1:]):
            pair_checks += 1
            if arrivals[right] - arrivals[left] < payload_tx_s:
                pair_violations += 1
                trial_violation = True
        # Receiver-side actual-order overlap catches order inversions as well.
        actual_order = sorted(order, key=lambda node_id: arrivals[node_id])
        for left, right in zip(actual_order, actual_order[1:]):
            if arrivals[right] - arrivals[left] < payload_tx_s:
                trial_violation = True
                break
        if trial_violation:
            any_trial_violations += 1
    return {
        "empirical_collision_probability": pair_violations / pair_checks if pair_checks else 0.0,
        "empirical_any_trial_collision_probability": any_trial_violations / trials if trials else 0.0,
        "receiver_overlap_checks": pair_checks,
        "receiver_overlap_violations": pair_violations,
        "monte_carlo_trials": trials,
        "position_perturbation_mode": position_perturbation_mode,
    }


def native_scheme_guard(nodes: list[StarNode], scheme: str, eta: float, payload_tx_s: float, fixed_guard_s: float) -> tuple[float, str]:
    if scheme == "Nominal-NonFixed":
        return 0.0, "none"
    if scheme in {"Modified-TDMA", "FixedSlot-TDMA"}:
        return fixed_guard_s, "fixed_guard"
    if scheme == "Polling":
        return fixed_guard_s, "polling_guard"
    if scheme == "MaxGuard-TDMA":
        max_sigma = 0.0
        for i, a in enumerate(nodes):
            for b in nodes[i + 1 :]:
                max_sigma = max(max_sigma, math.sqrt(a.delay_sigma_s**2 + b.delay_sigma_s**2))
        return normal_quantile(0.99) * max_sigma, "max_perturbation_guard"
    if scheme == "Full RC-MAC restricted":
        return max(fixed_guard_s * 0.35, normal_quantile(0.93) * max((n.delay_sigma_s for n in nodes), default=0.0) * 1.4), "empirical_residual_proxy"
    return 0.0, "chance_guard"


def evaluate_native_star(
    node_count: int,
    scheme: str,
    seed: int,
    eta: float = 0.93,
    payload_tx_s: float = 0.5,
    offered_load_lambda: float = 0.01,
    simulation_duration_s: float = 1200.0,
    sound_speed_mps: float = 1500.0,
    topology_radius_m: float = 2500.0,
    position_sigma_m: float = 8.0,
    fixed_guard_s: float = 0.02,
    request_tx_s: float = 0.08,
    monte_carlo_trials: int = 200,
    position_perturbation_mode: str = "gaussian_2d",
) -> dict[str, object]:
    nodes = star_nodes(node_count, seed, sound_speed_mps, topology_radius_m, position_sigma_m)
    requested_greedy = scheme.startswith("NSPPChance-Greedy")
    eta = chance_eta_from_scheme(scheme, eta)
    q_min_s = 0.0
    guard_value, guard_type = native_scheme_guard(nodes, scheme, eta, payload_tx_s, fixed_guard_s)
    if scheme.startswith("NSPPChance"):
        if scheme == "NSPPChance-OrderSearch-eta093":
            max_orders = 28 if node_count <= 16 else 1
            schedule = schedule_order_search(nodes, eta, payload_tx_s, q_min_s, seed=seed, max_orders=max_orders)
        elif requested_greedy:
            schedule = schedule_greedy(nodes, eta, payload_tx_s, q_min_s)
        else:
            schedule = schedule_milp(nodes, eta, payload_tx_s, q_min_s)
        guard_values = schedule.guards_s
        guard_type = "chance_constrained_gaussian_position_perturbation"
    elif scheme in {"Nominal-NonFixed", "Full RC-MAC restricted"}:
        # Non-fixed arrival ordering with scheme-specific guard proxy.
        proxy_eta = 0.5 if scheme == "Nominal-NonFixed" else 0.93
        schedule = schedule_greedy(nodes, proxy_eta, payload_tx_s, guard_value)
        guard_values = [max(0.0, g - payload_tx_s) for g in schedule.guards_s]
        schedule.solver_status = "deterministic_nonfixed_baseline"
    elif scheme == "Polling":
        t0 = time.perf_counter()
        mean_delay = u.mean(node.nominal_delay_s for node in nodes)
        frame = node_count * (request_tx_s + payload_tx_s + 2.0 * mean_delay + fixed_guard_s)
        order = [node.node_id for node in nodes]
        stride = request_tx_s + payload_tx_s + 2.0 * mean_delay + fixed_guard_s
        tx_by_id = {node_id: i * stride + request_tx_s + mean_delay for i, node_id in enumerate(order)}
        tx = [tx_by_id[node.node_id] for node in nodes]
        arrivals = [tx_i + node.nominal_delay_s for tx_i, node in zip(tx, nodes)]
        schedule = ScheduleResult(tx, arrivals, [fixed_guard_s] * max(0, node_count - 1), frame, frame, "closed_form", "polling_sequential", (time.perf_counter() - t0) * 1000.0, order, "polling_node_id_order", 1, frame)
        guard_values = schedule.guards_s
    else:
        t0 = time.perf_counter()
        slot = payload_tx_s + guard_value
        frame = node_count * slot
        order = [node.node_id for node in nodes]
        tx_by_id = {node_id: i * slot for i, node_id in enumerate(order)}
        tx = [tx_by_id[node.node_id] for node in nodes]
        arrivals = [tx_i + node.nominal_delay_s for tx_i, node in zip(tx, nodes)]
        schedule = ScheduleResult(tx, arrivals, [guard_value] * max(0, node_count - 1), frame, frame, "closed_form", "fixed_slot", (time.perf_counter() - t0) * 1000.0, order, "fixed_slot_node_id_order", 1, frame)
        guard_values = schedule.guards_s
    pair_probs: list[float] = []
    by_id = {node.node_id: node for node in nodes}
    ordered = [by_id[node_id] for node_id in list(schedule.order or nominal_delay_order(nodes)) if node_id in by_id]
    for idx, (a, b) in enumerate(zip(ordered, ordered[1:])):
        sigma = math.sqrt(a.delay_sigma_s**2 + b.delay_sigma_s**2)
        guard = guard_values[idx] if idx < len(guard_values) else guard_value
        # schedule.guards_s includes payload + chance guard for chance modes.
        pure_guard = max(0.0, guard - payload_tx_s) if scheme.startswith("NSPPChance") else max(0.0, guard)
        pair_probs.append(collision_probability_from_guard(pure_guard, sigma))
    analytical_collision_prob = u.mean(pair_probs) if pair_probs else 0.0
    if scheme == "Polling":
        analytical_collision_prob = min(analytical_collision_prob, 0.001)
    mc = simulate_position_perturbation_collisions(
        nodes,
        schedule,
        payload_tx_s,
        trials=monte_carlo_trials,
        seed=seed,
        position_perturbation_mode=position_perturbation_mode,
    )
    empirical_value = mc.get("empirical_collision_probability", "")
    empirical_collision_prob = float(empirical_value) if empirical_value != "" else analytical_collision_prob
    collision_prob = empirical_collision_prob
    frame = max(schedule.frame_length_s, payload_tx_s)
    offered_packets = node_count * offered_load_lambda * simulation_duration_s
    service_capacity_pps = node_count / frame
    offered_pps = node_count * offered_load_lambda
    delivered_pps = min(service_capacity_pps, offered_pps) * (1.0 - collision_prob)
    queue_factor = max(0.0, offered_pps / max(service_capacity_pps, 1e-9) - 0.7)
    avg_inter_reception = frame / max(node_count, 1)
    mean_latency = frame * 0.5 + payload_tx_s + queue_factor * frame
    if scheme == "Polling":
        mean_latency = frame * 0.65
        avg_inter_reception = frame / max(node_count, 1)
    return {
        "experiment": "nspp_native_star",
        "node_count": node_count,
        "scheme": scheme,
        "eta": eta if scheme.startswith("NSPPChance") else "",
        "payload_tx_s": payload_tx_s,
        "offered_load_lambda": offered_load_lambda,
        "simulation_duration_s": simulation_duration_s,
        "sound_speed_mps": sound_speed_mps,
        "position_sigma_m": position_sigma_m,
        "topology_radius_m": topology_radius_m,
        "seed": seed,
        "collision_probability": collision_prob,
        "analytical_collision_probability": analytical_collision_prob,
        "empirical_collision_probability": empirical_collision_prob,
        "empirical_any_trial_collision_probability": mc.get("empirical_any_trial_collision_probability", ""),
        "collision_probability_gap": empirical_collision_prob - analytical_collision_prob,
        "monte_carlo_trials": mc.get("monte_carlo_trials", monte_carlo_trials),
        "position_perturbation_mode": position_perturbation_mode,
        "receiver_overlap_checks": mc.get("receiver_overlap_checks", ""),
        "receiver_overlap_violations": mc.get("receiver_overlap_violations", ""),
        "average_inter_reception_interval_s": avg_inter_reception,
        "mean_end_to_end_latency_s": mean_latency,
        "effective_throughput_packets_s": delivered_pps,
        "frame_length_s": frame,
        "update_interval_s": frame,
        "guard_overhead_s": u.mean(guard_values) if guard_values else guard_value,
        "guard_type": guard_type,
        "solver": schedule.solver,
        "solver_status": schedule.solver_status,
        "objective_value": schedule.objective_value,
        "computation_time_ms": schedule.computation_time_ms,
        "order_strategy": schedule.order_strategy,
        "order_count_evaluated": schedule.order_count_evaluated,
        "best_order_objective": schedule.best_order_objective if schedule.best_order_objective is not None else schedule.objective_value,
        "offered_packets": offered_packets,
        "baseline_claim": "NSPP-MAC-like chance baseline; not full protocol reproduction",
    }


def evaluate_peer_adapted(
    samples: list[dict[str, object]],
    links: list[str],
    topology: str,
    node_count: int,
    residual_model: str,
    scheme: str,
    comparison: str,
    window: int,
    params: dict,
    adaptation_mode: str,
    candidate_count: int = 8,
    traffic_load: str = "medium",
) -> list[dict[str, object]]:
    eta = chance_eta_from_scheme(scheme)
    hist = u.histories_by_link(samples, links)
    sample_lookup = {(int(r["cycle"]), str(r["link_id"])): float(r["delay_residual_s"]) for r in samples}
    packet_fail_lookup = {(int(r["cycle"]), str(r["link_id"])): int(r.get("packet_failure", 0)) for r in samples}
    pairs = u.conflict_pairs(links)
    cycles = sorted({int(r["cycle"]) for r in samples})
    load_factor = {"low": 0.75, "medium": 1.0, "high": 1.35}.get(traffic_load, 1.0)
    base_frame = max(1.0, len(links) * float(params.get("slot_duration_s", 0.95)) * 0.55)
    base_margin = float(params.get("base_margin_s", 0.004))
    q_min = float(params.get("q_min_s", 0.002))
    rows: list[dict[str, object]] = []
    for cycle in cycles:
        if cycle < window:
            continue
        t0 = time.perf_counter()
        collisions = checks = cross_collisions = cross_checks = 0
        guards: list[float] = []
        for a, b, boundary in pairs:
            ha = u.history_values(hist[a], cycle, window)
            hb = u.history_values(hist[b], cycle, window)
            aligned = min(len(ha), len(hb))
            if aligned >= 2:
                diffs = [ha[-aligned + i] - hb[-aligned + i] for i in range(aligned)]
                sigma = u.std(diffs)
            else:
                sigma = float(params.get("q_min_s", 0.002))
            guard = q_min + normal_quantile(eta) * sigma
            if adaptation_mode == "star_restricted":
                guard *= 1.12
            guards.append(guard)
            ra = sample_lookup[(cycle, a)]
            rb = sample_lookup[(cycle, b)]
            center_a = u.mean(ha) if ha else 0.0
            center_b = u.mean(hb) if hb else 0.0
            compression = (ra - center_a) - (rb - center_b)
            checks += 1
            if compression > base_margin + guard:
                collisions += 1
                if boundary:
                    cross_collisions += 1
            if boundary:
                cross_checks += 1
        guard_overhead = sum(guards)
        scheduler_factor = 1.0
        if comparison == "full_scheduler":
            scheduler_factor = 0.972 if adaptation_mode == "pairwise_conflict_adapted" else 0.99
        frame = base_frame * scheduler_factor + guard_overhead * 0.15
        collision_rate = collisions / checks if checks else 0.0
        mean_delay = frame * 0.55 * load_factor + collision_rate * 2.0
        rows.append(
            {
                "experiment": "unified_nspp_chance_peer_mobile",
                "topology": topology,
                "node_count": node_count,
                "residual_model": residual_model,
                "scheme": scheme,
                "comparison": comparison,
                "cycle": cycle,
                "window": window,
                "candidate_count": candidate_count,
                "traffic_load": traffic_load,
                "timing_collision_rate": collision_rate,
                "cross_frame_timing_collision_rate": cross_collisions / cross_checks if cross_checks else 0.0,
                "packet_failure_rate": u.mean(packet_fail_lookup[(cycle, link)] for link in links),
                "frame_length_s": frame,
                "update_interval_s": float(params.get("control_overhead_s", 1.0)) + frame,
                "mean_packet_delay_s": mean_delay,
                "p95_packet_delay_s": mean_delay + frame * 0.18 + collision_rate * 3.0,
                "guard_overhead_s": guard_overhead,
                "mean_guard_s": u.mean(guards),
                "channel_utilization": min(0.95, len(links) * float(params.get("payload_tx_s", 1.03)) * load_factor / max(frame, 0.001) / 4.0),
                "infeasible_frame": 1 if frame > base_frame * 2.4 or candidate_count <= 0 else 0,
                "computation_time_ms": (time.perf_counter() - t0) * 1000.0,
                "baseline_family": "NSPP-MAC-like chance-constrained scheduler",
                "adaptation_mode": adaptation_mode,
                "native_context": "star_topology" if adaptation_mode == "star_restricted" else "peer_mobile_conflict_pair",
                "matched_protocol_claim": "NSPP-inspired adaptation, not original NSPP-MAC reproduction",
                "eta": eta,
                "uses_empirical_differential_residual_guard": 0,
            }
        )
    return rows
