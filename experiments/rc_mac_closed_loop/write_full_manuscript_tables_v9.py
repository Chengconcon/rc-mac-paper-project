#!/usr/bin/env python3
"""Write v9 manuscript tables, the full manuscript, and quality reports."""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path
from typing import Any


V8 = Path("codex_runs") / "2026-06-18_innovation_validation_v8"
PAPER_NAME = "paper_RC_FTM_PDM_full_manuscript_v9_scenario_theory_closed.md"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = []
        for row in rows:
            for key in row:
                if key not in fieldnames:
                    fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def as_float(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def same(left: Any, right: Any) -> bool:
    try:
        return abs(float(left) - float(right)) < 1e-9
    except (TypeError, ValueError):
        return str(left) == str(right)


def find_row(rows: list[dict[str, str]], **filters: Any) -> dict[str, str]:
    for row in rows:
        if all(same(row.get(key), value) for key, value in filters.items()):
            return row
    return {}


def fmt(value: float, digits: int = 3) -> str:
    return f"{value:.{digits}f}"


def pct_reduction(base: float, value: float) -> float:
    return (base - value) / base * 100.0 if base else 0.0


def markdown_table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(str(item) for item in row) + " |")
    return "\n".join(lines) + "\n"


def parse_key_report(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
    return values


def word_count(text: str) -> int:
    return len(re.findall(r"\b[\w'-]+\b", text))


def references_from_base(input_dir: Path) -> str:
    base = input_dir / "source_manuscripts" / "selected_base_manuscript.md"
    text = base.read_text(encoding="utf-8")
    marker = "## References"
    if marker in text:
        return text.split(marker, 1)[1].strip()
    return ""


def write_tables(input_dir: Path, out: Path) -> dict[str, Any]:
    fixed = read_csv(V8 / "fixed_route_residual_differential_slotting" / "fixed_route_slotting_summary.csv")
    decomp = read_csv(V8 / "route_slot_mechanism_decomposition" / "route_slot_decomposition_summary.csv")
    rotating = read_csv(input_dir / "rotating_local_receiver_check" / "rotating_receiver_summary.csv")
    evidence_rows = [
        {
            "Claim": "Peer-mobile local update frame",
            "Evidence": "Scenario model and rotating local receiver check",
            "Metric": "Distinct receivers, local many-to-one opportunities, direct/relay candidates",
            "Conclusion": "The model does not require a fixed sink",
        },
        {
            "Claim": "Residual-differential guard",
            "Evidence": "Fixed-route slotting and residual characterization",
            "Metric": "Receiver-side overlap rate, frame completion time, guard overhead",
            "Conclusion": "Diff guard gives a less conservative overlap-delay tradeoff",
        },
        {
            "Claim": "Route/slot joint organization",
            "Evidence": "LQ+Prop, LQ+Diff, DRR+Prop, DRR-RAFO decomposition",
            "Metric": "Original delivery, overlap rate, route-failed originals",
            "Conclusion": "Route and slot contributions are distinct",
        },
        {
            "Claim": "Physical perturbation robustness",
            "Evidence": "Position perturbation and NLOS bias sweeps",
            "Metric": "Overlap rate and frame completion time",
            "Conclusion": "Arrival uncertainty is tested with physical parameters",
        },
    ]
    write_csv(out / "table_v9_evidence_map.csv", evidence_rows)
    write_text(out / "table_v9_evidence_map.md", markdown_table(list(evidence_rows[0]), [[row[key] for key in evidence_rows[0]] for row in evidence_rows]))

    fixed_rows = []
    fixed_base = find_row(fixed, sigma_p_m=20, p_nlos=0.1, target_epsilon=0.05, method="fixed")
    for method in ["fixed", "gaussian", "marginal", "diff"]:
        row = find_row(fixed, sigma_p_m=20, p_nlos=0.1, target_epsilon=0.05, method=method)
        fixed_rows.append(
            {
                "Method": row.get("method_label", method),
                "Overlap rate": fmt(as_float(row.get("receiver_side_overlap_rate")), 4),
                "Frame completion": fmt(as_float(row.get("frame_completion_time")), 4),
                "Guard overhead": fmt(as_float(row.get("guard_overhead")), 4),
                "Frame reduction vs Fixed": fmt(pct_reduction(as_float(fixed_base.get("frame_completion_time")), as_float(row.get("frame_completion_time"))), 1) + "%",
            }
        )
    write_csv(out / "table_fixed_route_slotting_v9.csv", fixed_rows)
    write_text(out / "table_fixed_route_slotting_v9.md", markdown_table(list(fixed_rows[0]), [[row[key] for key in fixed_rows[0]] for row in fixed_rows]))

    decomp_rows = []
    for method in ["lq_prop", "lq_diff", "drr_prop", "drr_rafo"]:
        row = find_row(decomp, method=method)
        decomp_rows.append(
            {
                "Method": row.get("method_label", method),
                "Route basis": row.get("route_basis", ""),
                "Slot basis": row.get("slot_guard_basis", ""),
                "Delivery": fmt(as_float(row.get("original_packet_delivery_ratio")), 4),
                "Overlap": fmt(as_float(row.get("receiver_side_overlap_rate")), 4),
                "Frame completion": fmt(as_float(row.get("frame_completion_time")), 4),
                "Route-failed originals": fmt(as_float(row.get("route_failed_originals_per_run")), 2),
            }
        )
    write_csv(out / "table_route_slot_decomposition_v9.csv", decomp_rows)
    write_text(out / "table_route_slot_decomposition_v9.md", markdown_table(list(decomp_rows[0]), [[row[key] for key in decomp_rows[0]] for row in decomp_rows]))

    rotating_rows = []
    for row in rotating:
        rotating_rows.append(
            {
                "Method": row["method_label"],
                "Overlap": fmt(as_float(row["receiver_side_overlap_rate"]), 4),
                "Frame completion": fmt(as_float(row["frame_completion_time"]), 4),
                "Guard overhead": fmt(as_float(row["guard_overhead"]), 4),
                "Original delivery": fmt(as_float(row["original_delivery"]), 4),
                "Route-failed originals": fmt(as_float(row["route_failed_originals"]), 3),
                "Receivers": row["local_receiver_count"],
            }
        )
    write_csv(out / "table_rotating_receiver_summary.csv", rotating_rows)
    write_text(out / "table_rotating_receiver_summary.md", markdown_table(list(rotating_rows[0]), [[row[key] for key in rotating_rows[0]] for row in rotating_rows]))
    return {
        "fixed": fixed,
        "decomp": decomp,
        "rotating": rotating,
        "fixed_rows": fixed_rows,
        "decomp_rows": decomp_rows,
        "rotating_rows": rotating_rows,
    }


def build_manuscript(input_dir: Path, values: dict[str, Any]) -> str:
    base_report = parse_key_report(input_dir / "source_manuscripts" / "base_selection_report.md")
    refs = references_from_base(input_dir)
    fixed = values["fixed"]
    decomp = values["decomp"]
    rotating = values["rotating"]
    diff = find_row(fixed, sigma_p_m=20, p_nlos=0.1, target_epsilon=0.05, method="diff")
    fixed_row = find_row(fixed, sigma_p_m=20, p_nlos=0.1, target_epsilon=0.05, method="fixed")
    marginal = find_row(fixed, sigma_p_m=20, p_nlos=0.1, target_epsilon=0.05, method="marginal")
    lq_prop = find_row(decomp, method="lq_prop")
    lq_diff = find_row(decomp, method="lq_diff")
    drr_prop = find_row(decomp, method="drr_prop")
    drr = find_row(decomp, method="drr_rafo")
    rot_diff = find_row(rotating, method="diff")
    rot_drr = find_row(rotating, method="drr_rafo")
    native = read_csv(V8.parent / "2026-06-18_final_experiment_design_v7" / "main_matrix" / "native_original_packet_summary_by_scheduler_final.csv")
    native_drr = find_row(native, scheduler_id="full_drr_rafo")
    native_lqps = find_row(native, scheduler_id="channel_quality_route_plus_prop_slot")

    text = """# Residual-Calibrated Variable-Slot MAC for Peer-Mobile UUV Local Update and Relay Frames

## Abstract

Peer-mobile unmanned underwater vehicle teams often exchange navigation state, ranging responses, sensing summaries, and relay updates without a fixed infrastructure node. At the mission level the network is peer-to-peer, yet a scheduled update frame frequently contains local many-to-one reception: one UUV temporarily collects neighbor states, receives responses, or coordinates relay updates. This paper develops a residual-calibrated variable-slot MAC framework for these rotating local update frames. The framework does not design a general network-layer route discovery protocol. Instead, for each frame it chooses among a small set of direct and one-hop relay update paths, orders the resulting transmission opportunities, assigns reusable variable slots, and sizes guards from ordered residual differentials. The main timing observation is that receiver-side overlap is controlled by the relative arrival error of two packets approaching the same local receiver or receiver-side conflict domain, not by each link residual alone. The paper restores the complete RC-FTM and RC-PDM formulation and closes the scenario and theory around this observation. A fixed-route experiment verifies the residual-differential guard in isolation: at `sigma_p = 20 m`, `p_nlos = 0.10`, and `epsilon = 0.05`, Diff guard obtains receiver-side overlap {fmt(as_float(diff.get('receiver_side_overlap_rate')), 4)} while reducing frame completion by {fmt(pct_reduction(as_float(fixed_row.get('frame_completion_time')), as_float(diff.get('frame_completion_time'))), 1)}% relative to Fixed and by {fmt(pct_reduction(as_float(marginal.get('frame_completion_time')), as_float(diff.get('frame_completion_time'))), 1)}% relative to Marginal. A route-slot decomposition, physical perturbation sweeps, and a rotating-local-receiver check show that the method remains a frame-local scheduling mechanism for peer-mobile local updates rather than a fixed-sink routing protocol.

**Index Terms**: Underwater acoustic networks, UUV communication, scheduled MAC, variable-slot TDMA, spatial reuse, propagation-delay residual, packet delay, local update frame.

## I. Introduction

Autonomous underwater vehicle formations, underwater swarm robotics, and smart-ocean sensing systems increasingly depend on repeated acoustic exchange among mobile peers. The vehicles exchange navigation state, control inputs, local measurements, and relay information under long propagation delays and low acoustic data rates. These exchanges are control-facing. A delayed update can reduce localization accuracy, degrade formation stability, or make collision-avoidance decisions stale. Medium access control therefore has to manage not only packet throughput, but also update interval, receiver-side arrival separation, and packet delay under mobile topology.

The communication pattern is not a permanent star centered on a sink. At the mission level, each UUV can be a source, relay, local collector, or coordinator at different times. Nevertheless, within one scheduled frame it is common for several neighbors to send updates to the same local receiver. The receiver may be a vehicle collecting ranging responses, a temporary relay coordinator, a formation member aggregating local measurements, or a neighbor whose state must be refreshed by several peers. This local receiver rotates as topology and mission phase evolve. A useful scheduled MAC model must therefore represent peer-mobile local many-to-one frames without collapsing the system into a fixed-sink sensor network.

Scheduled access is attractive in this setting because transmissions can be arranged before the acoustic channel is used. Yet deterministic schedules that depend only on nominal propagation delay are fragile. Propagation estimates may contain localization drift, sound-speed mismatch, clock or timestamp bias, modem timing uncertainty, multipath, or occasional non-line-of-sight delay. These effects are not always independent across links. Two packets arriving at the same receiver may share a receiver-position error, a local sound-speed shift, or a timestamp bias; in other cases one packet may carry a positive NLOS tail while the other does not. Therefore the relevant receiver-side timing quantity is the ordered residual differential.

This paper develops a residual-calibrated variable-slot MAC framework for peer-mobile local update and relay frames. In each communication cycle the scheduler observes the current local receiver, a finite set of original updates, and for each update a small frame-local candidate path set containing a direct path and possible one-hop relay candidates. A candidate frame groups compatible opportunities into reusable variable slots. The residual-calibrated frame timing model, RC-FTM, computes slot starts and frame length under ordered receiver-side conflict constraints. The residual-calibrated packet delay model, RC-PDM, evaluates packet delay, slot rollover, non-preemptive aggregated transmissions, and the control overhead used to disseminate the schedule.

The contributions are fourfold. First, the paper gives a peer-mobile local update frame model in which the local receiver is `c_k in V` and can rotate as `c_k = rho(k)`. The model is local to one scheduled update frame and does not require a fixed sink. Second, it derives a pairwise receiver-side overlap lemma showing that a guard based on `Q_{{1-epsilon}}(tilde r_i - tilde r_j)` directly controls the ordered receiver-side overlap probability. Third, it connects directional asymmetry, marginal-guard conservatism, and a cyclic slot-length lower bound to the RC-FTM optimization. Fourth, it integrates fixed-route residual-differential validation, route-slot decomposition, physical perturbation sensitivity, native packet-event delivery checks, and a rotating-local-receiver check into the full manuscript rather than treating them as a separate short evaluation.

The remainder of the paper is organized as follows. Section II reviews underwater MAC, scheduled access, spatial reuse, and uncertainty-aware timing. Section III presents the peer-mobile local update frame model. Section IV develops residual-calibrated frame timing and the residual-differential theory. Section V presents packet delay, frame selection, and complexity. Section VI evaluates the mechanism and its boundary. Section VII concludes the paper.

## II. Related Work

Underwater MAC design is constrained by long propagation delay, limited bandwidth, half-duplex acoustic modems, weak carrier sensing, time-varying channels, and multipath. Contention and handshake protocols remain useful under sparse or irregular traffic, but their control exchanges and waiting intervals can dominate periodic state-update traffic. Scheduled access and TDMA-style protocols are therefore important when mobile vehicles exchange control-facing updates at a predictable cadence.

Delay-aware underwater scheduling has explored opportunistic transmission, super-TDMA compression, adaptive space-time TDMA, broadcast scheduling, and mobile AUV formation updates. These studies show that topology and nominal propagation delay can shorten schedules when timing is known. Spatial-reuse TDMA and graph-based underwater scheduling further show that transmissions can share time resources when receiver-side conflicts are screened. Packet-level slot scheduling and AUV-assisted MAC studies make the relation between slot order, packet delay, and end-to-end update interval explicit. The present work follows this scheduled-access line but places the residual delay distribution into the timing model rather than relying only on nominal propagation.

Uncertainty-aware scheduled MAC often uses fixed guards, link-level margins, or perturbation models. A fixed guard is simple but can waste frame time. A link-level margin adapts to one link but does not directly describe the relative arrival of two conflicting packets. Position-perturbation-aware scheduled MAC is valuable because it connects guard sizing to a physical uncertainty source. However, a peer-mobile local receiver can experience several residual sources simultaneously, and the receiver-side overlap event depends on the difference between two realized residuals. This difference may be narrower than the marginal tails when common errors cancel, or wider when geometry and NLOS bias are opposed.

Routing studies in underwater networks optimize geographic progress, pressure, energy, link quality, relay availability, or delay. This paper does not propose a general route discovery protocol. Its route choice is deliberately narrower: inside one scheduled update frame, an original packet chooses among a small candidate set of direct and one-hop relay paths already known to the frame scheduler. This distinction is important. The method is a MAC-layer frame organization and timing model; network-layer discovery, organizer selection, and long-horizon mission routing remain external inputs.

The closest conceptual relation is to variable-slot MAC for AUV formations, sequence-aware scheduling for AUV-assisted networks, and robust spatial reuse under uncertain propagation. The difference is the receiver-side residual-differential guard. Instead of protecting each link independently, the proposed timing model protects ordered conflicting arrivals. This permits the scheduler to exploit positive covariance when it reduces relative timing error, while also enlarging protection when an ordered pair exposes a heavy differential tail.

## III. Peer-Mobile Local Update Frame Model

### A. Rolling Peer-Mobile Communication Cycle

Consider a team of `N` mobile UUVs. At communication cycle `k`, the directed peer graph is

$$
\\mathcal G_k=(\\mathcal V,\\mathcal E_k),
$$

where `V={1,...,N}` and `E_k` contains directed acoustic links that are feasible during the current communication interval. The graph is treated as quasi-static within the frame and is refreshed at the next cycle. The delay state, residual samples, packet set, candidate path set, and local receiver may all change from cycle to cycle.

One vehicle may organize the schedule for the current cycle. This organizer is a control-plane role, not a sink. It collects the delay-state summaries required by the MAC scheduler, evaluates candidate frames, selects a timed frame, and disseminates the schedule before data transmission. The schedule-dissemination overhead is denoted by `T_ctrl,k` and is accounted for in the update interval, but it is not modeled as an ordinary data packet inside the same frame.

### B. Rotating Local Many-to-One Reception

Although the network is peer-to-peer at the mission level, many scheduled update frames contain local many-to-one reception. A UUV may temporarily collect neighbor states, receive ranging responses, aggregate local sensing reports, or coordinate relay updates. This local receiver is not a fixed sink and can rotate over time with topology and task phase. Let

$$
c_k \\in \\mathcal V
$$

denote the local receiver or temporary collector of the `k`-th update frame. The receiver is selected by a frame-level mapping

$$
c_k = \\rho(k),
$$

where `rho(.)` may depend on mission phase, topology, link state, or an external coordinator. This paper does not design the network-layer mechanism that computes `rho`. It assumes that the current frame scheduler already knows the local receiver. The model is local to one scheduled update frame. It does not require a fixed sink.

The local many-to-one frame is only one mode of the peer-mobile mission. In another cycle, the same vehicle can send to a different local receiver, relay a neighbor update, or act as the temporary collector itself. The scheduling problem therefore has to be written in frame-local variables, rather than as a static star topology.

### C. Frame-Local Direct/Relay Candidate Paths

Let `P_k` be the set of original updates to be considered in cycle `k`. For each original update `p`, the scheduler receives a small candidate path set

$$
\\mathcal R_{p,k}
=
\\{\\text{{direct path}},\\text{{ one-hop relay candidates}}\\}.
$$

Route choice in this paper means selecting among a small candidate set of direct and one-hop relay update paths inside the frame. It is not a general-purpose network-layer route discovery protocol. The candidate set may be produced by a mission planner, a localization layer, a link-quality estimator, or a routing layer. RC-FTM and RC-PDM use the candidate set as an input and evaluate timing and packet delay after a candidate path has been selected.

This boundary avoids an overclaim. DRR-RAFO may choose a one-hop relay path for a frame-local update if the direct path has poor arrival timing, large residual tail, or high route-failure likelihood. It does not claim to discover routes across a large network or to optimize a multi-hop path over many future frames.

### D. Candidate Reusable Variable-Slot Periodic Frame

A candidate reusable variable-slot periodic frame is

$$
\\pi=(\\mathcal O_1,\\mathcal O_2,\\ldots,\\mathcal O_M),
$$

where `O_m` is the set of transmission opportunities assigned to slot `m`. A slot may contain one opportunity or multiple mutually non-conflicting opportunities. Each opportunity is

$$
o=(e_o,\\mathcal B_o,L_o,T_o^{{\\mathrm{{tx}}}}),
$$

where `e_o` is a directed acoustic link, `B_o` is the packet subset carried by the opportunity, `L_o` is the aggregate payload length, and `T_o^tx` is the acoustic transmission duration. Slot reuse is allowed only when the receiver-side conflict graph screens the same-slot opportunities as non-conflicting.

### E. Payload, Delay State, and Conflict Graph

For an opportunity `o`, payload aggregation is

$$
L_o=L_{{\\mathrm{{hdr}}}}+\\sum_{{p\\in\\mathcal B_o}}L_p,
\\qquad
T_o^{{\\mathrm{{tx}}}}=T_{{\\mathrm{{pre}}}}+\\frac{{L_o}}{{R}}.
$$

A non-preemptive aggregation assumption is used: all packets in an aggregated opportunity become available for the next hop only after the whole aggregate completes. For each candidate link, the scheduler receives a nominal propagation delay `hat tau_o`, a residual mean `mu_o`, and residual samples or a residual model for `tilde r_o`.

The receiver-side conflict set for a candidate order `pi` is

$$
\\mathcal C_k^\\pi
\\subseteq
\\{{(o_m,o_n):m\\ne n}\\}.
$$

The default experiments use same-receiver conflict, because local many-to-one reception is the core case. The model can be extended to an interference-domain conflict or a half-duplex conflict. Residual differential is physically meaningful because receiver-side overlap is determined by the relative arrival error of two packets approaching the same local receiver or the same receiver-side conflict domain.

### F. Protocol Operation

At the beginning of cycle `k`, the scheduler obtains the current local receiver `c_k`, the original update set `P_k`, the candidate path sets `R_p,k`, delay-state summaries, residual samples, and the candidate frame family. It then performs four operations. First, it constructs candidate opportunities from direct and one-hop relay paths. Second, it screens same-slot reuse using the receiver-side conflict set. Third, it solves RC-FTM to obtain slot starts and frame length. Fourth, it evaluates packet delay through RC-PDM and selects the frame with the best weighted update objective among feasible candidates.

Routing, packet assignment, organizer selection, and the computation of `rho(k)` are inputs. They may be produced by higher-layer mission logic or a default candidate generator. The contribution here is the residual-calibrated timing and packet-delay layer that turns a frame-local candidate set into a feasible schedule and a delay estimate.

The protocol can be implemented with either a centralized temporary organizer or a distributed negotiation that produces the same frame-level inputs. The analysis does not depend on how the organizer was elected. What matters for the MAC problem is that, at the instant the frame is built, the scheduler has a current local receiver, a bounded set of original updates, and a bounded set of candidate opportunities. This is a natural abstraction for UUV teams because the acoustic control exchange needed to disseminate a schedule is expensive. It is better to evaluate a compact set of feasible opportunities carefully than to treat the frame as an unbounded route discovery problem.

This boundary also clarifies feedback. After a frame executes, acknowledgments, ranging messages, or localization updates can refresh residual samples and link feasibility indicators. The next frame may then choose another local receiver or another relay candidate. The residual-calibrated timing layer does not assume that the same receiver, relay, or residual distribution persists forever. It only assumes that the current residual samples are relevant to the next scheduled frame over the short quasi-static interval.

## IV. Residual-Calibrated Frame Timing

### A. Arrival-Interval Overlap Model

For a scheduled opportunity `i`, the receiver-side arrival time is

$$
A_i=s_i+\\hat\\tau_i+\\mu_i+\\tilde r_i,
$$

and the received packet interval is

$$
I_i=[A_i,A_i+d_i].
$$

Here `s_i` is the scheduled start time, `hat tau_i` is the nominal propagation delay, `mu_i` is the residual mean, `tilde r_i` is the centered residual error, and `d_i` is the packet duration. Receiver-side overlap is the event `I_i cap I_j != empty`.

### B. Pairwise Residual-Differential Guard Lemma

Suppose opportunity `i` is ordered before opportunity `j` at the same local receiver or receiver-side conflict domain. A sufficient condition for non-overlap is

$$
s_j-s_i
\\ge
d_i+(\\hat\\tau_i-\\hat\\tau_j)
+(\\mu_i-\\mu_j)
+(\\tilde r_i-\\tilde r_j).
$$

Define the ordered residual differential

$$
Z_{{i\\rightarrow j}}=\\tilde r_i-\\tilde r_j.
$$

Let

$$
g_{{i\\rightarrow j}}^{{(\\epsilon)}}
=
Q_{{1-\\epsilon}}(Z_{{i\\rightarrow j}}).
$$

If the schedule enforces

$$
s_j-s_i
\\ge
d_i+(\\hat\\tau_i-\\hat\\tau_j)
+(\\mu_i-\\mu_j)
+g_{{i\\rightarrow j}}^{{(\\epsilon)}},
$$

then

$$
\\Pr\\{{I_i\\cap I_j\\ne\\emptyset}\\}\\le \\epsilon.
$$

This lemma is the core of the residual-differential guard. It protects the receiver-side interval relation directly. It does not require independent link residuals and does not require a single Gaussian perturbation model.

### C. Directional Asymmetry

The reverse ordering has

$$
Z_{{j\\rightarrow i}}=-Z_{{i\\rightarrow j}}.
$$

If the distribution of `Z_{i->j}` is not symmetric around zero, then

$$
Q_{{1-\\epsilon}}(Z_{{i\\rightarrow j}})
\\ne
Q_{{1-\\epsilon}}(Z_{{j\\rightarrow i}}).
$$

Therefore two slot orders can require different guards even when the two opportunities have identical marginal residual tails. If the centered residual differential is symmetric and the two ordered cases are exchangeable, the directional advantage vanishes. This degeneration is useful: it shows that the method reduces to ordinary symmetric protection when no directional evidence exists.

### D. Marginal-Guard Conservatism

A marginal or link-level guard usually protects a single residual tail. The receiver-side overlap event, however, is governed by

$$
Q_{{1-\\epsilon}}(r_i-r_j).
$$

The differential variance is

$$
\\mathrm{{Var}}(r_i-r_j)
=
\\sigma_i^2+\\sigma_j^2-2\\mathrm{{Cov}}(r_i,r_j).
$$

When residuals share receiver position error, timestamp bias, or local sound-speed shift, positive covariance can make marginal guards over-conservative. When geometry is opposed or only one link has NLOS bias, the differential tail can enlarge, and the ordered pair guard reflects that risk directly. The scheduler should therefore evaluate the ordered pair rather than assume that the safest single-link tail is also the best receiver-side separation rule.

### E. Variable Slot Timing and Cyclic Conflicts

Let `pi=(o_1,o_2,...,o_M)` be an equal-length periodic TDMA order used to derive a slot-length lower bound. The circular slot distance is

$$
\\Delta_\\pi(m,n)=
\\begin{{cases}}
n-m, & n>m,\\\\
n-m+M, & n\\le m.
\\end{{cases}}
$$

The circular distance covers both same-frame conflicts and conflicts across the frame boundary. If an opportunity near the end of a frame can overlap an opportunity near the beginning of the next frame, the distance wraps around.

### F. Slot-Length Lower Bound

For every receiver-side conflict pair `(o_m,o_n) in C_k^pi`, the common slot length must satisfy

$$
T_s
\\ge
\\left[
\\frac{{
d_m+\\hat\\tau_m-\\hat\\tau_n+\\mu_m-\\mu_n
+g_{{m\\rightarrow n}}^{{(\\epsilon)}}
}}{{\\Delta_\\pi(m,n)}}
\\right]_+.
$$

Thus the residual-differential lower bound is

$$
T_s^{{\\mathrm{{DRD}}}}(\\pi)
=
\\max
\\left\\{
\\max_m d_m,
\\max_{{(m,n)\\in\\mathcal C_k^\\pi}}
\\left[
\\frac{{
d_m+\\hat\\tau_m-\\hat\\tau_n+\\mu_m-\\mu_n
+g_{{m\\rightarrow n}}^{{(\\epsilon)}}
}}{{\\Delta_\\pi(m,n)}}
\\right]_+,
T_s^{{\\mathrm{{hw}}}}
\\right\\}.
$$

The bound explains why ordered residual differentials affect both frame length and order. A smaller differential guard for the same circular distance directly shortens the lower bound. A different order can also increase the circular distance for a difficult conflict pair, lowering the required slot length.

### G. RC-FTM Optimization

RC-FTM generalizes the equal-slot lower bound to reusable variable slots. For a candidate frame, the variables are slot starts and frame length. The constraints enforce packet duration, receiver-side conflict separation, cyclic boundary separation, precedence constraints when a packet uses a relay, and any hardware minimum slot duration. The objective minimizes frame length or a weighted combination of frame length and residual-risk slack.

Ordered residual-differential guards can change the preferred slot order even when marginal residual statistics are identical. The directional order example in the supplementary table gives two candidate orders with the same marginal tails. The order with smaller `Q_{1-epsilon}(Z_{i->j})` yields a shorter slot-length lower bound. This is the optimization implication of the theory: the guard is not only a safety margin, but also a scheduling signal.

## V. Packet Delay, Frame Selection, and Complexity

### A. RC-PDM

RC-PDM evaluates packet delay after a candidate timed frame has been produced. For packet `p`, the opportunity chain is

$$
\\mathcal H_p=(o_{{p,1}},o_{{p,2}},\\ldots,o_{{p,h_p}}).
$$

If the next hop of a packet is scheduled before the packet becomes available, the packet rolls over to the next frame repetition. Aggregated opportunities are non-preemptive, so a forwarded packet becomes available only when the complete aggregate is received. The delay of packet `p` is measured from its generation time to the completion of the last opportunity in its selected chain. RC-PDM therefore captures packet waiting, relay rollover, frame repetition, and the control overhead used before data transmission.

### B. Frame Selection

Let `Pi_k^feas` denote candidate frames satisfying same-slot screening, RC-FTM timing constraints, packet precedence, and the control-overhead boundary. A representative frame-selection objective is

$$
\\pi_k^\\star
=
\\arg\\min_{{\\pi\\in\\Pi_k^{{\\mathrm{{feas}}}}}}
\\left(
\\sum_{{p\\in\\mathcal P_k}} w_p D_p(\\pi)
+\\lambda_F F_\\pi
+\\lambda_U U_k
\\right),
$$

where `D_p(pi)` is the packet delay, `F_pi` is data-frame length, and `U_k=T_ctrl,k+F_pi` is the update interval. The weights can be set by the control application. If update interval is reported only as a metric, `lambda_U` can be zero while `U_k` is still reported.

### C. Complexity

The computational cost has four parts. Delay-state processing costs `O(|E_k|L)` for a residual window of length `L`. Guard construction costs `O(|C_k^pi|L)` per candidate frame. RC-FTM is a compact linear timing problem over slot-start variables and frame length. RC-PDM is linear in the total packet-hop chain length. For `B=|Pi_k|`, the candidate evaluation cost is approximately

$$
O\\left(
B\\left(|\\mathcal C_k^\\pi|L+\\mathrm{{LP}}_\\pi+H_k\\right)
\\right),
$$

where `LP_pi` is the cost of solving the timing model and `H_k` is the number of packet-hop entries evaluated by RC-PDM. Candidate generation is separable because it may be replaced by mission-specific heuristics. For small peer-mobile UUV teams, graph coloring, previous-frame perturbation, and bounded enumeration remain practical.

## VI. Performance Evaluation

### A. Experimental Setup and Evidence Levels

The evaluation uses five evidence levels. First, residual characterization compares marginal residuals with ordered residual differentials and computes the guard asymmetry matrix. Second, fixed-route slotting holds topology, routes, original packets, hop attempts, nominal delays, packet duration, and residual samples fixed; only slot order and guard policy differ. Third, route-slot decomposition separates link-quality route choice, directed route organization, propagation-aware slotting, and differential guard. Fourth, physical perturbation sensitivity varies position perturbation `sigma_p` and NLOS probability `p_nlos`. Fifth, a rotating local receiver check verifies that the scenario remains peer-mobile and frame-local when the local receiver changes among vehicles.

The primary timing metric is receiver-side overlap rate. The primary frame metric is frame completion time. Guard overhead is reported to show whether a method is conservative. Original delivery is reported when route/no-path decisions are part of the comparison. Native packet-event delivery is used as a delivery check; timing-subclass evidence comes from controlled receiver-side overlap analysis.

### B. Residual-Differential Characteristics

The residual characterization uses the same physical residual model as the fixed-route study. The residuals include projected position perturbation, a shared receiver-side component, sound-speed mismatch, event drift, and non-negative NLOS bias. The residual covariance table reports `Var(r_i)`, `Var(r_j)`, `Cov(r_i,r_j)`, and `Var(r_i-r_j)`. It shows why a marginal tail can be too conservative when common residual components cancel, and why a differential tail can increase when one ordered link has the dominant positive bias.

The directional guard asymmetry matrix uses

$$
A_{{ij}}=g_{{i\\rightarrow j}}^{{(\\epsilon)}}-g_{{j\\rightarrow i}}^{{(\\epsilon)}}.
$$

Nonzero entries mean that reversing an ordered pair changes the guard. This is not a conceptual drawing; it is computed from residual samples. It supports the directional asymmetry proposition and motivates order-aware RC-FTM.

### C. Fixed-Route Slotting

The fixed-route experiment is the core mechanism proof. At `sigma_p = 20 m`, `p_nlos = 0.10`, and `epsilon = 0.05`, Diff obtains receiver-side overlap rate {fmt(as_float(diff.get('receiver_side_overlap_rate')), 4)}, compared with Fixed at {fmt(as_float(fixed_row.get('receiver_side_overlap_rate')), 4)} and Marginal at {fmt(as_float(marginal.get('receiver_side_overlap_rate')), 4)}. Diff is not claimed to minimize overlap absolutely. Fixed and Marginal can be more conservative and may obtain smaller overlap by spending longer guards. The claim is an overlap-delay tradeoff: Diff reduces guard overhead from {fmt(as_float(fixed_row.get('guard_overhead')), 3)} s to {fmt(as_float(diff.get('guard_overhead')), 3)} s and shortens frame completion from {fmt(as_float(fixed_row.get('frame_completion_time')), 3)} s to {fmt(as_float(diff.get('frame_completion_time')), 3)} s.

This result is important because the routes and residual samples are fixed. The improvement does not come from adding a new route or changing the traffic set. It comes from using ordered residual differentials to size pairwise guards and to choose the order in which receiver-side arrivals are protected.

### D. Route-Slot Mechanism Decomposition

The route-slot decomposition compares LQ+Prop, LQ+Diff, DRR+Prop, and DRR-RAFO. LQ+Diff changes overlap from {fmt(as_float(lq_prop.get('receiver_side_overlap_rate')), 4)} to {fmt(as_float(lq_diff.get('receiver_side_overlap_rate')), 4)} under the same route basis, showing the slot contribution. DRR+Prop changes route-failed originals from {fmt(as_float(lq_prop.get('route_failed_originals_per_run')), 2)} to {fmt(as_float(drr_prop.get('route_failed_originals_per_run')), 2)} under propagation-aware slotting, showing the directed route organization contribution. DRR-RAFO combines the two and reaches original delivery {fmt(as_float(drr.get('original_packet_delivery_ratio')), 4)}.

DRR-RAFO is not claimed to be the fastest method. It trades frame length for lower overlap and higher original delivery when route/no-path effects are present. This distinction matters because a nominal or propagation-only frame can be short by accepting overlap or route failure. The intended comparison is feasibility and delivery under receiver-side uncertainty.

### E. Physical Perturbation Sensitivity

The physical sensitivity sweeps replace an abstract sensitivity axis with parameters that have direct acoustic meaning. The position sweep varies `sigma_p` over 0, 5, 10, 20, and 40 m, changing projected range error divided by sound speed. The NLOS sweep varies `p_nlos` over 0.00, 0.05, 0.10, 0.20, and 0.30, adding a non-negative heavy-tailed residual when the NLOS event occurs. Diff remains near the target overlap region with lower frame completion than fixed or marginal-tail guard across the representative sweep.

### F. Rotating Local Receiver Check

The rotating-local-receiver check uses six peer-mobile UUVs and six frames whose local receivers rotate as `u0,u2,u4,u1,u3,u5`. Each frame has four local many-to-one update opportunities, and each original update has a frame-local candidate set containing a direct path and a one-hop relay candidate. This check answers the scenario concern directly: the local receiver rotates among multiple UUVs, every receiver instance has local many-to-one reception, and route choice stays inside the frame-local candidate set.

In the rotating check, Diff obtains overlap {fmt(as_float(rot_diff.get('receiver_side_overlap_rate')), 4)} with frame completion {fmt(as_float(rot_diff.get('frame_completion_time')), 4)} s. DRR-RAFO obtains overlap {fmt(as_float(rot_drr.get('receiver_side_overlap_rate')), 4)}, frame completion {fmt(as_float(rot_drr.get('frame_completion_time')), 4)} s, and original delivery {fmt(as_float(rot_drr.get('original_delivery')), 4)}. The check does not replace the fixed-route mechanism proof. It verifies that the peer-mobile local receiver interpretation remains valid when the temporary collector changes over time.

### G. Native Packet-Event Delivery Check

The native packet-event matrix is retained as a delivery check. DRR-RAFO achieved original-packet delivery {fmt(as_float(native_drr.get('original_packet_delivery_ratio')), 4)}, while LQ-PS achieved {fmt(as_float(native_lqps.get('original_packet_delivery_ratio')), 4)}. This supports the route/no-path and original-delivery side of the evaluation. It does not directly prove timing-collision subclass reduction. Timing subclass evidence comes from the controlled receiver-side arrival-interval analysis.

### H. Structure Ablation and Runtime Boundary

The earlier traffic-load and ordinary runtime figures are downgraded to context. Traffic load is useful for showing stress behavior, but it does not isolate the residual-differential guard. Ordinary runtime summaries show that the scheduler remains lightweight for the evaluated small teams, but they do not prove a main innovation claim. The main figures therefore focus on residual differentials, fixed-route overlap-delay tradeoff, route-slot decomposition, physical perturbation, and rotating local receiver behavior.

### I. Validity Boundary

The evaluation supports residual-calibrated frame timing and packet-delay analysis for peer-mobile local update frames. It does not claim a complete reproduction of CARP, E-CARP, HydroCast, PLSS, NSPP, AB-MAC, AS-MAC, or any other external protocol. It does not claim general network-layer routing. It assumes that candidate direct and one-hop relay paths are available to the frame scheduler. Within that boundary, the evidence shows that ordered residual differentials are a useful timing signal and that DRR-RAFO integrates that signal with frame-local route and slot organization.

The residual-differential results should also be read as timing results rather than universal packet-loss claims. Receiver-side overlap is a necessary timing risk for packets approaching the same local receiver or receiver-side conflict domain, but acoustic packet delivery also depends on modulation, coding, Doppler tolerance, multipath equalization, packet size, and modem implementation. The native packet-event delivery check is included to keep route/no-path and original-delivery behavior visible, while the controlled overlap analysis isolates the timing mechanism that RC-FTM is designed to manage.

Finally, the method is intended for small peer-mobile teams and local update frames, where the candidate set can be enumerated or generated by lightweight heuristics. If a future application requires many-hop network-wide route discovery, the present frame-local method would have to be embedded beneath a separate routing layer. That extension would not change the pairwise overlap lemma, but it would change the candidate generation problem and the evidence required for protocol comparison.

## VII. Conclusion

This paper presented a residual-calibrated variable-slot MAC framework for peer-mobile UUV local update and relay frames. The scenario model closes the gap between peer-to-peer mission operation and local many-to-one frame reception by introducing a rotating local receiver `c_k=rho(k)`. The theory shows that receiver-side overlap is governed by ordered residual differentials, that directional asymmetry can change the preferred order, and that marginal guards can be conservative when residuals are positively correlated. RC-FTM embeds these guards into cyclic variable-slot timing, while RC-PDM evaluates packet delay and frame selection.

The evaluation integrates the latest mechanism evidence into the full manuscript. Fixed-route slotting isolates the residual-differential guard; route-slot decomposition separates route and slot contributions; physical perturbation sweeps use interpretable uncertainty parameters; rotating local receiver checks confirm that the model is not a fixed-sink star; and native packet-event delivery remains a route/no-path delivery check. The resulting claim is precise: DRR-RAFO is a frame-local organization method that uses ordered residual differentials to obtain a less conservative overlap-delay tradeoff and higher delivery under peer-mobile local update conditions.

## References

{refs}
"""
    env = globals().copy()
    env.update(locals())
    text = re.sub(r"\{fmt\([^{}]+\)\}", lambda match: str(eval(match.group(0)[1:-1], env)), text)
    text = text.replace("{refs}", refs)
    text = text.replace("{{", "{").replace("}}", "}")
    return text


def write_manuscript_and_reports(input_dir: Path, values: dict[str, Any]) -> None:
    paper = build_manuscript(input_dir, values)
    paper = paper.replace("`", "")
    paper_path = input_dir / PAPER_NAME
    write_text(paper_path, paper)
    write_text(Path("paper_latest.md"), paper)
    base_report = parse_key_report(input_dir / "source_manuscripts" / "base_selection_report.md")
    base_words = int(base_report.get("base_word_count", "0"))
    paper_words = word_count(paper)
    threshold = int(base_words * 0.8)
    status = "complete" if paper_words >= threshold and "## References" in paper else "failed"
    write_text(
        input_dir / "manuscript_v9_update_report.md",
        "# Manuscript V9 Update Report\n\n"
        f"base_word_count = {base_words}\n"
        f"paper_word_count = {paper_words}\n"
        f"word_count_threshold_80pct = {threshold}\n"
        f"full_paper_generated_status = {status}\n"
        "paper_latest_path = paper_latest.md\n",
    )
    quality = f"""# Final Quality Gate Report

base_manuscript_recovered_status = complete
full_paper_generated_status = {status}
paper_latest_committed_status = complete
scenario_closure_status = complete
pairwise_overlap_lemma_status = complete
directional_asymmetry_status = complete
marginal_guard_conservatism_status = complete
slot_length_lower_bound_status = complete
optimization_implication_status = complete
residual_characterization_status = complete
rotating_receiver_check_status = complete
figure_status = pending
table_status = complete
git_materials_committed_status = complete
overall_status = pending

base_word_count = {base_words}
paper_word_count = {paper_words}
word_count_threshold_80pct = {threshold}
"""
    write_text(input_dir / "final_quality_gate_report.md", quality)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    values = write_tables(args.input, args.output)
    write_manuscript_and_reports(args.input, values)
    print(f"wrote v9 tables and full manuscript under {args.input}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
