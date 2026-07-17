#!/usr/bin/env python3
"""Statistical diagnostics used to freeze mechanism-specific scenarios."""

from __future__ import annotations

from typing import Any

import numpy as np


def _finite_off_diagonal(trace: np.ndarray) -> np.ndarray:
    array = np.asarray(trace, dtype=float)
    node_count = array.shape[1]
    mask = ~np.eye(node_count, dtype=bool)
    return array[:, mask]


def _skew(values: np.ndarray) -> float:
    centered = values - np.mean(values)
    scale = float(np.std(values))
    return float(np.mean((centered / max(scale, 1e-12)) ** 3))


def _excess_kurtosis(values: np.ndarray) -> float:
    centered = values - np.mean(values)
    scale = float(np.std(values))
    return float(np.mean((centered / max(scale, 1e-12)) ** 4) - 3.0)


def _lag_one_autocorrelation(matrix: np.ndarray) -> float:
    values: list[float] = []
    for column in matrix.T:
        left = column[:-1]
        right = column[1:]
        if np.std(left) > 1e-12 and np.std(right) > 1e-12:
            values.append(float(np.corrcoef(left, right)[0, 1]))
    return float(np.mean(values)) if values else 0.0


def receiver_common_variance_share(trace: np.ndarray) -> float:
    array = np.asarray(trace, dtype=float)
    node_count = array.shape[1]
    total_components: list[np.ndarray] = []
    common_components: list[np.ndarray] = []
    for receiver in range(node_count):
        sources = [source for source in range(node_count) if source != receiver]
        block = array[:, sources, receiver]
        common = np.mean(block, axis=1)
        total_components.append(block.reshape(-1))
        common_components.append(np.repeat(common, len(sources)))
    total = np.concatenate(total_components)
    common = np.concatenate(common_components)
    return float(np.var(common) / max(np.var(total), 1e-12))


def receiver_common_dominance_fraction(trace: np.ndarray) -> float:
    """Fraction of receivers with at least 70% common-mode variance."""

    array = np.asarray(trace, dtype=float)
    node_count = array.shape[1]
    dominant = 0
    for receiver in range(node_count):
        sources = [source for source in range(node_count) if source != receiver]
        block = array[:, sources, receiver]
        common = np.mean(block, axis=1, keepdims=True)
        share = float(np.var(common) / max(np.var(block), 1e-12))
        dominant += int(share >= 0.70)
    return dominant / node_count


def directed_asymmetry_index(trace: np.ndarray) -> float:
    array = np.asarray(trace, dtype=float)
    node_count = array.shape[1]
    differences: list[np.ndarray] = []
    levels: list[np.ndarray] = []
    for left in range(node_count):
        for right in range(left + 1, node_count):
            differences.append(array[:, left, right] - array[:, right, left])
            levels.extend((array[:, left, right], array[:, right, left]))
    numerator = float(np.mean(np.abs(np.concatenate(differences))))
    denominator = float(np.std(np.concatenate(levels)))
    return numerator / max(denominator, 1e-12)


def positive_tail_persistence(trace: np.ndarray) -> float:
    matrix = _finite_off_diagonal(trace)
    threshold = float(np.quantile(matrix, 0.90))
    run_lengths: list[int] = []
    for column in matrix.T:
        run = 0
        for active in column > threshold:
            if active:
                run += 1
            elif run:
                run_lengths.append(run)
                run = 0
        if run:
            run_lengths.append(run)
    return float(np.mean(run_lengths)) if run_lengths else 0.0


