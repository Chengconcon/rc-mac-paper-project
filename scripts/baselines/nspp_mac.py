"""Maintainable NSPP-MAC scheduling baseline extracted from uploaded test7.py."""

from __future__ import annotations

from statistics import NormalDist
from typing import Any

import numpy as np


SOUND_SPEED = 1500.0
TF_DEFAULT = 0.5
TF_COMPARE = 2.0
ERROR_RATIO = 0.05
MC_N = 200
GRID_SPACING = 100.0
SENDING_RATE_KBPS = 4.0
ETA_VALUES = (0.91, 0.92, 0.93, 0.99)
A_VALUES = tuple(range(2, 20))


def generate_nodes(a: int, d: float, seed: int | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Generate the square-grid random-node model used by the uploaded NSPP-MAC code."""
    rng = np.random.default_rng(seed)
    coords = []
    for i in range(a):
        for j in range(a):
            coords.append([i * d + rng.random() * d, j * d + rng.random() * d])
    xy = np.asarray(coords, dtype=float)
    receiver = xy[0]
    distances = np.linalg.norm(xy - receiver, axis=1)
    return xy, distances


def apply_error(
    distances: np.ndarray,
    error_ratio: float = ERROR_RATIO,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Apply the uniform distance perturbation model from the uploaded code."""
    rng = rng or np.random.default_rng()
    distances = np.asarray(distances, dtype=float)
    delta = distances * rng.uniform(-error_ratio, error_ratio, size=len(distances))
    return distances + delta


def heuristic_schedule(
    distances: np.ndarray,
    packet_duration: float,
    sound_speed: float = SOUND_SPEED,
    eta: float = 0.93,
    error_ratio: float = ERROR_RATIO,
) -> tuple[np.ndarray, float]:
    """Position-perturbation-aware NSPP-MAC heuristic schedule."""
    distances = np.asarray(distances, dtype=float)
    if len(distances) == 0:
        return np.asarray([], dtype=float), 0.0
    order = np.argsort(distances)
    starts = np.zeros(len(distances), dtype=float)
    phi_inv = NormalDist().inv_cdf(float(eta))
    sigma_d = error_ratio * distances
    guards = []
    for k in range(1, len(distances)):
        prev_idx = int(order[k - 1])
        cur_idx = int(order[k])
        guard = phi_inv * float(np.sqrt(sigma_d[prev_idx] ** 2 + sigma_d[cur_idx] ** 2)) / sound_speed
        guards.append(max(0.0, guard))
        starts[cur_idx] = (
            starts[prev_idx]
            + distances[prev_idx] / sound_speed
            + packet_duration
            + max(0.0, guard)
            - distances[cur_idx] / sound_speed
        )
    return starts, float(np.mean(guards)) if guards else 0.0


def fixed_guard_schedule(
    distances: np.ndarray,
    packet_duration: float,
    sound_speed: float = SOUND_SPEED,
) -> tuple[np.ndarray, float]:
    """TDMA-like fixed guard schedule retained from the uploaded NSPP-MAC script."""
    distances = np.asarray(distances, dtype=float)
    if len(distances) == 0:
        return np.asarray([], dtype=float), 0.0
    if len(distances) == 1:
        return np.zeros(1, dtype=float), 0.0
    max_delay = float(np.max(distances)) / sound_speed
    slot_duration = packet_duration + 0.1 * max_delay
    order = np.argsort(distances)
    starts = np.full(len(distances), np.inf, dtype=float)
    slot_ends: list[float] = []
    for idx in order:
        send_time = 0.0
        while True:
            arrival_start = send_time + distances[idx] / sound_speed
            arrival_end = arrival_start + slot_duration
            if all(arrival_start >= prev_end for prev_end in slot_ends):
                starts[idx] = send_time
                slot_ends.append(arrival_end)
                break
            send_time += slot_duration
    arrivals = starts + distances / sound_speed
    sorted_arrivals = np.sort(arrivals)
    gaps = sorted_arrivals[1:] - (sorted_arrivals[:-1] + packet_duration)
    return starts, float(np.mean(gaps)) if len(gaps) else 0.0


def polling_schedule(
    distances: np.ndarray,
    packet_duration: float,
    sound_speed: float = SOUND_SPEED,
) -> tuple[np.ndarray, float]:
    """Polling reference schedule retained from the uploaded NSPP-MAC script."""
    distances = np.asarray(distances, dtype=float)
    if len(distances) == 0:
        return np.asarray([], dtype=float), 0.0
    order = np.argsort(distances)
    starts = np.zeros(len(distances), dtype=float)
    gaps = []
    for k in range(1, len(distances)):
        prev_idx = int(order[k - 1])
        cur_idx = int(order[k])
        starts[cur_idx] = starts[prev_idx] + packet_duration + (distances[prev_idx] + distances[cur_idx]) / sound_speed
        arr_prev = starts[prev_idx] + distances[prev_idx] / sound_speed
        arr_cur = starts[cur_idx] + distances[cur_idx] / sound_speed
        gaps.append(arr_cur - arr_prev - packet_duration)
    return starts, float(np.mean(gaps)) if gaps else 0.0


def collision_probability(
    distances: np.ndarray,
    starts: np.ndarray,
    packet_duration: float,
    sound_speed: float = SOUND_SPEED,
    mc_runs: int = MC_N,
    error_ratio: float = ERROR_RATIO,
    seed: int | None = None,
) -> float:
    """Monte-Carlo timing collision probability from the uploaded NSPP-MAC script."""
    rng = np.random.default_rng(seed)
    distances = np.asarray(distances, dtype=float)
    starts = np.asarray(starts, dtype=float)
    if len(distances) <= 1:
        return 0.0
    order = np.argsort(distances)
    collided_packets = 0
    for _ in range(int(mc_runs)):
        perturbed = apply_error(distances, error_ratio=error_ratio, rng=rng)
        arrivals = starts + perturbed / sound_speed
        sorted_arrivals = arrivals[order]
        collided_packets += int(np.count_nonzero(np.diff(sorted_arrivals) < packet_duration))
    return collided_packets / (len(distances) * int(mc_runs))


def save_scale_data(filename: str, data_dict: dict[Any, list[float]]) -> dict[str, list[float]]:
    """Return the table payload used by the original save_scale_data helper."""
    table: dict[str, list[float]] = {
        "a": list(A_VALUES),
        "N": [x**2 for x in A_VALUES],
    }
    for eta in ETA_VALUES:
        table[f"NSPP_{eta}"] = list(data_dict.get(eta, []))
    if "Opt" in data_dict:
        table["TDMA"] = list(data_dict["Opt"])
    if "Poll" in data_dict:
        table["Polling"] = list(data_dict["Poll"])
    table["source_filename"] = [filename] * len(table["a"])
    return table


def nspp_mac_schedule(
    distances: np.ndarray,
    packet_duration: float,
    sound_speed: float = SOUND_SPEED,
    eta: float = 0.93,
    error_ratio: float = ERROR_RATIO,
    order: str = "distance",
) -> dict[str, Any]:
    """Return NSPP-MAC scheduled transmission times and guard statistics."""
    if order != "distance":
        raise ValueError("The uploaded NSPP-MAC code orders transmissions by distance.")
    starts, avg_guard = heuristic_schedule(
        distances,
        packet_duration=packet_duration,
        sound_speed=sound_speed,
        eta=eta,
        error_ratio=error_ratio,
    )
    return {
        "starts": starts,
        "average_guard": avg_guard,
        "guard_overhead": avg_guard * max(0, len(starts) - 1),
        "eta": float(eta),
        "order": order,
    }


def evaluate_nspp_mac(
    distances: np.ndarray,
    packet_duration: float,
    sound_speed: float = SOUND_SPEED,
    eta: float = 0.93,
    error_ratio: float = ERROR_RATIO,
    mc_runs: int = MC_N,
    sending_rate_kbps: float = SENDING_RATE_KBPS,
    seed: int | None = None,
) -> dict[str, float]:
    """Evaluate NSPP-MAC using the uploaded script's timing metrics."""
    schedule = nspp_mac_schedule(
        distances,
        packet_duration=packet_duration,
        sound_speed=sound_speed,
        eta=eta,
        error_ratio=error_ratio,
    )
    starts = np.asarray(schedule["starts"], dtype=float)
    distances = np.asarray(distances, dtype=float)
    collision = collision_probability(
        distances,
        starts,
        packet_duration=packet_duration,
        sound_speed=sound_speed,
        mc_runs=mc_runs,
        error_ratio=error_ratio,
        seed=seed,
    )
    arrivals = starts + distances / sound_speed
    packet_delay = arrivals + packet_duration
    completion = float(np.max(packet_delay)) if len(packet_delay) else 0.0
    useful_bits = len(distances) * packet_duration * sending_rate_kbps * 1000.0 * max(0.0, 1.0 - collision)
    return {
        "guard_overhead": float(schedule["guard_overhead"]),
        "receiver_side_overlap_rate": float(collision),
        "collision_probability": float(collision),
        "mean_packet_delay": float(np.mean(packet_delay)) if len(packet_delay) else 0.0,
        "p95_packet_delay": float(np.percentile(packet_delay, 95.0)) if len(packet_delay) else 0.0,
        "frame_completion_time": completion,
        "update_interval": completion,
        "goodput": useful_bits / completion if completion > 0 else 0.0,
        "original_delivery": max(0.0, min(1.0, 1.0 - collision)),
    }
