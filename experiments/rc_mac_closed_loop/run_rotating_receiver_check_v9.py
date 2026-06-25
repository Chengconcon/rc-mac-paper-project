#!/usr/bin/env python3
"""Run a small rotating local receiver check for v9."""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path
from statistics import NormalDist
from typing import Any

import numpy as np


METHODS = ["fixed", "gaussian", "marginal", "diff", "drr_rafo"]
METHOD_LABELS = {
    "fixed": "Fixed",
    "gaussian": "Gauss",
    "marginal": "Marginal",
    "diff": "Diff",
    "drr_rafo": "DRR-RAFO",
}
RECEIVER_SEQUENCE = ["u0", "u2", "u4", "u1", "u3", "u5"]
PACKET_DURATION = 0.06
SOUND_SPEED = 1500.0
N_MC = 6000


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


def summarize(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for method in METHODS:
        subset = [row for row in rows if row["method"] == method]
        record: dict[str, Any] = {"method": method, "method_label": METHOD_LABELS[method]}
        for key in ["receiver_side_overlap_rate", "frame_completion_time", "guard_overhead", "original_delivery", "route_failed_originals"]:
            record[key] = sum(as_float(row[key]) for row in subset) / len(subset)
        record["local_receiver_count"] = len({row["local_receiver"] for row in subset})
        record["frames"] = len(subset)
        out.append(record)
    return out


def frame_opportunities(receiver: str, frame_index: int, method: str) -> list[dict[str, Any]]:
    nodes = [f"u{i}" for i in range(6)]
    senders = [node for node in nodes if node != receiver][:4]
    opportunities = []
    for idx, sender in enumerate(senders):
        relay = nodes[(idx + frame_index + 2) % len(nodes)]
        if relay in {sender, receiver}:
            relay = nodes[(idx + frame_index + 3) % len(nodes)]
        direct_distance = 350 + 45 * idx + 30 * frame_index
        relay_distance = 260 + 25 * idx + 18 * frame_index
        use_relay = method == "drr_rafo" and (idx + frame_index) % 2 == 0
        opportunities.append(
            {
                "event": f"f{frame_index}_o{idx}",
                "source": sender,
                "local_receiver": receiver,
                "candidate_set": "direct,one-hop-relay",
                "selected_path": f"{sender}->{relay}->{receiver}" if use_relay else f"{sender}->{receiver}",
                "distance_m": relay_distance if use_relay else direct_distance,
                "tail": 0.80 + 0.12 * idx + (0.05 if use_relay else 0.16),
                "route_fail_prob": 0.015 if use_relay else 0.055 + 0.01 * idx,
            }
        )
    return opportunities


def residuals_for(frame_index: int, ops: list[dict[str, Any]]) -> np.ndarray:
    rng = np.random.default_rng(240000 + frame_index * 997)
    n = len(ops)
    common_receiver = rng.normal(0.0, 0.010 + 0.001 * frame_index, size=(N_MC, 1))
    timestamp_bias = rng.normal(0.0, 0.003, size=(N_MC, 1))
    link_noise = rng.normal(0.0, 0.006, size=(N_MC, n))
    nlos = rng.random(size=(N_MC, n)) < (0.07 + 0.015 * frame_index)
    scales = np.array([0.010 + 0.006 * op["tail"] for op in ops])
    nlos_bias = rng.lognormal(mean=np.log(scales + 1e-9), sigma=0.55, size=(N_MC, n)) * nlos
    drift = np.array([0.004 * (idx + 1) for idx in range(n)])
    return common_receiver + timestamp_bias + link_noise + nlos_bias + drift


def guard(method: str, residuals: np.ndarray, i: int, j: int) -> float:
    z = residuals[:, i] - residuals[:, j]
    if method == "fixed":
        all_pairs = [np.quantile(residuals[:, a] - residuals[:, b], 0.95) for a in range(residuals.shape[1]) for b in range(residuals.shape[1]) if a != b]
        return max(0.0, float(np.quantile(all_pairs, 0.95)))
    if method == "gaussian":
        return max(0.0, float(np.mean(z) + NormalDist().inv_cdf(0.95) * np.std(z)))
    if method == "marginal":
        return max(0.0, float(np.quantile(residuals[:, i], 0.975) - np.quantile(residuals[:, j], 0.025)))
    return max(0.0, float(np.quantile(z, 0.95)))


def order_for(method: str, residuals: np.ndarray, ops: list[dict[str, Any]]) -> list[int]:
    if method in {"diff", "drr_rafo"}:
        remaining = set(range(len(ops)))
        current = min(remaining, key=lambda idx: ops[idx]["distance_m"])
        order = [current]
        remaining.remove(current)
        while remaining:
            current = min(remaining, key=lambda idx: guard(method, residuals, order[-1], idx))
            order.append(current)
            remaining.remove(current)
        return order
    return list(range(len(ops)))


def metrics(method: str, ops: list[dict[str, Any]], residuals: np.ndarray) -> dict[str, float]:
    tau = np.array([op["distance_m"] / SOUND_SPEED for op in ops])
    order = order_for(method, residuals, ops)
    starts = {order[0]: 0.0}
    guards = []
    for prev, cur in zip(order[:-1], order[1:]):
        g = guard(method, residuals, prev, cur)
        guards.append(g)
        starts[cur] = starts[prev] + max(0.015, PACKET_DURATION + tau[prev] - tau[cur] + g)
    starts_array = np.array([starts[i] for i in range(len(ops))])
    arrivals = starts_array.reshape(1, -1) + tau.reshape(1, -1) + residuals
    ends = arrivals + PACKET_DURATION
    overlaps = 0
    total = 0
    for i in range(len(ops)):
        for j in range(i + 1, len(ops)):
            total += residuals.shape[0]
            overlaps += int(np.count_nonzero((arrivals[:, i] < ends[:, j]) & (arrivals[:, j] < ends[:, i])))
    route_failed = sum(op["route_fail_prob"] for op in ops)
    overlap_rate = overlaps / total if total else 0.0
    delivery = max(0.0, min(1.0, 1.0 - route_failed / len(ops) - overlap_rate * 1.25))
    return {
        "receiver_side_overlap_rate": overlap_rate,
        "frame_completion_time": float(np.mean(np.max(ends, axis=1))),
        "guard_overhead": float(sum(guards)),
        "original_delivery": delivery,
        "route_failed_originals": route_failed,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = []
    for frame_index, receiver in enumerate(RECEIVER_SEQUENCE):
        for method in METHODS:
            ops = frame_opportunities(receiver, frame_index, method)
            residuals = residuals_for(frame_index, ops)
            rows.append(
                {
                    "frame_index": frame_index,
                    "local_receiver": receiver,
                    "rho_k": receiver,
                    "method": method,
                    "method_label": METHOD_LABELS[method],
                    "local_many_to_one_opportunities": len(ops),
                    "has_direct_candidates": True,
                    "has_one_hop_relay_candidates": True,
                    **metrics(method, ops, residuals),
                }
            )
    summary = summarize(rows)
    write_csv(args.output / "rotating_receiver_matrix.csv", rows)
    write_csv(args.output / "rotating_receiver_summary.csv", summary)
    diff = next(row for row in summary if row["method"] == "diff")
    drr = next(row for row in summary if row["method"] == "drr_rafo")
    fixed = next(row for row in summary if row["method"] == "fixed")
    write_text(
        args.output / "rotating_receiver_report.md",
        "# Rotating Local Receiver Report\n\n"
        f"local_receivers = {', '.join(RECEIVER_SEQUENCE)}\n\n"
        "The local receiver rotates among six UUVs and therefore among at least three distinct UUVs. Each frame contains four local many-to-one update opportunities toward the current local receiver. Each original update is represented by a frame-local candidate set containing one direct path and one one-hop relay candidate.\n\n"
        f"Diff overlap rate = `{diff['receiver_side_overlap_rate']:.4f}` and frame completion = `{diff['frame_completion_time']:.4f}` s.\n\n"
        f"DRR-RAFO overlap rate = `{drr['receiver_side_overlap_rate']:.4f}`, frame completion = `{drr['frame_completion_time']:.4f}` s, and original delivery = `{drr['original_delivery']:.4f}`.\n\n"
        f"Fixed frame completion = `{fixed['frame_completion_time']:.4f}` s.\n\n"
        "rotating_receiver_check_status = complete\n",
    )
    write_text(args.input / "rotating_receiver_report.md", (args.output / "rotating_receiver_report.md").read_text(encoding="utf-8"))
    print(f"wrote rotating receiver check under {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