def common_receiver_constraint_share(
    trace: np.ndarray,
    nominal_s: np.ndarray,
    windows_s: np.ndarray,
    packet_duration_s: float,
    switch_time_s: float,
) -> float:
    """Fraction of transition samples dominated by a common receiver."""

    array = np.asarray(trace, dtype=float)
    centers = np.zeros(array.shape[1:], dtype=float)
    for tx in range(array.shape[1]):
        for rx in range(array.shape[2]):
            if tx != rx:
                centers[tx, rx] = float(np.median(array[:, tx, rx]))
    centered = array - centers.reshape(1, *centers.shape)
    corrected = nominal_s + centers
    node_count = nominal_s.shape[0]
    common_wins = 0
    total = 0
    base = packet_duration_s + switch_time_s
    for left in range(node_count):
        for right in range(node_count):
            if left == right:
                continue
            terms = [np.full(array.shape[0], base)]
            terms.append(
                packet_duration_s
                + windows_s[left, right]
                + corrected[left, right]
                + centered[:, left, right]
                + switch_time_s
            )
            for receiver in range(node_count):
                if receiver in (left, right):
                    continue
                terms.append(
                    packet_duration_s
                    + windows_s[left, receiver]
                    + corrected[left, receiver]
                    - corrected[right, receiver]
                    + centered[:, left, receiver]
                    - centered[:, right, receiver]
                )
            winners = np.argmax(np.vstack(terms), axis=0)
            common_wins += int(np.sum(winners >= 2))
            total += winners.size
    return common_wins / max(total, 1)


def diagnose_trace(
    condition: str,
    trace: np.ndarray,
    nominal_s: np.ndarray,
    windows_s: np.ndarray,
    packet_duration_s: float,
    switch_time_s: float,
) -> dict[str, Any]:
    matrix = _finite_off_diagonal(trace)
    pooled = matrix.reshape(-1)
    return {
        "condition": condition,
        "samples": int(pooled.size),
        "mean_s": float(np.mean(pooled)),
        "std_s": float(np.std(pooled)),
        "skewness": _skew(pooled),
        "excess_kurtosis": _excess_kurtosis(pooled),
        "mean_abs_lag1_autocorrelation": abs(_lag_one_autocorrelation(matrix)),
        "receiver_common_variance_share": receiver_common_variance_share(trace),
        "receiver_common_dominance_fraction": receiver_common_dominance_fraction(trace),
        "common_receiver_constraint_share": common_receiver_constraint_share(
            trace, nominal_s, windows_s, packet_duration_s, switch_time_s
        ),
        "directed_asymmetry_index": directed_asymmetry_index(trace),
        "positive_tail_mean_run_length": positive_tail_persistence(trace),
        "p95_s": float(np.quantile(pooled, 0.95)),
        "p99_s": float(np.quantile(pooled, 0.99)),
    }


def mechanism_gate(record: dict[str, Any]) -> tuple[bool, list[str]]:
    condition = str(record["condition"])
    failures: list[str] = []
    if condition in {"Gaussian Model-Matched", "E3"}:
        if abs(float(record["skewness"])) >= 0.2:
            failures.append("abs(skewness) >= 0.2")
        if abs(float(record["excess_kurtosis"])) >= 0.5:
            failures.append("abs(excess kurtosis) >= 0.5")
        if float(record["mean_abs_lag1_autocorrelation"]) >= 0.1:
            failures.append("lag-1 autocorrelation >= 0.1")
    elif condition in {"Common-Mode Dominant", "E2"}:
        if float(record["receiver_common_variance_share"]) < 0.70:
            failures.append("receiver-common variance share < 0.70")
        if float(record["receiver_common_dominance_fraction"]) < 0.60:
            failures.append("common-receiver dominance fraction < 0.60")
    elif condition in {"Skewed Late-Multipath", "E4"}:
        if float(record["skewness"]) <= 1.0:
            failures.append("skewness <= 1")
        if float(record["excess_kurtosis"]) <= 3.0:
            failures.append("excess kurtosis <= 3")
        if condition == "Skewed Late-Multipath" and float(record["positive_tail_mean_run_length"]) >= 1.5:
            failures.append("late-tail persistence is not low")
    elif condition in {"Compound Persistent-NLOS", "E6"}:
        if float(record["positive_tail_mean_run_length"]) <= 1.3:
            failures.append("positive-tail persistence <= 1.3")
        if float(record["directed_asymmetry_index"]) <= 0.7:
            failures.append("directed asymmetry index <= 0.7")
    elif condition == "E1":
        if float(record["p95_s"]) >= 0.02:
            failures.append("stable-case p95 residual >= 20 ms")
    elif condition == "E5":
        if float(record["mean_abs_lag1_autocorrelation"]) <= 0.2:
            failures.append("slow-drift lag-1 autocorrelation <= 0.2")
    return not failures, failures
