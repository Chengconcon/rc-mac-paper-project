#!/usr/bin/env python3
"""Residual-aware frame organization primitives for controlled validation.

The model is intentionally compact: prior acoustic estimates provide nominal
arrival times, while recent propagation residuals provide posterior evidence
about link-delay stability and receiver-side scheduling risk.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import itertools
import math
import statistics
from collections import defaultdict
from typing import Iterable


def finite(values: Iterable[float]) -> list[float]:
    return [float(v) for v in values if math.isfinite(float(v))]


def mean(values: Iterable[float], default: float = 0.0) -> float:
    vals = finite(values)
    return statistics.mean(vals) if vals else default


def stdev(values: Iterable[float]) -> float:
    vals = finite(values)
    if len(vals) < 2:
        return 0.0
    return statistics.stdev(vals)


def quantile(values: Iterable[float], q: float, default: float = 0.0) -> float:
    vals = sorted(finite(values))
    if not vals:
        return default
    if len(vals) == 1:
        return vals[0]
    pos = (len(vals) - 1) * q
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return vals[lo]
    frac = pos - lo
    return vals[lo] * (1.0 - frac) + vals[hi] * frac


def corr(xs: list[float], ys: list[float]) -> float:
    n = min(len(xs), len(ys))
    if n < 3:
        return 0.0
    x = xs[-n:]
    y = ys[-n:]
    mx = mean(x)
    my = mean(y)
    vx = sum((v - mx) ** 2 for v in x)
    vy = sum((v - my) ** 2 for v in y)
    if vx <= 1e-15 or vy <= 1e-15:
        return 0.0
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / math.sqrt(vx * vy)


def pair_key(a: str, b: str) -> tuple[str, str]:
    return (a, b) if a <= b else (b, a)


@dataclass(frozen=True)
class TransmissionOpportunity:
    opp_id: str
    src: str
    dst: str
    flow_id: str
    nominal_delay_s: float
    tx_duration_s: float
    priority: float = 1.0
    route_tag: str = ""


@dataclass
class ConflictGraph:
    opportunities: dict[str, TransmissionOpportunity]
    conflicts: dict[tuple[str, str], set[str]] = field(default_factory=dict)

    @classmethod
    def from_opportunities(
        cls,
        opportunities: list[TransmissionOpportunity],
        explicit_conflicts: Iterable[tuple[str, str]] | None = None,
        complete: bool = False,
    ) -> "ConflictGraph":
        opps = {opp.opp_id: opp for opp in opportunities}
        graph = cls(opps)
        explicit = {pair_key(a, b) for a, b in (explicit_conflicts or [])}
        for a, b in itertools.combinations(opportunities, 2):
            reasons: set[str] = set()
            if complete:
                reasons.add("complete_graph")
            if a.src == b.src:
                reasons.add("same_transmitter")
            if a.dst == b.dst:
                reasons.add("same_receiver")
            if a.src in {b.src, b.dst} or a.dst in {b.src, b.dst}:
                reasons.add("half_duplex")
            if pair_key(a.opp_id, b.opp_id) in explicit:
                reasons.add("explicit_interference")
            if reasons:
                graph.conflicts[pair_key(a.opp_id, b.opp_id)] = reasons
        return graph

    def conflict_reasons(self, a: str, b: str) -> set[str]:
        return self.conflicts.get(pair_key(a, b), set())

    def has_conflict(self, a: str, b: str) -> bool:
        return bool(self.conflict_reasons(a, b))

    def compatible(self, a: str, b: str) -> bool:
        return not self.has_conflict(a, b)

    def validate_slot(self, slot: Iterable[str]) -> bool:
        ids = list(slot)
        return all(self.compatible(a, b) for a, b in itertools.combinations(ids, 2))

    def conflict_pairs(self, subset: Iterable[str] | None = None) -> list[tuple[str, str]]:
        allowed = set(subset) if subset is not None else None
        pairs = []
        for a, b in sorted(self.conflicts):
            if allowed is None or (a in allowed and b in allowed):
                pairs.append((a, b))
        return pairs


@dataclass(frozen=True)
class PairRisk:
    opp_i: str
    opp_j: str
    q_tail_ij: float
    q_cov_ij: float
    rho_ij: float
    risk_cost_ij: float
    recommended_guard_ij: float
    residual_pair_type: str
    sample_count: int
    burst_ratio: float


@dataclass(frozen=True)
class DirectedPairRisk:
    before_opp: str
    after_opp: str
    q_tail_before_after: float
    q_cov_before_after: float
    rho_before_after: float
    risk_cost_before_after: float
    recommended_guard_before_after: float
    residual_pair_type: str
    sample_count: int
    burst_ratio: float


@dataclass
class ResidualRiskMatrix:
    pair_risks: dict[tuple[str, str], PairRisk]
    directed_pair_risks: dict[tuple[str, str], DirectedPairRisk] = field(default_factory=dict)
    q_min_s: float = 0.003

    @classmethod
    def from_histories(
        cls,
        histories: dict[str, list[float]],
        q_min_s: float = 0.003,
        q_tail: float = 0.95,
        tail_scale: float = 1.08,
        cov_scale: float = 1.35,
    ) -> "ResidualRiskMatrix":
        pair_risks: dict[tuple[str, str], PairRisk] = {}
        directed_pair_risks: dict[tuple[str, str], DirectedPairRisk] = {}
        for a, b in itertools.combinations(sorted(histories), 2):
            ha = finite(histories.get(a, []))
            hb = finite(histories.get(b, []))
            n = min(len(ha), len(hb))
            if n < 3:
                risk = PairRisk(a, b, 0.0, 0.0, 0.0, q_min_s, q_min_s, "insufficient_history", n, 0.0)
                pair_risks[pair_key(a, b)] = risk
                directed_pair_risks[(a, b)] = DirectedPairRisk(a, b, 0.0, 0.0, 0.0, q_min_s, q_min_s, "insufficient_history", n, 0.0)
                directed_pair_risks[(b, a)] = DirectedPairRisk(b, a, 0.0, 0.0, 0.0, q_min_s, q_min_s, "insufficient_history", n, 0.0)
                continue
            xa = ha[-n:]
            xb = hb[-n:]
            directed_ab = cls._directed_pair_risk(a, b, xa, xb, q_min_s, q_tail, tail_scale, cov_scale)
            directed_ba = cls._directed_pair_risk(b, a, xb, xa, q_min_s, q_tail, tail_scale, cov_scale)
            directed_pair_risks[(a, b)] = directed_ab
            directed_pair_risks[(b, a)] = directed_ba
            risk_cost = max(directed_ab.risk_cost_before_after, directed_ba.risk_cost_before_after)
            recommended_guard = max(directed_ab.recommended_guard_before_after, directed_ba.recommended_guard_before_after)
            q_tail_ij = max(directed_ab.q_tail_before_after, directed_ba.q_tail_before_after)
            q_cov_ij = max(directed_ab.q_cov_before_after, directed_ba.q_cov_before_after)
            rho_ij = min(directed_ab.rho_before_after, directed_ba.rho_before_after)
            burst_ratio = max(directed_ab.burst_ratio, directed_ba.burst_ratio)
            pair_type = directed_ab.residual_pair_type if directed_ab.risk_cost_before_after >= directed_ba.risk_cost_before_after else directed_ba.residual_pair_type
            pair_risks[pair_key(a, b)] = PairRisk(
                a,
                b,
                q_tail_ij,
                q_cov_ij,
                rho_ij,
                risk_cost,
                recommended_guard,
                pair_type,
                n,
                burst_ratio,
            )
        return cls(pair_risks, directed_pair_risks=directed_pair_risks, q_min_s=q_min_s)

    @staticmethod
    def _directed_pair_risk(
        before: str,
        after: str,
        hist_before: list[float],
        hist_after: list[float],
        q_min_s: float,
        q_tail: float,
        tail_scale: float,
        cov_scale: float,
    ) -> DirectedPairRisk:
        n = min(len(hist_before), len(hist_after))
        xb = hist_before[-n:]
        xa = hist_after[-n:]
        mb = mean(xb)
        ma = mean(xa)
        zb = [v - mb for v in xb]
        za = [v - ma for v in xa]
        z = [ib - ia for ib, ia in zip(zb, za)]
        positive = [max(0.0, v) for v in z]
        q_tail_ij = quantile(positive, q_tail)
        q_cov_ij = 1.645 * stdev(z)
        rho_ij = corr(xb, xa)
        p95_abs = quantile((abs(v) for v in z), 0.95)
        p50_abs = max(quantile((abs(v) for v in z), 0.50), 1e-9)
        burst_cut = max(0.010, 1.8 * p50_abs)
        burst_ratio = mean((1.0 if abs(v) > burst_cut else 0.0 for v in z), default=0.0)
        if rho_ij > 0.55 and q_tail_ij < 0.5 * max(q_cov_ij, q_min_s):
            pair_type = "same_direction_compatible"
        elif rho_ij < -0.20 or q_tail_ij > 1.15 * max(q_cov_ij, q_min_s):
            pair_type = "opposite_or_asymmetric_residual_risk"
        elif burst_ratio > 0.18 or p95_abs > 3.0 * p50_abs:
            pair_type = "heavy_tail_bursty_pair"
        else:
            pair_type = "mixed_residual_pair"
        recommended_guard = q_min_s + max(tail_scale * q_tail_ij, cov_scale * q_cov_ij) + 0.004 * burst_ratio
        risk_cost = q_tail_ij + 0.65 * q_cov_ij + max(0.0, -rho_ij) * 0.010 + burst_ratio * 0.012
        return DirectedPairRisk(before, after, q_tail_ij, q_cov_ij, rho_ij, risk_cost, recommended_guard, pair_type, n, burst_ratio)

    def get(self, a: str, b: str) -> PairRisk:
        return self.pair_risks.get(pair_key(a, b), PairRisk(a, b, 0.0, 0.0, 0.0, self.q_min_s, self.q_min_s, "missing_pair", 0, 0.0))

    def directed_get(self, before: str, after: str) -> DirectedPairRisk:
        return self.directed_pair_risks.get((before, after), DirectedPairRisk(before, after, 0.0, 0.0, 0.0, self.q_min_s, self.q_min_s, "missing_directed_pair", 0, 0.0))

    def guard(self, a: str, b: str, policy: str, fixed_guard_s: float = 0.018) -> float:
        return self.directed_guard(a, b, policy, fixed_guard_s=fixed_guard_s)

    def directed_guard(self, before: str, after: str, policy: str, fixed_guard_s: float = 0.018) -> float:
        risk = self.directed_get(before, after)
        if policy in {"nominal", "no_residual"}:
            return 0.0
        if policy in {"fixed", "fixed_guard"}:
            return fixed_guard_s
        if policy in {"gaussian", "gaussian_guard"}:
            return self.q_min_s + risk.q_cov_before_after
        if policy in {"tail", "rc_tail"}:
            return self.q_min_s + 1.15 * risk.q_tail_before_after
        if policy in {"cov", "rc_cov"}:
            return self.q_min_s + 1.35 * risk.q_cov_before_after
        if policy in {"full", "rc_full", "residual_aware"}:
            return risk.recommended_guard_before_after
        raise ValueError(f"unknown guard policy: {policy}")

    def route_risk(self, opp_ids: Iterable[str]) -> float:
        ids = list(opp_ids)
        return sum(self.get(a, b).risk_cost_ij for a, b in itertools.combinations(ids, 2))

    def directed_sequence_risk(self, ordered_ids: Iterable[str]) -> float:
        ids = list(ordered_ids)
        return sum(self.directed_get(a, b).risk_cost_before_after / max(j - i, 1) for i, a in enumerate(ids) for j, b in enumerate(ids) if i < j)


@dataclass
class CandidateFrame:
    slots: list[frozenset[str]]
    label: str = ""

    @classmethod
    def serial(cls, ordered_ids: list[str], label: str = "serial") -> "CandidateFrame":
        return cls([frozenset([opp_id]) for opp_id in ordered_ids], label=label)

    @property
    def opportunity_ids(self) -> list[str]:
        ids: list[str] = []
        for slot in self.slots:
            ids.extend(sorted(slot))
        return ids

    def slot_index(self, opp_id: str) -> int:
        for idx, slot in enumerate(self.slots):
            if opp_id in slot:
                return idx
        raise KeyError(opp_id)


@dataclass(frozen=True)
class ObjectiveWeights:
    alpha: float = 1.0
    beta: float = 0.30
    gamma: float = 14.0
    eta: float = 0.70
    lambda_route: float = 0.35


@dataclass
class FrameEvaluation:
    frame: CandidateFrame
    slot_starts_s: list[float]
    slot_guards_s: list[float]
    frame_length_s: float
    mean_packet_delay_s: float
    p95_packet_delay_s: float
    timing_collision_rate: float
    guard_overhead_s: float
    mean_guard_s: float
    residual_risk_cost: float
    route_nominal_cost: float
    objective_breakdown: dict[str, float]
    objective_total: float
    slot_count: int
    reuse_ratio: float
    average_opportunities_per_slot: float


@dataclass
class PlannedFrame:
    frame: CandidateFrame
    slot_starts_s: list[float]
    slot_guards_s: list[float]
    frame_length_s: float
    expected_mean_packet_delay_s: float
    expected_p95_packet_delay_s: float
    guard_overhead_s: float
    mean_guard_s: float
    directed_residual_risk_cost: float
    route_nominal_cost: float
    objective_breakdown: dict[str, float]
    objective_total: float
    slot_count: int
    reuse_ratio: float
    average_opportunities_per_slot: float
    planner_uses_realized_residual: bool = False


def greedy_reuse_frame(
    ordered_ids: list[str],
    graph: ConflictGraph,
    label: str,
    precedence: Iterable[tuple[str, str]] | None = None,
) -> CandidateFrame:
    precedes = set(precedence or [])
    slots: list[set[str]] = []
    placed: dict[str, int] = {}
    for opp_id in ordered_ids:
        earliest = 0
        for before, after in precedes:
            if after == opp_id and before in placed:
                earliest = max(earliest, placed[before] + 1)
        target = None
        for idx in range(earliest, len(slots)):
            if all(graph.compatible(opp_id, other) for other in slots[idx]):
                target = idx
                break
        if target is None:
            slots.append(set())
            target = len(slots) - 1
        slots[target].add(opp_id)
        placed[opp_id] = target
    return CandidateFrame([frozenset(slot) for slot in slots], label=label)


def boundary_guard(
    prev_slot: Iterable[str],
    curr_slot: Iterable[str],
    risk: ResidualRiskMatrix,
    policy: str,
    graph: ConflictGraph,
    fixed_guard_s: float,
) -> float:
    guards = []
    for a in prev_slot:
        for b in curr_slot:
            if graph.has_conflict(a, b):
                guards.append(risk.guard(a, b, policy, fixed_guard_s=fixed_guard_s))
    if not guards:
        for a in prev_slot:
            for b in curr_slot:
                guards.append(0.25 * risk.guard(a, b, policy, fixed_guard_s=fixed_guard_s))
    return max(guards) if guards else 0.0


def schedule_frame(
    opportunities: dict[str, TransmissionOpportunity],
    frame: CandidateFrame,
    risk: ResidualRiskMatrix,
    graph: ConflictGraph,
    guard_policy: str,
    fixed_guard_s: float = 0.018,
    min_tx_gap_s: float = 0.001,
) -> tuple[list[float], list[float]]:
    starts = [0.0]
    guards: list[float] = []
    for idx in range(1, len(frame.slots)):
        curr = frame.slots[idx]
        prev = frame.slots[idx - 1]
        min_start = starts[-1] + max(opportunities[o].tx_duration_s for o in prev) + min_tx_gap_s
        slot_guard = 0.0
        for prior_idx, prior_slot in enumerate(frame.slots[:idx]):
            prior_start = starts[prior_idx]
            for a in prior_slot:
                oa = opportunities[a]
                for b in curr:
                    if not graph.has_conflict(a, b):
                        continue
                    ob = opportunities[b]
                    guard = risk.directed_guard(a, b, guard_policy, fixed_guard_s=fixed_guard_s)
                    slot_guard = max(slot_guard, guard)
                    arrival_safe = prior_start + oa.nominal_delay_s + oa.tx_duration_s + guard - ob.nominal_delay_s
                    min_start = max(min_start, arrival_safe)
        guards.append(slot_guard)
        starts.append(max(min_start, 0.0))
    return starts, guards


def plan_frame(
    opportunities: dict[str, TransmissionOpportunity],
    frame: CandidateFrame,
    risk: ResidualRiskMatrix,
    graph: ConflictGraph,
    guard_policy: str,
    weights: ObjectiveWeights | None = None,
    fixed_guard_s: float = 0.018,
) -> PlannedFrame:
    weights = weights or ObjectiveWeights()
    starts, guards = schedule_frame(opportunities, frame, risk, graph, guard_policy, fixed_guard_s=fixed_guard_s)
    slot_of = {opp_id: idx for idx, slot in enumerate(frame.slots) for opp_id in slot}
    nominal_arrival_end = {}
    for opp_id, opp in opportunities.items():
        if opp_id not in slot_of:
            continue
        s = starts[slot_of[opp_id]]
        nominal_arrival_end[opp_id] = s + opp.nominal_delay_s + opp.tx_duration_s
    frame_length = 0.0
    for idx, slot in enumerate(frame.slots):
        if slot:
            frame_length = max(frame_length, starts[idx] + max(opportunities[o].tx_duration_s for o in slot))
    packet_delays = [nominal_arrival_end[o] for o in nominal_arrival_end]
    ids = list(nominal_arrival_end)
    route_nominal_cost = sum(opportunities[o].nominal_delay_s * opportunities[o].priority for o in ids)
    residual_risk_cost = 0.0
    for a, b in graph.conflict_pairs(ids):
        si = slot_of.get(a)
        sj = slot_of.get(b)
        if si is None or sj is None or si == sj:
            continue
        before, after = (a, b) if si < sj else (b, a)
        distance_weight = 1.0 / max(abs(si - sj), 1)
        residual_risk_cost += risk.directed_get(before, after).risk_cost_before_after * distance_weight
    guard_overhead = sum(guards)
    mean_delay = mean(packet_delays)
    p95_delay = quantile(packet_delays, 0.95)
    breakdown = {
        "frame_length": weights.alpha * frame_length,
        "mean_packet_delay": weights.beta * mean_delay,
        "residual_collision_risk": weights.gamma * residual_risk_cost,
        "guard_overhead": weights.eta * guard_overhead,
        "route_nominal_cost": weights.lambda_route * route_nominal_cost,
    }
    total = sum(breakdown.values())
    opp_count = len(ids)
    slot_count = len(frame.slots)
    avg_per_slot = opp_count / slot_count if slot_count else 0.0
    reuse_ratio = 1.0 - slot_count / opp_count if opp_count else 0.0
    return PlannedFrame(
        frame=frame,
        slot_starts_s=starts,
        slot_guards_s=guards,
        frame_length_s=frame_length,
        expected_mean_packet_delay_s=mean_delay,
        expected_p95_packet_delay_s=p95_delay,
        guard_overhead_s=guard_overhead,
        mean_guard_s=mean(guards),
        directed_residual_risk_cost=residual_risk_cost,
        route_nominal_cost=route_nominal_cost,
        objective_breakdown=breakdown,
        objective_total=total,
        slot_count=slot_count,
        reuse_ratio=reuse_ratio,
        average_opportunities_per_slot=avg_per_slot,
    )


def evaluate_frame_realized(
    opportunities: dict[str, TransmissionOpportunity],
    planned: PlannedFrame,
    risk: ResidualRiskMatrix,
    graph: ConflictGraph,
    residuals_k: dict[str, float],
) -> FrameEvaluation:
    slot_of = {opp_id: idx for idx, slot in enumerate(planned.frame.slots) for opp_id in slot}
    arrival_start: dict[str, float] = {}
    arrival_end: dict[str, float] = {}
    for opp_id, opp in opportunities.items():
        if opp_id not in slot_of:
            continue
        s = planned.slot_starts_s[slot_of[opp_id]]
        r = residuals_k.get(opp_id, 0.0)
        arrival_start[opp_id] = s + opp.nominal_delay_s + r
        arrival_end[opp_id] = arrival_start[opp_id] + opp.tx_duration_s
    collisions = 0
    checks = 0
    for a, b in itertools.combinations(arrival_start, 2):
        if not graph.has_conflict(a, b):
            continue
        checks += 1
        if arrival_start[a] < arrival_end[b] and arrival_start[b] < arrival_end[a]:
            collisions += 1
    packet_delays = [arrival_end[o] for o in arrival_end]
    return FrameEvaluation(
        frame=planned.frame,
        slot_starts_s=planned.slot_starts_s,
        slot_guards_s=planned.slot_guards_s,
        frame_length_s=planned.frame_length_s,
        mean_packet_delay_s=mean(packet_delays),
        p95_packet_delay_s=quantile(packet_delays, 0.95),
        timing_collision_rate=collisions / checks if checks else 0.0,
        guard_overhead_s=planned.guard_overhead_s,
        mean_guard_s=planned.mean_guard_s,
        residual_risk_cost=planned.directed_residual_risk_cost,
        route_nominal_cost=planned.route_nominal_cost,
        objective_breakdown=planned.objective_breakdown,
        objective_total=planned.objective_total,
        slot_count=planned.slot_count,
        reuse_ratio=planned.reuse_ratio,
        average_opportunities_per_slot=planned.average_opportunities_per_slot,
    )


def evaluate_frame(
    opportunities: dict[str, TransmissionOpportunity],
    frame: CandidateFrame,
    risk: ResidualRiskMatrix,
    graph: ConflictGraph,
    residuals: dict[str, float],
    guard_policy: str,
    weights: ObjectiveWeights | None = None,
    fixed_guard_s: float = 0.018,
) -> FrameEvaluation:
    planned = plan_frame(opportunities, frame, risk, graph, guard_policy, weights=weights, fixed_guard_s=fixed_guard_s)
    return evaluate_frame_realized(opportunities, planned, risk, graph, residuals)


def summarize_rows(rows: list[dict[str, object]], group_keys: list[str], metric_keys: list[str]) -> list[dict[str, object]]:
    groups: dict[tuple[object, ...], list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        groups[tuple(row.get(k, "") for k in group_keys)].append(row)
    out: list[dict[str, object]] = []
    for key, vals in sorted(groups.items()):
        item = {k: v for k, v in zip(group_keys, key)}
        item["cycle_count"] = len(vals)
        for metric in metric_keys:
            series = [float(v.get(metric, math.nan)) for v in vals]
            item[f"{metric}_mean"] = mean(series, default=math.nan)
            item[f"{metric}_p95"] = quantile(series, 0.95, default=math.nan)
        out.append(item)
    return out
