#!/usr/bin/env python3
"""Build explicit packet-demand files for RC-MAC RC-PDM evaluation.

The smoke default is a representative state-exchange demand. It intentionally
exercises routed packet chains and packet-delay accounting; it is not a final
traffic-load experiment.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict, deque
from pathlib import Path
from typing import Any


DEFAULT_SCENARIO_INDEX = Path("experiment_manifests/generated_scenarios/smoke/smoke_scenario_index.csv")
DEFAULT_CASE_MANIFEST = Path("experiment_manifests/rc_mac_final_case_manifest.csv")
DEFAULT_ADAPTER_SUMMARY = Path("experiment_smoke_outputs/smoke_adapter_summary.csv")
DEFAULT_OUTPUT_DIR = Path("experiment_smoke_outputs")


PACKET_PROFILES = {
    "short_80bit": {"payload_bits": 80, "weight": 1.2},
    "medium_800bit": {"payload_bits": 800, "weight": 1.0},
    "long_2s": {"payload_bits": 3000, "weight": 0.8},
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def adjacency_from_pairs(pairs: list[list[int]]) -> dict[int, list[int]]:
    adj: dict[int, list[int]] = defaultdict(list)
    for src, dst in pairs:
        adj[int(src)].append(int(dst))
    for src in adj:
        adj[src] = sorted(set(adj[src]))
    return dict(adj)


def shortest_path(adj: dict[int, list[int]], src: int, dst: int) -> list[int]:
    if src == dst:
        return [src]
    queue: deque[list[int]] = deque([[src]])
    seen = {src}
    while queue:
        path = queue.popleft()
        tail = path[-1]
        for nxt in adj.get(tail, []):
            if nxt in seen:
                continue
            next_path = path + [nxt]
            if nxt == dst:
                return next_path
            seen.add(nxt)
            queue.append(next_path)
    return []


def path_to_links(path: list[int]) -> list[str]:
    return [f"{path[i]}->{path[i + 1]}" for i in range(len(path) - 1)]


def all_routed_pairs(nodes: list[int], adj: dict[int, list[int]]) -> list[dict[str, object]]:
    routed: list[dict[str, object]] = []
    for src in nodes:
        for dst in nodes:
            if src == dst:
                continue
            path = shortest_path(adj, src, dst)
            if len(path) < 2:
                continue
            links = path_to_links(path)
            routed.append(
                {
                    "src_id": src,
                    "dst_id": dst,
                    "route_nodes": path,
                    "route_links": links,
                    "hop_count": len(links),
                }
            )
    routed.sort(key=lambda r: (-int(r["hop_count"]), int(r["src_id"]), int(r["dst_id"])))
    return routed


def representative_pairs(routed: list[dict[str, object]], max_packets_per_cycle: int) -> list[dict[str, object]]:
    if len(routed) <= max_packets_per_cycle:
        return routed
    selected: list[dict[str, object]] = []
    seen: set[tuple[int, int]] = set()
    for row in routed:
        src = int(row["src_id"])
        dst = int(row["dst_id"])
        reverse = (dst, src)
        if reverse in seen and len(selected) < max_packets_per_cycle // 2:
            continue
        selected.append(row)
        seen.add((src, dst))
        if len(selected) >= max_packets_per_cycle:
            break
    return selected


def deterministic_traffic_pairs(
    routed: list[dict[str, object]],
    cycle_id: int,
    traffic_load_pps: float,
    cycle_duration_s: float,
) -> list[dict[str, object]]:
    if traffic_load_pps <= 0:
        return []
    period = max(1, round(1.0 / (traffic_load_pps * cycle_duration_s)))
    selected: list[dict[str, object]] = []
    for index, row in enumerate(routed):
        if (cycle_id + index * 17) % period == 0:
            item = dict(row)
            offset_unit = ((index * 37 + cycle_id * 11) % 1000) / 1000.0
            item["generation_offset_s"] = offset_unit * cycle_duration_s
            selected.append(item)
    selected.sort(key=lambda row: float(row.get("generation_offset_s", 0.0)))
    return selected


def build_demand_rows(
    scenario: dict[str, Any],
    case_row: dict[str, str],
    scenario_id: str,
    mode: str,
    cycle_duration_s: float,
    max_packets_per_cycle: int,
    representative_period_cycles: int,
) -> list[dict[str, object]]:
    duration_s = float(scenario["simulation"]["duration"])
    cycle_count = int(duration_s // cycle_duration_s) + 1
    nodes = sorted(int(node["id"]) for node in scenario["nodes"])
    adj = adjacency_from_pairs(scenario["topology"]["pairs"])
    routed = all_routed_pairs(nodes, adj)
    if not routed:
        raise ValueError(f"no routed pairs for {scenario_id}")

    packet_profile = case_row.get("packet_profile", "medium_800bit")
    profile = PACKET_PROFILES.get(packet_profile, PACKET_PROFILES["medium_800bit"])
    traffic_load_pps = float(case_row.get("traffic_load_pps", "0") or 0.0)

    rows: list[dict[str, object]] = []
    packet_index = 0
    for cycle_id in range(cycle_count):
        if mode == "representative":
            if representative_period_cycles > 1 and cycle_id % representative_period_cycles != 0:
                pairs = []
            else:
                pairs = representative_pairs(routed, max_packets_per_cycle)
        elif mode == "traffic_rate":
            pairs = deterministic_traffic_pairs(routed, cycle_id, traffic_load_pps, cycle_duration_s)
            pairs = pairs[:max_packets_per_cycle]
        else:
            raise ValueError(f"unsupported demand mode: {mode}")

        for pair in pairs:
            packet_id = f"{scenario_id}_p{packet_index:07d}"
            packet_index += 1
            generation_offset_s = float(pair.get("generation_offset_s", 0.0))
            generation_time_s = cycle_id * cycle_duration_s + generation_offset_s
            rows.append(
                {
                    "packet_id": packet_id,
                    "scenario_id": scenario_id,
                    "case_id": case_row["case_id"],
                    "cycle_id": cycle_id,
                    "generation_time_s": f"{generation_time_s:.6f}",
                    "generation_offset_s": f"{generation_offset_s:.6f}",
                    "src_id": pair["src_id"],
                    "dst_id": pair["dst_id"],
                    "weight": profile["weight"],
                    "payload_bits": profile["payload_bits"],
                    "packet_profile": packet_profile,
                    "traffic_load_pps": traffic_load_pps,
                    "demand_mode": mode,
                    "route_nodes": " ".join(str(x) for x in pair["route_nodes"]),
                    "route_links": ";".join(str(x) for x in pair["route_links"]),
                    "hop_count": pair["hop_count"],
                }
            )
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="Build RC-MAC packet-demand files.")
    parser.add_argument("--scenario-index", type=Path, default=DEFAULT_SCENARIO_INDEX)
    parser.add_argument("--case-manifest", type=Path, default=DEFAULT_CASE_MANIFEST)
    parser.add_argument("--adapter-summary", type=Path, default=DEFAULT_ADAPTER_SUMMARY)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--mode", choices=["representative", "traffic_rate"], default="representative")
    parser.add_argument("--packet-demand-name", default="packet_demand.csv")
    parser.add_argument("--summary-name", default="")
    parser.add_argument("--cycle-duration-s", type=float, default=1.0)
    parser.add_argument("--max-packets-per-cycle", type=int, default=12)
    parser.add_argument("--representative-period-cycles", type=int, default=1)
    args = parser.parse_args()

    scenario_rows = read_csv(args.scenario_index)
    case_rows = {row["case_id"]: row for row in read_csv(args.case_manifest)}
    adapter_rows = {row["scenario_id"]: row for row in read_csv(args.adapter_summary)}

    summary_rows: list[dict[str, object]] = []
    for scenario_row in scenario_rows:
        scenario_id = scenario_row["scenario_id"]
        scenario_file = Path(scenario_row["scenario_file"])
        if not scenario_file.is_absolute():
            scenario_file = Path(".") / scenario_file
        case_row = case_rows[scenario_row["case_id"]]
        scenario = load_json(scenario_file)
        demand_rows = build_demand_rows(
            scenario,
            case_row,
            scenario_id,
            args.mode,
            args.cycle_duration_s,
            args.max_packets_per_cycle,
            args.representative_period_cycles,
        )

        if scenario_id in adapter_rows:
            out_dir = Path(adapter_rows[scenario_id]["output_dir"])
        else:
            out_dir = args.output_dir / scenario_id
        demand_path = out_dir / args.packet_demand_name
        write_csv(demand_path, demand_rows)

        hop_counts = [int(row["hop_count"]) for row in demand_rows]
        summary_rows.append(
            {
                "scenario_id": scenario_id,
                "case_id": scenario_row["case_id"],
                "demand_file": str(demand_path),
                "demand_mode": args.mode,
                "packet_count": len(demand_rows),
                "cycle_duration_s": args.cycle_duration_s,
                "max_packets_per_cycle": args.max_packets_per_cycle,
                "representative_period_cycles": args.representative_period_cycles,
                "mean_hop_count": (sum(hop_counts) / len(hop_counts)) if hop_counts else 0.0,
                "max_hop_count": max(hop_counts) if hop_counts else 0,
                "packet_profile": case_row.get("packet_profile", ""),
                "traffic_load_pps": case_row.get("traffic_load_pps", ""),
            }
        )
        print(scenario_id, "packets", len(demand_rows), "demand", demand_path)

    summary_name = args.summary_name
    if not summary_name:
        if args.mode == "representative" and args.packet_demand_name == "packet_demand.csv":
            summary_name = "packet_demand_summary.csv"
        else:
            summary_name = f"packet_demand_summary_{args.mode}.csv"
    summary_path = args.output_dir / summary_name
    write_csv(summary_path, summary_rows)
    meta = {
        "scenario_count": len(scenario_rows),
        "summary_path": str(summary_path),
        "mode": args.mode,
        "packet_demand_name": args.packet_demand_name,
        "cycle_duration_s": args.cycle_duration_s,
        "max_packets_per_cycle": args.max_packets_per_cycle,
        "representative_period_cycles": args.representative_period_cycles,
        "note": (
            "Representative demand is for smoke RC-PDM regression, not final traffic-load evidence."
            if args.mode == "representative"
            else "Traffic-rate demand uses deterministic arrivals for queue-aware evaluator regression."
        ),
    }
    with (args.output_dir / "packet_demand_summary.json").open("w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
